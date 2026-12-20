"""Experiment A: does a longer training period help? Same model and settings as lgbm/ M5 (66 features, 2M sampled
train rows, 1M val rows, lr 0.1, early stop 50), only the training period and the profile source change.

  R    train 09-01..11-07, profile lgbm/work/profile.npz (03-15..08-29)  -> should reproduce lgbm M5
  A0   train 09-01..11-07, profile work/profile.npz (03-15..05-31)       -> cost of the shorter profile period
  A    train 06-01..11-07, profile 03-15..05-31, 2M rows                 -> + more varied training days
  A+   as A, but sampled at R's rate (rows per week), about 2x the rows  -> + more training rows

val 11-08..11-14 and test 11-15..11-29 are the same rows as lgbm/. Writes results/metrics_<tag>.csv only; lgbm/ is not
touched. Baselines other than persistence are skipped (persistence is the check that the test rows match).
"""
import argparse
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "lgbm"))
import train as base  # noqa: E402  (lgbm/train.py: layers, PARAMS, metrics, add_profile)

WORK = HERE / "work"
RES = HERE / "results"
GRID_T0 = pd.Timestamp("2026-05-17 00:00")
FILES = {"jun_aug": WORK / "features_jun_aug.parquet", "sep_nov": WORK / "features_sep_nov.parquet"}
R_TRAIN_ROWS = 11_639_599  # train rows of lgbm/ at h=15 (rate for A+ = 2M / this)


def split_rows(path, h, train_start):
    """Row numbers of the train / val / test rows of one feature file, in file order (same rules as lgbm/train.py).
    Reads only 3 columns, so the full table is never copied in pandas (the first version ran out of memory)."""
    tb = pq.read_table(path, columns=["t_idx", f"ok_h{h}", f"y_ratio_h{h}"])
    t = np.datetime64(GRID_T0) + tb["t_idx"].to_numpy().astype("timedelta64[m]") * 5
    ok = tb[f"ok_h{h}"].to_numpy(zero_copy_only=False)
    y = tb[f"y_ratio_h{h}"].to_numpy(zero_copy_only=False)
    del tb
    code = lambda x: np.where(x >= np.datetime64(base.TEST_START), 2, np.where(x >= np.datetime64(base.VAL_START), 1, 0))
    sp, tsp = code(t), code(t + np.timedelta64(h, "m"))
    keep = (ok == 1) & ~np.isnan(y) & (sp == tsp) & ~((sp == 0) & (t < np.datetime64(pd.Timestamp(train_start))))
    rows = np.nonzero(keep)[0]
    s = sp[rows]
    return rows[s == 0], rows[s == 1], rows[s == 2]


def take(path, cols, idx):
    import pyarrow as pa
    df = pq.read_table(path, columns=cols).take(pa.array(idx)).to_pandas()
    df["t"] = GRID_T0 + pd.to_timedelta(df.t_idx.to_numpy() * 5, unit="min")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", required=True)
    ap.add_argument("--train_start", default="2026-09-01")
    ap.add_argument("--profile", default=str(WORK))
    ap.add_argument("--files", default="sep_nov")
    ap.add_argument("--train_rows", type=int, default=2_000_000, help="0 = sample at the rate of R (2M / 11.64M)")
    ap.add_argument("--horizons", default="15,30,60")
    args = ap.parse_args()
    base.WORK = Path(args.profile)  # add_profile reads base.WORK / profile.npz
    print("profile:", base.WORK / "profile.npz", " train from", args.train_start, " files", args.files, flush=True)
    rows = []
    for h in map(int, args.horizons.split(",")):
        t0 = time.time()
        L = base.layers(h)
        cols = ["s_idx", "t_idx", f"y_ratio_h{h}", f"y_bikes_h{h}", f"y_empty_h{h}", f"y_full_h{h}", f"ok_h{h}",
                f"cap_h{h}"] + [f for k, v in L.items() if k != "P" for f in v]
        paths = [FILES[k] for k in args.files.split(",")]
        splits = [split_rows(p, h, args.train_start) for p in paths]
        n_tr = [len(s[0]) for s in splits]
        K = args.train_rows or int(round(sum(n_tr) * 2_000_000 / R_TRAIN_ROWS))
        tr_parts, va_parts, te_parts = [], [], []
        for p, (r_tr, r_va, r_te), n in zip(paths, splits, n_tr):
            k = min(K, n) if len(paths) == 1 else int(round(K * n / sum(n_tr)))
            pick = np.random.RandomState(0).choice(n, k, replace=False)  # = pandas .sample(k, random_state=0)
            idx = np.concatenate([r_tr[pick], r_va, r_te])
            d = take(p, cols, idx)
            tr_parts.append(d.iloc[:k])
            va_parts.append(d.iloc[k:k + len(r_va)])
            te_parts.append(d.iloc[k + len(r_va):])
            del d
        tr, va_all, te = (base.add_profile(pd.concat(x).reset_index(drop=True), h)
                          for x in (tr_parts, va_parts, te_parts))
        del tr_parts, va_parts, te_parts
        va = va_all.sample(min(1_000_000, len(va_all)), random_state=0)
        print(f"\n=== {args.tag} h={h}  train pool {sum(n_tr):,} (sampled {len(tr):,}, from {tr.t.min():%m-%d})"
              f"  val {len(va_all):,}  test {len(te):,}  load {time.time() - t0:.0f}s", flush=True)
        rows.append(dict(h=h, model="persistence", task="reg", **base.reg_metrics(te.ratio_t.to_numpy(), te, h)))
        F = base.feats("M5", h)
        for task in ("reg", "empty", "full"):
            t1 = time.time()
            if task == "reg":
                y_tr, y_va = tr[f"y_ratio_h{h}"] - tr.ratio_t, va[f"y_ratio_h{h}"] - va.ratio_t
                p = dict(base.PARAMS, objective="regression_l1", metric="l1")
            else:
                y_tr, y_va = tr[f"y_{task}_h{h}"].astype(int), va[f"y_{task}_h{h}"].astype(int)
                p = dict(base.PARAMS, objective="binary", metric="average_precision", learning_rate=0.1)
            dtr = lgb.Dataset(tr[F], y_tr, free_raw_data=True)
            dva = lgb.Dataset(va[F], y_va, reference=dtr)
            m = lgb.train(p, dtr, 2000, valid_sets=[dva], callbacks=[lgb.early_stopping(50, verbose=False)])
            pt = m.predict(te[F], num_iteration=m.best_iteration)
            if task == "reg":
                met = base.reg_metrics(te.ratio_t.to_numpy() + pt, te, h)
            else:
                pv = m.predict(va_all[F], num_iteration=m.best_iteration)
                thr = base.best_threshold(va_all[f"y_{task}_h{h}"].to_numpy().astype(int), pv)
                met = base.cls_metrics(te[f"y_{task}_h{h}"].to_numpy().astype(int), pt, thr)
            rows.append(dict(h=h, model=f"lgbm_{args.tag}", task=task, train_rows=len(tr), rounds=m.best_iteration,
                             secs=round(time.time() - t1), **met))
            print(f"h={h} {task:5s} rounds={m.best_iteration:4d} {time.time() - t1:5.0f}s  "
                  + "  ".join(f"{k}={v:.4f}" for k, v in met.items()), flush=True)
            pd.DataFrame({"feature": F, "gain": m.feature_importance("gain")}).to_csv(
                RES / f"importance_{args.tag}_h{h}_{task}.csv", index=False)
            pd.DataFrame(rows).to_csv(RES / f"metrics_{args.tag}.csv", index=False)
        del tr, va, va_all, te
    print("\ndone")


if __name__ == "__main__":
    main()
