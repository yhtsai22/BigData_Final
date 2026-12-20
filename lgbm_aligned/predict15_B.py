"""Forecasts of the aligned FINAL models every 15 min over the test month, for the downstream uses that decide every
15 min (dispatch lists, fleet simulation, demo page). Scores in the slides come from train_B.py (every 10 min, the
ST-GNN protocol); this file only re-applies the same saved models at the 15-min decision times.

Input : work/features_nov15.parquet (build_features_B.py 2026-11-01 2026-11-30 nov15 3), results/model_FINAL_h*_*.txt
Output: results/pred15_h<h>.parquet  (s_idx, t, targets, cap, ratio / bikes / docks at t, window labels, scenario
        columns, FINAL_ratio, FINAL_p_empty, FINAL_p_full, persistence and historical-average scores)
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
for h in (15, 30, 60, 120):
    L = base.layers(h)
    feat_cols = [f for k, v in L.items() if k != "P" for f in v]
    cols = list(dict.fromkeys(["s_idx", "t_idx", f"y_ratio_h{h}", f"y_bikes_h{h}", f"y_empty_h{h}", f"y_full_h{h}",
                               f"cap_h{h}", f"ok_h{h}"] + feat_cols + tb.EXTRA))
    d = pq.read_table(tb.WORK / "features_nov15.parquet", columns=cols).to_pandas()
    d["t"] = tb.tcol(d.t_idx)
    d = d[(d.t >= tb.TEST_START) & (d[f"ok_h{h}"] == 1) & d[f"y_ratio_h{h}"].notna()].reset_index(drop=True)
    d = base.add_profile(d, h)
    F = base.feats("FINAL", h)
    out = d[list(dict.fromkeys(["s_idx", "t", f"y_bikes_h{h}", f"y_ratio_h{h}", f"y_empty_h{h}", f"y_full_h{h}",
                                f"cap_h{h}", "ratio_t", "bikes_t", "docks_t"] + tb.EXTRA
                               + [f"fc_precipitation_h{h}"]))].copy()
    for task in ("reg", "empty", "full"):
        m = lgb.Booster(model_file=str(tb.RES / f"model_FINAL_h{h}_{task}.txt"))
        p = m.predict(d[F])
        if task == "reg":
            out["FINAL_ratio"] = np.clip(d.ratio_t.to_numpy() + p, 0, 1)
        else:
            out[f"FINAL_p_{task}"] = p
    hcols = ["s_idx", "t_idx", "minute_of_day", f"tgt_is_offday_h{h}", "ratio_t",
             f"y_ratio_h{h}", f"y_empty_h{h}", f"y_full_h{h}"]
    tr_full, _ = tb.load(tb.TRAIN_FILES, h, "train", hcols)
    out["hist_avg_ratio"], out["hist_avg_p_empty"], out["hist_avg_p_full"] = base.historical_average(tr_full, d, h)
    out["persistence_ratio"] = d.ratio_t.to_numpy()
    out.to_parquet(tb.RES / f"pred15_h{h}.parquet", index=False)
    print(h, len(out), "rows", flush=True)
    del d, out, tr_full
