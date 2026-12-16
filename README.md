# A Comparative Evaluation of Skyline Query Algorithms under Different Data Distributions

This is the code and supporting material for my DATA72000 Extended Research Project, MSc Data Science, University of Manchester. I compared five in-memory skyline algorithms on synthetic data. All coordinates are minimised.

## Running the code

Download the repository as a ZIP and extract it. Open a terminal in the folder containing `generate_data.py`. Use a fresh Python 3.9–3.12 environment.

```sh
python -m pip install -r requirements.txt
python plot_data.py --saved --only comparisons
```

This reads the measurements used in the report from `data/saved_measurements/` and writes seven plots to `plots/`. The original PNGs are in `figures/`. The fonts and spacing may differ.

To repeat the experiments with new timings, run these two commands in order.

```sh
python generate_data.py
python plot_data.py --only comparisons
```

The first script generates the inputs, checks the answers and writes `data/pilot_benchmark.csv` and `data/runs.csv`. It leaves the archived measurements unchanged. The second script reads the new CSV files. Without any options it draws just three Naive plots.

## How I chose the figures

```sh
python plot_data.py --saved --only all
```

This draws 49 plots from the same measurements. The 15 single-method plots show how each method changes with dimension. The 27 distribution plots let me hold the number of rows and the data pattern fixed while comparing methods.

I used seven comparison plots in the report. Figure 2 covers the pilot. For Figures 3–5 I kept the input size at 2,000 and used the same three panels for time, test count and skyline fraction. This makes it easier to see how much of the input survives filtering. Figures 6–8 focus on candidate order. On four-dimensional correlated data, moving a candidate to the front saved tests for all ten seeds but saved time for only five. That is why I included both timings and test counts.

Figure 1 is a workflow diagram drawn separately. Click a figure description below to see the original.

| Report figure | Original figure | File created in `plots/` |
| --- | --- | --- |
| 2 | [Pilot runtime at 4 dimensions](figures/bnl_sfs_runtime_d4.png) | `bnl_sfs_runtime_by_input_size_d4.png` |
| 3 | [Runtime at 2,000 rows](figures/runtime_by_dimension.png) | `runtime_by_dimension_n2000.png` |
| 4 | [Dominance tests at 2,000 rows](figures/dominance_tests_by_dimension.png) | `dominance_tests_by_dimension_n2000.png` |
| 5 | [Skyline fraction at 2,000 rows](figures/skyline_fraction_by_dimension.png) | `skyline_fraction_by_dimension_n2000.png` |
| 6 | [Paired runtime ratio](figures/bnl_mtf_runtime_ratio_by_input_order.png) | `bnl_mtf_runtime_ratio_by_input_order_n1000.png` |
| 7 | [Test ratios by seed](figures/bnl_mtf_test_ratio_by_seed.png) | `bnl_mtf_test_ratio_by_seed_n1000.png` |
| 8 | [BNL tests by input order](figures/bnl_tests_by_input_order.png) | `bnl_tests_by_input_order_n1000_d4.png` |

## Experiment settings

* **Pilot:** BNL and SFS, 500 and 1,000 rows, 2, 4 and 6 dimensions, three seeds. The 36 summary rows cover 108 timings. Each pair of points examined counts once.
* **Scale:** 500, 1,000 and 2,000 rows, 2, 4, 6 and 10 dimensions, ten seeds. Naive runs up to 1,000 rows. BNL, BNL-MTF, SFS and DC-pairmerge run at all sizes.
* **Input order:** 1,000 rows in 4 and 10 dimensions. The generated order comes from the scale runs. Sorting the same rows by increasing and decreasing coordinate sum gives 480 extra timings, in addition to the 1,680 scale timings.

The extended experiments count directional dominance calls. The timer includes internal sorting and window updates. An independent NumPy calculation checks the set of returned coordinates outside the timer.

`data/input_list.csv` lists 360 input arrays and their seeds. `data/example.csv` is one independent sample. The label `anticorrelated` refers to the project's trade-off stress test. Each row has one low coordinate and higher values in the other columns.

As a check, at 1,000 rows and 10 dimensions the archived median SFS test count is 4,701 on correlated data and 438,148 on trade-off-heavy data (rounded). Times vary between machines.

## Method sources

* Börzsönyi, Kossmann and Stocker (2001). The Skyline Operator. ICDE. BNL and its self-organising window.
* Chomicki et al. (2003). Skyline with Presorting. ICDE. SFS.
* Kung, Luccio and Preparata (1975). On Finding the Maxima of a Set of Vectors. JACM. This project uses a simple pairwise merge.

## Copyright

Copyright © 2026 haoyangxie926. All rights reserved.

The code and figures are provided for academic assessment and reproduction of this coursework. Please cite this repository if you refer to the work. The notice covers the original contributions to this project. The cited algorithms and third-party libraries remain subject to their respective authors' rights and licences.
