# First make the inputs, then run the methods and save the measurements.
from pathlib import Path
import csv,json,time,platform,random,statistics
import numpy as np
R=Path(__file__).resolve().parent
OUT=R/'data'
INPUTS=OUT/'inputs'
INPUTS.mkdir(parents=True,exist_ok=True)

def make_data(n: int, d: int, kind: str, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    if kind == "independent":
        x = rng.random((n, d))
    elif kind == "correlated":
        shared = rng.random((n, 1))
        noise = rng.random((n, d))
        x = np.clip(0.8 * shared + 0.2 * noise, 0.0, 1.0)
    elif kind == "anticorrelated":
        # Each row has one randomly selected strong objective and weaker
        # values on the remaining objectives, producing trade-offs.
        x = rng.uniform(0.65, 1.0, size=(n, d))
        pivot = rng.integers(0, d, size=n)
        x[np.arange(n), pivot] = rng.uniform(0.0, 0.15, size=n)
    else:
        raise ValueError(kind)
    return x


def dominates(a,b):
    strict=False
    for x,y in zip(a,b):
        if x>y:return False
        if x<y:strict=True
    return strict
def pairwise(data):
    result=[]; calls=0
    for i,p in enumerate(data):
        for j,q in enumerate(data):
            if i==j:continue
            calls+=1
            if dominates(q,p):break
        else:result.append(p)
    return result,calls
def bnl(data,mtf=False):
    window=[];calls=0
    for p in data:
        remove=[];reject=False
        for i,q in enumerate(window):
            calls+=1
            if dominates(q,p):
                if mtf:window.insert(0,window.pop(i))
                reject=True;break
            calls+=1
            if dominates(p,q):remove.append(i)
        if not reject:
            for i in reversed(remove):window.pop(i)
            window.append(p)
    return window,calls
def sfs(data):
    window=[];calls=0
    for p in sorted(data,key=lambda p:(sum(p),p)):
        for q in window:
            calls+=1
            if dominates(q,p):break
        else:window.append(p)
    return window,calls
def dc(data):
    calls=0
    def solve(points):
        nonlocal calls
        if len(points)<=1:return points
        mid=len(points)//2
        left=solve(points[:mid]);right=solve(points[mid:])
        survivors=[]
        for p in right:
            for q in left:
                calls+=1
                if dominates(q,p):break
            else:survivors.append(p)
        return left+survivors
    return solve(sorted(data)),calls
ALGS={'Naive':pairwise,'BNL':bnl,'BNL-MTF':lambda x:bnl(x,True),'SFS':sfs,'DC-pairmerge':dc}
def oracle(data):
    # Independent array expression; never calls dominates().
    a=np.array(data,dtype=float)
    return {tuple(p) for i,p in enumerate(a)
            if not np.any(np.all(a<=p,axis=1)&np.any(a<p,axis=1))}
def verify():
    cases=[[],[(1.,1.)],[(1.,1.),(1.,1.)],[(0.,0.),(1.,1.),(2.,2.)],
           [(0.,2.),(1.,1.),(2.,0.)],[(1.,2.),(1.,1.),(2.,1.)]]
    rng=np.random.default_rng(72000)
    for d in [2,3,4,6,10]:
        for n in [2,7,25]:
            for rep in range(10):cases.append([tuple(x) for x in rng.integers(-3,4,(n,d))])
    for x in cases:
        expected=oracle(x) if x else set()
        for name,alg in ALGS.items():
            if set(alg(x)[0])!=expected:raise AssertionError((name,x))
def pilot_dominates(a: np.ndarray, b: np.ndarray) -> bool:
    return bool(np.all(a <= b) and np.any(a < b))


def skyline_bnl(data: np.ndarray) -> tuple[np.ndarray, int]:
    candidates: list[np.ndarray] = []
    comparisons = 0
    for point in data:
        rejected = False
        remove: list[int] = []
        for i, candidate in enumerate(candidates):
            comparisons += 1
            if pilot_dominates(candidate, point):
                rejected = True
                break
            if pilot_dominates(point, candidate):
                remove.append(i)
        if not rejected:
            for i in reversed(remove):
                candidates.pop(i)
            candidates.append(point)
    return np.array(candidates).reshape((-1, data.shape[1])), comparisons


def skyline_sfs(data: np.ndarray) -> tuple[np.ndarray, int]:
    # Sum is a monotone score for minimisation: a dominator cannot appear
    # after the dominated point. Lexicographic tie-breaks make ordering stable.
    order = np.lexsort(tuple(data[:, j] for j in reversed(range(data.shape[1]))) + (data.sum(axis=1),))
    candidates: list[np.ndarray] = []
    comparisons = 0
    for point in data[order]:
        rejected = False
        for candidate in candidates:
            comparisons += 1
            if pilot_dominates(candidate, point):
                rejected = True
                break
        if not rejected:
            candidates.append(point)
    return np.array(candidates).reshape((-1, data.shape[1])), comparisons


ALGORITHMS = {"BNL": skyline_bnl, "SFS": skyline_sfs}


def canonical(points: np.ndarray) -> set[tuple[float, ...]]:
    return {tuple(row.tolist()) for row in points}


def run_pilot(output: Path, sizes: list[int], dims: list[int], repeats: int, base_seed: int) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for kind in ("independent", "correlated", "anticorrelated"):
        for d in dims:
            for n in sizes:
                elapsed: dict[str, list[float]] = {name: [] for name in ALGORITHMS}
                counts: dict[str, list[int]] = {name: [] for name in ALGORITHMS}
                skyline_sizes = []
                for repeat in range(repeats):
                    seed = base_seed + repeat + 1000 * d + 100000 * n + 10000000 * (0 if kind == "independent" else 1 if kind == "correlated" else 2)
                    data = np.load(INPUTS / f"{kind}_{n}_{d}_{seed}.npy")
                    reference, _ = skyline_bnl(data)
                    skyline_sizes.append(len(reference))
                    # Warm both paths, then alternate measurement order to
                    # reduce consistent first/second-run bias.
                    for algorithm in ALGORITHMS.values():
                        algorithm(data)
                    timed_algorithms = list(ALGORITHMS.items())
                    if repeat % 2:
                        timed_algorithms.reverse()
                    for name, algorithm in timed_algorithms:
                        start = time.perf_counter()
                        result, count = algorithm(data)
                        elapsed[name].append(time.perf_counter() - start)
                        counts[name].append(count)
                        if canonical(result) != canonical(reference):
                            raise AssertionError(f"{name} returned a different skyline for {kind}, d={d}, n={n}, seed={seed}")
                for name in ALGORITHMS:
                    rows.append({
                        "distribution": kind, "dimensions": d, "n": n,
                        "algorithm": name, "repeats": repeats,
                        "median_runtime_seconds": statistics.median(elapsed[name]),
                        "mean_comparisons": statistics.mean(counts[name]),
                        "mean_skyline_size": statistics.mean(skyline_sizes),
                        "seed_base": base_seed,
                    })
    with output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)



def save_inputs():
    # Save the actual coordinates too, so it is easy to inspect the inputs.
    rows=[]
    for kind in ['correlated','independent','anticorrelated']:
        for n in [500,1000,2000]:
            for d in [2,4,6,10]:
                for rep in range(10):
                    seed=72000+rep+1000*d+100000*n+10000000*['independent','correlated','anticorrelated'].index(kind)
                    name=f'{kind}_{n}_{d}_{seed}.npy'
                    np.save(INPUTS/name,make_data(n,d,kind,seed))
                    rows.append([name,kind,n,d,rep,seed])
    with (OUT/'input_list.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['file','distribution','rows','dimensions','repeat','seed']);w.writerows(rows)
    example=np.load(INPUTS/'independent_1000_4_100076000.npy')
    np.savetxt(OUT/'example.csv',example,delimiter=',',header='x1,x2,x3,x4',comments='')

def main():
    verify()
    save_inputs()
    meta={'python':platform.python_version(),'numpy':np.__version__,'os':platform.platform(),'processor':platform.processor(),'timing':'perf_counter; excludes generation and conversion; includes internal sorting and MTF moves','count':'each directional dominance predicate call; excludes sorting','seeds':10,'naive_max_n':1000}
    (OUT/'environment.json').write_text(json.dumps(meta,indent=2))
    f=(OUT/'runs.csv').open('w',newline='')
    fields=['experiment','distribution','n','dimensions','seed','order','algorithm','seconds','calls','skyline_size','skyline_fraction','agreement','oracle_checked']
    w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
    jobs=[]
    for kind in ['correlated','independent','anticorrelated']:
        for n in [500,1000,2000]:
            for d in [2,4,6,10]:
                for seed in range(10):jobs.append(('scale',kind,n,d,seed,'random'))
        for d in [4,10]:
            for seed in range(10):
                for order in ['ascending','descending']:jobs.append(('order',kind,1000,d,seed,order))
    for index,(exp,kind,n,d,rep,order) in enumerate(jobs):
        seed=72000+rep+1000*d+100000*n+10000000*['independent','correlated','anticorrelated'].index(kind)
        x=[tuple(p) for p in np.load(INPUTS / f"{kind}_{n}_{d}_{seed}.npy").tolist()]
        if order=='ascending':x.sort(key=lambda p:(sum(p),p))
        if order=='descending':x.sort(key=lambda p:(sum(p),p),reverse=True)
        names=[k for k in ALGS if k!='Naive' or n<=1000]
        if exp=='order':names=['BNL','BNL-MTF','SFS','DC-pairmerge']
        random.Random(seed+len(order)).shuffle(names)
        # Check the answer separately before timing.
        expected=oracle(x)
        for name in names:
            ALGS[name](x[:min(30,n)]) # small untimed warm-up
            t=time.perf_counter();result,calls=ALGS[name](x);elapsed=time.perf_counter()-t
            if set(result)!=expected:raise AssertionError((name,kind,n,d,seed))
            size=len(set(result))
            w.writerow(dict(zip(fields,[exp,kind,n,d,seed,order,name,elapsed,calls,size,size/n,True,True])))
            f.flush()
        if index%10==0:print('Completed inputs',index+1,'/',len(jobs),flush=True)
    f.close()
    run_pilot(OUT/'pilot_benchmark.csv',[500,1000],[2,4,6],3,72000)
    print('Done. The input arrays and measurement CSV files are in data.',flush=True)
if __name__=='__main__':main()
