"""Step 1: resample the every-minute YouBike records onto a fixed 5-minute grid.

Output: work/grid.npz with arrays shaped [N stations, T time steps]
  bikes, docks   float32, value of the last record with SrcUpdateTime <= t (NaN if none in the last 30 min)
  ok             bool, station in normal service at t (ServiceStatus == 正常營運)
  age_min        float32, minutes since that record (staleness)
  capacity       float32, BikesCapacity of the station version valid on t's date
plus station_uid [N] and time [T] (Asia/Taipei, the grid point t).

Only information known at t is used: a grid value at t comes from records at or before t.
"""
from pathlib import Path
import glob
import numpy as np
import pandas as pd

DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
OUT = Path(__file__).parent / "work"
OUT.mkdir(exist_ok=True)

T0 = pd.Timestamp("2026-08-30 00:00", tz="Asia/Taipei")
T_END = pd.Timestamp("2026-11-30 00:00", tz="Asia/Taipei")  # exclusive
STEP = pd.Timedelta("5min")
FFILL_LIMIT = 6  # carry a value at most 30 min forward

times = pd.date_range(T0, T_END - STEP, freq=STEP)
T = len(times)

files = [f for f in sorted(glob.glob(str(DATA / "bike_availability" / "*.parquet")))
         if Path(f).stem.split("_")[1] >= "2026-08-30"]
print("files:", [Path(f).stem for f in files])

stations = pd.read_parquet(DATA / "bike_station.parquet")
uids = np.array(sorted(stations.StationUID.unique()))
N = len(uids)
uid_index = pd.Series(np.arange(N), index=uids)

bikes = np.full((N, T), np.nan, np.float32)
docks = np.full((N, T), np.nan, np.float32)
okraw = np.full((N, T), np.nan, np.float32)
obs_t = np.full((N, T), np.nan, np.float64)  # record time, minutes since T0

cols = ["StationUID", "SrcUpdateTime", "AvailableRentBikes", "AvailableReturnBikes", "ServiceStatus"]
for f in files:
    df = pd.read_parquet(f, columns=cols)
    df = df[(df.SrcUpdateTime >= T0 - FFILL_LIMIT * STEP) & (df.SrcUpdateTime < T_END)]
    s = uid_index.reindex(df.StationUID.to_numpy()).to_numpy()
    keep = ~np.isnan(s)
    df = df[keep]
    s = s[keep].astype(np.int32)
    mins = (df.SrcUpdateTime - T0).dt.total_seconds().to_numpy() / 60.0
    # grid point t = ceil to the next 5-minute mark: a record at 10:01 is first known at the 10:05 grid point
    ti = np.ceil(mins / 5.0 - 1e-9).astype(np.int64)
    inr = (ti >= 0) & (ti < T)
    s, ti, mins = s[inr], ti[inr], mins[inr]
    rent = df.AvailableRentBikes.to_numpy()[inr]
    ret = df.AvailableReturnBikes.to_numpy()[inr]
    status = df.ServiceStatus.astype(str).to_numpy()[inr]
    ok = np.isin(status, ["正常營運", "1"]).astype(np.float32)
    # keep the last record per (station, grid point)
    order = np.lexsort((mins, ti, s))
    s, ti, mins, rent, ret, ok = s[order], ti[order], mins[order], rent[order], ret[order], ok[order]
    last = np.r_[(s[1:] != s[:-1]) | (ti[1:] != ti[:-1]), True]
    s, ti = s[last], ti[last]
    bikes[s, ti] = rent[last]
    docks[s, ti] = ret[last]
    okraw[s, ti] = ok[last]
    obs_t[s, ti] = mins[last]
    print(Path(f).stem, "records", len(df), "grid cells", last.sum())
    del df


def ffill_limit(a: np.ndarray, limit: int) -> np.ndarray:
    """Forward-fill NaN along axis 1, at most `limit` steps."""
    out = a.copy()
    valid = ~np.isnan(a)
    idx = np.where(valid, np.arange(a.shape[1])[None, :], -1)
    np.maximum.accumulate(idx, axis=1, out=idx)
    gap = np.arange(a.shape[1])[None, :] - idx
    fill = (~valid) & (idx >= 0) & (gap <= limit)
    rows, colsx = np.nonzero(fill)
    out[rows, colsx] = a[rows, idx[rows, colsx]]
    return out


bikes = ffill_limit(bikes, FFILL_LIMIT)
docks = ffill_limit(docks, FFILL_LIMIT)
okraw = ffill_limit(okraw, FFILL_LIMIT)
obs_t = ffill_limit(obs_t, FFILL_LIMIT)
grid_min = np.arange(T) * 5.0
age = (grid_min[None, :] - obs_t).astype(np.float32)
ok = okraw == 1

# capacity of the station version valid on each date (latest version with valid_from <= date)
dates = pd.date_range(T0.date(), (T_END - STEP).date(), freq="D")
st = stations[["StationUID", "valid_from", "BikesCapacity"]].copy()
st["valid_from"] = pd.to_datetime(st.valid_from)
grid = pd.DataFrame([(u, d) for u in uids for d in dates], columns=["StationUID", "date"])
grid = pd.merge_asof(grid.sort_values("date"), st.sort_values("valid_from"),
                     left_on="date", right_on="valid_from", by="StationUID", direction="backward")
cap_day = grid.pivot(index="StationUID", columns="date", values="BikesCapacity").reindex(uids).to_numpy(np.float32)
capacity = np.repeat(cap_day, 288, axis=1)[:, :T]

np.savez_compressed(OUT / "grid.npz", bikes=bikes, docks=docks, ok=ok, age_min=age, capacity=capacity,
                    station_uid=uids, time=times.tz_convert("Asia/Taipei").tz_localize(None).to_numpy())
have = ~np.isnan(bikes)
print("N, T =", N, T, " filled share:", have.mean().round(4))
print("share filled per week:", np.round([have[:, i:i + 2016].mean() for i in range(0, T, 2016)], 3))
