"""Experiment A copy of lgbm/build_profile.py. Only change: profile period 2026-03-15 .. 05-31 (was .. 08-29).
Same method as lgbm/ (carry forward at most 30 min), so prof_n keeps its meaning; the docstring below is the original.

Step 2b: station profiles ("layer P") from an earlier, separate period: 2026-03-15 .. 2026-08-29.

These records are sparser than Sep-Nov (median gap ~2 min, 90th percentile ~12 min), but dense enough for long-run
averages. The period ends before every decision time used for training and testing (from 2026-09-01), so profiles
carry no information from the train, val or test periods.

Per station x day type (0 = workday, 1 = weekend or holiday) x 15-min slot (96 per day):
  prof_ratio  mean occupancy ratio
  prof_empty  share of time with 0 bikes
  prof_full   share of time with 0 free docks
  prof_n      number of 5-min grid values behind the cell
Per station: the same three over all slots, plus the std of the ratio.

Output: work/profile.npz
"""
from pathlib import Path
import glob
import numpy as np
import pandas as pd

DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
WORK = Path(__file__).parent / "work"
P0 = pd.Timestamp("2026-03-15 00:00", tz="Asia/Taipei")
P_END = pd.Timestamp("2026-06-01 00:00", tz="Asia/Taipei")  # exclusive
STEP = pd.Timedelta("5min")
FFILL_LIMIT = 6
# weekday holidays in the profile period (115年 government calendar): 兒童節/清明 make-up days, 勞動節, 端午
HOLIDAYS = pd.to_datetime(["2026-04-03", "2026-04-06", "2026-05-01", "2026-06-19"]).date

uids = np.load(WORK / "grid.npz", allow_pickle=True)["station_uid"]   # same station order as the grid
N = len(uids)
uid_index = pd.Series(np.arange(N), index=uids)
times = pd.date_range(P0, P_END - STEP, freq=STEP)
T = len(times)
bikes = np.full((N, T), np.nan, np.float32)
docks = np.full((N, T), np.nan, np.float32)
okraw = np.full((N, T), np.nan, np.float32)

files = [f for f in sorted(glob.glob(str(DATA / "bike_availability" / "*.parquet")))
         if "2026-03-15" <= Path(f).stem.split("_")[0] <= "2026-05-31"]
print("files:", Path(files[0]).stem, "..", Path(files[-1]).stem, len(files))
cols = ["StationUID", "SrcUpdateTime", "AvailableRentBikes", "AvailableReturnBikes", "ServiceStatus"]
for f in files:
    df = pd.read_parquet(f, columns=cols)
    s = uid_index.reindex(df.StationUID.to_numpy()).to_numpy()
    keep = ~np.isnan(s)
    df, s = df[keep], s[keep].astype(np.int32)
    mins = (df.SrcUpdateTime - P0).dt.total_seconds().to_numpy() / 60.0
    ti = np.ceil(mins / 5.0 - 1e-9).astype(np.int64)
    inr = (ti >= 0) & (ti < T)
    s, ti, mins = s[inr], ti[inr], mins[inr]
    rent = df.AvailableRentBikes.to_numpy()[inr]
    ret = df.AvailableReturnBikes.to_numpy()[inr]
    ok = np.isin(df.ServiceStatus.astype(str).to_numpy()[inr], ["正常營運", "1"]).astype(np.float32)
    order = np.lexsort((mins, ti, s))
    s, ti, rent, ret, ok = s[order], ti[order], rent[order], ret[order], ok[order]
    last = np.r_[(s[1:] != s[:-1]) | (ti[1:] != ti[:-1]), True]
    bikes[s[last], ti[last]] = rent[last]
    docks[s[last], ti[last]] = ret[last]
    okraw[s[last], ti[last]] = ok[last]
    print(Path(f).stem, len(df))
    del df


def ffill_limit(a, limit):
    out = a.copy()
    valid = ~np.isnan(a)
    idx = np.where(valid, np.arange(a.shape[1])[None, :], -1)
    np.maximum.accumulate(idx, axis=1, out=idx)
    gap = np.arange(a.shape[1])[None, :] - idx
    fill = (~valid) & (idx >= 0) & (gap <= limit)
    r, c = np.nonzero(fill)
    out[r, c] = a[r, idx[r, c]]
    return out


bikes, docks, okraw = (ffill_limit(a, FFILL_LIMIT) for a in (bikes, docks, okraw))

# capacity of the station version valid on each date
st = pd.read_parquet(DATA / "bike_station.parquet", columns=["StationUID", "valid_from", "BikesCapacity"])
st["valid_from"] = pd.to_datetime(st.valid_from)
dates = pd.date_range(P0.date(), (P_END - STEP).date(), freq="D")
lk = pd.DataFrame([(u, d) for d in dates for u in uids], columns=["StationUID", "date"])
lk = pd.merge_asof(lk.sort_values("date"), st.sort_values("valid_from"), left_on="date", right_on="valid_from",
                   by="StationUID", direction="backward")
cap = np.repeat(lk.pivot(index="StationUID", columns="date", values="BikesCapacity").reindex(uids).to_numpy(np.float32),
                288, axis=1)[:, :T]

valid = (okraw == 1) & ~np.isnan(bikes) & ~np.isnan(cap)
ratio = np.where(valid, bikes / cap, np.nan)
empty = np.where(valid, (bikes == 0).astype(np.float32), np.nan)
full = np.where(valid, (docks == 0).astype(np.float32), np.nan)

offday = ((times.dayofweek >= 5) | np.isin(times.date, HOLIDAYS)).astype(int)
slot = ((times.hour * 60 + times.minute) // 15).to_numpy()
cell = offday * 96 + slot                       # 0 .. 191
prof = {}
with np.errstate(all="ignore"):
    n = np.zeros((N, 192), np.float32)
    for name, a in [("ratio", ratio), ("empty", empty), ("full", full)]:
        sums = np.zeros((N, 192), np.float64)
        cnt = np.zeros((N, 192), np.float64)
        for c in range(192):
            m = cell == c
            sums[:, c] = np.nansum(a[:, m], axis=1)
            cnt[:, c] = np.sum(~np.isnan(a[:, m]), axis=1)
        prof[f"prof_{name}"] = (sums / np.where(cnt > 0, cnt, np.nan)).reshape(N, 2, 96).astype(np.float32)
        n = cnt
        prof[f"stat_{name}_mean"] = np.nanmean(a, axis=1).astype(np.float32)
    prof["prof_n"] = n.reshape(N, 2, 96).astype(np.float32)
    prof["stat_ratio_std"] = np.nanstd(ratio, axis=1).astype(np.float32)

np.savez_compressed(WORK / "profile.npz", station_uid=uids, **prof)
has = ~np.isnan(prof["stat_ratio_mean"])
print(f"stations with a profile: {has.sum()} of {N}")
print("median grid values per cell:", np.nanmedian(prof["prof_n"]))
print("mean empty share:", np.nanmean(prof["stat_empty_mean"]).round(4), " mean full share:",
      np.nanmean(prof["stat_full_mean"]).round(4))
