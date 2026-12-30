from pathlib import Path
import time
import warnings

import numpy as np
import pandas as pd
import requests
import xarray as xr
from herbie import Herbie
from pyproj import Transformer
from scipy.stats import binned_statistic_2d

warnings.filterwarnings(
    "ignore",
    message="invalid value encountered in create_collection",
    category=RuntimeWarning,
)

# --- Study Configuration ---
START_DATE = "2026-05-15"   # Peak Southern Plains spring rain (AIFS v2 / IFS 50r1)
N_DAYS = 224                # Confirm 3 days work first, then change to 30
LEAD_DAYS = [1, 3, 5, 6, 7]       # Day 1 (0-24h), Day 3 (48-72h), Day 5 (96-120h)

LAT_MIN, LAT_MAX = 30.0, 38.0
LON_MIN, LON_MAX = -103.0, -93.0

RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
RESULTS_DIR = Path("results")
for d in (RAW_DIR, PROC_DIR, RESULTS_DIR):
    d.mkdir(parents=True, exist_ok=True)

HRAP_PROJ = (
    "+proj=stere +lat_0=90 +lat_ts=60 +lon_0=-105 "
    "+x_0=0 +y_0=0 +a=6371200 +b=6371200 +units=m +no_defs"
)

_ST4_LATLON_CACHE = {}
_ST4_DAILY_CACHE = {}


def _fetch_ecmwf_cum_tp_mm(run_date: str, model: str, fxx: int) -> xr.DataArray:
    """Fetch cumulative ECMWF total precipitation (tp) at forecast hour fxx in mm."""
    kwargs = {"resolution": "0p25"} if model == "ifs" else {}
    try:
        H = Herbie(run_date, model=model, product="oper", fxx=fxx, verbose=False, **kwargs)
    except TypeError:
        H = Herbie(run_date, model=model, product="oper", fxx=fxx, verbose=False)

    ds = H.xarray(":tp:")
    if isinstance(ds, list):
        ds = ds[0]

    # Standardize longitudes to -180..180, sort ascending, and crop to Southern Plains
    ds = ds.assign_coords(longitude=((ds.longitude + 180) % 360) - 180)
    ds = ds.sortby(["latitude", "longitude"]).sel(
        latitude=slice(LAT_MIN, LAT_MAX),
        longitude=slice(LON_MIN, LON_MAX),
    )

    precip_var = "tp" if "tp" in ds.data_vars else [v for v in ds.data_vars if v != "gribfile_projection"][0]
    da = ds[precip_var].reset_coords(drop=True)

    # IFS tp is typically in meters; AIFS GRIB2 tp may be kg m**-2 (== mm) or meters
    units = str(da.attrs.get("units", "")).strip().lower()
    if units in ("m", "m of water equivalent"):
        da = da * 1000.0
    return da


def fetch_24h_ecmwf_precip(run_date: str, model: str, lead_day: int) -> xr.DataArray:
    """Compute 24-hour (12Z-12Z) ECMWF precipitation in mm by differencing cumulative tp."""
    end_hour = lead_day * 24
    start_hour = end_hour - 24

    tp_end = _fetch_ecmwf_cum_tp_mm(run_date, model=model, fxx=end_hour)
    if start_hour == 0:
        total_24h = tp_end.clip(min=0.0)
    else:
        tp_start = _fetch_ecmwf_cum_tp_mm(run_date, model=model, fxx=start_hour)
        total_24h = (tp_end - tp_start).clip(min=0.0)

    total_24h.name = f"{model}_precip_mm"
    total_24h.attrs = {"units": "mm", "lead_day": lead_day}
    return total_24h


def get_stage4_regridded(valid_dt: pd.Timestamp, target_lats: np.ndarray, target_lons: np.ndarray) -> xr.DataArray:
    """Download Stage IV 1-day QPE (12Z-12Z) and area-average onto the 0.25-deg model grid."""
    key = valid_dt.strftime("%Y%m%d")
    if key in _ST4_DAILY_CACHE:
        return _ST4_DAILY_CACHE[key]

    filename = f"nws_precip_1day_{key}_conus.nc"
    st4_path = RAW_DIR / filename
    url = (
        f"https://water.noaa.gov/resources/downloads/precip/stageIV/"
        f"{valid_dt:%Y/%m/%d}/{filename}"
    )

    if not st4_path.exists():
        resp = requests.get(url, timeout=60)
        resp.raise_for_status()
        st4_path.write_bytes(resp.content)

    with xr.open_dataset(st4_path) as ds_st4:
        obs_raw = ds_st4["observation"].load()
        raw_units = str(obs_raw.attrs.get("units", "unknown"))
        x_vals = ds_st4["x"].values
        y_vals = ds_st4["y"].values

    obs_clean = obs_raw.where(obs_raw >= 0)
    obs_mm = (obs_clean * 25.4) if ("in" in raw_units.lower() and "mm" not in raw_units.lower()) else obs_clean

    grid_shape = (len(y_vals), len(x_vals))
    if grid_shape not in _ST4_LATLON_CACHE:
        xx, yy = np.meshgrid(x_vals, y_vals)
        transformer = Transformer.from_crs(HRAP_PROJ, "EPSG:4326", always_xy=True)
        _ST4_LATLON_CACHE[grid_shape] = transformer.transform(xx, yy)

    st4_lon, st4_lat = _ST4_LATLON_CACHE[grid_shape]

    dlat = float(np.abs(np.diff(target_lats).mean()))
    dlon = float(np.abs(np.diff(target_lons).mean()))
    lat_edges = np.concatenate([[target_lats[0] - dlat / 2], target_lats[:-1] + dlat / 2, [target_lats[-1] + dlat / 2]])
    lon_edges = np.concatenate([[target_lons[0] - dlon / 2], target_lons[:-1] + dlon / 2, [target_lons[-1] + dlon / 2]])

    vals = obs_mm.values
    valid_mask = (
        np.isfinite(vals)
        & (st4_lat >= lat_edges[0]) & (st4_lat <= lat_edges[-1])
        & (st4_lon >= lon_edges[0]) & (st4_lon <= lon_edges[-1])
    )

    binned = binned_statistic_2d(
        st4_lat[valid_mask],
        st4_lon[valid_mask],
        vals[valid_mask],
        statistic="mean",
        bins=[lat_edges, lon_edges],
    )

    da = xr.DataArray(
        binned.statistic,
        coords={"latitude": target_lats, "longitude": target_lons},
        dims=["latitude", "longitude"],
        name="stage4_precip_mm",
        attrs={"units": "mm", "valid_time": str(valid_dt)},
    )
    _ST4_DAILY_CACHE[key] = da
    return da


def main():
    init_dates = pd.date_range(f"{START_DATE} 12:00", periods=N_DAYS, freq="1D")
    error_log = RESULTS_DIR / "fetch_errors.log"
    total_jobs = len(init_dates) * len(LEAD_DAYS)
    done = 0
    failed = 0

    for init_dt in init_dates:
        run_str = init_dt.strftime("%Y-%m-%d %H:%M")
        for lead_day in LEAD_DAYS:
            done += 1
            valid_dt = init_dt + pd.Timedelta(days=lead_day)
            out_path = PROC_DIR / f"precip_24h_init{init_dt:%Y%m%d%H}_lead{lead_day}d.nc"

            if out_path.exists():
                print(f"[{done:02d}/{total_jobs}] Skip (cached): {out_path.name}")
                continue

            print(f"[{done:02d}/{total_jobs}] Fetching init={init_dt:%Y-%m-%d} 12Z | Lead Day {lead_day} (valid {valid_dt:%Y-%m-%d} 12Z)...")
            try:
                ifs_24h = fetch_24h_ecmwf_precip(run_str, model="ifs", lead_day=lead_day)
                aifs_24h = fetch_24h_ecmwf_precip(run_str, model="aifs", lead_day=lead_day)

                assert np.allclose(ifs_24h.latitude, aifs_24h.latitude), "Latitude mismatch"
                assert np.allclose(ifs_24h.longitude, aifs_24h.longitude), "Longitude mismatch"

                stage4_24h = get_stage4_regridded(
                    valid_dt,
                    ifs_24h.latitude.values,
                    ifs_24h.longitude.values,
                )

                ds_matched = xr.Dataset(
                    {"stage4": stage4_24h, "ifs": ifs_24h, "aifs": aifs_24h},
                    attrs={
                        "init_time": str(init_dt),
                        "valid_time": str(valid_dt),
                        "lead_day": lead_day,
                    },
                )
                ds_matched.to_netcdf(out_path)
                time.sleep(0.2)
            except Exception as exc:
                failed += 1
                msg = f"{init_dt:%Y-%m-%d %H}Z | lead={lead_day} | {type(exc).__name__}: {exc}"
                print(f"  WARNING: {msg}")
                with error_log.open("a") as f:
                    f.write(msg + "\n")

    print(f"\nFinished batch fetch. Saved/cached: {total_jobs - failed}/{total_jobs} | Failed: {failed}")
    if failed:
        print(f"Inspect failure details in {error_log}")


if __name__ == "__main__":
    main()
    # Tradd Siegling, 2026 