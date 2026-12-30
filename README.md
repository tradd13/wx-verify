# Southern Plains Precipitation Verification: ECMWF IFS vs. AIFS

Around a 218-day operational precip verification study comparing ECMWF's physics-based **IFS** against its AI-based **AIFS** across the Southern Plains (`30°N–38°N`, `103°W–93°W`) for **May 15 – Dec 25, 2026** 12Z initializations ; Lead Days 1, 3, 5, 6(n=92) and 7

## Summary

Our biggest question was can an AI global weather model outperform traditional physicals models on  convective rainfall? And if so, how does it accomplish this result. Across 226 days verified against NCEP Stage IV QPE's, the answer had to do with two things  **placement skill** of the model and the way both models forecast  **extreme convective intensity** 

* **AIFS wins on overall error and spatial skill through Day 5:** AIFS reduces 24-hour precipitation RMSE by around **13%–18%** across all lead times and outperforms IFS on Threat Score (CSI) at every threshold (`0.25–25 mm`) through Day 5 by cutting heavy-rain False Alarm Ratios by **18–21 percentage points**. 
* **AIFS exhibits classic smoothing:** AIFS progressively smears light-rain coverage ( this is most clearly represented by `0.25 mm` Frequency Bias rising from `1.64` at Day 1 to `1.89` at Day 7) while imposing a hard ceiling near `45–49 mm` on upper-tail extremes (`99th` percentile dropping from `0.62×` to `0.58×` of Stage IV). This most clearly represents a model that is almost designed to smooth out extreme totals and smooth out false alarms. 
* **Case study confirms core suppression:** During the peak event of the sample (`2026-09-02 12Z`, Stage IV max `303.7 mm` on the SE Texas / SW Louisiana border), Day 1 IFS captured `176.7 mm` (`58%`), whereas AIFS placed the system accurately but compressed the core to `67.2 mm` (`22%`) while the domain in the 95-percentile nearly doubled (`10.1 mm` vs. `5.2 mm` observed). This event was modeled poorly by both but it even bigger representation of the limitations the AI model faces in terms of extreme forcasting. 
* **Divergent Day 7 predictability behavior:** Near the deterministic predictability limit, IFS commits to full storm amplitude—preserving `99th`-percentile intensity (`0.94×` of observed) at the cost of large false-alarm busts (`+10` to `+17 mm/d` domain-wide on five runs)—whereas AIFS hedges toward a damped conditional mean, muting busts (`-0.19 mm/d` bias) while missing 91% of actual `25 mm+` grid cells (`POD = 0.09`).

---

## Results

### Continuous & Extreme Tail Metrics (180-Day Pooled Sample)

| Lead Day | Model | Mean Bias (mm) | RMSE (mm) | 95th Pct Mod / Obs (mm) | 99th Pct Mod / Obs (mm) | 99th Ratio |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| **Day 1** | IFS (Physics) | -0.20 | 6.74 | 14.25 / 16.76 | 31.27 / 42.90 | 0.73× |
| **Day 1** | **AIFS (AI)** | -0.27 | **5.88** | 13.69 / 16.76 | 26.71 / 42.90 | 0.62× |
| **Day 3** | IFS (Physics) | -0.31 | 7.83 | 14.19 / 16.76 | 31.49 / 42.90 | 0.73× |
| **Day 3** | **AIFS (AI)** | -0.32 | **6.52** | 12.62 / 16.76 | 25.80 / 42.90 | 0.60× |
| **Day 5** | IFS (Physics) | -0.24 | 8.44 | 14.26 / 16.97 | 32.24 / 42.48 | 0.76× |
| **Day 5** | **AIFS (AI)** | -0.25 | **7.14** | 12.78 / 16.97 | 26.05 / 42.48 | 0.61× |
| **Day 7** | IFS (Physics) | +0.25* | 9.94 | 16.36 / 16.68 | 39.14 / 41.82 | 0.94× |
| **Day 7** | **AIFS (AI)** | -0.19 | **8.10** | 12.36 / 16.68 | 24.38 / 41.82 | 0.58× |

*\*IFS Day 7 median daily bias remains `+0.02 mm/d`; removing the five wettest Day 7 synoptic bust runs returns IFS Day 7 mean bias to `-0.07 mm/d`.*

### 1. Threshold Skill: Threat Score (CSI) & Frequency Bias

![Threat Score and Frequency Bias vs. Precipitation Threshold](figures/fig1_skill_vs_threshold.png)

AIFS leads on CSI across `0.25`, `5`, `15`, and `25 mm` thresholds through Day 5 before IFS edges ahead at Day 7 / `25 mm` (`0.079` vs. `0.073`). Frequency Bias reveals the structural trade-off across every lead time: both models pivot around `5 mm`, with AIFS increasingly over-forecasting light rain (`0.25 mm` bias up to `1.89`) and under-forecasting heavy rain (`25 mm` bias down to `0.33`).

### 2. Extreme Precipitation Tail Smoothing (90th–99.9th Percentiles)

![Extreme Precipitation Q-Q Distribution](figures/fig2_extreme_tail_qq.png)

Both `0.25°` global models under-predict convective rainfall extremes relative to area-averaged Stage IV, but AIFS's upper tail flattens markedly above `~35 mm` and degrades monotonically with lead time—consistent with deterministic MSE-loss training steering uncertain forecasts toward a smooth conditional expectation.

### 3. Spatial Mean Bias & Day 7 Predictability Divergence

![Spatial Mean Precipitation Bias Across the Southern Plains](figures/fig3_spatial_mean_bias.png)

Through Day 5, IFS and AIFS display nearly identical spatial dry biases along the KS/OK border and SE Texas (`-0.20` to `-0.32 mm/d`). At Day 7, IFS flips to `+0.25 mm/d` while its daily bias standard deviation triples from `0.97` to `3.09 mm/d`. Inspection of the five wettest Day 7 runs (`May 18`, `Jun 8–9`, `Sep 23`, `Oct 28`) shows four shared synoptic timing errors amplified by IFS plus one physics-only false-alarm storm (`May 18 → May 25`: `1.49 mm` obs, `2.70 mm` AIFS, `13.24 mm` IFS).

### 4. Heavy-Rain Case Study: September 2, 2026 (`303.7 mm` Observed)

![Peak Heavy-Rain Case Study](figures/fig4_peak_rain_case_study.png)

On the wettest Day 1 event in the 180-day archive (24h ending `2026-09-02 12Z`), both models accurately localized the heavy-rain corridor on the TX/LA border, but AIFS suppressed peak accumulation to **22%** of observed (`67.2 mm` vs. `303.7 mm`) while spreading rain broadly enough to nearly double Stage IV's domain 95th percentile (`10.1 mm` vs. `5.2 mm`).

---

## Methodology

* **Forecast Data:** 12Z operational runs of ECMWF **IFS** (`0.25°` open data) and **AIFS** (`0.25°` open data), fetched via [`herbie-data`](https://github.com/blaylockbk/Herbie). 24-hour (`12Z–12Z`) totals are computed by differencing cumulative total precipitation (`tp`) at `f24`, `f72 - f48`, `f120 - f96`, and `f168 - f144`, standardized to `mm`.
* **Observations:** NCEP **Stage IV** 24-hour CONUS QPE (`12Z–12Z`, ~4 km Polar Stereographic HRAP grid) from NOAA Water (`water.noaa.gov`).
* **Grid Alignment:** Native ~4 km Stage IV pixels are projected to WGS84 (`pyproj`) and area-averaged directly into `0.25° × 0.25°` cells centered on the exact ECMWF grid coordinates (`scipy.stats.binned_statistic_2d`) to avoid point-vs.-grid scale mismatches.
* **Verification:** Pooled contingency tables (`0.25`, `5`, `15`, and `25 mm`) compute CSI, Frequency Bias, POD, and FAR across identical valid grid masks for both models.

---

## Reproducing This Study

```bash
# 1. Create and activate the conda environment
conda env create -f environment.yml
conda activate wx-verify

# 2. Fetch and cache aligned Stage IV, IFS, and AIFS NetCDF files
python src/01_fetch_data.py

# 3. Compute pooled verification metrics and daily diagnostics
python src/02_verify.py

# 4. Generate all four verification figures
python src/03_make_figures.py
