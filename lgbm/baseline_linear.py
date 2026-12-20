"""Linear baselines (Ridge for the ratio change, Logistic regression for empty / full) on the full feature set M4,
same split and metrics as train.py. Adds a rung between persistence and LightGBM (as in the teammate's comparison).

Output: results/metrics_linear.csv
"""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

import train as T

rows = []
for h in [15, 30, 60]:
    df = T.load(h)
    F = T.feats("M4", h)
    tr = df[df.split == "train"].sample(1_000_000, random_state=0)
    va, te = df[df.split == "val"], df[df.split == "test"]
    med = tr[F].median()
    sc = StandardScaler().fit(tr[F].fillna(med))
    X = lambda d: sc.transform(d[F].fillna(med))
    Xtr, Xva, Xte = X(tr), X(va), X(te)
    ridge = Ridge(alpha=1.0).fit(Xtr, tr[f"y_ratio_h{h}"] - tr.ratio_t)
    rows.append(dict(h=h, model="linear", task="reg", **T.reg_metrics(te.ratio_t.to_numpy() + ridge.predict(Xte), te, h)))
    for task in ["empty", "full"]:
        y = f"y_{task}_h{h}"
        lr = LogisticRegression(max_iter=300, class_weight="balanced").fit(Xtr, tr[y].astype(int))
        thr = T.best_threshold(va[y].astype(int).to_numpy(), lr.predict_proba(Xva)[:, 1])
        met = T.cls_metrics(te[y].astype(int).to_numpy(), lr.predict_proba(Xte)[:, 1], thr)
        rows.append(dict(h=h, model="linear", task=task, threshold=thr, **met))
    print(pd.DataFrame([r for r in rows if r["h"] == h]).round(4).to_string(), flush=True)
pd.DataFrame(rows).to_csv(T.RES / "metrics_linear.csv", index=False)
