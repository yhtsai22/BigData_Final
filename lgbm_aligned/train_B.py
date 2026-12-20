"""Aligned evaluation: LightGBM scored exactly like the team's ST-GNN (github.com/chester71206/youbike-gnn).

Split (as the ST-GNN):
  train       2026-06-01 .. 09-30, a decision every 15 min (features_jun_jul, features_aug_sep)
  validation  2026-10-01 .. 10-31, every 15 min (features_oct): early stopping and F1 thresholds only
  test        2026-11-01 02:00 .. 11-29 21:50, every 10 min (features_nov)
A train / validation row is kept only if its target time t + h is in the same split.
Test rows follow the ST-GNN rules (gnn/train4.py): station in service at t and t + h, the record used at t is at most
30 min old, the record used for the target at most 15 min old. Persistence on these rows reproduces the ST-GNN
report (1.289 / 1.952 / 2.871 / 4.113 bikes at 15 / 30 / 60 / 120 min).
Layer P (station profile) comes from 2026-03-15 .. 05-31 (lgbm_expA/work/profile.npz), before every row.
Empty = bikes(t + h) == 0, full = free docks(t + h) == 0, as in both projects.

Metrics per horizon: bike MAE (and MAE of the prediction rounded to whole bikes, the ST-GNN reports integers),
RMSE; empty / full PR-AUC and ROC-AUC on all test rows, F1 at the validation-best threshold and at 0.5.

Usage: python train_B.py --tag FINAL --variants FINAL --horizons 15,30,60,120 --train_rows 6000000 --cls_lr 0.05
       python train_B.py --tag ablation --variants M0,M1,M2,M3,M4,M4-B,M4-C,M4-D,M5 --train_rows 2000000
"""
import argparse
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "lgbm"))
import train as base  # noqa: E402  (lgbm/train.py: layers, VARIANTS, PARAMS, add_profile, best_threshold)

base.VARIANTS["FINAL"] = "ABCDEP"
base.WORK = HERE.parent / "lgbm_expA" / "work"          # add_profile reads base.WORK / profile.npz (03-15 .. 05-31)
WORK, RES = HERE / "work", HERE / "results"
RES.mkdir(exist_ok=True)
GRID_T0 = pd.Timestamp("2026-05-17 00:00")
TRAIN_START, VAL_START, TEST_START = pd.Timestamp("2026-06-01"), pd.Timestamp("2026-10-01"), pd.Timestamp("2026-11-01")
TEST_FIRST, TEST_LAST = pd.Timestamp("2026-11-01 02:00"), pd.Timestamp("2026-11-29 21:50")
TRAIN_FILES, VAL_FILES, TEST_FILES = ["jun_jul", "aug_sep"], ["oct"], ["nov"]
EXTRA = base.WINDOW_LABELS + base.SCENARIO_COLS


def tcol(t_idx):
    return GRID_T0 + pd.to_timedelta(np.asarray(t_idx) * 5, unit="min")


def rows_of(tag, h, split):
    """Row numbers of one feature file that belong to the split (reads only the columns needed to decide)."""
    tb = pq.read_table(WORK / f"features_{tag}.parquet",
                       columns=["t_idx", "age_min_t", f"ok_h{h}", f"y_ratio_h{h}", f"age_h{h}"]).to_pandas()
    t = tcol(tb.t_idx)
    tt = t + pd.Timedelta(minutes=h)
    keep = (tb[f"ok_h{h}"] == 1).to_numpy() & tb[f"y_ratio_h{h}"].notna().to_numpy()
    if split == "train":
        keep &= np.asarray((t >= TRAIN_START) & (tt < VAL_START))
    elif split == "val":
        keep &= np.asarray((t >= VAL_START) & (tt < TEST_START))
    else:
        keep &= np.asarray((t >= TEST_FIRST) & (t <= TEST_LAST))
        keep &= (tb.age_min_t <= 30).to_numpy() & (tb[f"age_h{h}"] <= 15).to_numpy()
    return np.nonzero(keep)[0]


def load(tags, h, split, cols, n=None, seed=0):
    """Rows of the split from the files, optionally a random sample of n rows spread over the files."""
    parts_idx = [rows_of(tg, h, split) for tg in tags]
    tot = sum(len(r) for r in parts_idx)
    out = []
    rng = np.random.RandomState(seed)
    for tg, r in zip(tags, parts_idx):
        if n is not None and n < tot:
            k = int(round(n * len(r) / tot))
            r = np.sort(rng.choice(r, k, replace=False))
        d = pq.read_table(WORK / f"features_{tg}.parquet", columns=cols).take(pa.array(r)).to_pandas()
        d["t"] = tcol(d.t_idx)
        out.append(d)
    return pd.concat(out, ignore_index=True), tot


def reg_metrics(pb, d, h):
    y = d[f"y_bikes_h{h}"].to_numpy()
    e = pb - y
    return {"mae_bikes": float(np.abs(e).mean()), "mae_bikes_round": float(np.abs(np.round(pb) - y).mean()),
            "rmse_bikes": float(np.sqrt((e ** 2).mean()))}


def cls_metrics(y, score, thr=None, pred=None):
    out = {"pr_auc": float(average_precision_score(y, score)), "roc_auc": float(roc_auc_score(y, score))}
    if pred is None:
        pred = score >= thr
        out["f1_at_0.5"] = float(f1_score(y, score >= 0.5))
    out["f1"] = float(f1_score(y, pred))
    out["precision"] = float((y[pred] == 1).mean()) if pred.any() else 0.0
    out["recall"] = float(pred[y == 1].mean())
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--variants", default="FINAL")
    ap.add_argument("--horizons", default="15,30,60,120")
    ap.add_argument("--train_rows", type=int, default=2_000_000)
    ap.add_argument("--val_rows", type=int, default=1_000_000)
    ap.add_argument("--rounds", type=int, default=2000)
    ap.add_argument("--cls_lr", type=float, default=0.1)
    ap.add_argument("--patience", type=int, default=50)
    ap.add_argument("--baselines", action="store_true", help="persistence and historical average")
    ap.add_argument("--append", action="store_true", help="keep the rows already in metrics_<tag>.csv (resume)")
    args = ap.parse_args()
    rows = []
    mf = RES / f"metrics_{args.tag}.csv"
    if args.append and mf.exists():
        old = pd.read_csv(mf)
        old = old[~old.h.isin([int(x) for x in args.horizons.split(",")])]
        rows = old.to_dict("records")
    for h in map(int, args.horizons.split(",")):
        t0 = time.time()
        L = base.layers(h)
        feat_cols = [f for k, v in L.items() if k != "P" for f in v]
        cols = list(dict.fromkeys(["s_idx", "t_idx", f"y_ratio_h{h}", f"y_bikes_h{h}", f"y_empty_h{h}", f"y_full_h{h}",
                                   f"cap_h{h}"] + feat_cols + EXTRA))
        tr, n_tr = load(TRAIN_FILES, h, "train", cols, n=args.train_rows)
        va_all, _ = load(VAL_FILES, h, "val", cols)
        te, _ = load(TEST_FILES, h, "test", cols)
        tr, va_all, te = (base.add_profile(d, h) for d in (tr, va_all, te))
        va = va_all.sample(min(args.val_rows, len(va_all)), random_state=0)
        print(f"\n=== {args.tag} h={h}  train pool {n_tr:,} (sampled {len(tr):,})  val {len(va_all):,}  test {len(te):,}"
              f"  load {time.time() - t0:.0f}s", flush=True)
        keep_cols = ["s_idx", "t", f"y_bikes_h{h}", f"y_ratio_h{h}", f"y_empty_h{h}", f"y_full_h{h}", f"cap_h{h}",
                     "ratio_t", "bikes_t", "docks_t"] + EXTRA + [f"fc_precipitation_h{h}"]
        pred_out = te[list(dict.fromkeys(keep_cols))].copy()
        if args.baselines:
            rows.append(dict(h=h, model="persistence", task="reg", **reg_metrics(te.bikes_t.to_numpy(), te, h)))
            hcols = ["s_idx", "t_idx", "minute_of_day", f"tgt_is_offday_h{h}", "ratio_t",
                     f"y_ratio_h{h}", f"y_empty_h{h}", f"y_full_h{h}"]
            tr_full, _ = load(TRAIN_FILES, h, "train", hcols)
            ha_r, ha_e, ha_f = base.historical_average(tr_full, te, h)
            _, va_e, va_f = base.historical_average(tr_full, va_all, h)
            del tr_full
            rows.append(dict(h=h, model="hist_avg", task="reg",
                             **reg_metrics(np.clip(ha_r, 0, 1) * te[f"cap_h{h}"].to_numpy(), te, h)))
            for task, cur, ha, vha in [("empty", "bikes_t", ha_e, va_e), ("full", "docks_t", ha_f, va_f)]:
                y = te[f"y_{task}_h{h}"].to_numpy().astype(int)
                c = te[cur].to_numpy()
                rows.append(dict(h=h, model="persistence", task=task, **cls_metrics(y, -c, pred=c == 0)))
                thr = base.best_threshold(va_all[f"y_{task}_h{h}"].to_numpy().astype(int), vha)
                rows.append(dict(h=h, model="hist_avg", task=task, **cls_metrics(y, ha, thr)))
            pred_out["hist_avg_ratio"], pred_out["hist_avg_p_empty"], pred_out["hist_avg_p_full"] = ha_r, ha_e, ha_f
            print(pd.DataFrame([r for r in rows if r["h"] == h]).round(4).to_string(), flush=True)
        for v in args.variants.split(","):
            F = base.feats(v, h)
            for task in ("reg", "empty", "full"):
                t1 = time.time()
                if task == "reg":
                    y_tr, y_va = tr[f"y_ratio_h{h}"] - tr.ratio_t, va[f"y_ratio_h{h}"] - va.ratio_t
                    p = dict(base.PARAMS, objective="regression_l1", metric="l1")
                else:
                    y_tr, y_va = tr[f"y_{task}_h{h}"].astype(int), va[f"y_{task}_h{h}"].astype(int)
                    p = dict(base.PARAMS, objective="binary", metric="average_precision", learning_rate=args.cls_lr)
                dtr = lgb.Dataset(tr[F], y_tr, free_raw_data=True)
                dva = lgb.Dataset(va[F], y_va, reference=dtr)
                m = lgb.train(p, dtr, args.rounds, valid_sets=[dva],
                              callbacks=[lgb.early_stopping(args.patience, verbose=False)])
                pt = m.predict(te[F], num_iteration=m.best_iteration)
                if task == "reg":
                    r = np.clip(te.ratio_t.to_numpy() + pt, 0, 1)
                    met = reg_metrics(r * te[f"cap_h{h}"].to_numpy(), te, h)
                    pred_out[f"{v}_ratio"] = r
                else:
                    pv = m.predict(va_all[F], num_iteration=m.best_iteration)
                    thr = base.best_threshold(va_all[f"y_{task}_h{h}"].to_numpy().astype(int), pv)
                    met = cls_metrics(te[f"y_{task}_h{h}"].to_numpy().astype(int), pt, thr)
                    met["threshold"] = thr
                    pred_out[f"{v}_p_{task}"] = pt
                rows.append(dict(h=h, model=f"lgbm_{v}", task=task, n_features=len(F), train_rows=len(tr),
                                 rounds=m.best_iteration, secs=round(time.time() - t1), **met))
                print(f"h={h} {v:5s} {task:5s} feats={len(F):2d} rounds={m.best_iteration:4d} {time.time() - t1:5.0f}s  "
                      + "  ".join(f"{k}={x:.4f}" for k, x in met.items()), flush=True)
                pd.DataFrame({"feature": F, "gain": m.feature_importance("gain")}).to_csv(
                    RES / f"importance_{args.tag}_{v}_h{h}_{task}.csv", index=False)
                if v == "FINAL":
                    m.save_model(str(RES / f"model_FINAL_h{h}_{task}.txt"))
                pd.DataFrame(rows).to_csv(RES / f"metrics_{args.tag}.csv", index=False)
        pred_out.to_parquet(RES / f"test_predictions_h{h}_{args.tag}.parquet", index=False)
        del tr, va, va_all, te, pred_out
    print("\ndone", flush=True)


if __name__ == "__main__":
    main()
