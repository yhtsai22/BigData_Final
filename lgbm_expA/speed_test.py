"""CPU vs GPU speed test on the lgbm/ M5 data (h = 60): 2M train rows, 1M val rows, 100 boosting rounds each.
LightGBM's pip build has no GPU learner on this machine, so the GPU side is CatBoost (CUDA); CatBoost CPU is run too,
so the GPU gain can be read within one library. Writes results/speed_test.csv. Does not touch lgbm/.
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "lgbm"))
import train as base  # noqa: E402

import lightgbm as lgb  # noqa: E402
from catboost import CatBoostClassifier, CatBoostRegressor  # noqa: E402

H, ROUNDS = 60, 100
df = base.load(H)
tr = df[df.split == "train"].sample(2_000_000, random_state=0)
va = df[df.split == "val"].sample(1_000_000, random_state=0)
del df
F = base.feats("M5", H)
Xtr, Xva = tr[F].to_numpy(np.float32), va[F].to_numpy(np.float32)
yr_tr = (tr[f"y_ratio_h{H}"] - tr.ratio_t).to_numpy()
yr_va = (va[f"y_ratio_h{H}"] - va.ratio_t).to_numpy()
ye_tr, ye_va = tr[f"y_empty_h{H}"].to_numpy().astype(int), va[f"y_empty_h{H}"].to_numpy().astype(int)
cap_va = va[f"cap_h{H}"].to_numpy()
print("rows", len(tr), len(va), "features", len(F), flush=True)


def mae_bikes(pred_delta):
    pb = np.clip(va.ratio_t.to_numpy() + pred_delta, 0, 1) * cap_va
    return float(np.abs(pb - va[f"y_bikes_h{H}"].to_numpy()).mean())


rows = []
# LightGBM CPU (same params as the project)
for task in ("reg", "empty"):
    p = dict(base.PARAMS, objective="regression_l1" if task == "reg" else "binary")
    y = yr_tr if task == "reg" else ye_tr
    t = time.time()
    m = lgb.train(p, lgb.Dataset(Xtr, y), ROUNDS)
    secs = time.time() - t
    pv = m.predict(Xva)
    score = mae_bikes(pv) if task == "reg" else float(
        __import__("sklearn.metrics", fromlist=["average_precision_score"]).average_precision_score(ye_va, pv))
    rows.append(dict(lib="LightGBM", device="CPU 16 threads", task=task, secs=round(secs, 1), val_score=round(score, 4)))
    print(rows[-1], flush=True)

# CatBoost CPU and GPU (depth 8 ~ comparable tree size; 254 borders)
from sklearn.metrics import average_precision_score  # noqa: E402
for device in ("GPU", "CPU"):
    for task in ("reg", "empty"):
        kw = dict(iterations=ROUNDS, depth=8, learning_rate=0.1, border_count=254, verbose=0, random_seed=0,
                  task_type=device, thread_count=16)
        m = CatBoostRegressor(loss_function="MAE", **kw) if task == "reg" else CatBoostClassifier(loss_function="Logloss", **kw)
        t = time.time()
        m.fit(Xtr, yr_tr if task == "reg" else ye_tr)
        secs = time.time() - t
        score = mae_bikes(m.predict(Xva)) if task == "reg" else float(average_precision_score(ye_va, m.predict_proba(Xva)[:, 1]))
        rows.append(dict(lib="CatBoost", device=device if device == "CPU" else "GPU RTX 5060 Laptop", task=task,
                         secs=round(secs, 1), val_score=round(score, 4)))
        print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(HERE / "results" / "speed_test.csv", index=False)
print(pd.DataFrame(rows).to_string())
