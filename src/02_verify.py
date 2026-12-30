from pathlib import Path
import numpy as np
import pandas as pd
import xarray as xr

PROC_DIR = Path("data/processed")
RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

THRESHOLDS_MM = [0.25, 5.0, 15.0, 25.0]
SUPPORTED_PAIRS = [("ifs", "aifs"), ("gfs", "aigfs")]


def detect_model_pair(files: list[Path]) -> tuple[str, str]:
    """Detect whether cached NetCDF files contain (ifs, aifs) or (gfs, aigfs)."""
    for path in files:
        with xr.open_dataset(path) as ds:
            for pair in SUPPORTED_PAIRS:
                if {"stage4", *pair}.issubset(ds.data_vars):
                    return pair
    with xr.open_dataset(files[0]) as ds:
        found = list(ds.data_vars)
    raise ValueError(f"Could not detect IFS/AIFS or GFS/AIGFS in {files[0].name} (found: {found}).")


def compute_categorical(obs: np.ndarray, mod: np.ndarray, thresh: float) -> dict:
    """Compute pooled contingency table scores at a precipitation threshold (mm)."""
    obs_yes = obs >= thresh
    mod_yes = mod >= thresh

    hits = int(np.sum(obs_yes & mod_yes))
    misses = int(np.sum(obs_yes & ~mod_yes))
    false_alarms = int(np.sum(~obs_yes & mod_yes))
    correct_neg = int(np.sum(~obs_yes & ~mod_yes))

    csi = hits / (hits + misses + false_alarms) if (hits + misses + false_alarms) > 0 else np.nan
    freq_bias = (hits + false_alarms) / (hits + misses) if (hits + misses) > 0 else np.nan
    pod = hits / (hits + misses) if (hits + misses) > 0 else np.nan
    far = false_alarms / (hits + false_alarms) if (hits + false_alarms) > 0 else np.nan

    return {
        "hits": hits,
        "misses": misses,
        "false_alarms": false_alarms,
        "correct_neg": correct_neg,
        "csi": round(float(csi), 4) if np.isfinite(csi) else np.nan,
        "freq_bias": round(float(freq_bias), 4) if np.isfinite(freq_bias) else np.nan,
        "pod": round(float(pod), 4) if np.isfinite(pod) else np.nan,
        "far": round(float(far), 4) if np.isfinite(far) else np.nan,
    }


def main():
    files = sorted(PROC_DIR.glob("precip_24h_init*_lead*d.nc"))
    if not files:
        raise FileNotFoundError(f"No cached NetCDF files found in {PROC_DIR}. Run src/01_fetch_data.py first.")

    phys_model, ai_model = detect_model_pair(files)
    models = [phys_model, ai_model]
    required_vars = {"stage4", phys_model, ai_model}
    print(f"Detected model pair: {phys_model.upper()} vs. {ai_model.upper()}")

    pooled = {}
    daily_rows = []
    skipped = 0

    for path in files:
        with xr.open_dataset(path) as ds:
            if not required_vars.issubset(ds.data_vars):
                skipped += 1
                continue
            lead_day = int(ds.attrs["lead_day"])
            init_time = ds.attrs["init_time"]
            valid_time = ds.attrs["valid_time"]

            obs = ds["stage4"].values
            phys = ds[phys_model].values
            ai = ds[ai_model].values

        ok = np.isfinite(obs) & np.isfinite(phys) & np.isfinite(ai)
        obs_v, phys_v, ai_v = obs[ok], phys[ok], ai[ok]

        if lead_day not in pooled:
            pooled[lead_day] = {"n_days": 0, "stage4": [], phys_model: [], ai_model: []}
        pooled[lead_day]["n_days"] += 1
        pooled[lead_day]["stage4"].append(obs_v)
        pooled[lead_day][phys_model].append(phys_v)
        pooled[lead_day][ai_model].append(ai_v)

        for model, mod_v in [(phys_model, phys_v), (ai_model, ai_v)]:
            diff = mod_v - obs_v
            daily_rows.append({
                "init_time": init_time,
                "valid_time": valid_time,
                "lead_day": lead_day,
                "model": model,
                "obs_mean_mm": round(float(np.mean(obs_v)), 3),
                "obs_max_mm": round(float(np.max(obs_v)), 2),
                "mod_mean_mm": round(float(np.mean(mod_v)), 3),
                "mod_max_mm": round(float(np.max(mod_v)), 2),
                "mean_bias_mm": round(float(np.mean(diff)), 3),
                "rmse_mm": round(float(np.sqrt(np.mean(diff ** 2))), 3),
                "p95_obs_mm": round(float(np.percentile(obs_v, 95)), 2),
                "p95_mod_mm": round(float(np.percentile(mod_v, 95)), 2),
            })

    if skipped:
        print(f"Note: Skipped {skipped} non-{phys_model.upper()}/{ai_model.upper()} file(s).")

    summary_rows = []
    for lead_day in sorted(pooled.keys()):
        n_days = pooled[lead_day]["n_days"]
        obs_all = np.concatenate(pooled[lead_day]["stage4"])

        p95_obs = float(np.percentile(obs_all, 95))
        p99_obs = float(np.percentile(obs_all, 99))

        for model in models:
            mod_all = np.concatenate(pooled[lead_day][model])
            diff = mod_all - obs_all

            mean_bias = float(np.mean(diff))
            rmse = float(np.sqrt(np.mean(diff ** 2)))
            mae = float(np.mean(np.abs(diff)))

            p95_mod = float(np.percentile(mod_all, 95))
            p99_mod = float(np.percentile(mod_all, 99))
            p95_bias = p95_mod - p95_obs
            p99_bias = p99_mod - p99_obs
            p95_ratio = (p95_mod / p95_obs) if p95_obs > 0 else np.nan
            p99_ratio = (p99_mod / p99_obs) if p99_obs > 0 else np.nan

            for thresh in THRESHOLDS_MM:
                cat = compute_categorical(obs_all, mod_all, thresh)
                summary_rows.append({
                    "lead_day": lead_day,
                    "model": model,
                    "n_days": n_days,
                    "n_grid_points": int(len(obs_all)),
                    "threshold_mm": thresh,
                    "mean_bias_mm": round(mean_bias, 3),
                    "rmse_mm": round(rmse, 3),
                    "mae_mm": round(mae, 3),
                    "p95_obs_mm": round(p95_obs, 2),
                    "p95_mod_mm": round(p95_mod, 2),
                    "p95_bias_mm": round(p95_bias, 2),
                    "p95_ratio": round(p95_ratio, 3) if np.isfinite(p95_ratio) else np.nan,
                    "p99_obs_mm": round(p99_obs, 2),
                    "p99_mod_mm": round(p99_mod, 2),
                    "p99_bias_mm": round(p99_bias, 2),
                    "p99_ratio": round(p99_ratio, 3) if np.isfinite(p99_ratio) else np.nan,
                    **cat,
                })

    df_summary = pd.DataFrame(summary_rows)
    df_daily = pd.DataFrame(daily_rows).sort_values(["lead_day", "init_time", "model"])

    summary_path = RESULTS_DIR / "metrics_summary.csv"
    daily_path = RESULTS_DIR / "daily_summary.csv"
    df_summary.to_csv(summary_path, index=False)
    df_daily.to_csv(daily_path, index=False)

    print(f"Saved aggregate metrics -> {summary_path}")
    print(f"Saved daily breakdown   -> {daily_path}\n")

    cont_cols = ["lead_day", "model", "n_days", "mean_bias_mm", "rmse_mm", "p95_obs_mm", "p95_mod_mm", "p99_obs_mm", "p99_mod_mm"]
    print("=== Continuous & Extreme Tail Summary ===")
    print(df_summary[df_summary["threshold_mm"] == THRESHOLDS_MM[0]][cont_cols].to_string(index=False))

    cat_cols = ["lead_day", "threshold_mm", "model", "csi", "freq_bias", "pod", "far"]
    print("\n=== Threshold Skill (CSI & Frequency Bias) ===")
    print(df_summary[cat_cols].to_string(index=False))

    day1_obs = df_daily[(df_daily["lead_day"] == 1) & (df_daily["model"] == phys_model)]
    if not day1_obs.empty:
        peak = day1_obs.loc[day1_obs["obs_max_mm"].idxmax()]
        print(
            f"\nPeak-rain candidate (Day 1): valid {peak['valid_time']} "
            f"(init {peak['init_time']}) | Stage IV max={peak['obs_max_mm']} mm, mean={peak['obs_mean_mm']} mm"
        )


if __name__ == "__main__":
    main()
    # Tradd Siegling, 2026