"""Replay the team's 81 November windows (same included list as their results/paired.csv) with replay.py, fleet 10 x 20
bikes and a 150 km cap (their main table), for: history (no trucks), current (persistence) and LightGBM at
15 / 30 / 60 / 120 min ("L15".."L120"). history and current must equal the team's results/combined.csv exactly.

Usage: python run_L.py [--policies history,current,15,30,60,120]
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "repos" / "youbike_rebalancing"
os.environ.setdefault("YOUBIKE_WORK", str(HERE / "work"))
sys.path.insert(0, str(REPO))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

POLICIES = []


def evaluate(tag):
    import replay as r
    r.configure(["--day", tag, "--sweep", "--km-cap", "150"])
    r.load_window()
    initial = np.flatnonzero(r.valid[0])
    centers, _ = r.kmeans2(r.xy[initial], 10, iter=40, minit="++", seed=42)
    start = initial[r.cdist(centers, r.xy[initial]).argmin(1)]
    assert len(set(start)) == 10
    out = []
    for label in POLICIES:
        if label.isdigit():
            r.delta = r.d["h" + label]
        rows, jobs, z = r.simulate("P50" if label.isdigit() else label, start, 20)
        assert all(0 < j["end"] - j["start"] <= 30 for j in jobs)
        z.update(window=tag, policy=("L" + label) if label.isdigit() else label, fleet=10, km_cap=150,
                 total=z["empty_minutes"] + z["full_minutes"])
        out.append(z)
    r.d.close()
    print(tag, flush=True)
    return out


def init(p):
    global POLICIES
    POLICIES = p


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--policies", default="history,current,15,30,60,120")
    ap.add_argument("--out", default="lgbm_windows.csv")
    a = ap.parse_args()
    tags = sorted(pd.read_csv(REPO / "results" / "paired.csv").window.unique())
    assert len(tags) == 81
    pol = a.policies.split(",")
    with ProcessPoolExecutor(max_workers=4, initializer=init, initargs=(pol,)) as pool:
        res = pd.DataFrame([z for g in pool.map(evaluate, tags) for z in g])
    res.to_csv(Path(os.environ["YOUBIKE_WORK"]) / a.out, index=False)
    ref = pd.read_csv(REPO / "results" / "combined.csv")
    ref = ref[(ref.fleet == 10) & (ref.km_cap == 150) & ref.policy.isin(["history", "current"])]
    m = res.merge(ref, on=["window", "policy"], suffixes=("", "_ref"))
    if len(m):
        diff = (m.total != m.total_ref) | (m.empty_minutes != m.empty_minutes_ref)
        print(f"check vs team combined.csv: {len(m)} rows, {int(diff.sum())} differ")
    print(res.groupby("policy")[["empty_minutes", "full_minutes", "total", "km"]].sum())
