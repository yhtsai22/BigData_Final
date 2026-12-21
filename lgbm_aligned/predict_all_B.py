"""LightGBM forecasts in the team's rebalancing format (github.com/SkyUwU/youbike_rebalancing, README "預測" columns).

For every station row of work/features_nov.parquet (a decision every 10 min) at the dispatch times of the November
windows (07:00-10:00, 12:00-15:00, 17:00-20:00), each horizon 15 / 30 / 60 / 120 min, the saved FINAL regression model
gives the occupancy at t + h; times the station capacity at t + h it is a bike count, rounded to whole bikes like the
ST-GNN's pred_p50. bikes_now / docks_now are the grid values at t; the rebalancing code uses a forecast only where they
match its own minute-aligned state.

Output: results/preds_L_11.parquet  (t tz Asia/Taipei, station_uid, horizon_min, bikes_now, docks_now, pred_p50)
"""
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import train_B as tb  # noqa: E402

base = tb.base
TAG = sys.argv[1] if len(sys.argv) > 1 else "nov"            # nov_recv: grid under the received rule
OUTF = "preds_L_11.parquet" if TAG == "nov" else f"preds_L_11_{TAG}.parquet"
uids = np.load(HERE.parent / "lgbm_expA" / "work" / "grid.npz", allow_pickle=True)["station_uid"]
parts = []
for h in (15, 30, 60, 120):
    F = base.feats("FINAL", h)
    L = base.layers(h)
    cols = list(dict.fromkeys(["s_idx", "t_idx", f"cap_h{h}"] + [f for k, v in L.items() if k != "P" for f in v]))
    d = pq.read_table(tb.WORK / f"features_{TAG}.parquet", columns=cols).to_pandas()
    d["t"] = tb.tcol(d.t_idx)
    hm = d.t.dt.hour * 60 + d.t.dt.minute
    keep = ((hm >= 420) & (hm <= 600)) | ((hm >= 720) & (hm <= 900)) | ((hm >= 1020) & (hm <= 1200))
    d = d[keep & d.bikes_t.notna() & d.docks_t.notna()].reset_index(drop=True)
    d = base.add_profile(d, h)
    m = lgb.Booster(model_file=str(tb.RES / f"model_FINAL_h{h}_reg.txt"))
    ratio = np.clip(d.ratio_t.to_numpy() + m.predict(d[F]), 0, 1)
    pb = np.round(ratio * d[f"cap_h{h}"].to_numpy())
    parts.append(pd.DataFrame({"t": d.t.dt.tz_localize("Asia/Taipei"), "station_uid": uids[d.s_idx.to_numpy().astype(int)],
                               "horizon_min": h, "bikes_now": d.bikes_t.to_numpy().astype(np.int16),
                               "docks_now": d.docks_t.to_numpy().astype(np.int16), "pred_p50": pb}))
    print(h, len(d), "rows", flush=True)
    del d
out = pd.concat(parts, ignore_index=True)
out.to_parquet(tb.RES / OUTF, index=False)
print("written", len(out))
