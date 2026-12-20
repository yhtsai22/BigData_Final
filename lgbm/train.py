"""Step 3: baselines, LightGBM ablation (M0..M4, leave-one-out), metrics and test predictions.

Split by decision time t (no shuffling):
  train 2026-09-01 .. 2026-11-07   val 2026-11-08 .. 2026-11-14   test 2026-11-15 .. 2026-11-29
A row is kept in a split only if its target time t + h is in the same split.

Tasks per horizon h:
  reg   : occupancy ratio at t+h (model learns ratio(t+h) - ratio(t)); reported as bike counts (MAE / RMSE)
  empty : bikes(t+h) == 0     full : docks(t+h) == 0     (PR-AUC, F1 at the threshold that is best on val)
"""
import argparse
import json
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from sklearn.metrics import average_precision_score, f1_score, precision_recall_curve, roc_auc_score

WORK = Path(__file__).parent / "work"
RES = Path(__file__).parent / "results"
RES.mkdir(exist_ok=True)

VAL_START = pd.Timestamp("2026-11-08")
TEST_START = pd.Timestamp("2026-11-15")
GRID_T0 = pd.Timestamp("2026-08-30 00:00")
WINDOW_LABELS = ["empty_min_next60", "full_min_next60", "empty_min_15_60", "full_min_15_60"]
# columns kept in the test predictions for scenario breakdowns (MRT-adjacent, rush hour, rain, off-day)
SCENARIO_COLS = ["geo_mrt_distance_m", "geo_mrt_stations_500m", "rush_am", "rush_pm", "is_offday", "minute_of_day",
                 "obs_rain_1h", "geo_BikesCapacity"]


def layers(h):
    A = ["ratio_t", "bikes_t", "docks_t", "age_min_t", "d_ratio_5m", "d_ratio_10m", "d_ratio_15m", "d_ratio_30m",
         "d_ratio_45m", "d_ratio_60m", "roll60_mean", "roll60_std", "roll60_min", "roll60_max", "zero_bikes_60m",
         "zero_docks_60m", "ratio_1d", "ratio_7d", f"ratio_1d_tgt_h{h}", f"ratio_7d_tgt_h{h}"]
    B = ["tod_sin", "tod_cos", "minute_of_day", "dow", "is_weekend", "is_holiday", "is_offday", "rush_am", "rush_pm",
         f"tgt_is_offday_h{h}"]
    C = ["geo_BikesCapacity", "geo_PositionLat", "geo_PositionLon", "geo_mrt_distance_m", "geo_mrt_stations_500m",
         "geo_school_distance_m", "geo_university_distance_m", "geo_high_school_distance_m",
         "geo_junior_high_distance_m", "geo_elementary_distance_m", "geo_in_university"]
    D = ["obs_rain_1h", "obs_rain_3h", "obs_temp", "obs_rh", "obs_wind"] + \
        [f"fc_{c}_h{h}" for c in ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m",
                                  "cloud_cover"]]
    E = ["nbr_ratio_mean", "nbr_d_ratio_15m", "nbr_d_ratio_60m", "nbr_empty_frac", "nbr_full_frac"]
    P = PROFILE_FEATS
    return dict(A=A, B=B, C=C, D=D, E=E, P=P)


# layer P: station profiles from 2026-03-15 .. 08-29 (build_profile.py), before every train / val / test row
PROFILE_FEATS = ["prof_ratio_tgt", "prof_empty_tgt", "prof_full_tgt", "prof_ratio_now", "prof_d_ratio",
                 "prof_n_tgt", "stat_ratio_mean", "stat_ratio_std", "stat_empty_mean", "stat_full_mean"]


def add_profile(df, h):
    pf = np.load(WORK / "profile.npz", allow_pickle=True)
    s = df.s_idx.to_numpy().astype(int)
    mod = df.minute_of_day.to_numpy().astype(int)
    off_now = df.is_offday.to_numpy().astype(int)
    off_tgt = df[f"tgt_is_offday_h{h}"].to_numpy().astype(int)
    slot_now = mod // 15
    slot_tgt = ((mod + h) % 1440) // 15
    df["prof_ratio_tgt"] = pf["prof_ratio"][s, off_tgt, slot_tgt]
    df["prof_empty_tgt"] = pf["prof_empty"][s, off_tgt, slot_tgt]
    df["prof_full_tgt"] = pf["prof_full"][s, off_tgt, slot_tgt]
    df["prof_ratio_now"] = pf["prof_ratio"][s, off_now, slot_now]
    df["prof_d_ratio"] = df.prof_ratio_tgt - df.prof_ratio_now      # typical change from now to the target time
    df["prof_n_tgt"] = pf["prof_n"][s, off_tgt, slot_tgt]
    for c in ["stat_ratio_mean", "stat_ratio_std", "stat_empty_mean", "stat_full_mean"]:
        df[c] = pf[c][s]
    return df


VARIANTS = {
    "M0": "A", "M4": "ABCDE", "M1": "AB", "M2": "ABC", "M3": "ABCD",
    "M4-B": "ACDE", "M4-C": "ABDE", "M4-D": "ABCE",  # leave one layer out of the full model (M4-E is M3)
    "M5": "ABCDEP",  # + station profiles
    "FINAL": "ABCDEP",  # final model: M5 layers, all training rows, classification lr 0.05 (run with --tag _FINAL)
}

PARAMS = dict(learning_rate=0.1, num_leaves=255, min_data_in_leaf=500, feature_fraction=0.8, bagging_fraction=0.8,
              bagging_freq=1, lambda_l2=1.0, max_bin=255, num_threads=16, verbose=-1, seed=0)


def feats(variant, h):
    L = layers(h)
    return [f for k in VARIANTS[variant] if k in L for f in L[k]]


def load(h):
    L = layers(h)
    need = ["s_idx", "t_idx", f"y_ratio_h{h}", f"y_bikes_h{h}", f"y_empty_h{h}", f"y_full_h{h}", f"ok_h{h}",
            f"cap_h{h}"] + WINDOW_LABELS + [f for k, v in L.items() if k != "P" for f in v]
    df = pq.read_table(WORK / "features.parquet", columns=need).to_pandas()
    df["t"] = GRID_T0 + pd.to_timedelta(df.t_idx.to_numpy() * 5, unit="min")  # grid starts 2026-08-30 00:00
    df = df[(df[f"ok_h{h}"] == 1) & df[f"y_ratio_h{h}"].notna()]
    tgt = df.t + pd.Timedelta(minutes=h)
    split = np.where(df.t >= TEST_START, "test", np.where(df.t >= VAL_START, "val", "train"))
    tsplit = np.where(tgt >= TEST_START, "test", np.where(tgt >= VAL_START, "val", "train"))
    df["split"] = split
    df = df[split == tsplit].reset_index(drop=True)
    return add_profile(df, h)


def best_threshold(y, p):
    pr, rc, th = precision_recall_curve(y, p)
    f1 = 2 * pr * rc / np.clip(pr + rc, 1e-12, None)
    i = int(np.nanargmax(f1[:-1]))
    return float(th[i])


def cls_metrics(y, score, thr=None, pred=None):
    out = {"pr_auc": average_precision_score(y, score), "roc_auc": roc_auc_score(y, score)}
    if pred is None:
        pred = score >= thr
    out["f1"] = f1_score(y, pred)
    out["precision"] = float((y[pred] == 1).mean()) if pred.any() else 0.0
    out["recall"] = float(pred[y == 1].mean())
    return out


def reg_metrics(pred_ratio, d, h):
    pb = np.clip(pred_ratio, 0, 1) * d[f"cap_h{h}"].to_numpy()
    yb = d[f"y_bikes_h{h}"].to_numpy()
    e = pb - yb
    return {"mae_bikes": float(np.abs(e).mean()), "rmse_bikes": float(np.sqrt((e ** 2).mean())),
            "mae_ratio": float(np.abs(np.clip(pred_ratio, 0, 1) - d[f"y_ratio_h{h}"].to_numpy()).mean())}


def historical_average(tr, te, h):
    """Mean of the target per station x (offday of target) x 15-min slot of target time, from train only."""
    def keys(d):
        slot = ((d.minute_of_day.to_numpy() + h) % 1440) // 15
        return pd.MultiIndex.from_arrays([d.s_idx.to_numpy(), d[f"tgt_is_offday_h{h}"].to_numpy(), slot])
    g = pd.DataFrame({"r": tr[f"y_ratio_h{h}"].to_numpy(), "e": tr[f"y_empty_h{h}"].to_numpy(),
                      "f": tr[f"y_full_h{h}"].to_numpy()}, index=keys(tr)).groupby(level=[0, 1, 2]).mean()
    m = g.reindex(keys(te))
    fallback = te.ratio_t.to_numpy()  # station / slot never seen in train
    return (np.where(m.r.isna(), fallback, m.r), m.e.fillna(0).to_numpy(), m.f.fillna(0).to_numpy())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizons", default="15,30,60")
    ap.add_argument("--variants", default=",".join(v for v in VARIANTS if v not in ("M5", "FINAL")))
    ap.add_argument("--tag", default="", help="suffix for output files, e.g. _M5")
    ap.add_argument("--tasks", default="reg,empty,full")
    ap.add_argument("--train_rows", type=int, default=3_000_000)
    ap.add_argument("--val_rows", type=int, default=1_000_000)
    ap.add_argument("--rounds", type=int, default=2000)
    ap.add_argument("--cls_lr", type=float, default=0.1, help="learning rate of the empty / full classifiers")
    ap.add_argument("--patience", type=int, default=50, help="early-stopping rounds")
    args = ap.parse_args()
    rows = []
    rng = np.random.default_rng(0)
    for h in map(int, args.horizons.split(",")):
        t0 = time.time()
        df = load(h)
        tr_all, va_all, te = (df[df.split == s] for s in ("train", "val", "test"))
        tr = tr_all if args.train_rows >= len(tr_all) else tr_all.sample(args.train_rows, random_state=0)  # all rows: no copy
        va = va_all.sample(min(args.val_rows, len(va_all)), random_state=0)
        print(f"\n=== h={h}  train {len(tr_all):,} (sampled {len(tr):,})  val {len(va_all):,}  test {len(te):,}"
              f"  load {time.time() - t0:.0f}s")
        pred_out = te[["s_idx", "t", f"y_bikes_h{h}", f"y_ratio_h{h}", f"y_empty_h{h}", f"y_full_h{h}",
                       f"cap_h{h}", "ratio_t", "bikes_t", "docks_t"] + WINDOW_LABELS + SCENARIO_COLS
                      + [f"fc_precipitation_h{h}"]].copy()

        # ---- baselines ----
        ha_r, ha_e, ha_f = historical_average(tr_all, te, h)
        rows.append(dict(h=h, model="persistence", task="reg", **reg_metrics(te.ratio_t.to_numpy(), te, h)))
        rows.append(dict(h=h, model="hist_avg", task="reg", **reg_metrics(ha_r, te, h)))
        for task, ycol, cur, ha in [("empty", f"y_empty_h{h}", "bikes_t", ha_e), ("full", f"y_full_h{h}", "docks_t", ha_f)]:
            y = te[ycol].to_numpy().astype(int)
            c = te[cur].to_numpy()
            rows.append(dict(h=h, model="persistence", task=task, **cls_metrics(y, -c, pred=c == 0)))
            # hist_avg threshold chosen on val, like the models
            _, va_e, va_f = historical_average(tr_all, va_all, h)
            vha = va_e if task == "empty" else va_f
            thr = best_threshold(va_all[ycol].to_numpy().astype(int), vha)
            rows.append(dict(h=h, model="hist_avg", task=task, **cls_metrics(y, ha, thr)))
        pred_out["persistence_ratio"] = te.ratio_t.to_numpy()
        pred_out["hist_avg_ratio"], pred_out["hist_avg_p_empty"], pred_out["hist_avg_p_full"] = ha_r, ha_e, ha_f
        print(pd.DataFrame([r for r in rows if r["h"] == h]).round(4).to_string())

        # ---- LightGBM ----
        for v in args.variants.split(","):
            F = feats(v, h)
            for task in args.tasks.split(","):
                t1 = time.time()
                if task == "reg":
                    y_tr = tr[f"y_ratio_h{h}"] - tr.ratio_t
                    y_va = va[f"y_ratio_h{h}"] - va.ratio_t
                    p = dict(PARAMS, objective="regression_l1", metric="l1")  # L1: L2 stops at round 1 (most deltas are 0)
                else:
                    ycol = f"y_{task}_h{h}"
                    y_tr, y_va = tr[ycol].astype(int), va[ycol].astype(int)
                    p = dict(PARAMS, objective="binary", metric="average_precision", learning_rate=args.cls_lr)
                dtr = lgb.Dataset(tr[F], y_tr, free_raw_data=True)
                dva = lgb.Dataset(va[F], y_va, reference=dtr)
                m = lgb.train(p, dtr, args.rounds, valid_sets=[dva],
                              callbacks=[lgb.early_stopping(args.patience, verbose=False)])
                pt = m.predict(te[F], num_iteration=m.best_iteration)
                if task == "reg":
                    pr = te.ratio_t.to_numpy() + pt
                    met = reg_metrics(pr, te, h)
                    pred_out[f"{v}_ratio"] = np.clip(pr, 0, 1)
                else:
                    pv = m.predict(va_all[F], num_iteration=m.best_iteration)
                    thr = best_threshold(va_all[f"y_{task}_h{h}"].to_numpy().astype(int), pv)
                    met = cls_metrics(te[f"y_{task}_h{h}"].to_numpy().astype(int), pt, thr)
                    met["threshold"] = thr
                    pred_out[f"{v}_p_{task}"] = pt
                rows.append(dict(h=h, model=f"lgbm_{v}", task=task, n_features=len(F), rounds=m.best_iteration,
                                 secs=round(time.time() - t1), **met))
                print(f"h={h} {v:5s} {task:5s} feats={len(F):2d} rounds={m.best_iteration:4d} "
                      f"{time.time() - t1:5.0f}s  " + "  ".join(f"{k}={val:.4f}" for k, val in met.items()), flush=True)
                if v in ("M4", "M5", "FINAL"):
                    m.save_model(str(RES / f"model_{v}_h{h}_{task}.txt"))
                    imp = pd.DataFrame({"feature": F, "gain": m.feature_importance("gain")})
                    imp.to_csv(RES / f"importance_{v}_h{h}_{task}.csv", index=False)
                pd.DataFrame(rows).to_csv(RES / f"metrics{args.tag}.csv", index=False)
        pred_out.to_parquet(RES / f"test_predictions_h{h}{args.tag}.parquet", index=False)
        del df, tr_all, va_all, te, tr, va
    pd.DataFrame(rows).to_csv(RES / f"metrics{args.tag}.csv", index=False)
    print("\ndone")


if __name__ == "__main__":
    main()
