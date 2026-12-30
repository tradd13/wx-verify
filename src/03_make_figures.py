from pathlib import Path
import warnings

import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

warnings.filterwarnings(
    "ignore",
    message="invalid value encountered in create_collection",
    category=RuntimeWarning,
)

# --- Paths & Study Bounds ---
PROC_DIR = Path("data/processed")
METRICS_CSV = Path("results/metrics_summary.csv")
FIG_DIR = Path("figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)

LAT_MIN, LAT_MAX = 30.0, 38.0
LON_MIN, LON_MAX = -103.0, -93.0

# Colorblind-safe palette supporting both NOAA (GFS/AIGFS) and ECMWF (IFS/AIFS)
MODEL_STYLE = {
    "gfs": {"label": "GFS (Physics)", "short": "GFS", "color": "#0072B2", "marker": "o"},
    "aigfs": {"label": "AIGFS (AI)", "short": "AIGFS", "color": "#D55E00", "marker": "s"},
    "ifs": {"label": "IFS (Physics)", "short": "IFS", "color": "#0072B2", "marker": "o"},
    "aifs": {"label": "AIFS (AI)", "short": "AIFS", "color": "#D55E00", "marker": "s"},
}

SUPPORTED_PAIRS = [("ifs", "aifs"), ("gfs", "aigfs")]

plt.rcParams.update({
    "font.size": 10.5,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10.5,
    "legend.fontsize": 9.5,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "savefig.dpi": 300,
})


def load_processed_datasets(df_metrics: pd.DataFrame) -> tuple[str, str, dict[int, list[xr.Dataset]]]:
    """Auto-detect the active model pair and load matching NetCDF files by lead day."""
    files = sorted(PROC_DIR.glob("precip_24h_init*_lead*d.nc"))
    if not files:
        raise FileNotFoundError(
            f"No cached NetCDF files found in {PROC_DIR}. Run src/01_fetch_data.py first."
        )

    csv_models = set(df_metrics["model"].astype(str).str.lower().unique())
    selected_pair = None
    for pair in SUPPORTED_PAIRS:
        if set(pair).issubset(csv_models):
            selected_pair = pair
            break

    # Fall back to inspecting the NetCDF files directly if needed
    if selected_pair is None:
        for path in files:
            with xr.open_dataset(path) as ds:
                for pair in SUPPORTED_PAIRS:
                    if {"stage4", *pair}.issubset(ds.data_vars):
                        selected_pair = pair
                        break
            if selected_pair is not None:
                break

    if selected_pair is None:
        with xr.open_dataset(files[0]) as ds:
            found_vars = list(ds.data_vars)
        raise ValueError(
            f"Could not detect GFS/AIGFS or IFS/AIFS. Found variables {found_vars} in {files[0].name}."
        )

    phys_model, ai_model = selected_pair
    required_vars = {"stage4", phys_model, ai_model}

    datasets_by_lead: dict[int, list[xr.Dataset]] = {}
    skipped = 0
    for path in files:
        with xr.open_dataset(path) as ds:
            if not required_vars.issubset(ds.data_vars):
                skipped += 1
                continue
            lead_day = int(ds.attrs["lead_day"])
            datasets_by_lead.setdefault(lead_day, []).append(ds.load())

    if skipped:
        print(f"Note: Skipped {skipped} file(s) not matching {phys_model.upper()}/{ai_model.upper()}.")
    if not datasets_by_lead:
        raise ValueError(
            f"results/metrics_summary.csv lists {selected_pair}, but no matching NetCDF files "
            f"were found in {PROC_DIR}. Re-run src/02_verify.py so the CSV matches your cached files."
        )

    print(f"Detected model pair: {MODEL_STYLE[phys_model]['short']} vs. {MODEL_STYLE[ai_model]['short']}")
    return phys_model, ai_model, datasets_by_lead


def style_map_ax(ax) -> None:
    """Apply consistent Southern Plains borders and map extent."""
    ax.add_feature(cfeature.STATES, linewidth=0.75, edgecolor="#222222")
    ax.add_feature(cfeature.COASTLINE, linewidth=0.75, edgecolor="#222222")
    ax.set_extent([LON_MIN, LON_MAX, LAT_MIN, LAT_MAX], crs=ccrs.PlateCarree())


def make_fig1_skill_vs_threshold(df: pd.DataFrame, phys_model: str, ai_model: str) -> Path:
    """Figure 1: Threat Score (CSI) and Frequency Bias vs. 24-hr rain threshold."""
    leads = sorted(df["lead_day"].unique())
    thresholds = sorted(df["threshold_mm"].unique())
    x_pos = np.arange(len(thresholds))
    x_labels = [f"{t:g}" for t in thresholds]
    n_days_max = int(df["n_days"].max())

    fig, axes = plt.subplots(
        2, len(leads),
        figsize=(4.6 * len(leads), 7.2),
        sharex=True,
        sharey="row",
        squeeze=False,
        constrained_layout=True,
    )

    for col, lead in enumerate(leads):
        sub_lead = df[df["lead_day"] == lead]
        n_days = int(sub_lead["n_days"].iloc[0])

        ax_csi = axes[0, col]
        ax_fb = axes[1, col]

        for model in (phys_model, ai_model):
            st = MODEL_STYLE[model]
            sub = (
                sub_lead[sub_lead["model"] == model]
                .set_index("threshold_mm")
                .reindex(thresholds)
            )
            ax_csi.plot(
                x_pos, sub["csi"],
                label=st["label"], color=st["color"], marker=st["marker"],
                linewidth=2.2, markersize=6.5,
            )
            ax_fb.plot(
                x_pos, sub["freq_bias"],
                label=st["label"], color=st["color"], marker=st["marker"],
                linewidth=2.2, markersize=6.5,
            )

        ax_csi.set_title(f"Lead Day {lead} (n={n_days} days)")
        ax_csi.grid(True, linestyle=":", alpha=0.5)
        ax_csi.spines[["top", "right"]].set_visible(False)

        ax_fb.axhline(1.0, color="#333333", linestyle="--", linewidth=1.1, alpha=0.8, label="Unbiased (1.0)")
        ax_fb.set_xticks(x_pos)
        ax_fb.set_xticklabels(x_labels)
        ax_fb.set_xlabel("24-hr Precipitation Threshold (mm)")
        ax_fb.grid(True, linestyle=":", alpha=0.5)
        ax_fb.spines[["top", "right"]].set_visible(False)

    valid_csi = df["csi"].dropna()
    csi_ymax = min(1.0, float(valid_csi.max()) + 0.12) if not valid_csi.empty else 1.0

    axes[0, 0].set_ylabel("Threat Score (CSI)  [higher is better]")
    axes[1, 0].set_ylabel("Frequency Bias  [1.0 = unbiased]")
    axes[0, 0].set_ylim(0.0, csi_ymax)
    axes[0, 0].legend(frameon=True, facecolor="white", framealpha=0.9)
    axes[1, 0].legend(frameon=True, facecolor="white", framealpha=0.9)

    phys_name = MODEL_STYLE[phys_model]["short"]
    ai_name = MODEL_STYLE[ai_model]["short"]
    fig.suptitle(
        f"Southern Plains 24-hr Precipitation Verification: {phys_name} vs. {ai_name} ({n_days_max}-Day Sample)",
        fontsize=13, fontweight="bold",
    )

    out_path = FIG_DIR / "fig1_skill_vs_threshold.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def make_fig2_extreme_tail_qq(
    datasets_by_lead: dict[int, list[xr.Dataset]], phys_model: str, ai_model: str
) -> Path:
    """Figure 2: Upper-tail Q-Q plot (90th to 99.9th percentiles) vs. Stage IV."""
    leads = sorted(datasets_by_lead.keys())
    quantiles = np.linspace(90.0, 99.9, 60)
    phys_st = MODEL_STYLE[phys_model]
    ai_st = MODEL_STYLE[ai_model]

    fig, axes = plt.subplots(
        1, len(leads),
        figsize=(4.8 * len(leads), 4.8),
        squeeze=False,
        constrained_layout=True,
    )

    for col, lead in enumerate(leads):
        ax = axes[0, col]
        ds_list = datasets_by_lead[lead]
        obs_list, phys_list, ai_list = [], [], []

        for ds in ds_list:
            obs = ds["stage4"].values
            phys = ds[phys_model].values
            ai = ds[ai_model].values
            ok = np.isfinite(obs) & np.isfinite(phys) & np.isfinite(ai)
            obs_list.append(obs[ok])
            phys_list.append(phys[ok])
            ai_list.append(ai[ok])

        obs_all = np.concatenate(obs_list)
        phys_all = np.concatenate(phys_list)
        ai_all = np.concatenate(ai_list)

        q_obs = np.percentile(obs_all, quantiles)
        q_phys = np.percentile(phys_all, quantiles)
        q_ai = np.percentile(ai_all, quantiles)

        p95_obs, p99_obs = np.percentile(obs_all, [95, 99])
        p95_phys, p99_phys = np.percentile(phys_all, [95, 99])
        p95_ai, p99_ai = np.percentile(ai_all, [95, 99])

        lim = max(float(q_obs.max()), float(q_phys.max()), float(q_ai.max()), 5.0) * 1.08

        ax.plot([0, lim], [0, lim], color="#333333", linestyle="--", linewidth=1.1, label="1:1 Perfect Match")
        ax.plot(q_obs, q_phys, color=phys_st["color"], linewidth=2.2, label=phys_st["label"])
        ax.plot(q_obs, q_ai, color=ai_st["color"], linewidth=2.2, label=ai_st["label"])

        ax.scatter([p95_obs], [p95_phys], color=phys_st["color"], marker="o", s=55, zorder=5)
        ax.scatter([p95_obs], [p95_ai], color=ai_st["color"], marker="o", s=55, zorder=5)
        ax.scatter([p99_obs], [p99_phys], color=phys_st["color"], marker="D", s=60, edgecolor="black", linewidth=0.6, zorder=6)
        ax.scatter([p99_obs], [p99_ai], color=ai_st["color"], marker="D", s=60, edgecolor="black", linewidth=0.6, zorder=6)

        ratio_phys = (p99_phys / p99_obs) if p99_obs > 0 else np.nan
        ratio_ai = (p99_ai / p99_obs) if p99_obs > 0 else np.nan
        note = (
            f"99th pct (◆):\n"
            f"  Obs:   {p99_obs:.1f} mm\n"
            f"  {phys_st['short']:5s}: {p99_phys:.1f} mm ({ratio_phys:.2f}×)\n"
            f"  {ai_st['short']:5s}: {p99_ai:.1f} mm ({ratio_ai:.2f}×)"
        )
        ax.text(
            0.04, 0.96, note, transform=ax.transAxes, va="top", ha="left",
            fontsize=8.8, family="monospace",
            bbox={"boxstyle": "round,pad=0.35", "facecolor": "white", "alpha": 0.9, "edgecolor": "#cccccc"},
        )

        ax.set_xlim(0, lim)
        ax.set_ylim(0, lim)
        ax.set_aspect("equal", adjustable="box")
        ax.set_title(f"Lead Day {lead} (n={len(ds_list)} days)")
        ax.set_xlabel("Stage IV Observed Quantile (mm)")
        if col == 0:
            ax.set_ylabel("Forecast Quantile (mm)")
        ax.grid(True, linestyle=":", alpha=0.5)
        ax.spines[["top", "right"]].set_visible(False)

    axes[0, -1].legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.9)
    fig.suptitle(
        "Extreme Precipitation Tail Distribution (90th–99.9th Percentiles; ● = 95th, ◆ = 99th)",
        fontsize=12.5, fontweight="bold",
    )

    out_path = FIG_DIR / "fig2_extreme_tail_qq.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def make_fig3_spatial_mean_bias(
    datasets_by_lead: dict[int, list[xr.Dataset]], phys_model: str, ai_model: str
) -> Path:
    """Figure 3: Spatial mean bias maps (Model - Stage IV) across all lead days."""
    leads = sorted(datasets_by_lead.keys())
    bias_maps = {}
    all_abs = []

    for lead in leads:
        ds_stack = xr.concat(datasets_by_lead[lead], dim="day")
        for model in (phys_model, ai_model):
            bmap = (ds_stack[model] - ds_stack["stage4"]).mean(dim="day", skipna=True)
            bias_maps[(model, lead)] = bmap
            vals = np.abs(bmap.values)
            all_abs.append(vals[np.isfinite(vals)])

    vlim = max(2.0, float(np.percentile(np.concatenate(all_abs), 98)))
    vlim = float(np.ceil(vlim))
    n_days_max = max(len(v) for v in datasets_by_lead.values())

    fig, axes = plt.subplots(
        2, len(leads),
        figsize=(4.9 * len(leads), 7.6),
        subplot_kw={"projection": ccrs.PlateCarree()},
        squeeze=False,
        constrained_layout=True,
    )

    mesh = None
    for row, model in enumerate((phys_model, ai_model)):
        for col, lead in enumerate(leads):
            ax = axes[row, col]
            bmap = bias_maps[(model, lead)]
            n_days = len(datasets_by_lead[lead])

            mesh = ax.pcolormesh(
                bmap.longitude, bmap.latitude, bmap,
                transform=ccrs.PlateCarree(),
                cmap="BrBG", vmin=-vlim, vmax=vlim,
            )
            style_map_ax(ax)

            domain_mean = float(np.nanmean(bmap.values))
            ax.text(
                0.03, 0.04, f"Domain mean: {domain_mean:+.2f} mm/d",
                transform=ax.transAxes, va="bottom", ha="left", fontsize=9,
                bbox={"boxstyle": "round,pad=0.25", "facecolor": "white", "alpha": 0.88, "edgecolor": "#cccccc"},
            )
            ax.set_title(f"{MODEL_STYLE[model]['label']} − Stage IV | Day {lead} (n={n_days})")

    fig.colorbar(
        mesh, ax=axes, orientation="horizontal", shrink=0.55, pad=0.04, extend="both",
        label="Mean 24-hr Precipitation Bias (mm/day)   [Brown = Too Dry | Teal = Too Wet]",
    )
    fig.suptitle(
        f"Spatial Mean Precipitation Bias Across the Southern Plains ({n_days_max}-Day Sample)",
        fontsize=13, fontweight="bold",
    )

    out_path = FIG_DIR / "fig3_spatial_mean_bias.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def make_fig4_peak_rain_case_study(
    datasets_by_lead: dict[int, list[xr.Dataset]], phys_model: str, ai_model: str
) -> Path:
    """Figure 4: Three-panel map of the single heaviest Stage IV rain day in the sample."""
    target_lead = 1 if 1 in datasets_by_lead else min(datasets_by_lead.keys())
    ds_peak = max(
        datasets_by_lead[target_lead],
        key=lambda ds: float(np.nanmax(ds["stage4"].values)),
    )

    init_dt = pd.Timestamp(ds_peak.attrs["init_time"])
    valid_dt = pd.Timestamp(ds_peak.attrs["valid_time"])

    stage4 = ds_peak["stage4"]
    phys = ds_peak[phys_model]
    ai = ds_peak[ai_model]

    vmax = max(
        float(np.nanmax(stage4.values)),
        float(np.nanmax(phys.values)),
        float(np.nanmax(ai.values)),
        5.0,
    )
    vmax = float(np.ceil(vmax / 5.0) * 5.0)

    fig, axes = plt.subplots(
        1, 3,
        figsize=(15.5, 5.2),
        subplot_kw={"projection": ccrs.PlateCarree()},
        constrained_layout=True,
    )

    panels = [
        (stage4, f"Stage IV Observed (0.25° avg)\n24h ending {valid_dt:%Y-%m-%d %H}Z"),
        (phys, f"{MODEL_STYLE[phys_model]['label']} — Lead Day {target_lead}\nInit {init_dt:%Y-%m-%d %H}Z"),
        (ai, f"{MODEL_STYLE[ai_model]['label']} — Lead Day {target_lead}\nInit {init_dt:%Y-%m-%d %H}Z"),
    ]

    mesh = None
    for ax, (da, title) in zip(axes, panels):
        mesh = ax.pcolormesh(
            da.longitude, da.latitude, da,
            transform=ccrs.PlateCarree(),
            cmap="YlGnBu", vmin=0.0, vmax=vmax,
        )
        style_map_ax(ax)
        ax.set_title(title)

        vals = da.values[np.isfinite(da.values)]
        stats_txt = f"Max: {np.max(vals):.1f} mm\n95th: {np.percentile(vals, 95):.1f} mm"
        ax.text(
            0.03, 0.04, stats_txt,
            transform=ax.transAxes, va="bottom", ha="left", fontsize=9,
            bbox={"boxstyle": "round,pad=0.28", "facecolor": "white", "alpha": 0.9, "edgecolor": "#cccccc"},
        )

    fig.colorbar(
        mesh, ax=axes, orientation="horizontal", shrink=0.5, pad=0.05,
        label="24-hr Accumulated Precipitation (mm)",
    )
    fig.suptitle(
        f"Peak Heavy-Rain Case Study (Valid {valid_dt:%Y-%m-%d %H}Z): Placement vs. Core Smoothing",
        fontsize=13, fontweight="bold",
    )

    out_path = FIG_DIR / "fig4_peak_rain_case_study.png"
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    return out_path


def main():
    if not METRICS_CSV.exists():
        raise FileNotFoundError(
            f"Missing {METRICS_CSV}. Run src/02_verify.py first."
        )

    df_metrics = pd.read_csv(METRICS_CSV)
    phys_model, ai_model, datasets_by_lead = load_processed_datasets(df_metrics)

    f1 = make_fig1_skill_vs_threshold(df_metrics, phys_model, ai_model)
    f2 = make_fig2_extreme_tail_qq(datasets_by_lead, phys_model, ai_model)
    f3 = make_fig3_spatial_mean_bias(datasets_by_lead, phys_model, ai_model)
    f4 = make_fig4_peak_rain_case_study(datasets_by_lead, phys_model, ai_model)

    print("Generated all 4 figures:")
    for path in (f1, f2, f3, f4):
        print(f"  -> {path}")


if __name__ == "__main__":
    main()
    # Tradd Siegling, 2026