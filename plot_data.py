# Load the measurements first, then call whichever plots you want to look at.
from pathlib import Path
from collections import defaultdict
import argparse
import csv
import math
import statistics as st
from PIL import Image, ImageDraw, ImageFont

R = Path(__file__).resolve().parent
F = R / 'plots'
rows = []
pilot_rows = []
groups = defaultdict(list)
kinds = ['correlated', 'independent', 'anticorrelated']
titles = ['Correlated', 'Independent', 'Trade-off-heavy']
algs = ['BNL', 'BNL-MTF', 'SFS', 'DC-pairmerge']
colors = ['#255f9c', '#bd5e29', '#26834b', '#8157a3']
font = ImageFont.load_default(size=30)
small = ImageFont.load_default(size=24)

def load_data(saved=False):
    global rows, pilot_rows, groups
    source = R / 'data'
    if saved:
        source = source / 'saved_measurements'
    if not (source / 'runs.csv').exists():
        raise FileNotFoundError('No runs.csv in ' + str(source) + '. Use the current data folder, or run generate_data.py first.')
    with (source / 'runs.csv').open() as f:
        rows = list(csv.DictReader(f))
    with (source / 'pilot_benchmark.csv').open() as f:
        pilot_rows = list(csv.DictReader(f))
    groups = defaultdict(list)
    for r in rows:
        key = (r['experiment'], r['distribution'], int(r['n']),
               int(r['dimensions']), r['order'], r['algorithm'])
        groups[key].append(r)
    F.mkdir(exist_ok=True)

def stats(kind, n, d, algorithm, order='random', metric='seconds'):
    experiment = 'scale' if order == 'random' else 'order'
    selected = groups[(experiment, kind, n, d, order, algorithm)]
    if not selected:
        raise ValueError('No measurements for this setting.')
    values = [float(r[metric]) for r in selected]
    q = st.quantiles(values, n=4, method='inclusive')
    return st.median(values), q[0], q[2]

def ratio(kind, d, order='random', metric='seconds'):
    experiment = 'scale' if order == 'random' else 'order'
    a = {r['seed']: float(r[metric])
         for r in groups[(experiment, kind, 1000, d, order, 'BNL')]}
    b = {r['seed']: float(r[metric])
         for r in groups[(experiment, kind, 1000, d, order, 'BNL-MTF')]}
    return st.median(a[seed] / b[seed] for seed in a)

def plot_dimension_panels(metric,name,title,log=True):
    im=Image.new('RGB',(1250,1250),'white');g=ImageDraw.Draw(im)
    g.text((625,26),title,font=font,fill='black',anchor='mm')
    values=[stats(k,2000,d,a,metric=metric)[v] for k in kinds for d in [2,4,6,10] for a in algs for v in range(3)]
    low=math.floor(math.log10(min(values))) if log else 0
    high=math.ceil(math.log10(max(values))) if log else 1
    for idx,(k,label) in enumerate(zip(kinds,titles)):
        x0=140; x1=1150; top=110+idx*340;bottom=top+220
        y=lambda z:bottom-( (math.log10(z) if log else z)-low)/(high-low)*(bottom-top)
        g.text(((x0+x1)/2,top-35),label,font=font,fill='black',anchor='mm')
        ticks=list(range(low,high+1)) if log else [0,.25,.5,.75,1]
        for tick in ticks:
            yy=bottom-(tick-low)/(high-low)*(bottom-top);g.line((x0,yy,x1,yy),fill='#dddddd')
            g.text((x0-7,yy),('10^'+str(tick)) if log else f'{tick:.2f}',font=small,fill='black',anchor='rm')
        g.line((x0,top,x0,bottom,x1,bottom),fill='black',width=2)
        for a,c in zip(algs,colors):
            points=[]
            for j,d in enumerate([2,4,6,10]):
                xx=x0+60+j*295;med,q1,q3=stats(k,2000,d,a,metric=metric)
                points.append((xx,y(med)));g.line((xx,y(q1),xx,y(q3)),fill=c,width=2)
                g.line((xx-5,y(q1),xx+5,y(q1)),fill=c,width=2);g.line((xx-5,y(q3),xx+5,y(q3)),fill=c,width=2)
                g.ellipse((xx-4,y(med)-4,xx+4,y(med)+4),fill=c)
                g.text((xx,bottom+20),str(d),font=small,fill='black',anchor='mm')
            g.line(points,fill=c,width=3)
    for i,(a,c) in enumerate(zip(algs,colors)):
        x=50+i*300;g.line((x,1200,x+30,1200),fill=c,width=4);g.text((x+40,1200),a,font=small,fill='black',anchor='lm')
    g.text((625,1130),'Dimensions (n = 2,000; median and interquartile range; 10 seeds)',font=small,fill='black',anchor='mm')
    im.save(F/name)

def plot_runtime():
    plot_dimension_panels('seconds', 'runtime_by_dimension_n2000.png',
                          'Runtime in seconds (log scale)')

def plot_dominance_tests():
    plot_dimension_panels('calls', 'dominance_tests_by_dimension_n2000.png',
                          'Directional dominance tests (log scale)')

def plot_skyline_fraction():
    plot_dimension_panels('skyline_fraction', 'skyline_fraction_by_dimension_n2000.png',
                          'Skyline size divided by input size', False)

def plot_bnl_mtf_runtime_ratio():
    im=Image.new('RGB',(1300,530),'white');g=ImageDraw.Draw(im)
    g.text((650,25),'Paired runtime ratio: BNL / BNL-MTF at n = 1,000',font=font,fill='black',anchor='mm')
    for j,order in enumerate(['random','ascending','descending']):g.text((470+j*280,75),order,font=font,fill='black',anchor='mm')
    for i,(k,d) in enumerate((k,d) for k in kinds for d in [4,10]):
        y=105+i*62;g.text((310,y+25),titles[kinds.index(k)]+f', d={d}',font=small,fill='black',anchor='rm')
        for j,order in enumerate(['random','ascending','descending']):
            r=ratio(k,d,order);x=330+j*280;g.rectangle((x,y,x+260,y+52),fill='#d9ecdf' if r>1 else '#f1ded5')
            g.text((x+130,y+26),f'{r:.2f}x',font=font,fill='black',anchor='mm')
    g.text((650,505),'Median of 10 seed-wise ratios; above 1 favours BNL-MTF',font=small,fill='black',anchor='mm');im.save(F/'bnl_mtf_runtime_ratio_by_input_order_n1000.png')

def plot_bnl_mtf_tests_by_seed():
    from pathlib import Path
    import csv, math, statistics as st
    from PIL import Image, ImageDraw, ImageFont
    R=Path(__file__).resolve().parent
    kinds=['correlated','independent','anticorrelated']; labels=['Correlated','Independent','Trade-off-heavy']
    def values(k,d,order,alg,metric):
        return {r['seed']:float(r[metric]) for r in rows if (r['distribution'],r['dimensions'],r['n'],r['order'],r['algorithm'])==(k,str(d),'1000',order,alg)}
    def ratios(k,d,m):
        a=values(k,d,'random','BNL',m);b=values(k,d,'random','BNL-MTF',m)
        return [v/b[s] for s,v in a.items()]
    F=R/'plots';F.mkdir(parents=True,exist_ok=True)
    font=ImageFont.load_default(size=27);sm=ImageFont.load_default(size=23)
    def canvas(): 
        im=Image.new('RGB',(1440,610),'white');return im,ImageDraw.Draw(im)
    im,g=canvas()
    for i,k in enumerate(kinds):
        for j,d in enumerate([4,10]):
            y=80+80*(2*i+j);g.text((230,y),f'{labels[i]}, {d}D',font=sm,fill='black',anchor='rm')
            vals=sorted(ratios(k,d,'calls'));x=lambda v:300+(v-.5)*470
            g.line((x(1),y-34,x(1),y+34),fill='#808080',width=2)
            for h,v in enumerate(vals):
                xx=x(v);yy=y+((h%3)-1)*8;g.ellipse((xx-6,yy-6,xx+6,yy+6),fill='#337baa')
            xx=x(st.median(vals));g.line((xx,y-18,xx,y+18),fill='#913c26',width=4)
            g.text((1365,y),f'{st.median(vals):.2f}',font=sm,fill='black',anchor='rm')
    g.text((1365,24),'Median',font=sm,fill='black',anchor='rm')
    for v in [.5,1,1.5,2,2.5]:g.text((x(v),540),str(v),font=sm,fill='black',anchor='mm')
    g.text((720,590),'BNL calls divided by BNL-MTF calls',font=font,fill='black',anchor='mm')
    im.save(F/'bnl_mtf_test_ratio_by_seed_n1000.png')


def plot_bnl_input_order():
    from pathlib import Path
    import csv, math, statistics as st
    from PIL import Image, ImageDraw, ImageFont
    R=Path(__file__).resolve().parent
    kinds=['correlated','independent','anticorrelated']; labels=['Correlated','Independent','Trade-off-heavy']
    def values(k,d,order,alg,metric):
        return {r['seed']:float(r[metric]) for r in rows if (r['distribution'],r['dimensions'],r['n'],r['order'],r['algorithm'])==(k,str(d),'1000',order,alg)}
    def ratios(k,d,m):
        a=values(k,d,'random','BNL',m);b=values(k,d,'random','BNL-MTF',m)
        return [v/b[s] for s,v in a.items()]
    F=R/'plots';F.mkdir(parents=True,exist_ok=True)
    font=ImageFont.load_default(size=27);sm=ImageFont.load_default(size=23)
    def canvas(): 
        im=Image.new('RGB',(1440,610),'white');return im,ImageDraw.Draw(im)
    im,g=canvas()
    order=['ascending','random','descending'];colors=['#34765e','#3775ab','#b86634']
    for i,k in enumerate(kinds):
        y=122+i*135;g.text((230,y),labels[i],font=font,fill='black',anchor='rm')
        for j,o in enumerate(order):
            v=st.median(values(k,4,o,'BNL','calls').values());xx=275+(math.log10(v)-3)*350;yy=y+31*(j-1)
            g.line((275,yy,xx,yy),fill=colors[j],width=5);g.ellipse((xx-6,yy-6,xx+6,yy+6),fill=colors[j]);g.text((xx+12,yy),f'{v:,.0f}',font=sm,fill='black',anchor='lm')
    for j,o in enumerate(order):g.text((245+j*400,30),o.capitalize(),font=font,fill=colors[j])
    for e in range(3,7):g.text((275+(e-3)*350,493),f'10^{e}',font=sm,fill='black',anchor='mm')
    g.text((720,550),'Median directional calls per input (logarithmic scale)',font=font,fill='black',anchor='mm')
    im.save(F/'bnl_tests_by_input_order_n1000_d4.png')

def plot_pilot():
    import csv,math
    from pathlib import Path
    from PIL import Image,ImageDraw,ImageFont
    R=Path(__file__).resolve().parent
    rows=pilot_rows
    im=Image.new("RGB",(1500,850),"white");g=ImageDraw.Draw(im)
    f=ImageFont.load_default(size=32);sm=ImageFont.load_default(size=25)
    g.text((750,40),"Median runtime by distribution (4 dimensions)",font=f,fill="black",anchor="mm")
    g.text((750,84),"Median of three seeds; vertical axis is logarithmic",font=sm,fill="black",anchor="mm")
    left,right,top,bottom=150,1390,140,650
    timings = [float(r['median_runtime_seconds']) for r in rows if r['dimensions']=='4']
    low = min(0.004, min(timings)/1.3)
    high = max(0.6, max(timings)*1.3)
    y=lambda v:bottom-(math.log10(v)-math.log10(low))/(math.log10(high)-math.log10(low))*(bottom-top)
    g.line((left,top,left,bottom,right,bottom),fill="black",width=2)
    for t in [10**(math.log10(low)+i*(math.log10(high)-math.log10(low))/5) for i in range(6)]:
     yy=y(t);g.line((left,yy,right,yy),fill="#dddddd");g.text((left-15,yy),f"{t:.3g}s",font=sm,fill="black",anchor="rm")
    for n,x in [(500,460),(1000,1090)]:
     g.text((x,bottom+35),f"n={n}",font=sm,fill="black",anchor="mm")
     for k,shape in [("independent","circle"),("correlated","square"),("anticorrelated","triangle")]:
      for a,dx,col in [("BNL",-12,"#245ec0"),("SFS",12,"#168a66")]:
       v=float(next(r for r in rows if r["n"]==str(n) and r["dimensions"]=="4" and r["distribution"]==k and r["algorithm"]==a)["median_runtime_seconds"]);xx=x+dx;yy=y(v)
       if shape=="circle":g.ellipse((xx-7,yy-7,xx+7,yy+7),fill=col)
       elif shape=="square":g.rectangle((xx-7,yy-7,xx+7,yy+7),fill=col)
       else:g.polygon([(xx,yy-9),(xx-8,yy+7),(xx+8,yy+7)],fill=col)
    g.text((150,740),"Circle: independent     Square: correlated     Triangle: trade-off-heavy",font=sm,fill="black")
    g.text((150,790),"Blue: BNL          Green: SFS",font=sm,fill="black")
    (R/"plots").mkdir(exist_ok=True);im.save(R/"plots/bnl_sfs_runtime_by_input_size_d4.png")
    print("BNL and SFS runtime plotted at both input sizes.")

def plot_distribution_measure(kind, metric, n):
    out = F
    font = ImageFont.load_default(size=24)
    statistics = st
    im=Image.new('RGB',(1200,720),'white');g=ImageDraw.Draw(im)
    g.text((70,25),f'{kind}: {metric}, n={n}',font=font,fill='black')
    dims=[2,4,6,10];names=['BNL','BNL-MTF','SFS','DC-pairmerge']
    if n<=1000:names=['Naive']+names
    colors={'Naive':'#333333','BNL':'#3366aa','BNL-MTF':'#aa6633','SFS':'#338855','DC-pairmerge':'#8866aa'}
    values={a:[statistics.median(float(r[metric]) for r in rows if r['experiment']=='scale' and r['distribution']==kind and int(r['n'])==n and int(r['dimensions'])==d and r['algorithm']==a) for d in dims] for a in names}
    hi=max(v for vv in values.values() for v in vv)*1.1 or 1
    def yy(v):return 575-450*v/hi
    for k in range(6):
        v=hi*k/5;y=yy(v);g.line((140,y,1090,y),fill='#dddddd');g.text((15,y-12),f'{v:.3g}',font=font,fill='black')
    g.line((140,125,140,575,1090,575),fill='black',width=2)
    for j,d in enumerate(dims):g.text((180+j*280,600),str(d),font=font,fill='black')
    for i,a in enumerate(names):
        pts=[(190+j*280,yy(v)) for j,v in enumerate(values[a])];g.line(pts,fill=colors[a],width=3)
        for x,y in pts:g.ellipse((x-5,y-5,x+5,y+5),fill=colors[a])
        g.text((70+i*220,665),a,font=font,fill=colors[a])
    g.text((530,625),'Dimensions',font=font,fill='black')
    im.save(out/f'{kind}_{metric}_by_dimension_n{n}.png')


def plot_one_algorithm(algorithm, n=1000):
    # Look at one method before comparing it with the others.
    for metric, label in [('seconds', 'Runtime (s)'),
                          ('calls', 'Dominance tests'),
                          ('skyline_fraction', 'Skyline fraction')]:
        im = Image.new('RGB', (1200, 720), 'white')
        g = ImageDraw.Draw(im)
        f = ImageFont.load_default(size=25)
        g.text((70, 30), f'{algorithm}: {label}, n={n}', font=f, fill='black')
        values = {k: [stats(k, n, d, algorithm, metric=metric)[0]
                      for d in [2, 4, 6, 10]] for k in kinds}
        high = max(v for series in values.values() for v in series) * 1.1 or 1
        y = lambda v: 570 - v / high * 430
        for j in range(6):
            v = j * high / 5
            g.line((150, y(v), 1100, y(v)), fill='#dddddd')
            g.text((15, y(v)-12), f'{v:.3g}', font=f, fill='black')
        g.line((150, 140, 150, 570, 1100, 570), fill='black', width=2)
        for i, (kind, colour) in enumerate(zip(kinds, ['#3366aa','#338855','#aa6633'])):
            points = [(190+j*280, y(v)) for j,v in enumerate(values[kind])]
            g.line(points, fill=colour, width=3)
            for x,yy in points:
                g.ellipse((x-5,yy-5,x+5,yy+5), fill=colour)
            g.text((130+i*350, 660), titles[i], font=f, fill=colour)
        for j,d in enumerate([2,4,6,10]):
            g.text((180+j*280, 590), str(d), font=f, fill='black')
        g.text((520, 620), 'Dimensions', font=f, fill='black')
        name = algorithm.lower().replace('-', '_')
        im.save(F / f'{name}_{metric}_by_dimension_n{n}.png')

def plot_naive():
    plot_one_algorithm('Naive')

def plot_bnl():
    plot_one_algorithm('BNL')

def plot_bnl_mtf():
    plot_one_algorithm('BNL-MTF')

def plot_sfs():
    plot_one_algorithm('SFS')

def plot_dc_pairmerge():
    plot_one_algorithm('DC-pairmerge')

def plot_algorithm_comparisons():
    plot_runtime()
    plot_dominance_tests()
    plot_skyline_fraction()
    plot_bnl_mtf_runtime_ratio()
    plot_bnl_mtf_tests_by_seed()
    plot_bnl_input_order()
    plot_pilot()

def plot_distribution_comparisons():
    for kind in kinds:
        for metric in ['seconds', 'calls', 'skyline_fraction']:
            for n in [500, 1000, 2000]:
                plot_distribution_measure(kind, metric, n)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--saved', action='store_true')
    parser.add_argument('--only', default='naive',
                        choices=['naive','bnl','mtf','sfs','dc',
                                 'runtime','calls','skyline','order',
                                 'comparisons','distributions','all'])
    args = parser.parse_args()
    load_data(args.saved)
    tasks = {'naive':plot_naive, 'bnl':plot_bnl, 'mtf':plot_bnl_mtf,
             'sfs':plot_sfs, 'dc':plot_dc_pairmerge,
             'runtime':plot_runtime, 'calls':plot_dominance_tests,
             'skyline':plot_skyline_fraction,
             'order':plot_bnl_input_order,
             'comparisons':plot_algorithm_comparisons,
             'distributions':plot_distribution_comparisons}
    if args.only == 'all':
        for name in ['naive','bnl','mtf','sfs','dc',
                     'comparisons','distributions']:
            tasks[name]()
    else:
        tasks[args.only]()
    print('Plots saved in', F)

if __name__ == '__main__':
    main()
