"""Build the team's November rebalancing windows (github.com/SkyUwU/youbike_rebalancing, experiments/prepare.py) with
LightGBM forecasts instead of the ST-GNN files, which are not in that repository.

Same code path as prepare.py --november: the minute grid, the station-state alignment (experiments/alignment.py), the
station versions per day, and the rule that a forecast is used only when its bikes_now / docks_now match the aligned
state at t (otherwise the change is NaN -> 0). The forecast deltas are stored as h15..h120 so replay.py runs unchanged.
Without --pred the deltas are all NaN: enough to replay "history" and "current" and check them against the team's
results/combined.csv.

Usage: python prepare_L.py [--pred lgbm_aligned/results/preds_L_11.parquet]
Env: YOUBIKE_PROCESSED (processed data), YOUBIKE_WORK (output folder)
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "repos" / "youbike_rebalancing"
os.environ.setdefault("YOUBIKE_PROCESSED", str(HERE.parent / "processed_2026-12-11" / "processed_2026-12-11" / "data" / "processed"))
os.environ.setdefault("YOUBIKE_WORK", str(HERE / "work"))
sys.path.insert(0, str(REPO))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from experiments.alignment import align  # noqa: E402
from paths import PROCESSED as base, WORK as root  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--pred", default="")
args = ap.parse_args()
root.mkdir(parents=True, exist_ok=True)
versions = pd.read_parquet(base / "bike_station.parquet")
audit = []
month, first, last = "2026-11", 1, 29
for path in sorted((base / "bike_availability").glob("*.parquet")):
    begin, end = path.stem.split("_")
    start, stop = max(begin, f"{month}-{first:02d}"), min(end, f"{month}-{last:02d}")
    if start > stop:
        continue
    days = pd.date_range(start, stop, tz="Asia/Taipei")
    grid = pd.DatetimeIndex([day + pd.Timedelta(minutes=i + 60 * h) for day in days for h in [7, 12, 17] for i in range(211)])
    keys = versions.StationUID.unique()
    shape = (len(grid), len(keys))
    v = np.zeros(shape, bool)
    o = v.copy()
    r = np.zeros(shape + (2,), np.int16)
    align([path], grid, dict(zip(keys, range(len(keys)))), r, v, o)
    for day in days:
        s = versions[(versions.valid_from <= day.date()) & (versions.valid_to >= day.date())].set_index("StationUID").sort_index()
        assert s.index.is_unique
        idx = pd.Index(keys).get_indexer(s.index)
        p = None
        if args.pred:
            p = pq.read_table(args.pred, columns=["t", "station_uid", "bikes_now", "docks_now", "pred_p50", "horizon_min"],
                              filters=[("t", ">=", (day + pd.Timedelta(hours=7)).to_pydatetime()),
                                       ("t", "<=", (day + pd.Timedelta(hours=20)).to_pydatetime())]).to_pandas()
        for hour in [7, 12, 17]:
            tag = f"nov{day.day:02d}_{hour:02d}"
            a = grid.get_loc(day + pd.Timedelta(hours=hour))
            ts = grid[a: a + 211]
            rc = r[a: a + 211, idx]
            ok = v[a: a + 211, idx] & o[a: a + 211, idx] & (rc.sum(2) > 0)
            extras = {}
            for h in [15, 30, 60, 120]:
                z = np.full(ok.shape, np.nan)
                if p is not None:
                    g = p[(p.t >= ts[0]) & (p.t <= ts[180])]
                    q = g[g.horizon_min == h]
                    assert not q.duplicated(["t", "station_uid"]).any()
                    x = ts.get_indexer(q.t)
                    y = s.index.get_indexer(q.station_uid)
                    assert (x >= 0).all() and (x % 10 == 0).all()
                    m = (y >= 0) & ok[x, np.maximum(y, 0)]
                    match = (q.bikes_now.values == rc[x, np.maximum(y, 0), 0]) & (q.docks_now.values == rc[x, np.maximum(y, 0), 1])
                    usable = m & match & np.isfinite(q.pred_p50.values)
                    z[x[usable], y[usable]] = (q.pred_p50 - q.bikes_now).values[usable]
                    audit.append([tag, h, q.t.nunique(), ok[:181:10].sum(), m.sum(), (m & ~match).sum(), usable.sum(),
                                  ok.sum(axis=1).min(), ok[:-1].sum()])
                extras[f"h{h}"] = z
            np.savez_compressed(root / (tag + "_minute.npz"), **extras, station_uid=s.index.to_numpy(dtype=str),
                                names=s.StationNameZh_tw.to_numpy(dtype=str), lat=s.PositionLat, lon=s.PositionLon,
                                valid=ok, bikes=rc[:, :, 0], docks=rc[:, :, 1])
            print(tag, flush=True)
if audit:
    pd.DataFrame(audit, columns=["window", "horizon", "origins", "eligible", "matched", "mismatch", "usable",
                                 "minimum_active", "valid_minutes"]).to_csv(root / "lgbm_audit.csv", index=False)
