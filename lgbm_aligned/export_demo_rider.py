"""Demo data for lgbm/demo/index.html: the rider view uses the aligned LightGBM (results/pred15_h<h>.parquet), the
dispatch-center view embeds the team's rebalancing replay with LightGBM (rebalancing_lgbm/work/YouBike-compare-LightGBM.html).

Writes lgbm/demo/data/days/<day>.json.gz for every test day (Nov 1-29, 00:00-23:45 where forecasts exist), summary.json
and extra.json (the dispatch page is built by rebalancing_lgbm/build_demo3.py). stations.json and
basemap.json are kept (same station order). The previous data folder is copied to lgbm/demo/data_v1/ once.
"""
import base64
import gzip
import json
import os
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
PROJ = HERE.parent
RES, TAB = HERE / "results", HERE / "results" / "tables"
DEMO = PROJ / "lgbm" / "demo"
OUT = DEMO / "data"
TEAM = PROJ.parent / "repos" / "youbike_rebalancing" / "results"
RL = PROJ / "rebalancing_lgbm" / "work_recv"  # forecasts from received records only (run_recv.sh)
H = [15, 30, 60]

if not (DEMO / "data_v1").exists():
    shutil.copytree(OUT, DEMO / "data_v1")
g = np.load(PROJ / "lgbm_expA" / "work" / "grid.npz", allow_pickle=True)
gtime = pd.DatetimeIndex(g["time"])
bikes_g, docks_g, ok_g = g["bikes"], g["docks"], g["ok"]
N = bikes_g.shape[0]
pred = {h: pd.read_parquet(RES / f"pred15_h{h}.parquet").set_index(["t", "s_idx"]) for h in H}
# the whole test period: every day the forecasts cover, 15-min steps up to the last forecast time
T_END = min(pred[h].index.get_level_values("t").max() for h in H)
DAYS = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-11-01", T_END.normalize())]
(OUT / "days").mkdir(exist_ok=True)
# ST-GNN forecasts (the team's prediction file: t, station_uid, horizon_min, pred_p50 [, p_empty, p_full]), every 10 min,
# so on this page's 15-min slider they exist at :00 and :30. Without the file the ST-GNN arrays are a labelled
# placeholder (a copy of LightGBM) that the page flags in red.
GNN = os.environ.get("GNN_PREDS", "")
uid2s = {u: i for i, u in enumerate(g["station_uid"])}
gnn = None
if GNN and Path(GNN).exists():
    gnn = pd.read_parquet(GNN)
    gnn["t"] = pd.DatetimeIndex(gnn.t).tz_convert("Asia/Taipei").tz_localize(None) if pd.DatetimeIndex(gnn.t).tz is not None else pd.DatetimeIndex(gnn.t)
    gnn["s_idx"] = gnn.station_uid.astype(str).map(uid2s)
    gnn = gnn[gnn.s_idx.notna() & gnn.horizon_min.isin(H)]
    gnn["s_idx"] = gnn.s_idx.astype(int)
GNN_SOURCE = Path(GNN).name if gnn is not None else "placeholder"


def pack(a):
    a = np.where(np.isnan(a), 255, np.clip(np.round(a), 0, 254)).astype(np.uint8)
    return base64.b64encode(a.tobytes()).decode()


for day in DAYS:
    d0 = pd.Timestamp(day)
    dec = pd.date_range(d0, min(d0 + pd.Timedelta(hours=23, minutes=45), T_END), freq="15min")
    act_t = pd.date_range(dec[0], dec[-1] + pd.Timedelta(hours=1), freq="15min")
    gi = gtime.get_indexer(act_t)
    have = (gi >= 0)[None, :] & ok_g[:, gi]  # an actual time past the grid's end is missing, not the last column
    out = {"day": day, "model": "FINAL (aligned)", "times": [t.strftime("%H:%M") for t in dec],
           "actual_times": [t.strftime("%H:%M") for t in act_t], "n": N,
           "bikes": pack(np.where(have, bikes_g[:, gi], np.nan).T),
           "docks": pack(np.where(have, docks_g[:, gi], np.nan).T), "fleet": None}
    idx = pd.MultiIndex.from_product([dec, np.arange(N)], names=["t", "s_idx"])
    for h in H:
        p = pred[h].reindex(idx)
        out[f"pb{h}"] = pack((p.FINAL_ratio.to_numpy() * p[f"cap_h{h}"].to_numpy()).reshape(len(dec), N))
        out[f"pe{h}"] = pack(100 * p.FINAL_p_empty.to_numpy().reshape(len(dec), N))
        out[f"pf{h}"] = pack(100 * p.FINAL_p_full.to_numpy().reshape(len(dec), N))
        if h == 60:
            out["em"] = pack(p["empty_min_15_60"].to_numpy().reshape(len(dec), N))
            out["fm"] = pack(p["full_min_15_60"].to_numpy().reshape(len(dec), N))
            out["obs_rain"] = [float(x) if x == x else None for x in
                               p["obs_rain_1h"].groupby(level="t").median().reindex(dec).to_numpy()]
        if gnn is not None:  # without the file the page copies the LightGBM arrays as the flagged placeholder
            q = gnn[gnn.horizon_min == h].set_index(["t", "s_idx"]).reindex(idx)
            out[f"gpb{h}"] = pack(q.pred_p50.to_numpy(float).reshape(len(dec), N))
            for k, c in [("gpe", "p_empty"), ("gpf", "p_full")]:
                out[f"{k}{h}"] = pack(100 * q[c].to_numpy(float).reshape(len(dec), N)) if c in q else pack(np.full((len(dec), N), np.nan))
    out["gnn_placeholder"] = gnn is None
    (OUT / "days" / f"{day}.json.gz").write_bytes(gzip.compress(json.dumps(out).encode("utf-8"), 9))
    print(day, "written", flush=True)

met = pd.concat([pd.read_csv(RES / "metrics_FINAL.csv")] +
                ([pd.read_csv(RES / "metrics_ablation.csv")] if (RES / "metrics_ablation.csv").exists() else []))
met["model"] = met.model.str.replace("lgbm_", "", regex=False)
met = met.drop_duplicates(["h", "model", "task"])
summ = {"model": "FINAL", "rows": []}
for h in sorted(met.h.unique()):
    for m in ["persistence", "hist_avg", "M0", "M5", "FINAL"]:
        r = met[(met.h == h) & (met.model == m)].set_index("task")
        if {"reg", "empty", "full"} <= set(r.index):
            summ["rows"].append(dict(h=int(h), model=m, mae=round(r.loc["reg", "mae_bikes"], 3),
                                     empty_ap=round(r.loc["empty", "pr_auc"], 3), full_ap=round(r.loc["full", "pr_auc"], 3)))
(OUT / "summary.json").write_text(json.dumps(summ), encoding="utf-8")

fin = met[met.model == "FINAL"]
thr = {f"{r.task}{int(r.h)}": round(float(r.threshold), 4) for r in fin[fin.task != "reg"].itertuples()}
mae = {f"{m}{int(r.h)}": float(r.mae_bikes) for m in ["persistence", "FINAL"] for r in met[(met.model == m) & (met.task == "reg")].itertuples()}
# rebalancing: the team's main table (ST-GNN) and our LightGBM run in the same simulator and windows
team = pd.read_csv(TEAM / "main.csv").set_index("policy")
lw = pd.read_csv(RL / "lgbm_windows.csv")
paired = pd.read_csv(TEAM / "paired.csv").set_index("window")
cur = team.loc["current", "total"]
rebal = [dict(policy=p, label=lab, total=int(team.loc[p, "total"]), cut=float(1 - team.loc[p, "total"] / cur),
              wins=int(team.loc[p, "wins"]) if p not in ("current", "history") else None)
         for p, lab in [("history", "No trucks"), ("current", "Persistence"), ("S60", "ST-GNN +60"), ("E60", "ST-GNN ensemble +60")]]
x = lw[lw.policy == "L60"].set_index("window")
rebal.append(dict(policy="L60", label="LightGBM +60", total=int(x.total.sum()), cut=float(1 - x.total.sum() / cur),
                  wins=int((x.total < paired.loc[x.index, "current"]).sum())))
extra = {"model": "FINAL", "threshold": thr, "rider_proactive": pd.read_csv(TAB / "rider_proactive.csv").round(4).to_dict("records"),
         "mae": mae, "rebal": rebal, "days": DAYS, "rebal_windows": int(len(x)), "gnn_source": GNN_SOURCE}
(OUT / "extra.json").write_text(json.dumps(extra), encoding="utf-8")
print("summary.json, extra.json written (dispatch/index.html: rebalancing_lgbm/build_demo3.py)")
