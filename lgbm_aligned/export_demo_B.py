"""Demo data from the aligned model (ST-GNN protocol) for lgbm/demo/index.html.

Writes lgbm/demo/data/<day>.json, fleet_<day>.json, summary.json and extra.json (stations.json and basemap.json are
kept: the station order of the two grids is the same). The previous data are copied to lgbm/demo/data_v1/ first.

Sources: lgbm_expA/work/grid.npz (actual bikes / docks), results/pred15_h<h>.parquet (FINAL every 15 min),
results/fleet_logs_FINAL.json (fleet_sim_B.py), results/metrics_*.csv and results/tables/*.csv (train_B.py, analyze_B.py).
The per-station fleet series are rebuilt by replaying the logged trips, checked step by step against the logged counts.
"""
import base64
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
RES, TAB = HERE / "results", HERE / "results" / "tables"
OUT = HERE.parent / "lgbm" / "demo" / "data"
DAYS = ["2026-11-24", "2026-11-28"]
H = [15, 30, 60]
N_TRUCKS, TRUCK_CAP, START_LOAD, PLEN = 10, 20, 10, 42
POLICIES = ["persistence", "lgbm_h60", "oracle_h60"]

bak = OUT.parent / "data_v1"
if not bak.exists():
    shutil.copytree(OUT, bak)

g = np.load(HERE.parent / "lgbm_expA" / "work" / "grid.npz", allow_pickle=True)
gtime = pd.DatetimeIndex(g["time"])
bikes_g, docks_g, ok_g = g["bikes"], g["docks"], g["ok"]
N = bikes_g.shape[0]
total_g = bikes_g + docks_g
pred = {h: pd.read_parquet(RES / f"pred15_h{h}.parquet").set_index(["t", "s_idx"]) for h in H}
logs = json.loads((RES / "fleet_logs_FINAL.json").read_text(encoding="utf-8"))


def pack(a):
    a = np.where(np.isnan(a), 255, np.clip(np.round(a), 0, 254)).astype(np.uint8)
    return base64.b64encode(a.tobytes()).decode()


def replay(i0, trips):
    off = np.zeros(N, np.float32); load = np.full(N_TRUCKS, START_LOAD, np.float32)
    offs = np.zeros((N, PLEN), np.float32); moved = [0.0] * len(trips); ne, nf = [], []
    for st in range(PLEN):
        i = i0 + st
        for j, t in enumerate(trips):
            if t["arrive"] != st:
                continue
            k, s = t["truck"], t["dst"]
            amt = t["amount"] if t["kind"] == "drop" else -t["amount"]
            if np.isnan(bikes_g[s, i]) or not ok_g[s, i]:
                continue
            simb = np.clip(bikes_g[s, i] + off[s], 0, total_g[s, i])
            if amt > 0:
                q = min(amt, load[k], total_g[s, i] - simb); off[s] += q; load[k] -= q
            else:
                q = min(-amt, simb, TRUCK_CAP - load[k]); off[s] -= q; load[k] += q
            moved[j] = float(q)
        offs[:, st] = off
        live = ok_g[:, i] & ~np.isnan(bikes_g[:, i])
        simb = np.clip(bikes_g[live, i] + off[live], 0, total_g[live, i])
        ne.append(int(np.sum(simb == 0))); nf.append(int(np.sum(simb == total_g[live, i])))
    return offs, moved, ne, nf


for day in DAYS:
    d0 = pd.Timestamp(day)
    dec = pd.date_range(d0 + pd.Timedelta(hours=6), d0 + pd.Timedelta(hours=23, minutes=45), freq="15min")
    act_t = pd.date_range(dec[0], dec[-1] + pd.Timedelta(hours=1), freq="15min")
    gi = gtime.get_indexer(act_t)
    out = {"day": day, "model": "FINAL (aligned)", "times": [t.strftime("%H:%M") for t in dec],
           "actual_times": [t.strftime("%H:%M") for t in act_t], "n": N,
           "bikes": pack(np.where(ok_g[:, gi], bikes_g[:, gi], np.nan).T),
           "docks": pack(np.where(ok_g[:, gi], docks_g[:, gi], np.nan).T)}
    idx = pd.MultiIndex.from_product([dec, np.arange(N)], names=["t", "s_idx"])
    for h in H:
        p = pred[h].reindex(idx)
        cap = p[f"cap_h{h}"].to_numpy()
        out[f"pb{h}"] = pack((p.FINAL_ratio.to_numpy() * cap).reshape(len(dec), N))
        out[f"pe{h}"] = pack(100 * p.FINAL_p_empty.to_numpy().reshape(len(dec), N))
        out[f"pf{h}"] = pack(100 * p.FINAL_p_full.to_numpy().reshape(len(dec), N))
        if h == 60:
            out["em"] = pack(p["empty_min_15_60"].to_numpy().reshape(len(dec), N))
            out["fm"] = pack(p["full_min_15_60"].to_numpy().reshape(len(dec), N))
            out["obs_rain"] = [float(x) if x == x else None for x in
                               p["obs_rain_1h"].groupby(level="t").median().reindex(dec).to_numpy()]
    fl = logs.get(day, {})
    out["fleet"] = {per: {k: v for k, v in pols.items() if k in ["none"] + POLICIES} for per, pols in fl.items()}
    (OUT / f"{day}.json").write_text(json.dumps(out), encoding="utf-8")
    # per-station fleet series
    fo = {}
    for per, pols in fl.items():
        i0 = gtime.get_loc(d0 + pd.Timedelta(per + ":00"))
        sl = slice(i0, i0 + PLEN)
        _, _, e0, f0 = replay(i0, [])
        assert e0 == pols["none"]["empty"] and f0 == pols["none"]["full"], (day, per)
        scene, touched = {"policies": {}}, set()
        for pk in POLICIES:
            trips = pols[pk].get("trips", [])
            offs, moved, ne, nf = replay(i0, trips)
            if ne != pols[pk]["empty"] or nf != pols[pk]["full"]:
                raise SystemExit(f"replay differs from the fleet log: {day} {per} {pk}")
            st_p = sorted({t["dst"] for t in trips}); touched |= set(st_p)
            scene["policies"][pk] = {"moved": [round(m, 1) for m in moved],
                                     "off": {str(s): [round(float(v), 1) for v in offs[s]] for s in st_p}}
        scene["real"] = {str(s): [None if np.isnan(v) or not o else int(v) for v, o in zip(bikes_g[s, sl], ok_g[s, sl])]
                         for s in sorted(touched)}
        scene["total"] = {str(s): [None if np.isnan(v) else int(v) for v in total_g[s, sl]] for s in sorted(touched)}
        fo[per] = scene
    (OUT / f"fleet_{day}.json").write_text(json.dumps(fo), encoding="utf-8")
    print(day, "written", flush=True)

# ---- summary.json (metrics table, dispatch K = 50, fleet) and extra.json
met = pd.concat([pd.read_csv(RES / "metrics_FINAL.csv")] +
                ([pd.read_csv(RES / "metrics_ablation.csv")] if (RES / "metrics_ablation.csv").exists() else []))
met["model"] = met.model.str.replace("lgbm_", "", regex=False)
met = met.drop_duplicates(["h", "model", "task"])
summ = {"model": "FINAL", "rows": []}
for h in sorted(met.h.unique()):
    for m in ["persistence", "hist_avg", "M0", "M4", "M5", "FINAL"]:
        r = met[(met.h == h) & (met.model == m)].set_index("task")
        if not {"reg", "empty", "full"} <= set(r.index):
            continue
        summ["rows"].append(dict(h=int(h), model=m, mae=round(r.loc["reg", "mae_bikes"], 3),
                                 empty_ap=round(r.loc["empty", "pr_auc"], 3), full_ap=round(r.loc["full", "pr_auc"], 3)))
dp = pd.read_csv(TAB / "dispatch_all.csv")
summ["rebalancing_K50"] = dp[dp.K == 50][["task", "policy", "precision", "minutes_covered", "share_of_oracle"]].round(3).to_dict("records")
fs = pd.read_csv(TAB / "fleet_summary_FINAL.csv")
summ["fleet"] = fs[fs.period == "all"][["policy", "scenes", "stockout_min", "reduction_vs_none", "reduction_vs_persistence",
                                         "wins_vs_persistence"]].round(4).to_dict("records")
(OUT / "summary.json").write_text(json.dumps(summ), encoding="utf-8")

fin = met[met.model == "FINAL"]
thr = {f"{r.task}{int(r.h)}": round(float(r.threshold), 4) for r in fin[fin.task != "reg"].itertuples()}
rider = pd.read_csv(TAB / "rider_proactive.csv").round(4)
sc = pd.read_csv(RES / "fleet_scenes_FINAL.csv")
fsa = fs[(fs.period == "all") & fs.policy.isin(["none"] + POLICIES)].copy()
for kind in ["empty", "full"]:
    pv = sc.pivot_table(index=["day", "period"], columns="policy", values=f"{kind}_min")
    fsa[f"wins_{kind}"] = fsa.policy.map(lambda q: int((pv[q] < pv["persistence"]).sum()))
mae = {f"{m}{int(r.h)}": float(r.mae_bikes) for m in ["persistence", "FINAL"]
       for r in met[(met.model == m) & (met.task == "reg")].itertuples()}
setup = pd.read_csv(TAB / "dispatch_setup.csv")
extra = {"model": "FINAL", "threshold": thr, "rider_proactive": rider.to_dict("records"), "mae": mae,
         "dispatch_decisions": int(setup.decisions.iloc[0]),
         "fleet_split": fsa[["policy", "scenes", "empty_min", "full_min", "stockout_min", "wins_vs_persistence", "wins_empty",
                             "wins_full", "bikes_moved", "fleet_km"]].round(1).to_dict("records")}
(OUT / "extra.json").write_text(json.dumps(extra), encoding="utf-8")
print("summary.json, extra.json written")
