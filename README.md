# A comparative evaluation of skyline query algorithms under different data distributions

This repository compares Naive, Block Nested Loop (BNL), BNL with move-to-front (BNL-MTF), Sort-Filter-Skyline (SFS) and divide-and-conquer with pairwise merging (DC-pairmerge). All objectives are minimised. A point dominates another if it is no worse in any coordinate and strictly better in at least one.

## Recreate Figures 2–8 from the archived measurements

Download and extract the repository. From its root, use Python 3.9–3.12 in a fresh environment and run:

```sh
python -m pip install -r requirements.txt
python plot_data.py --saved --only comparisons
```

The seven PNGs go to `plots/`. Compare them with the originals in `figures/`. Fonts and spacing can vary. The workflow diagram (Figure 1) was drawn separately.

| Figure | Measurement |
| --- | --- |
| 2 | Pilot BNL and SFS runtimes in four dimensions |
| 3–5 | Runtime, directional dominance tests and skyline fraction at 2,000 rows |
| 6 | Median paired BNL / BNL-MTF runtime ratios |
| 7 | BNL / BNL-MTF test ratios for individual seeds |
| 8 | BNL test counts by input order in four dimensions |

## Run the experiments again

```sh
python generate_data.py
python plot_data.py --only comparisons
```

The first command generates the inputs, checks the algorithms and times them. Allow time for the full benchmark to finish. The second command reads the new measurements. Use `--only all` for all 49 plots. Without options the plotting script draws only the three Naive plots.

* `data/input_list.csv` gives the seed for each of 360 arrays. The script recreates these in `data/inputs/`. The repeat index starts at zero. The file `data/example.csv` shows 1,000 independent points in four dimensions.
* `data/saved_measurements/` holds the original measurements. New runs write `data/runs.csv` and `data/pilot_benchmark.csv` separately. The archived timings used Python 3.12.14 and NumPy 2.3.5. The dependency pins here also support Python 3.9. Compare counts and skyline sizes across machines. Timing depends on hardware, software and system load.

## Inputs and checks

Independent coordinates are uniform on [0, 1]. Correlated coordinates use 0.8 times a uniform value shared within a row plus 0.2 times independent uniform noise. For the trade-off stress test, each row starts with values uniform on [0.65, 1]. One randomly chosen coordinate is replaced by a draw from [0, 0.15]. This project-specific distribution is labelled `anticorrelated` in the CSV files.

The pilot uses 500 and 1,000 rows, 2, 4 and 6 dimensions and three seeds. It counts point pairs for BNL and SFS. The summary contains 36 rows representing 108 timings.

The scale experiment adds 2,000 rows and 10 dimensions and uses ten seeds per setting. Naive stops at 1,000 rows. The input-order experiment reuses the generated order from the scale experiment and adds ascending and descending coordinate sums at 1,000 rows in 4 and 10 dimensions. The extended CSV contains 1,680 scale timings and 480 additional order timings. Its counter records directional dominance calls, which can exceed the number of pairs examined.

The independent NumPy check compares sets of coordinate tuples. The rerun script checks every extended input before timing. The original benchmark checked the largest inputs against SFS first and audited them separately. Generation and warm-up are excluded from timings. Internal sorting and candidate movement are included.

For a quick check, filter the archived scale runs to SFS, 1,000 rows and ten dimensions. Median dominance calls are 4,701 on correlated data and 438,148 on trade-off-heavy data.

## Method sources

* Börzsönyi, Kossmann and Stocker (2001). The Skyline Operator. ICDE. BNL and the self-organising window.
* Chomicki et al. (2003). Skyline with Presorting. ICDE. SFS.
* Kung, Luccio and Preparata (1975). On Finding the Maxima of a Set of Vectors. JACM. DC-pairmerge uses a simple pairwise merge in place of the paper's faster multidimensional merge.
