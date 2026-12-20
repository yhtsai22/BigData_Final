"""Extra data for the two-view demo page (demo/index.html): writes new files only, changes no result.

  demo/data/extra.json        model thresholds, rider-facing accuracy, fleet results split into empty / full
  demo/data/fleet_<day>.json  per simulated period: for every station a truck visited, the real bikes and the
                              bikes with trucks (per 5-min step), and the bikes each trip really moved

The per-station series are rebuilt from the trips in results/fleet_logs_<model>.json by replaying the arrivals
exactly as fleet_sim.py does. As a check, the number of empty and full stations at every step is recomputed and
compared with the counts fleet_sim.py logged; the script stops if any step differs.

Usage: python export_demo_extra.py --model FINAL
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
RES = ROOT / "results"
OUT = ROOT / "demo" / "data"
N_TRUCKS, TRUCK_CAP, START_LOAD = 10, 20, 10      # as in fleet_sim.py
PLEN = 42                                         # 3.5 h of 5-min steps
POLICIES = ["persistence", "lgbm_h60", "oracle_h60"]

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="FINAL")
args = ap.parse_args()
M = args.model

g = np.load(ROOT / "work" / "grid.npz", allow_pickle=True)
bikes, docks, ok = g["bikes"], g["docks"], g["ok"]
times = pd.DatetimeIndex(g["time"])
N = bikes.shape[0]
total = bikes + docks
logs = json.loads((RES / f"fleet_logs_{M}.json").read_text(encoding="utf-8"))


def replay(i0, trips):
    """Offsets [N, PLEN] after each step's arrivals, the bikes each trip moved, and empty/full counts per step."""
    off = np.zeros(N, np.float32)
    load = np.full(N_TRUCKS, START_LOAD, np.float32)
    offs = np.zeros((N, PLEN), np.float32)
    moved = [0.0] * len(trips)
    n_empty, n_full = [], []
    for st in range(PLEN):
        i = i0 + st
        for j, t in enumerate(trips):
            if t["arrive"] != st:
                continue
            k, s, amt = t["truck"], t["dst"], t["amount"] if t["kind"] == "drop" else -t["amount"]
            if np.isnan(bikes[s, i]) or not ok[s, i]:
                continue
            simb = np.clip(bikes[s, i] + off[s], 0, total[s, i])
            if amt > 0:
                q = min(amt, load[k], total[s, i] - simb)
                off[s] += q; load[k] -= q
            else:
                q = min(-amt, simb, TRUCK_CAP - load[k])
                off[s] -= q; load[k] += q
            moved[j] = float(q)
        offs[:, st] = off
        live = ok[:, i] & ~np.isnan(bikes[:, i])
        simb = np.clip(bikes[live, i] + off[live], 0, total[live, i])
        n_empty.append(int(np.sum(simb == 0)))
        n_full.append(int(np.sum(simb == total[live, i])))
    return offs, moved, n_empty, n_full


for day, periods in logs.items():
    d0 = pd.Timestamp(day)
    out = {}
    for per, pols in periods.items():
        i0 = times.get_loc(d0 + pd.Timedelta(per + ":00"))
        sl = slice(i0, i0 + PLEN)
        # check the "none" policy too: offsets stay zero, counts must match
        _, _, e0, f0 = replay(i0, [])
        assert e0 == pols["none"]["empty"] and f0 == pols["none"]["full"], (day, per, "none")
        scene = {"policies": {}}
        touched = set()
        for p in POLICIES:
            trips = pols[p].get("trips", [])
            offs, moved, ne, nf = replay(i0, trips)
            if ne != pols[p]["empty"] or nf != pols[p]["full"]:
                raise SystemExit(f"replay differs from fleet_sim log: {day} {per} {p}")
            st_p = sorted({t["dst"] for t in trips})
            touched |= set(st_p)
            scene["policies"][p] = {
                "moved": [round(m, 1) for m in moved],
                "off": {str(s): [round(float(v), 1) for v in offs[s]] for s in st_p},
            }
        scene["real"] = {str(s): [None if np.isnan(v) or not o else int(v) for v, o in zip(bikes[s, sl], ok[s, sl])]
                         for s in sorted(touched)}
        scene["total"] = {str(s): [None if np.isnan(v) else int(v) for v in total[s, sl]] for s in sorted(touched)}
        out[per] = scene
        print(day, per, "ok:", len(touched), "stations visited")
    (OUT / f"fleet_{day}.json").write_text(json.dumps(out), encoding="utf-8")

# ---- extra summary
met = pd.read_csv(RES / f"metrics_{M}.csv")
met = met[met.model == f"lgbm_{M}"]
thr = {f"{r.task}{int(r.h)}": float(r.threshold) for r in met[met.task != "reg"].itertuples()}
# rider view: stations that still have bikes (free docks) at t. How often do they run out by t + h, and how well
# does the model warn, at the threshold chosen on val? An app showing only the current count never warns here.
rows = []
for h in [15, 30, 60]:
    d = pd.read_parquet(RES / f"test_predictions_h{h}_{M}.parquet",
                        columns=["bikes_t", "docks_t", f"y_empty_h{h}", f"y_full_h{h}", f"{M}_p_empty", f"{M}_p_full"])
    for task, cur in [("empty", "bikes_t"), ("full", "docks_t")]:
        s = d[(d[cur] > 0) & d[f"y_{task}_h{h}"].notna()]
        y = s[f"y_{task}_h{h}"].astype(bool).to_numpy()
        w = s[f"{M}_p_{task}"].to_numpy() >= thr[f"{task}{h}"]
        rows.append(dict(h=h, task=task, thr=round(thr[f"{task}{h}"], 4), rows=len(s), event_rate=y.mean(), events=int(y.sum()),
                         warned=int(w.sum()), precision=(y & w).sum() / w.sum(), recall=(y & w).sum() / y.sum()))
rider = pd.DataFrame(rows).round(4)
rider.to_csv(RES / "tables" / f"rider_proactive_{M}.csv", index=False)
print(rider.to_string(index=False))
fs = pd.read_csv(RES / "tables" / f"fleet_summary_{M}.csv")
fs = fs[(fs.period == "all") & fs.policy.isin(["none", "persistence", "lgbm_h60", "oracle_h60"])].copy()
# scenes won against persistence, counting empty and full minutes separately
sc = pd.read_csv(RES / f"fleet_scenes_{M}.csv")
for kind in ["empty", "full"]:
    p = sc.pivot_table(index=["day", "period"], columns="policy", values=f"{kind}_min")
    fs[f"wins_{kind}"] = fs.policy.map(lambda q: int((p[q] < p["persistence"]).sum()))
# bike MAE at full precision (summary.json rounds to 3 decimals, which can flip the 2nd decimal)
base = pd.read_csv(RES / "metrics.csv")
mae = {f"{tag}{int(r.h)}": float(r.mae_bikes) for tag, df in [("persistence", base[base.model == "persistence"]),
                                                              (M, met)] for r in df[df.task == "reg"].itertuples()}
extra = {
    "model": M,
    "mae": mae,
    "threshold": {k: round(v, 4) for k, v in thr.items()},
    "rider_proactive": rider.to_dict("records"),
    "fleet_split": fs[["policy", "scenes", "empty_min", "full_min", "stockout_min", "wins_vs_persistence",
                       "wins_empty", "wins_full", "bikes_moved", "fleet_km"]].round(1).to_dict("records"),
}
(OUT / "extra.json").write_text(json.dumps(extra), encoding="utf-8")
print("extra.json written")
