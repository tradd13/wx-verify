# wx-verify | Southern Plains precipitation forecasts from IFS and AIFS

[Tradd (@tradd13)](https://github.com/tradd13) · Independent undergraduate research · Meteorology, University of Oklahoma

**Does lower overall forecast error mean better predictions of heavy rain?** This study compares 24-hour precipitation forecasts from ECMWF’s physics-based Integrated Forecasting System (IFS) and AI-based Artificial Intelligence Forecasting System (AIFS) against NCEP Stage IV precipitation estimates.

AIFS had **13.7% to 18.1% lower root mean square error than IFS** across the five lead times studied. Its advantage for heavy rain depended on lead time. At Day 1, AIFS identified almost as many grid cells with at least 25 mm of rain as IFS did, with 52% fewer false alarms. By Day 7, AIFS still produced fewer false alarms, but it also missed more heavy rain.

[Results](#results) · [Case study](#case-study) · [Data and methods](#data-and-methods) · [Reproduce the analysis](#reproduce-the-analysis) · [Limitations and next steps](#limitations-and-next-steps)

## Research questions

1. How do IFS and AIFS compare on 24-hour precipitation amounts at Days 1, 3, 5, 6 and 7?
2. When one model scores better for heavy rain, does it detect more events, issue fewer false alarms, or both?
3. How closely does each forecast reproduce the highest precipitation totals in the Stage IV distribution?

## Results

The [pooled metrics](results/metrics_summary.csv) summarize all available grid cells and dates at each lead. The [daily results](results/daily_summary.csv) list individual forecasts. Both models use the same sample **within each lead**. The dates differ across leads, especially for Day 6.

### Error in 24-hour totals

Root mean square error (RMSE) gives more weight to large errors. Mean absolute error (MAE) gives each millimeter of error equal weight. AIFS had lower values of both measures at every lead.

| Lead | Verified days | IFS RMSE (mm) | AIFS RMSE (mm) | RMSE reduction | IFS MAE (mm) | AIFS MAE (mm) |
|---|---:|---:|---:|---:|---:|---:|
| Day 1 | 218 | 6.376 | 5.504 | 13.7% | 2.119 | 1.843 |
| Day 3 | 217 | 7.394 | 6.108 | 17.4% | 2.459 | 2.085 |
| Day 5 | 216 | 7.988 | 6.743 | 15.6% | 2.757 | 2.426 |
| Day 6 | 92 | 9.346 | 7.918 | 15.3% | 3.924 | 3.350 |
| Day 7 | 214 | 9.385 | 7.691 | 18.1% | 3.488 | 2.943 |

RMSE reduction is calculated relative to IFS as `100 × (IFS RMSE − AIFS RMSE) / IFS RMSE`.

### Heavy rain detection

Here, a heavy rain event means **at least 25 mm in one grid cell over 24 hours**. A single storm can account for many events. A hit occurs when both the model and Stage IV reach the threshold. A false alarm occurs when only the model reaches it. The critical success index (CSI) rewards hits and penalizes both misses and false alarms.

| Lead | IFS hits | AIFS hits | IFS false alarms | AIFS false alarms | IFS CSI | AIFS CSI |
|---|---:|---:|---:|---:|---:|---:|
| Day 1 | 2,391 | 2,389 | 2,345 | 1,123 | 0.2405 | 0.2740 |
| Day 3 | 1,733 | 1,760 | 3,076 | 1,291 | 0.1624 | 0.1980 |
| Day 5 | 1,406 | 1,581 | 3,736 | 1,834 | 0.1235 | 0.1666 |
| Day 6 | 485 | 514 | 2,085 | 595 | 0.0765 | 0.1060 |
| Day 7 | 1,074 | 757 | 5,634 | 1,862 | 0.0818 | 0.0810 |

Day 5 shows the clearest gain in both measures. AIFS recorded **175 more hits and 1,902 fewer false alarms**. On Day 7, the two CSI values were nearly identical despite different outcomes. IFS detected 14.34% of observed heavy rain events and AIFS detected 10.11%. Of the heavy rain events each model forecast, 83.99% were false alarms for IFS and 71.10% for AIFS.

Across the four thresholds, AIFS had higher CSI in 18 of 20 comparisons. IFS held small leads at 0.25 mm on Day 3 and 25 mm on Day 7. These are descriptive differences. The study has not yet estimated their statistical uncertainty.

![Critical success index and frequency bias for IFS and AIFS at four precipitation thresholds, grouped by lead day](figures/fig1_skill_vs_threshold.png)

### Extreme precipitation intensity

The 99th percentile (P99) is the threshold for the wettest 1% of grid-cell totals. It measures intensity without testing whether the heaviest rain fell in the right place. The calculation includes dry cells.

| Lead | Stage IV P99 (mm) | IFS P99 (mm) | AIFS P99 (mm) | IFS / Stage IV | AIFS / Stage IV |
|---|---:|---:|---:|---:|---:|
| Day 1 | 41.12 | 30.36 | 26.38 | 73.8% | 64.1% |
| Day 3 | 41.19 | 30.60 | 25.32 | 74.3% | 61.5% |
| Day 5 | 41.01 | 31.72 | 26.45 | 77.4% | 64.5% |
| Day 6 | 45.71 | 32.28 | 24.00 | 70.6% | 52.5% |
| Day 7 | 40.49 | 37.18 | 23.88 | 91.8% | 59.0% |

The percentage columns use the CSV’s `p99_ratio`, computed before rounding the totals to hundredths of a millimeter.

Both models underestimated P99 at every lead. IFS came closer to Stage IV each time. Day 7 illustrates why intensity and detection need separate measures. IFS reached 91.8% of the observed P99 but detected only 14.34% of the grid cells that received at least 25 mm.

![Quantile–quantile plots comparing the 90th through 99.9th percentiles of forecast precipitation with Stage IV](figures/fig2_extreme_tail_qq.png)

### Where the forecasts were wet or dry

Mean bias is forecast precipitation minus Stage IV. Positive values indicate a wet bias and negative values indicate a dry bias. Through Day 5, both models had a small average dry bias. On Day 7, IFS averaged +0.145 mm and AIFS averaged −0.186 mm. The maps show where regional errors can cancel in the domain average.

![Maps of mean 24-hour precipitation bias across the Southern Plains for each model and lead day, with brown for dry bias and teal for wet bias](figures/fig3_spatial_mean_bias.png)

## Case study

### September 2, 2026 · Heavy rain near the Texas–Louisiana border

The largest Stage IV grid-cell total in the Day 1 sample occurred during the 24 hours ending at **12 UTC on September 2**. Both forecasts were initialized at 12 UTC on September 1.

![Stage IV, IFS and AIFS 24-hour precipitation totals ending September 2, 2026 at 12 UTC on a shared color scale](figures/fig4_peak_rain_case_study.png)

| Domain statistic | Stage IV | IFS | AIFS |
|---|---:|---:|---:|
| Mean (mm) | 2.593 | 2.089 | 1.786 |
| 95th percentile (mm) | 5.23 | 4.33 | 10.06 |
| Maximum (mm) | 303.74 | 176.70 | 67.21 |

AIFS produced a 95th percentile nearly twice the Stage IV value, yet its maximum reached only 22% of the Stage IV maximum. IFS reached 58%. The AIFS forecast is consistent with rain spread over a broader area and a weaker peak. Each maximum is taken independently across the domain, so these ratios do not measure the forecast at the exact location of the observed maximum.

## Data and methods

The study evaluates archived operational forecasts. The scripts download model output, align it with observations and calculate verification scores.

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

Each lead represents one 24-hour window. For example, Day 3 uses hours 48–72 of the forecast. The valid date is the end of that window. The date ranges below include gaps.

| Lead | Forecast hours | First and last valid dates (2026) | Paired days | Grid-cell comparisons per model |
|---|---:|---|---:|---:|
| Day 1 | 0–24 | May 16 – Dec 25 | 218 | 294,954 |
| Day 3 | 48–72 | May 18 – Dec 26 | 217 | 293,601 |
| Day 5 | 96–120 | May 20 – Dec 26 | 216 | 292,248 |
| Day 6 | 120–144 | May 21 – Dec 26 | 92 | 124,476 |
| Day 7 | 144–168 | May 22 – Dec 26 | 214 | 289,542 |

**Day 6 has a different seasonal sample.** Its initializations cover May 15–July 10 and November 16–December 20. The daily CSV contains 89 valid dates shared by all five leads and 207 shared by Days 1, 3, 5 and 7. It records which forecasts were available but does not identify the cause of each gap. The tables above use all available pairs at each lead.

### Processing

1. **Calculate forecast totals.** Retrieve cumulative precipitation with Herbie and convert it to millimeters. Use the 24-hour field directly for Day 1. For later leads, subtract the cumulative field 24 hours earlier. Clip negative differences to zero.
2. **Align Stage IV.** Read the daily analysis for the forecast’s valid date, exclude negative values and convert inches to millimeters where needed. Transform the native grid coordinates to longitude and latitude with `pyproj`.
3. **Aggregate to the forecast grid.** Assign each valid Stage IV pixel center to a 0.25° cell and take the arithmetic mean of the values in that cell using `scipy.stats.binned_statistic_2d`.
4. **Match and pool.** Keep only cells with finite values in Stage IV, IFS and AIFS. Pool the matched cell values across all available dates at each lead. Compute scores from this pool so that both models are evaluated at the same locations and times.

### How to read the scores

Let `H` be hits, `M` misses and `F` false alarms. A miss occurs when Stage IV reaches the threshold and the forecast falls below it.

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

The committed CSVs and figures are available without downloading the weather data. To rebuild them, install Git and Conda, then run the following commands from a terminal.

```bash
git clone https://github.com/tradd13/wx-verify.git
cd wx-verify
conda env create -f environment.yml
conda activate wx-verify
```

The [Conda environment](environment.yml) uses Python 3.12. For a small test in a fresh clone, set `N_DAYS = 3` and `LEAD_DAYS = [1]` near the top of [the fetch script](src/01_fetch_data.py). Choose a start date with available forecast and observation files. The full configuration requests 1,120 initialization and lead combinations.

> The verification and plotting scripts overwrite the corresponding CSVs and figures. Use a separate clone for a test run to preserve the published outputs. The verification script reads all matching cached files, even if you later shorten the date range.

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

Check the fetch log and the verified day counts before comparing a rerun with the published results. Archive availability can change. The fetch script skips existing processed files, so rerunning it can fill gaps. To reproduce the published sample, match the initialization time and lead pairs in the daily CSV.

The published daily CSV contains **1,914 rows** for 957 initialization and lead pairs. The pooled CSV contains **40 rows** for five leads, two models and four thresholds. Continuous metrics repeat across threshold rows for the same lead and model.

## Limitations and next steps

- **Storm type.** The sample includes all precipitation in the domain. Separate convective, tropical and stratiform cases before drawing conclusions about individual weather regimes.
- **Location and intensity.** Grid-cell scores can penalize a displaced rain band twice, once as a miss and once as a false alarm. Compare neighborhood Fractions Skill Scores at fixed rainfall thresholds and at matched event frequencies to investigate placement.
- **Sampling uncertainty.** Nearby cells and consecutive days can belong to the same storm. Recalculate scores on shared valid dates and estimate confidence intervals by resampling paired blocks of days.
- **Extreme rainfall.** Stage IV is an estimate, and averaging it onto the forecast grid reduces local peaks. Test how smoothing IFS changes its scores before attributing AIFS’s weaker extremes to a particular model design or training method.

## Data sources and documentation

- [ECMWF Open Data](https://www.ecmwf.int/en/forecasts/datasets/open-data) provides the IFS and AIFS forecast products. Forecast data © ECMWF, used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project subsets the fields, computes daily totals and derives verification statistics.
- [NOAA National Water Prediction Service](https://water.noaa.gov/) provides the Stage IV analyses. The [NWPS product guide](https://www.weather.gov/media/owp/operations/nwps_user_guide.pdf) describes the daily precipitation products.
- [Herbie](https://herbie.readthedocs.io/en/latest/) provides the Python interface for retrieving model forecast fields.
