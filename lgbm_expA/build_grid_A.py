"""Experiment A, step 1: 5-min grid for 2026-05-17 .. 11-29 (lgbm/build_grid.py extended back in time).

Two record regimes (verified 2026-12-20):
  before 2026-08-30  a row only when the bike count changes -> no row means "unchanged": carry forward without limit
                     (assumption agreed with the user: no outages in this period)
  from   2026-08-30  every station every minute -> no row means an outage: carry forward at most 30 min (as lgbm/)
age_min before 08-30 is capped at 1 min: under the no-outage assumption the state is known, not stale.
Capacity is NaN after a station's last version valid_to, so removed stations are not carried forward forever.
Output: work/grid.npz (same arrays as lgbm/work/grid.npz).
"""
from pathlib import Path
import glob
import numpy as np
import pandas as pd

DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
OUT = Path(__file__).parent / "work"
T0 = pd.Timestamp("2026-05-17 00:00", tz="Asia/Taipei")
T_END = pd.Timestamp("2026-11-30 00:00", tz="Asia/Taipei")
MINUTE_START = pd.Timestamp("2026-08-30 00:00", tz="Asia/Taipei")
STEP = pd.Timedelta("5min")
FFILL_LIMIT = 6

times = pd.date_range(T0, T_END - STEP, freq=STEP)
T = len(times)
B = times.get_loc(MINUTE_START)
files = [f for f in sorted(glob.glob(str(DATA / "bike_availability" / "*.parquet")))
         if Path(f).stem.split("_")[1] >= "2026-05-17"]
stations = pd.read_parquet(DATA / "bike_station.parquet")
uids = np.array(sorted(stations.StationUID.unique()))
N = len(uids)
uid_index = pd.Series(np.arange(N), index=uids)
bikes = np.full((N, T), np.nan, np.float32)
docks = np.full((N, T), np.nan, np.float32)
okraw = np.full((N, T), np.nan, np.float32)
obs_t = np.full((N, T), np.nan, np.float64)
cols = ["StationUID", "SrcUpdateTime", "AvailableRentBikes", "AvailableReturnBikes", "ServiceStatus"]
for f in files:
    df = pd.read_parquet(f, columns=cols)
    df = df[(df.SrcUpdateTime >= T0 - FFILL_LIMIT * STEP) & (df.SrcUpdateTime < T_END)]
    s = uid_index.reindex(df.StationUID.to_numpy()).to_numpy()
    keep = ~np.isnan(s)
    df, s = df[keep], s[keep].astype(np.int32)
    mins = (df.SrcUpdateTime - T0).dt.total_seconds().to_numpy() / 60.0
    ti = np.ceil(mins / 5.0 - 1e-9).astype(np.int64)
    inr = (ti >= 0) & (ti < T)
    s, ti, mins = s[inr], ti[inr], mins[inr]
    rent = df.AvailableRentBikes.to_numpy()[inr]
    ret = df.AvailableReturnBikes.to_numpy()[inr]
    ok = np.isin(df.ServiceStatus.astype(str).to_numpy()[inr], ["正常營運", "1"]).astype(np.float32)
    order = np.lexsort((mins, ti, s))
    s, ti, mins, rent, ret, ok = s[order], ti[order], mins[order], rent[order], ret[order], ok[order]
    last = np.r_[(s[1:] != s[:-1]) | (ti[1:] != ti[:-1]), True]
    s, ti = s[last], ti[last]
    bikes[s, ti], docks[s, ti], okraw[s, ti], obs_t[s, ti] = rent[last], ret[last], ok[last], mins[last]
    print(Path(f).stem, len(df), flush=True)
    del df

col = np.arange(T)
valid = ~np.isnan(bikes)
idx = np.where(valid, col[None, :], -1)
np.maximum.accumulate(idx, axis=1, out=idx)
fill = (~valid) & (idx >= 0) & (((col[None, :] - idx) <= FFILL_LIMIT) | (col[None, :] < B))
del valid
r, c = np.nonzero(fill)
src = idx[r, c]
del fill, idx
for a in (bikes, docks, okraw, obs_t):
    a[r, c] = a[r, src]
del r, c, src
age = (col[None, :] * 5.0 - obs_t).astype(np.float32)
del obs_t
age[:, :B] = np.minimum(age[:, :B], 1.0)
ok = okraw == 1
del okraw

dates = pd.date_range(T0.date(), (T_END - STEP).date(), freq="D")
st = stations[["StationUID", "valid_from", "valid_to", "BikesCapacity"]].copy()
st["valid_from"] = pd.to_datetime(st.valid_from)
st["valid_to"] = pd.to_datetime(st.valid_to)
g = pd.DataFrame([(u, d) for u in uids for d in dates], columns=["StationUID", "date"])
g = pd.merge_asof(g.sort_values("date"), st.sort_values("valid_from"), left_on="date", right_on="valid_from",
                  by="StationUID", direction="backward")
g.loc[g.date > g.valid_to, "BikesCapacity"] = np.nan
cap_day = g.pivot(index="StationUID", columns="date", values="BikesCapacity").reindex(uids).to_numpy(np.float32)
capacity = np.repeat(cap_day, 288, axis=1)[:, :T]
np.savez_compressed(OUT / "grid.npz", bikes=bikes, docks=docks, ok=ok, age_min=age, capacity=capacity,
                    station_uid=uids, time=times.tz_convert("Asia/Taipei").tz_localize(None).to_numpy())
have = ~np.isnan(bikes) & ~np.isnan(capacity)
print("N, T =", N, T, " filled & capacity share:", have.mean().round(4))
print("filled share per week:", np.round([have[:, i:i + 2016].mean() for i in range(0, T, 2016)], 3))
