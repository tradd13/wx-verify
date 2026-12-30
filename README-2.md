# wx-verify | IFS vs. AIFS precipitation forecasts over the Southern Plains

[Tradd (@tradd13)](https://github.com/tradd13) · Independent undergraduate research · Meteorology, University of Oklahoma

**Where will at least an inch of rain fall in the next 24 hours?** I started wx-verify to see how well an AI model could answer that question compared with a physics-based model.

I compared ECMWF’s Integrated Forecasting System (IFS) and Artificial Intelligence Forecasting System (AIFS) over the Southern Plains from May through December 2026. I checked both against NCEP’s Stage IV precipitation estimates.

AIFS had lower overall error at every lead I tested. What stood out to me was how it did on Day 1. At 25 mm (about an inch), **AIFS recorded two fewer hits and 1,222 fewer false alarms than IFS.** Each model caught about 31.5% of the grid cells that reached that threshold.

What I still want to know is how often the two models got the *same places* right.

[Results](#results) · [September case study](#case-study) · [Data and methods](#data-and-methods) · [Run the code](#reproduce-the-analysis) · [What’s next](#next-steps)

## Results

I scored both models on the same dates and grid cells within each lead. The available dates change between leads, and [Day 6 has a long gap](#coverage-by-lead).

The [daily CSV](results/daily_summary.csv) has one row per initialization, lead and model. The [metrics CSV](results/metrics_summary.csv) combines the days at each lead and breaks out the scores by rainfall threshold.

### Detecting heavy rain

A **hit** means both the forecast and Stage IV reached 25 mm in the same cell over the same 24 hours. If only the forecast reached it, that’s a **false alarm**. If only Stage IV did, that’s a **miss**. The counts below are for individual grid cells on individual days. A single storm can cover hundreds of cells.

The critical success index (CSI) combines hits, misses and false alarms into one score. Higher is better.

| Lead | IFS hits | AIFS hits | IFS false alarms | AIFS false alarms | IFS CSI | AIFS CSI |
|---|---:|---:|---:|---:|---:|---:|
| Day 1 | 2,391 | 2,389 | 2,345 | 1,123 | 0.2405 | 0.2740 |
| Day 3 | 1,733 | 1,760 | 3,076 | 1,291 | 0.1624 | 0.1980 |
| Day 5 | 1,406 | 1,581 | 3,736 | 1,834 | 0.1235 | 0.1666 |
| Day 6 | 485 | 514 | 2,085 | 595 | 0.0765 | 0.1060 |
| Day 7 | 1,074 | 757 | 5,634 | 1,862 | 0.0818 | 0.0810 |

On **Day 1**, Stage IV reached 25 mm in 7,596 grid-cell observations. With almost identical hit counts, AIFS earned its higher CSI by cutting false alarms by 52%.

On **Day 5**, AIFS gained on both counts, with 175 more hits and 1,902 fewer false alarms than IFS.

By **Day 7**, the CSI scores were nearly identical. IFS detected 14.34% of the cells that reached 25 mm, compared with 10.11% for AIFS. IFS also had a higher false alarm ratio. Of the cells where it forecast heavy rain, 83.99% fell short of 25 mm, compared with 71.10% for AIFS.

Across all four thresholds and five leads, AIFS had the higher CSI in 18 of 20 comparisons. IFS was slightly ahead at 0.25 mm on Day 3 and 25 mm on Day 7. I haven’t tested whether those small differences would hold up with a different set of storms.

![Critical success index and frequency bias for IFS and AIFS at four precipitation thresholds, grouped by lead day](figures/fig1_skill_vs_threshold.png)

### How far off were the rainfall totals?

AIFS had lower root mean square error (RMSE) and mean absolute error (MAE) at every lead. MAE gives the average size of an error in millimeters. RMSE gives more weight to large errors.

| Lead | Verified days | IFS RMSE (mm) | AIFS RMSE (mm) | RMSE reduction | IFS MAE (mm) | AIFS MAE (mm) |
|---|---:|---:|---:|---:|---:|---:|
| Day 1 | 218 | 6.376 | 5.504 | 13.7% | 2.119 | 1.843 |
| Day 3 | 217 | 7.394 | 6.108 | 17.4% | 2.459 | 2.085 |
| Day 5 | 216 | 7.988 | 6.743 | 15.6% | 2.757 | 2.426 |
| Day 6 | 92 | 9.346 | 7.918 | 15.3% | 3.924 | 3.350 |
| Day 7 | 214 | 9.385 | 7.691 | 18.1% | 3.488 | 2.943 |

I calculated the percentage reduction relative to IFS using `100 × (IFS RMSE − AIFS RMSE) / IFS RMSE`.

### Did the models capture the highest totals?

The 99th percentile (P99) marks the cutoff for the wettest 1% of grid-cell totals, with dry cells included in the sample. A model can get this value right even if it puts the rain in the wrong county.

| Lead | Stage IV P99 (mm) | IFS P99 (mm) | AIFS P99 (mm) | IFS / Stage IV | AIFS / Stage IV |
|---|---:|---:|---:|---:|---:|
| Day 1 | 41.12 | 30.36 | 26.38 | 73.8% | 64.1% |
| Day 3 | 41.19 | 30.60 | 25.32 | 74.3% | 61.5% |
| Day 5 | 41.01 | 31.72 | 26.45 | 77.4% | 64.5% |
| Day 6 | 45.71 | 32.28 | 24.00 | 70.6% | 52.5% |
| Day 7 | 40.49 | 37.18 | 23.88 | 91.8% | 59.0% |

Both models underestimated P99 at every lead. IFS came closer to Stage IV each time. On Day 7, for example, IFS reached 91.8% of the observed P99 even though it caught only about one in seven of the cells that received at least 25 mm.

The last two columns use `p99_ratio` from the metrics CSV. The script calculates the ratios before rounding the rainfall totals.

![Quantile–quantile plots comparing the 90th through 99.9th percentiles of forecast precipitation with Stage IV](figures/fig2_extreme_tail_qq.png)

### Where was each model too wet or too dry?

I subtracted Stage IV from each forecast and averaged the differences at each grid cell. Brown areas on the maps show a dry bias and teal areas show a wet bias. These can cancel out when you average over the whole region.

Both models ran slightly dry across the region on Days 1, 3 and 5. By Day 7, the average bias was +0.145 mm for IFS and −0.186 mm for AIFS.

![Maps of mean 24-hour precipitation bias across the Southern Plains for each model and lead day, with brown for dry bias and teal for wet bias](figures/fig3_spatial_mean_bias.png)

## Case study

### September 2, 2026 · Heavy rain near the Texas–Louisiana border

I picked this case because it had the largest Stage IV grid-cell total in the Day 1 sample. The forecasts started at 12 UTC on September 1. The maps cover the following 24 hours and use the same color scale.

![Stage IV, IFS and AIFS 24-hour precipitation totals ending September 2, 2026 at 12 UTC on a shared color scale](figures/fig4_peak_rain_case_study.png)

| Domain statistic | Stage IV | IFS | AIFS |
|---|---:|---:|---:|
| Mean (mm) | 2.593 | 2.089 | 1.786 |
| 95th percentile (mm) | 5.23 | 4.33 | 10.06 |
| Maximum (mm) | 303.74 | 176.70 | 67.21 |

The AIFS 95th percentile was nearly twice the Stage IV value, yet its maximum reached just 22% of the Stage IV peak. The IFS maximum reached 58%.

That pattern is consistent with AIFS spreading rain over a wider area and underestimating the most intense part of the storm. I took the maximum from each map separately, so those percentages don’t tell us how much rain each model predicted at the exact location of the Stage IV peak.

## Data and methods

I used archived operational forecasts. The Python scripts retrieve the forecasts, put the observations on the same grid and calculate the scores.

| Setting | Specification |
|---|---|
| Domain | 30°–38° N, 103°–93° W |
| Forecasts | ECMWF IFS and AIFS, operational total precipitation (`tp`) |
| Reference | NCEP Stage IV daily quantitative precipitation estimate (QPE), approximately 4 km |
| Verification grid | 0.25° latitude × 0.25° longitude, 33 × 41 grid cells |
| Scheduled initializations | 224 daily runs at 12 UTC, May 15 through December 24, 2026 |
| Accumulation | 24 hours ending at 12 UTC on the valid date |
| Thresholds | 0.25, 5, 15 and 25 mm, inclusive |

ECMWF introduced [IFS Cycle 50r1 and AIFS v2](https://www.ecmwf.int/en/about/media-centre/news/2026/ifs-cycle-50r1-aifsv2-live) on May 12, 2026, three days before the first scheduled initialization.

### Coverage by lead

Each forecast covers a single 24-hour period. For example, Day 3 measures rain that fell between forecast hours 48 and 72. The *valid date* is the date that period ended. The ranges below include gaps.

| Lead | Forecast hours | First and last valid dates (2026) | Paired days | Grid-cell comparisons per model |
|---|---:|---|---:|---:|
| Day 1 | 0–24 | May 16 – Dec 25 | 218 | 294,954 |
| Day 3 | 48–72 | May 18 – Dec 26 | 217 | 293,601 |
| Day 5 | 96–120 | May 20 – Dec 26 | 216 | 292,248 |
| Day 6 | 120–144 | May 21 – Dec 26 | 92 | 124,476 |
| Day 7 | 144–168 | May 22 – Dec 26 | 214 | 289,542 |

**Day 6 covers just two stretches of the year.** The available forecasts were initialized from May 15 through July 10 and from November 16 through December 20. The daily CSV shows which dates are missing, but it doesn’t say why.

Days 1, 3, 5 and 7 share 207 valid dates. Adding Day 6 brings that down to 89. The results above use every available pair at each lead, so differences between leads can partly reflect which storms made it into each sample.

### How I matched the forecasts to Stage IV

1. I used Herbie to retrieve cumulative precipitation and converted it to millimeters. For Day 1 I used the 24-hour value directly. For later leads I subtracted the cumulative total from 24 hours earlier and set any negative differences to zero.
2. I matched each forecast to the Stage IV analysis ending at the same time. I excluded negative observations, converted inches to millimeters where needed and used `pyproj` to transform the grid coordinates to latitude and longitude.
3. I assigned each valid Stage IV pixel center to a 0.25° forecast cell. I then averaged those pixel values with `scipy.stats.binned_statistic_2d`. This step can reduce local peaks, so the numbers here describe rainfall on the forecast grid.
4. I kept a cell only when Stage IV, IFS and AIFS all had finite values. For each lead, I pooled those cells across dates before calculating the scores.

### Metric reference

In the formulas below, `H` means hits, `M` means misses and `F` means false alarms.

| Metric | Calculation | Interpretation |
|---|---|---|
| Mean bias | Mean of forecast minus observation | Zero indicates no net wet or dry bias |
| MAE | Mean absolute error | Lower is better |
| RMSE | Square root of the mean squared error | Lower is better |
| CSI | `H / (H + M + F)` | Higher is better, with correct negatives excluded |
| Frequency bias | `(H + F) / (H + M)` | Above 1 means the forecast exceeds the threshold too often |
| Probability of detection (POD) | `H / (H + M)` | Fraction of observed events detected |
| False alarm ratio (FAR) | `F / (H + F)` | Fraction of forecast events that did not occur |
| P95 or P99 ratio | Model percentile divided by Stage IV percentile | Below 1 indicates a weaker forecast percentile |

## Reproduce the analysis

You can explore the [figures](figures/) and both CSVs without downloading any forecast data. To rebuild them, you’ll need Git, Conda and access to the forecast and observation archives.

```bash
git clone https://github.com/tradd13/wx-verify.git
cd wx-verify
conda env create -f environment.yml
conda activate wx-verify
```

The [Conda environment](environment.yml) uses Python 3.12. For a small test, start with a fresh clone and set `N_DAYS = 3` and `LEAD_DAYS = [1]` in [01_fetch_data.py](src/01_fetch_data.py). Pick a start date with both forecasts and Stage IV available. The full configuration requests 1,120 combinations of initialization date and lead.

> **Use a separate clone for test runs.** The scripts overwrite the CSVs and figures. The verification script also reads all matching cached files, even if you shorten the date range later.

```bash
python src/01_fetch_data.py
python src/02_verify.py
python src/03_make_figures.py
```

| Script | Inputs and outputs |
|---|---|
| [01_fetch_data.py](src/01_fetch_data.py) | Downloads forecast and observation data. Caches Stage IV under `data/raw/` and aligned NetCDF files under `data/processed/`. Logs failed requests to `results/fetch_errors.log`. |
| [02_verify.py](src/02_verify.py) | Reads the processed NetCDF files. Writes [daily_summary.csv](results/daily_summary.csv) and [metrics_summary.csv](results/metrics_summary.csv). |
| [03_make_figures.py](src/03_make_figures.py) | Reads the pooled metrics and processed NetCDF files. Writes four PNGs to [figures/](figures/). |

If your results differ, check `results/fetch_errors.log` and compare your initialization dates and lead days with the original daily CSV. The fetch script skips files it has already processed. A rerun can fill gaps if previously missing data become available.

For reference, the daily CSV has 1,914 data rows covering 957 initialization and lead pairs. The metrics CSV has 40 rows (five leads × two models × four thresholds). The continuous scores repeat across the four thresholds for a given model and lead.

## Next steps

I’ll start by going back to the Day 1 maps. For every cell where Stage IV reached 25 mm, I want to count how often both models caught it, only IFS did, only AIFS did, or neither did. That takes the aligned NetCDF files because the summary CSVs don’t keep the locations.

- **Do the results hold up on the same dates?** Repeat the comparison on the 207 dates shared by Days 1, 3, 5 and 7. Estimate uncertainty by resampling blocks of days, keeping both models together.
- **How close were the near misses?** Use the Fractions Skill Score to see how the results change when a forecast gets credit for rain falling nearby. Compare fixed rainfall thresholds with thresholds that give each model the same event frequency as Stage IV.
- **How much does smoothing matter?** Smooth the IFS fields by different amounts and see what happens to error, detection and false alarms. That would test one possible explanation for the weaker AIFS peaks.

So far I’ve included every type of precipitation in the region. I’d need to classify the storms before drawing conclusions about thunderstorms or organized convective systems specifically.

## Data sources and documentation

- [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data) provides the IFS and AIFS forecast products. Forecast data © ECMWF, used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project subsets the fields, computes daily totals and derives verification statistics.
- [NOAA National Water Prediction Service](https://water.noaa.gov/) provides the Stage IV analyses. The [NWPS product guide](https://www.weather.gov/media/owp/operations/nwps_user_guide.pdf) describes the daily precipitation products.
- [Herbie](https://herbie.readthedocs.io/en/latest/) provides the Python interface for retrieving model forecast fields.
