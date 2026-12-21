"""Aligned evaluation (ST-GNN protocol): lgbm_expA/build_features_A.py with
  + horizon 120 min, + decision stride from argv (2 = every 10 min for the test month, 3 = every 15 min),
  + age_h<h>: minutes since the record used for the target (the ST-GNN keeps a target only if <= 15 min).
Usage: python build_features_B.py START END TAG STRIDE   (grid: env GRID_NPZ or lgbm_expA/work/grid.npz, output: work/features_<TAG>.parquet)


Step 2: build the feature table (layers A-E) and targets from work/grid.npz.

One row per (station, decision time t), t every 15 min. Every feature uses only data known at t:
  A history   : grid values at or before t
  B calendar  : the clock and the published holiday calendar (known in advance)
  C geo / MRT : the station version valid on t's date (MRT / school snapshots are static, see processed.md)
  D weather   : CODiS observations with time <= t; ECMWF forecast runs published by t (run_time + 6h12m <= t)
  E neighbors : grid values of the k nearest stations at or before t
Targets use t + h (h = 15, 30, 60 min).

Output: work/features.parquet
"""
import os
from pathlib import Path
import numpy as np
import pandas as pd

DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
WORK = Path(__file__).parent / "work"
GRID = Path(os.environ.get("GRID_NPZ") or Path(__file__).parent.parent / "lgbm_expA" / "work" / "grid.npz")
HORIZONS = {15: 3, 30: 6, 60: 12, 120: 24}  # minutes -> grid steps
K_NEIGHBORS = 5
FORECAST_DELAY = pd.Timedelta(hours=6, minutes=12)  # ECMWF publication delay ("realistic" rule)

# Taiwan public holidays 2026-09 .. 2026-11 that fall on weekdays (DGPA calendar, 115年 辦公日曆表).
# 10-26 is the make-up day for 光復節 (10-25 is a Sunday): to be confirmed against the official calendar.
HOLIDAYS = pd.to_datetime(["2026-06-19", "2026-09-25", "2026-09-28", "2026-10-09", "2026-10-26"]).date
import sys
START, END, TAG, STRIDE = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])

g = np.load(GRID, allow_pickle=True)
bikes, docks, ok, age, cap = g["bikes"], g["docks"], g["ok"], g["age_min"], g["capacity"]
uids = g["station_uid"]
times = pd.DatetimeIndex(g["time"]).tz_localize("Asia/Taipei")
N, T = bikes.shape
ratio = bikes / cap
print("grid", N, T)

# decision times: from 2026-09-01 00:00 (a week of history before it) to the last t with a +60 min target
start = times.get_loc(pd.Timestamp(START + " 00:00", tz="Asia/Taipei"))
end = min(times.get_loc(pd.Timestamp(END + " 00:00", tz="Asia/Taipei")) if pd.Timestamp(END + " 00:00", tz="Asia/Taipei") in times else T, T - max(HORIZONS.values()))
idx = np.arange(start, end, STRIDE)
M = len(idx)
print("decision times", M)


def at(a, offset=0):
    """a[:, idx + offset] -> [N, M]; NaN where the index falls outside the grid."""
    j = idx + offset
    out = np.full((a.shape[0], M), np.nan, np.float32)
    v = (j >= 0) & (j < a.shape[1])
    out[:, v] = a[:, j[v]]
    return out


cols = {}
s_idx = np.tile(np.arange(N), M)          # time-major rows: all stations at t0, then t1, ...
t_idx = np.repeat(idx, N)


def put(name, arr2d):
    cols[name] = arr2d.T.ravel().astype(np.float32)


# ---------- A: temporal history ----------
r_t = at(ratio)
put("ratio_t", r_t)
put("bikes_t", at(bikes))
put("docks_t", at(docks))
put("age_min_t", at(age))
for k in (1, 2, 3, 6, 9, 12):
    put(f"d_ratio_{5 * k}m", r_t - at(ratio, -k))
win = np.stack([at(ratio, -k) for k in range(12)], axis=0)  # last 60 min incl. t
with np.errstate(all="ignore"):
    put("roll60_mean", np.nanmean(win, axis=0))
    put("roll60_std", np.nanstd(win, axis=0))
    put("roll60_min", np.nanmin(win, axis=0))
    put("roll60_max", np.nanmax(win, axis=0))
    put("zero_bikes_60m", np.nansum(np.stack([at(bikes, -k) == 0 for k in range(12)]), axis=0))
    put("zero_docks_60m", np.nansum(np.stack([at(docks, -k) == 0 for k in range(12)]), axis=0))
del win
put("ratio_1d", at(ratio, -288))
put("ratio_7d", at(ratio, -2016))
for h, hs in HORIZONS.items():  # same clock time as the target, yesterday and last week
    put(f"ratio_1d_tgt_h{h}", at(ratio, -288 + hs))
    put(f"ratio_7d_tgt_h{h}", at(ratio, -2016 + hs))

# ---------- targets ----------
for h, hs in HORIZONS.items():
    put(f"y_ratio_h{h}", at(ratio, hs))
    put(f"y_bikes_h{h}", at(bikes, hs))
    put(f"y_empty_h{h}", np.where(np.isnan(at(bikes, hs)), np.nan, at(bikes, hs) == 0))
    put(f"y_full_h{h}", np.where(np.isnan(at(docks, hs)), np.nan, at(docks, hs) == 0))
    put(f"ok_h{h}", at(ok.astype(np.float32), hs))
    put(f"cap_h{h}", at(cap, hs))
    put(f"age_h{h}", at(age, hs))
put("ok_t", at(ok.astype(np.float32)))
# window labels for the rebalancing evaluation: minutes empty / full during (t, t + 60 min]
with np.errstate(all="ignore"):
    put("empty_min_next60", 5 * np.nansum(np.stack([at(bikes, k) == 0 for k in range(1, 13)]), axis=0))
    put("full_min_next60", 5 * np.nansum(np.stack([at(docks, k) == 0 for k in range(1, 13)]), axis=0))
    put("empty_min_15_60", 5 * np.nansum(np.stack([at(bikes, k) == 0 for k in range(4, 13)]), axis=0))
    put("full_min_15_60", 5 * np.nansum(np.stack([at(docks, k) == 0 for k in range(4, 13)]), axis=0))

# ---------- B: calendar ----------
tt = times[idx]
cal = pd.DataFrame(index=range(M))
mod = (tt.hour * 60 + tt.minute).to_numpy()
cal["tod_sin"] = np.sin(2 * np.pi * mod / 1440)
cal["tod_cos"] = np.cos(2 * np.pi * mod / 1440)
cal["minute_of_day"] = mod
dow = tt.dayofweek.to_numpy()  # 0 = Monday
cal["dow"] = dow
cal["is_weekend"] = dow >= 5
cal["is_holiday"] = np.isin(tt.date, HOLIDAYS)
cal["is_offday"] = cal.is_weekend | cal.is_holiday
hour = tt.hour.to_numpy()
cal["rush_am"] = (~cal.is_offday) & (hour >= 7) & (hour < 10)
cal["rush_pm"] = (~cal.is_offday) & (hour >= 17) & (hour < 20)
for h in HORIZONS:
    tg = tt + pd.Timedelta(minutes=h)
    cal[f"tgt_is_offday_h{h}"] = (tg.day_of_week >= 5) | np.isin(tg.date, HOLIDAYS)
for c in cal.columns:
    cols[c] = np.repeat(cal[c].to_numpy(np.float32), N)

# ---------- C: geo & MRT (station version valid on t's date) ----------
st = pd.read_parquet(DATA / "bike_station.parquet")
st["valid_from"] = pd.to_datetime(st.valid_from)
geo_cols = ["BikesCapacity", "PositionLat", "PositionLon", "mrt_distance_m", "mrt_stations_500m",
            "school_distance_m", "university_distance_m", "high_school_distance_m",
            "junior_high_distance_m", "elementary_distance_m", "in_university"]
dates = pd.DatetimeIndex(pd.Series(tt.date).unique())
lk = pd.DataFrame([(u, d) for d in dates for u in uids], columns=["StationUID", "date"])
lk = pd.merge_asof(lk.sort_values("date"), st.sort_values("valid_from")[["StationUID", "valid_from"] + geo_cols
                   + ["forecast_lat", "forecast_lon", "weather_station_id"]],
                   left_on="date", right_on="valid_from", by="StationUID", direction="backward")
day_of_m = pd.DatetimeIndex(tt.date).normalize()
day_i_m = dates.get_indexer(day_of_m)
day_i = np.repeat(day_i_m, N)                       # row -> date index


def by_day(col):
    """[D, N] array of a station-version column, gathered per row."""
    piv = lk.pivot(index="date", columns="StationUID", values=col).reindex(index=dates, columns=uids)
    return piv.to_numpy()[day_i, s_idx]


for c in geo_cols:
    cols["geo_" + c] = by_day(c).astype(np.float32)

# ---------- D: weather ----------
# observed (CODiS): the hour ending at or before t, at the station's nearest weather station; 466920 if missing
w = pd.read_parquet(DATA / "weather.parquet",
                    columns=["StationID", "time", "Precipitation_Accumulation", "AirTemperature_Instantaneous",
                             "RelativeHumidity_Instantaneous", "WindSpeed_Mean"])
wst = np.array(sorted(w.StationID.astype(str).unique()), dtype=str)
h0 = w.time.min()
nh = int((w.time.max() - h0) / pd.Timedelta(hours=1)) + 1
w_si = np.searchsorted(wst, w.StationID.astype(str).to_numpy(dtype=str))
w_hi = ((w.time - h0) / pd.Timedelta(hours=1)).to_numpy().astype(int)
ws_code_dn = lk.assign(code=lambda x: np.searchsorted(wst, x.weather_station_id.fillna("466920").to_numpy(dtype=str))) \
    .pivot(index="date", columns="StationUID", values="code").reindex(index=dates, columns=uids).to_numpy()
ws_row = ws_code_dn[day_i, s_idx].astype(int)
tpe = int(np.searchsorted(wst, "466920"))
hour_i_m = ((tt.floor("h") - h0) / pd.Timedelta(hours=1)).to_numpy().astype(int)
for c, name in [("Precipitation_Accumulation", "obs_rain_1h"), ("AirTemperature_Instantaneous", "obs_temp"),
                ("RelativeHumidity_Instantaneous", "obs_rh"), ("WindSpeed_Mean", "obs_wind")]:
    arr = np.full((len(wst), nh), np.nan, np.float32)
    arr[w_si, w_hi] = w[c].to_numpy(np.float32)
    fill = arr[tpe][None, :]
    arr = np.where(np.isnan(arr), fill, arr)      # fallback to 466920 臺北
    hi = np.repeat(hour_i_m, N)
    cols[name] = arr[ws_row, hi]
    if name == "obs_rain_1h":
        r3 = np.zeros(len(hi), np.float32)
        for k in range(3):
            r3 += np.nan_to_num(arr[ws_row, np.clip(hi - k, 0, None)])
        cols["obs_rain_3h"] = r3
    del arr

# forecast (ECMWF via Open-Meteo): newest run published by t, row for the hour containing t + h
fc_vars = ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m", "cloud_cover"]
wf = pd.read_parquet(DATA / "weather_forecast.parquet",
                     columns=["run_time", "requested_latitude", "requested_longitude", "lead_h"] + fc_vars)
runs = pd.DatetimeIndex(np.sort(wf.run_time.unique()))
pts = wf[["requested_latitude", "requested_longitude"]].drop_duplicates().reset_index(drop=True)
pts["p"] = np.arange(len(pts))
wf = wf.merge(pts, on=["requested_latitude", "requested_longitude"])
F = np.full((len(runs), len(pts), 24, len(fc_vars)), np.nan, np.float32)
F[runs.get_indexer(wf.run_time), wf.p.to_numpy(), wf.lead_h.to_numpy()] = wf[fc_vars].to_numpy(np.float32)
avail = runs + FORECAST_DELAY
run_i_m = np.searchsorted(avail.asi8, tt.asi8, side="right") - 1   # newest run published at or before t
p_dn = lk.merge(pts, left_on=["forecast_lat", "forecast_lon"], right_on=["requested_latitude", "requested_longitude"],
                how="left").pivot(index="date", columns="StationUID", values="p").reindex(index=dates, columns=uids).to_numpy()
p_row = np.nan_to_num(p_dn[day_i, s_idx], nan=-1).astype(int)
for h in HORIZONS:
    tgt_end = (tt + pd.Timedelta(minutes=h)).ceil("h")
    lead_m = ((tgt_end - runs[run_i_m]) / pd.Timedelta(hours=1)).to_numpy().astype(int)
    lead_row = np.repeat(lead_m, N)
    run_row = np.repeat(run_i_m, N)
    good = (p_row >= 0) & (lead_row >= 1) & (lead_row < 24) & (run_row >= 0)
    for vi, c in enumerate(fc_vars):
        out = np.full(len(p_row), np.nan, np.float32)
        out[good] = F[run_row[good], p_row[good], lead_row[good], vi]
        cols[f"fc_{c}_h{h}"] = out
print("forecast lead (h) at +60: min/max", lead_m.min(), lead_m.max())

# ---------- E: spatial neighbors (k nearest stations) ----------
# position of each station on its first date in the period (stations opening after 09-01 use their opening date)
pos = lk.dropna(subset=["PositionLat"]).sort_values("date").groupby("StationUID").first()[["PositionLat", "PositionLon"]].reindex(uids)
lat = np.radians(pos.PositionLat.to_numpy())
lon = np.radians(pos.PositionLon.to_numpy())
x = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
d = 1 - x @ x.T  # monotone in great-circle distance
np.fill_diagonal(d, np.inf)
d[np.isnan(d)] = np.inf
nbr = np.argsort(d, axis=1)[:, :K_NEIGHBORS]
np.save(WORK / f"neighbors_{TAG}.npy", nbr)
with np.errstate(all="ignore"):
    rn = at(ratio)[nbr]                      # [N, K, M]
    put("nbr_ratio_mean", np.nanmean(rn, axis=1))
    put("nbr_d_ratio_15m", np.nanmean(rn - at(ratio, -3)[nbr], axis=1))
    put("nbr_d_ratio_60m", np.nanmean(rn - at(ratio, -12)[nbr], axis=1))
    put("nbr_empty_frac", np.nanmean(at(bikes)[nbr] == 0, axis=1))
    put("nbr_full_frac", np.nanmean(at(docks)[nbr] == 0, axis=1))
del rn

import pyarrow as pa
import pyarrow.parquet as pq

keep = (cols["ok_t"] == 1) & ~np.isnan(cols["ratio_t"])
print(f"rows {len(keep):,} -> {keep.sum():,} with a station in service at t")
table = {"s_idx": s_idx[keep].astype(np.int16), "t_idx": t_idx[keep].astype(np.int32)}
for c in list(cols):
    table[c] = cols.pop(c)[keep]
pq.write_table(pa.table(table), WORK / f"features_{TAG}.parquet")
print("columns:", len(table))
