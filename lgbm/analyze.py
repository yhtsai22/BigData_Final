"""Step 4: tables and figures from results/ (run after train.py and the M5 run).

  results/summary.md              all tables, in Markdown
  results/tables/*.csv            the same tables as CSV
  results/figures/*.png           figures for the slides (English)

Sections: main results, feature ablation M0..M4 (+M5), leave-one-out, feature importance by layer,
scenario breakdowns, rebalancing evaluation (top-K dispatch lists).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

RES = Path(__file__).parent / "results"
TAB = RES / "tables"
FIG = RES / "figures"
TAB.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
H = [15, 30, 60]
VARS = ["M0", "M1", "M2", "M3", "M4"]
LAYER_NAME = {"A": "History", "B": "Calendar", "C": "Geo & MRT", "D": "Weather", "E": "Neighbors",
              "P": "Station profile"}
STEP_LAYER = {"M1": "B", "M2": "C", "M3": "D", "M4": "E", "M5": "P"}

# palette (dataviz reference palette, light mode)
INK, INK2, GRID = "#191919", "#666666", "#e5e5e5"
GRAY, GRAY_LIGHT = "#9c9c9c", "#c9c9c9"
BLUE_RAMP = {"M0": "#9dc8f7", "M1": "#6aabf1", "M2": "#338ced", "M3": "#2370cd", "M4": "#1757ac", "M5": "#0e3d7e"}
SERIES = {"persistence": GRAY, "hist_avg": GRAY_LIGHT, "M0": "#257de0", "M4": "#f47230", "M5": "#00b894", "FINAL": "#00b894",
          "oracle": INK}
LABEL = {"persistence": "Persistence", "hist_avg": "Historical avg", "M0": "LightGBM M0 (history)",
         "M4": "LightGBM M4 (full)", "M5": "LightGBM M5 (+profile)", "FINAL": "LightGBM final (M5, all data)", "oracle": "Oracle (perfect foresight)"}

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRAY_LIGHT,
                     "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.titlesize": 11,
                     "axes.titlecolor": INK, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
                     "legend.frameon": False, "figure.dpi": 150})

md = ["# LightGBM results\n", "Test period 2026-11-15 .. 11-29 (2.4 M station x time rows per horizon). "
      "Bike MAE / RMSE in bikes; PR-AUC for empty (0 bikes) and full (0 docks) at t + h.\n"]


def table(df, name, title, note=None, floatfmt=4):
    df.to_csv(TAB / f"{name}.csv", index=False)
    md.append(f"\n## {title}\n")
    if note:
        md.append(note + "\n")
    md.append(df.round(floatfmt).to_markdown(index=False) + "\n")


# ---------------------------------------------------------------- metrics
met = pd.read_csv(RES / "metrics.csv")
for tag in ["M5", "FINAL"]:
    if (RES / f"metrics_{tag}.csv").exists():
        mt = pd.read_csv(RES / f"metrics_{tag}.csv")
        met = pd.concat([met, mt[mt.model == f"lgbm_{tag}"]], ignore_index=True)
if (RES / "metrics_linear.csv").exists():
    met = pd.concat([met, pd.read_csv(RES / "metrics_linear.csv")], ignore_index=True)
met["model"] = met.model.str.replace("lgbm_", "", regex=False)
has_m5 = (met.model == "M5").any()
has_final = (met.model == "FINAL").any()
BEST = "FINAL" if has_final else ("M5" if has_m5 else "M4")


def pivot_main(m):
    reg = m[m.task == "reg"].set_index(["h", "model"])[["mae_bikes", "rmse_bikes"]]
    emp = m[m.task == "empty"].set_index(["h", "model"])[["pr_auc", "f1"]].add_prefix("empty_")
    ful = m[m.task == "full"].set_index(["h", "model"])[["pr_auc", "f1"]].add_prefix("full_")
    return reg.join(emp).join(ful).reset_index()


main = pivot_main(met)
order = ["persistence", "hist_avg"] + (["linear"] if (met.model == "linear").any() else []) + VARS + (["M5"] if has_m5 else []) + (["FINAL"] if has_final else [])
main_core = main[main.model.isin(order)].copy()
main_core["model"] = pd.Categorical(main_core.model, order)
main_core = main_core.sort_values(["h", "model"])
table(main_core, "main_results", "1. Main results (baselines vs LightGBM)")

# improvement of the best LightGBM over persistence
best = BEST
rows = []
for h in H:
    p = main.set_index(["h", "model"]).loc[(h, "persistence")]
    b = main.set_index(["h", "model"]).loc[(h, best)]
    rows.append(dict(h=h, model=best, mae_change_pct=100 * (b.mae_bikes / p.mae_bikes - 1),
                     rmse_change_pct=100 * (b.rmse_bikes / p.rmse_bikes - 1),
                     empty_pr_auc_gain=b.empty_pr_auc - p.empty_pr_auc, full_pr_auc_gain=b.full_pr_auc - p.full_pr_auc))
table(pd.DataFrame(rows), "vs_persistence", f"2. {best} vs persistence",
      "Negative MAE / RMSE change = fewer bikes of error. PR-AUC gain in absolute points.", 3)

# ---------------------------------------------------------------- ablation (adjacent steps)
abl = []
steps = VARS + (["M5"] if has_m5 else [])
mi = main.set_index(["h", "model"])
for h in H:
    for prev, cur in zip(steps[:-1], steps[1:]):
        a, b = mi.loc[(h, prev)], mi.loc[(h, cur)]
        abl.append(dict(h=h, step=f"{cur} vs {prev}", added=LAYER_NAME[STEP_LAYER[cur]],
                        mae_change=b.mae_bikes - a.mae_bikes, rmse_change=b.rmse_bikes - a.rmse_bikes,
                        empty_pr_auc_gain=b.empty_pr_auc - a.empty_pr_auc, full_pr_auc_gain=b.full_pr_auc - a.full_pr_auc))
abl = pd.DataFrame(abl)
table(abl, "ablation_steps", "3. Feature ablation: adding one layer at a time",
      "Each row compares a variant with the one before it (same LightGBM settings, split and metrics). "
      "Gains depend on the order layers are added.")

# ---------------------------------------------------------------- leave-one-out
loo = []
for h in H:
    full = mi.loc[(h, "M4")]
    for v, lay in [("M4-B", "B"), ("M4-C", "C"), ("M4-D", "D"), ("M3", "E")]:
        if (h, v) not in mi.index:
            continue
        x = mi.loc[(h, v)]
        loo.append(dict(h=h, removed=LAYER_NAME[lay], variant=v,
                        mae_increase=x.mae_bikes - full.mae_bikes, rmse_increase=x.rmse_bikes - full.rmse_bikes,
                        empty_pr_auc_loss=full.empty_pr_auc - x.empty_pr_auc,
                        full_pr_auc_loss=full.full_pr_auc - x.full_pr_auc))
loo = pd.DataFrame(loo)
table(loo, "leave_one_out", "4. Leave-one-out: removing one layer from the full model M4",
      "Positive = the full model is better, i.e. the removed layer carried information no other layer replaced. "
      "M4 without E is M3.")

# ---------------------------------------------------------------- importance by layer
def layer_of(f):
    if f.startswith("prof_") or f.startswith("stat_"):
        return "P"
    if f.startswith("geo_"):
        return "C"
    if f.startswith(("obs_", "fc_")):
        return "D"
    if f.startswith("nbr_"):
        return "E"
    if f in {"tod_sin", "tod_cos", "minute_of_day", "dow", "is_weekend", "is_holiday", "is_offday", "rush_am",
             "rush_pm"} or f.startswith("tgt_is_offday"):
        return "B"
    return "A"


imp_rows = []
top_rows = []
for model in (["FINAL"] if has_final else []) + (["M5"] if has_m5 else []) + ["M4"]:
    for h in H:
        for task in ["reg", "empty", "full"]:
            for f in [RES / f"importance_{model}_h{h}_{task}.csv", RES / f"importance_h{h}_{task}.csv"]:
                if f.exists() and (model == "M4") == (f.name.startswith("importance_h") or "_M4_" in f.name):
                    d = pd.read_csv(f)
                    d["layer"] = d.feature.map(layer_of)
                    share = d.groupby("layer").gain.sum() / d.gain.sum()
                    for lay, s in share.items():
                        imp_rows.append(dict(model=model, h=h, task=task, layer=LAYER_NAME[lay], gain_share=s))
                    top = d.sort_values("gain", ascending=False).head(10)
                    for r, (_, x) in enumerate(top.iterrows(), 1):
                        top_rows.append(dict(model=model, h=h, task=task, rank=r, feature=x.feature,
                                             layer=LAYER_NAME[x.layer], gain_share=x.gain / d.gain.sum()))
                    break
imp = pd.DataFrame(imp_rows)
if len(imp):
    imp_w = imp.pivot_table(index=["model", "h", "task"], columns="layer", values="gain_share").reset_index()
    table(imp_w, "importance_by_layer", "5. Feature importance (share of total gain) by layer", floatfmt=3)
    table(pd.DataFrame(top_rows).query("h == 60"), "top_features_h60", "5b. Top 10 features at h = 60", floatfmt=3)

# ---------------------------------------------------------------- predictions
def load_pred(h):
    p = pd.read_parquet(RES / f"test_predictions_h{h}.parquet")
    for tag in ["M5", "FINAL"]:
        f5 = RES / f"test_predictions_h{h}_{tag}.parquet"
        if f5.exists():
            q = pd.read_parquet(f5, columns=["s_idx", "t", f"{tag}_ratio", f"{tag}_p_empty", f"{tag}_p_full"])
            p = p.merge(q, on=["s_idx", "t"], how="left")
    return p


SCEN = {
    "MRT within 500 m": lambda d: d.geo_mrt_stations_500m >= 1,
    "No MRT within 500 m": lambda d: d.geo_mrt_stations_500m == 0,
    "Rush hour (workday 7-10, 17-20)": lambda d: (d.rush_am == 1) | (d.rush_pm == 1),
    "Off-peak": lambda d: (d.rush_am == 0) & (d.rush_pm == 0),
    "Raining (rain in last hour)": lambda d: d.obs_rain_1h > 0,
    "Dry": lambda d: d.obs_rain_1h == 0,
    "Workday": lambda d: d.is_offday == 0,
    "Weekend / holiday": lambda d: d.is_offday == 1,
}


def mae(d, col, h):
    pb = np.clip(d[col], 0, 1) * d[f"cap_h{h}"]
    return float(np.abs(pb - d[f"y_bikes_h{h}"]).mean())


def prauc(d, score, task, h):
    y = d[f"y_{task}_h{h}"].astype(int)
    return float(average_precision_score(y, score)) if 0 < y.sum() < len(y) else np.nan


scen_rows, layer_rows = [], []
preds = {}
for h in H:
    d = load_pred(h)
    preds[h] = d
    models = ["persistence", "hist_avg"] + VARS + [m for m in ["M5", "FINAL"] if f"{m}_ratio" in d]
    for name, f in SCEN.items():
        s = d[f(d)]
        row = dict(h=h, scenario=name, rows=len(s), empty_rate=s[f"y_empty_h{h}"].mean())
        for m in models:
            rc = f"{m}_ratio"
            row[f"mae_{m}"] = mae(s, rc, h)
            if m == "persistence":
                es = -s.bikes_t
            elif m == "hist_avg":
                es = s.hist_avg_p_empty
            else:
                es = s[f"{m}_p_empty"]
            row[f"emptyAP_{m}"] = prauc(s, es, "empty", h)
            if m in ("persistence", "M0", "M4", "M5", "FINAL"):
                yy = s[f"y_empty_h{h}"].astype(int)
                row[f"emptyROC_{m}"] = float(roc_auc_score(yy, es)) if 0 < yy.sum() < len(yy) else np.nan
        scen_rows.append(row)
        for cur in VARS[1:] + (["M5"] if "M5_ratio" in d else []):  # ablation steps only (FINAL is not a step)
            prev = steps[steps.index(cur) - 1]
            layer_rows.append(dict(h=h, scenario=name, layer=LAYER_NAME[STEP_LAYER[cur]],
                                   mae_change=row[f"mae_{cur}"] - row[f"mae_{prev}"],
                                   empty_pr_auc_gain=row[f"emptyAP_{cur}"] - row[f"emptyAP_{prev}"]))
scen = pd.DataFrame(scen_rows)
table(scen[scen.h == 60], "scenarios_h60", "6. Scenario breakdown at h = 60",
      "mae_* = bike MAE, emptyAP_* = PR-AUC for empty, emptyROC_* = ROC-AUC for empty. PR-AUC rises with the share "
      "of empty rows, so compare scenarios with ROC-AUC and MAE. The test period has 3 days with rain "
      "(11-15, 11-24, 11-26), so the raining rows are few.")
scen.to_csv(TAB / "scenarios_all.csv", index=False)
lay = pd.DataFrame(layer_rows)
table(lay[lay.h == 60].pivot_table(index="scenario", columns="layer", values="empty_pr_auc_gain").reset_index(),
      "layer_gain_by_scenario_h60", "7. Where each layer pays off (h = 60): PR-AUC gain for empty when the layer is added",
      floatfmt=4)
lay.to_csv(TAB / "layer_gain_by_scenario_all.csv", index=False)

# ---------------------------------------------------------------- rebalancing evaluation
# Every 30 min from 06:00 to 23:30 a crew can serve K stations (separate lists for "add bikes" and "remove bikes").
# A truck needs 15 min to arrive, so what counts is the time a station is empty (or full) during (t+15, t+60].
# Each policy ranks stations by its score; the oracle ranks by the true stockout minutes (upper bound).
KS = [10, 20, 30, 50, 100, 200]


def rebalance(d, task, proactive):
    d = d[(d.t.dt.minute % 30 == 0) & (d.t.dt.hour >= 6)].copy()
    truth = d[f"{task}_min_15_60"]
    cur = d.bikes_t if task == "empty" else d.docks_t
    if proactive:  # only stations that are not empty / full yet at t: the case forecasting is for
        d, truth, cur = d[cur > 0], truth[cur > 0], cur[cur > 0]
    scores = {"persistence": -cur - 1e-3 * (d.ratio_t if task == "empty" else -d.ratio_t),
              "hist_avg": d[f"hist_avg_p_{task}"], "M0": d[f"M0_p_{task}"], "M4": d[f"M4_p_{task}"],
              "oracle": truth.astype(float)}
    for tag in ["M5", "FINAL"]:
        if f"{tag}_p_{task}" in d:
            scores[tag] = d[f"{tag}_p_{task}"]
    total_min = truth.sum()
    n_events = (truth > 0).sum()
    n_dec = d.t.nunique()
    out = []
    for name, sc in scores.items():
        rk = sc.groupby(d.t).rank(method="first", ascending=False)
        for K in KS:
            sel = rk <= K
            out.append(dict(task=task, proactive=proactive, policy=name, K=K,
                            precision=float((truth[sel] > 0).sum() / (K * n_dec)),
                            recall=float((truth[sel] > 0).sum() / n_events),
                            minutes_covered=float(truth[sel].sum() / total_min)))
    o = pd.DataFrame(out)
    orc = o[o.policy == "oracle"].set_index("K").minutes_covered
    o["share_of_oracle"] = o.minutes_covered / o.K.map(orc)
    return o, dict(decisions=n_dec, stations_per_decision=len(d) / n_dec, events=int(n_events),
                   stockout_minutes=float(total_min))


reb_all, reb_info = [], []
d60 = preds[60]
for task in ["empty", "full"]:
    for pro in [False, True]:
        o, info = rebalance(d60, task, pro)
        reb_all.append(o)
        reb_info.append(dict(task=task, proactive=pro, **info))
reb = pd.concat(reb_all, ignore_index=True)
table(pd.DataFrame(reb_info), "rebalancing_setup", "8. Rebalancing evaluation: setup",
      "Decision every 30 min, 06:00-23:30, test period. Scores: P(empty / full at t + 60) from each model; "
      "persistence ranks by the current number of bikes (docks). Truth: minutes empty (full) during (t+15, t+60]. "
      "proactive = only stations not yet empty (full) at t.", 1)
for task in ["empty", "full"]:
    for pro in [True, False]:
        sub = reb[(reb.task == task) & (reb.proactive == pro) & reb.K.isin([20, 50, 100])]
        w = sub.pivot_table(index="policy", columns="K", values=["precision", "minutes_covered", "share_of_oracle"])
        w.columns = [f"{a}@{b}" for a, b in w.columns]
        table(w.reset_index(), f"rebalancing_{task}_{'proactive' if pro else 'all'}",
              f"8{'a' if task == 'empty' else 'b'}. Rebalancing, {task} stations, "
              f"{'proactive (not yet ' + task + ' at t)' if pro else 'all stations'}", floatfmt=3)
reb.to_csv(TAB / "rebalancing_all.csv", index=False)

# ---------------------------------------------------------------- figures
def end_label(ax, x, y, text, color):
    ax.annotate(text, (x, y), xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=INK)
    ax.plot([x], [y], "o", color=color, ms=5, zorder=5)


# F1: main metrics by horizon
fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
show = ["persistence", "hist_avg", "M0", "M4"] + ([BEST] if BEST != "M4" else [])
for ax, (col, title, lab) in zip(axes, [("mae_bikes", "Bike count error (MAE)", "bikes"),
                                       ("empty_pr_auc", "Empty-station detection (PR-AUC)", "PR-AUC"),
                                       ("full_pr_auc", "Full-station detection (PR-AUC)", "PR-AUC")]):
    for m in show:
        if m == "hist_avg" and col == "mae_bikes":
            continue  # off the scale (about 4 bikes); listed in the table
        y = [mi.loc[(h, m), col] for h in H]
        ax.plot(H, y, color=SERIES[m], lw=2, ls="--" if m in ("persistence", "hist_avg") else "-",
                label=LABEL[m])
        ax.plot(H, y, "o", color=SERIES[m], ms=4)
    ax.set_xticks(H, [f"+{h} min" for h in H])
    ax.set_title(title, loc="left")
    ax.set_ylabel(lab)
hd, lb = axes[1].get_legend_handles_labels()  # panel 1 has every series (hist avg is off the MAE scale)
fig.legend(hd, lb, loc="lower center", ncol=len(lb), fontsize=9, frameon=False)
fig.suptitle("Test period Nov 15-29, 2026 · 1,800 Taipei stations", x=0.01, ha="left", color=INK2, fontsize=9)
fig.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(FIG / "f1_main_metrics.png")
plt.close(fig)

# F2: ablation bars per horizon (empty PR-AUC and MAE)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.8))
for ax, (col, title) in zip(axes, [("empty_pr_auc", "Empty-station PR-AUC (higher is better)"),
                                   ("mae_bikes", "Bike MAE (lower is better)")]):
    w = 0.8 / len(steps)
    for i, v in enumerate(steps):
        y = [mi.loc[(h, v), col] for h in H]
        ax.bar(np.arange(3) + (i - (len(steps) - 1) / 2) * w, y, w * 0.9, color=BLUE_RAMP[v],
               label=f"{v}" + ("" if v == "M0" else f" +{LAYER_NAME[STEP_LAYER[v]]}"))
    base = [mi.loc[(h, "persistence"), col] for h in H]
    for j, b in enumerate(base):
        ax.hlines(b, j - 0.45, j + 0.45, color=GRAY, ls="--", lw=1.5, label="Persistence" if j == 0 else None)
    lo = min(min(mi.loc[(h, v), col] for v in steps for h in H), min(base))
    hi = max(max(mi.loc[(h, v), col] for v in steps for h in H), max(base))
    ax.set_ylim(lo - 0.15 * (hi - lo), hi + 0.1 * (hi - lo))
    ax.set_xticks(range(3), [f"+{h} min" for h in H])
    ax.set_title(title, loc="left")
axes[0].legend(fontsize=8, ncol=2, loc="upper right")
fig.suptitle("Ablation: one feature layer added at a time (y-axis zoomed)", x=0.01, ha="left", color=INK2, fontsize=9)
fig.tight_layout()
fig.savefig(FIG / "f2_ablation.png")
plt.close(fig)

# F3: leave-one-out
if len(loo):
    fig, ax = plt.subplots(figsize=(7, 3.6))
    layers_ = list(dict.fromkeys(loo.removed))
    w = 0.25
    for j, h in enumerate(H):
        y = [loo[(loo.h == h) & (loo.removed == L)].empty_pr_auc_loss.squeeze() for L in layers_]
        ax.barh(np.arange(len(layers_)) + (j - 1) * w, y, w * 0.9, color=["#9dc8f7", "#338ced", "#1757ac"][j],
                label=f"+{h} min")
    ax.axvline(0, color=GRAY, lw=1)
    ax.set_yticks(range(len(layers_)), [f"without {L}" for L in layers_])
    ax.invert_yaxis()
    ax.set_xlabel("Drop in empty-station PR-AUC vs full model M4")
    ax.set_title("Leave-one-out: which layer is irreplaceable?", loc="left")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "f3_leave_one_out.png")
    plt.close(fig)

# F4: importance by layer (M4 or M5, h = 60)
if len(imp):
    mdl = BEST
    sub = imp[(imp.model == mdl) & (imp.h == 60)]
    tasks = ["reg", "empty", "full"]
    lays = [LAYER_NAME[k] for k in "ABCDEP" if LAYER_NAME[k] in set(sub.layer)]
    cols = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2"]
    fig, ax = plt.subplots(figsize=(8, 2.8))
    left = np.zeros(3)
    for L, c in zip(lays, cols):
        v = np.array([sub[(sub.task == t) & (sub.layer == L)].gain_share.sum() for t in tasks])
        ax.barh(range(3), v, left=left, color=c, edgecolor="white", linewidth=2, label=L)
        for i, (x0, x) in enumerate(zip(left, v)):
            if x > 0.06:
                ax.text(x0 + x / 2, i, f"{x:.0%}", ha="center", va="center", fontsize=8, color="white")
        left += v
    ax.set_yticks(range(3), ["Bike count", "Empty", "Full"])
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.set_title(f"Share of LightGBM gain by feature layer ({mdl}, +60 min)", loc="left")
    ax.legend(ncol=len(lays), fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "f4_importance_layers.png")
    plt.close(fig)

# F5: rebalancing coverage curves (proactive)
fig, axes = plt.subplots(1, 2, figsize=(12, 3.9), sharey=True)
pols = ["oracle"] + ([BEST] if BEST != "M4" else []) + ["M4", "M0", "hist_avg", "persistence"]
for ax, task in zip(axes, ["empty", "full"]):
    sub = reb[(reb.task == task) & reb.proactive]
    for p in pols:
        s = sub[sub.policy == p].sort_values("K")
        ax.plot(s.K, s.minutes_covered, color=SERIES[p], lw=2, ls=":" if p == "oracle" else
                ("--" if p in ("persistence", "hist_avg") else "-"), label=LABEL[p])
        ax.plot(s.K, s.minutes_covered, "o", color=SERIES[p], ms=3.5)
    ax.set_xscale("log")
    ax.set_xticks(KS, [str(k) for k in KS])
    ax.minorticks_off()
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
    ax.set_xlabel("K = stations a crew can serve per 30-min round")
    ax.set_title(f"{'Empty' if task == 'empty' else 'Full'} stations: share of stockout minutes caught in time",
                 loc="left")
axes[0].set_ylabel("stockout minutes covered")
axes[0].legend(fontsize=8, loc="upper left")
fig.suptitle("Rebalancing simulation, stations not yet empty/full at decision time · truck arrives in 15 min, "
             "window to +60 min", x=0.01, ha="left", color=INK2, fontsize=9)
fig.tight_layout()
fig.savefig(FIG / "f5_rebalancing.png")
plt.close(fig)

# F6: MAE improvement over persistence by scenario (h = 60)
s60 = scen[scen.h == 60].copy()
mdl = BEST
s60["gain"] = 1 - s60[f"mae_{mdl}"] / s60.mae_persistence
fig, ax = plt.subplots(figsize=(7.5, 3.8))
ax.barh(range(len(s60)), s60.gain, color="#257de0", height=0.6)
for i, (g, n) in enumerate(zip(s60.gain, s60.rows)):
    ax.text(g, i, f"  {g:.1%}  (n={n / 1e3:.0f}k)", va="center", fontsize=8, color=INK2)
ax.set_yticks(range(len(s60)), s60.scenario)
ax.invert_yaxis()
ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1))
ax.set_xlim(0, s60.gain.max() * 1.45)
ax.set_title(f"Bike MAE reduction vs persistence by scenario ({mdl}, +60 min)", loc="left")
ax.grid(axis="y", visible=False)
fig.tight_layout()
fig.savefig(FIG / "f6_scenarios.png")
plt.close(fig)

# ---------------------------------------------------------------- fleet simulation (fleet_sim.py)
fm = next((m for m in ["FINAL", "M5", "M4"] if (TAB / f"fleet_summary_{m}.csv").exists()), "M4")
ff = TAB / f"fleet_summary_{fm}.csv"
if ff.exists():
    fs = pd.read_csv(ff)
    table(fs[fs.period == "all"].drop(columns="period"), "fleet_all",
          f"9. Fleet simulation driven by each forecast ({fm})",
          "10 trucks x 20 bikes, decisions every 15 min, Greedy by bikes moved per minute, trips up to 30 min, "
          f"150 km per scene. {int(fs[fs.period == 'all'].scenes.iloc[0])} scenes: 15 test days x (07:00-10:30, 12:00-15:30, 17:00-20:30), "
          "less the scenes with a data gap (all of 11-19, 11-25 07:00 and 12:00). Stockout = "
          "station-minutes empty or full. Oracle = the real future at that horizon.", 4)
    table(fs[fs.period != "all"].pivot_table(index="policy", columns="period", values="reduction_vs_none").reset_index(),
          "fleet_by_period", "9b. Fleet simulation: reduction vs no trucks, by period", floatfmt=4)
    a = fs[fs.period == "all"].set_index("policy")
    pols = [p for p in ["persistence", "lgbm_h15", "lgbm_h30", "lgbm_h60", "oracle_h15", "oracle_h30", "oracle_h60"] if p in a.index]
    fig, ax = plt.subplots(figsize=(8, 3.4))
    cols = [GRAY if p == "persistence" else ("#257de0" if p.startswith("lgbm") else "#9dc8f7") for p in pols]
    v = [a.loc[p, "reduction_vs_none"] for p in pols]
    ax.bar(range(len(pols)), v, color=cols, width=0.6)
    for i, x in enumerate(v):
        ax.text(i, x, f"{x:.2%}", ha="center", va="bottom", fontsize=8, color=INK)
    ax.set_xticks(range(len(pols)), [{"persistence": "Persistence"}.get(p, p.replace("lgbm_h", "LightGBM +").replace("oracle_h", "Oracle +")) for p in pols], fontsize=8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=1))
    ax.set_ylabel("fewer stockout minutes\nthan with no trucks")
    ax.set_title(f"Fleet of 10 trucks: what each forecast adds ({fm}, {int(a.scenes.iloc[0])} scenes)", loc="left")
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "f7_fleet.png")
    plt.close(fig)

(RES / "summary.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
