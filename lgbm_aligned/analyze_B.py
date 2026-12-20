"""Tables for the slides from the aligned runs (ST-GNN protocol). Writes results/tables/*.csv and results/summary.md.

  main      persistence, historical average, M0 (history only) and FINAL at 15 / 30 / 60 / 120 min
  ablation  gain of each layer when added (M0 -> M1 -> ... -> M5), and loss when one layer is removed from M4
  importance  share of LightGBM split gain by layer, FINAL
  scenarios FINAL vs persistence at +60 min: near MRT, rush hour, rain, off-day (MAE, empty ROC-AUC)
  dispatch  Top-K lists every 30 min 06:00-23:30 over Nov 1-29 (from pred15_h60, same rules as lgbm/analyze.py)
  rider     stations that still have bikes (docks) at t: how often they run out by t + h, and how well FINAL warns
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

RES = Path(__file__).parent / "results"
TAB = RES / "tables"
TAB.mkdir(exist_ok=True)
md = ["# Aligned evaluation (ST-GNN protocol): test Nov 1 02:00 – Nov 29 21:50, every 10 min", ""]


def table(df, name, title, note=None, fmt=4):
    df.to_csv(TAB / f"{name}.csv", index=False)
    md.extend([f"## {title}", ""] + ([note, ""] if note else []) + [df.round(fmt).to_markdown(index=False), ""])


fin = pd.read_csv(RES / "metrics_FINAL.csv")
abl = pd.read_csv(RES / "metrics_ablation.csv") if (RES / "metrics_ablation.csv").exists() else None
met = pd.concat([fin] + ([abl[abl.model != "persistence"]] if abl is not None else []), ignore_index=True)
met["model"] = met.model.str.replace("lgbm_", "", regex=False)

# ---- main
rows = []
for h in sorted(met.h.unique()):
    for m in ["persistence", "hist_avg", "M0", "M5", "FINAL"]:
        r = met[(met.h == h) & (met.model == m)].set_index("task")
        if "reg" not in r.index:
            continue
        rows.append(dict(h=h, model=m, mae=r.loc["reg", "mae_bikes"], mae_round=r.loc["reg", "mae_bikes_round"],
                         empty_pr_auc=r.loc["empty", "pr_auc"] if "empty" in r.index else np.nan,
                         full_pr_auc=r.loc["full", "pr_auc"] if "full" in r.index else np.nan,
                         empty_roc=r.loc["empty", "roc_auc"] if "empty" in r.index else np.nan))
main = pd.DataFrame(rows)
p = main[main.model == "persistence"].set_index("h").mae
main["mae_vs_persistence"] = main.mae / main.h.map(p) - 1
table(main, "main", "Main results", "MAE in bikes; mae_round = prediction rounded to whole bikes (the ST-GNN outputs integers).")

# ---- ablation
if abl is not None:
    a = abl.copy()
    a["model"] = a.model.str.replace("lgbm_", "", regex=False)
    steps = [("M0", "M1", "Calendar"), ("M1", "M2", "Geo & MRT"), ("M2", "M3", "Weather"), ("M3", "M4", "Neighbors"),
             ("M4", "M5", "Station profile")]
    loo = [("M4-B", "Calendar"), ("M4-C", "Geo & MRT"), ("M4-D", "Weather"), ("M3", "Neighbors")]
    g = lambda m, h, task, col: a[(a.model == m) & (a.h == h) & (a.task == task)][col].iloc[0]
    need = {"M0", "M1", "M2", "M3", "M4", "M5", "M4-B", "M4-C", "M4-D"}
    hs = [h for h in sorted(a.h.unique()) if need <= set(a[(a.h == h)].groupby("model").task.nunique().loc[lambda x: x == 3].index)]
    rows = []
    for h in hs:
        for prev, cur, name in steps:
            rows.append(dict(h=h, layer=name, mae_reduction=g(prev, h, "reg", "mae_bikes") - g(cur, h, "reg", "mae_bikes"),
                             empty_pr_auc_gain=g(cur, h, "empty", "pr_auc") - g(prev, h, "empty", "pr_auc"),
                             full_pr_auc_gain=g(cur, h, "full", "pr_auc") - g(prev, h, "full", "pr_auc")))
    table(pd.DataFrame(rows), "ablation_steps", "Layer added (M0 → M5)", "mae_reduction > 0 and gains > 0 mean the layer helps.")
    rows = []
    for h in hs:
        for m, name in loo:
            rows.append(dict(h=h, layer_removed=name,
                             mae_increase=g(m, h, "reg", "mae_bikes") - g("M4", h, "reg", "mae_bikes"),
                             empty_pr_auc_lost=g("M4", h, "empty", "pr_auc") - g(m, h, "empty", "pr_auc"),
                             full_pr_auc_lost=g("M4", h, "full", "pr_auc") - g(m, h, "full", "pr_auc")))
    table(pd.DataFrame(rows), "leave_one_out", "One layer removed from M4 (A-E)")

# ---- importance by layer (FINAL)
import sys
sys.path.insert(0, str(Path(__file__).parent.parent / "lgbm"))
import train as base  # noqa: E402
rows = []
for h in sorted(fin.h.unique()):
    L = base.layers(h)
    lay = {f: k for k, v in L.items() for f in v}
    for task in ("reg", "empty", "full"):
        f = RES / f"importance_FINAL_FINAL_h{h}_{task}.csv"
        if not f.exists():
            continue
        imp = pd.read_csv(f)
        imp["layer"] = imp.feature.map(lay)
        s = imp.groupby("layer").gain.sum() / imp.gain.sum()
        rows.append(dict(h=h, task=task, **s.to_dict()))
table(pd.DataFrame(rows), "importance_by_layer", "Share of split gain by layer (FINAL)",
      "A history, B calendar, C geo & MRT, D weather, E neighbors, P station profile.", 3)

# ---- scenarios at +60 (FINAL, every 10 min)
h = 60
d = pd.read_parquet(RES / f"test_predictions_h{h}_FINAL.parquet")
pb = d.FINAL_ratio * d[f"cap_h{h}"]
d["e_fin"] = (pb - d[f"y_bikes_h{h}"]).abs()
d["e_per"] = (d.bikes_t - d[f"y_bikes_h{h}"]).abs()
hr = d.minute_of_day // 60
rush = (d.is_offday == 0) & (((hr >= 7) & (hr < 10)) | ((hr >= 17) & (hr < 20)))
scen = {"all": np.ones(len(d), bool), "MRT within 500 m": (d.geo_mrt_distance_m <= 500).to_numpy(),
        "no MRT within 500 m": (d.geo_mrt_distance_m > 500).to_numpy(), "rush hour 7-10 & 17-20": rush.to_numpy(),
        "off-peak": (~rush).to_numpy(), "raining (last hour)": (d.obs_rain_1h > 0).to_numpy(),
        "dry": (d.obs_rain_1h.fillna(0) == 0).to_numpy(), "workday": (d.is_offday == 0).to_numpy(),
        "off-day": (d.is_offday == 1).to_numpy()}
rows = []
for name, m in scen.items():
    y = d[f"y_empty_h{h}"].to_numpy()[m].astype(int)
    rows.append(dict(scenario=name, rows=int(m.sum()), empty_rate=y.mean(), mae_final=d.e_fin[m].mean(),
                     mae_persistence=d.e_per[m].mean(),
                     empty_roc_final=roc_auc_score(y, d.FINAL_p_empty.to_numpy()[m]) if 0 < y.sum() < len(y) else np.nan))
sc = pd.DataFrame(rows)
sc["mae_vs_persistence"] = sc.mae_final / sc.mae_persistence - 1
table(sc, "scenarios_h60", "Scenarios at +60 min (FINAL)")

# ---- rider: stations that still have bikes / docks at t
rows = []
for h in sorted(fin.h.unique()):
    d = pd.read_parquet(RES / f"test_predictions_h{h}_FINAL.parquet",
                        columns=["bikes_t", "docks_t", f"y_empty_h{h}", f"y_full_h{h}", "FINAL_p_empty", "FINAL_p_full"])
    for task, cur in [("empty", "bikes_t"), ("full", "docks_t")]:
        thr = fin[(fin.h == h) & (fin.model == "lgbm_FINAL") & (fin.task == task)].threshold.iloc[0]
        s = d[d[cur] > 0]
        y = s[f"y_{task}_h{h}"].astype(bool).to_numpy()
        w = s[f"FINAL_p_{task}"].to_numpy() >= thr
        rows.append(dict(h=h, task=task, thr=thr, rows=len(s), event_rate=y.mean(), warned=int(w.sum()),
                         precision=(y & w).sum() / max(w.sum(), 1), recall=(y & w).sum() / max(y.sum(), 1)))
table(pd.DataFrame(rows), "rider_proactive", "Rider view: stations not yet empty (full) at t")

# ---- dispatch lists (every 30 min 06:00-23:30, from the 15-min forecasts)
KS = [10, 20, 30, 50, 100, 200]
f = RES / "pred15_h60.parquet"
if f.exists():
    d = pd.read_parquet(f)
    d = d[(d.t.dt.minute % 30 == 0) & (d.t.dt.hour >= 6)]
    rows, info = [], []
    for task in ("empty", "full"):
        truth = d[f"{task}_min_15_60"]
        cur = d.bikes_t if task == "empty" else d.docks_t
        k = cur > 0
        dd, tr, cc = d[k], truth[k], cur[k]
        scores = {"persistence": -cc - 1e-3 * (dd.ratio_t if task == "empty" else -dd.ratio_t),
                  "hist_avg": dd[f"hist_avg_p_{task}"], "FINAL": dd[f"FINAL_p_{task}"], "oracle": tr.astype(float)}
        tot, n_ev, n_dec = tr.sum(), (tr > 0).sum(), dd.t.nunique()
        info.append(dict(task=task, decisions=n_dec, stations_per_decision=len(dd) / n_dec, events=int(n_ev),
                         stockout_minutes=float(tot)))
        for name, sc_ in scores.items():
            rk = sc_.groupby(dd.t).rank(method="first", ascending=False)
            for K in KS:
                sel = rk <= K
                rows.append(dict(task=task, policy=name, K=K, precision=(tr[sel] > 0).sum() / (K * n_dec),
                                 minutes_covered=tr[sel].sum() / tot))
    r = pd.DataFrame(rows)
    orc = r[r.policy == "oracle"].set_index(["task", "K"]).minutes_covered
    r["share_of_oracle"] = r.minutes_covered / [orc[(t, k)] for t, k in zip(r.task, r.K)]
    table(pd.DataFrame(info), "dispatch_setup", "Dispatch lists: setup (proactive: stations not yet empty / full)")
    table(r[r.K.isin([20, 50, 100])], "dispatch", "Dispatch lists", None, 3)
    r.to_csv(TAB / "dispatch_all.csv", index=False)

f = RES / "tables" / "fleet_summary_FINAL.csv"
if f.exists():
    fs = pd.read_csv(f)
    md.extend(["## Fleet simulation (all scenes)", "", fs[fs.period == "all"].round(4).to_markdown(index=False), ""])
(RES / "summary.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
