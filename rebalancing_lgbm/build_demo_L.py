"""The team's comparison page (github.com/SkyUwU/youbike_rebalancing, visualization/map_build.py) with LightGBM +60 in
place of the ST-GNN: Persistence vs LightGBM on the three Nov 2 windows, same template, map and decision annotations.

Run after prepare_L.py --pred ... and run_L.py, then for each window replay.py once (it writes the per-minute states):
  python build_demo_L.py
Output: work/YouBike-compare-LightGBM.html
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "repos" / "youbike_rebalancing"
os.environ.setdefault("YOUBIKE_WORK", str(HERE / "work"))
sys.path.insert(0, str(REPO))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

root = Path(os.environ["YOUBIKE_WORK"])
LABEL = os.environ.get("MODEL_LABEL", "LightGBM")
OUT_NAME = os.environ.get("OUT_NAME", "YouBike-compare-LightGBM.html")
for h in ("07", "12", "17"):
    if not (root / f"v2_nov02_{h}_10x20_h60_km150" / "P50.npz").exists():
        subprocess.run([sys.executable, "replay.py", "--day", f"nov02_{h}", "--horizon", "60", "--km-cap", "150"],
                       cwd=REPO, check=True, env=os.environ)

from visualization import build_demo as demo  # noqa: E402

res = pd.read_csv(root / "lgbm_windows.csv")
w = res.pivot(index="window", columns="policy", values="total")
names = []
for h in ("07", "12", "17"):
    tag = "nov02_" + h
    p = root / f"v2_{tag}_10x20_h60_km150"
    with np.load(p / "current.npz") as a, np.load(p / "P50.npz") as b, np.load(root / (tag + "_minute.npz")) as d:
        x, y, v = a["stock"][:-1], b["stock"][:-1], d["valid"][:-1]
        c = (d["bikes"] + d["docks"])[:-1]
        for mat, key in [(x, "current"), (y, "L60")]:
            assert (((mat == 0) | (mat == c)) & v).sum() == w.loc[tag, key], (tag, key)
        z = (((x == 0).astype(int) - (y == 0)) * v).sum(0)
        rank = np.argsort(z if h == "12" else -z)
        stations = [s.split("_", 1)[-1] for s in d["names"]]
        i = next(i for i in rank if v[:, i].all() and stations.count(stations[i]) == 1)
        names.append(stations[i])
cur, l60 = w["current"].sum(), w["L60"].sum()
gain = 100 * (1 - l60 / cur)
wins = int((w["L60"] < w["current"]).sum())
s = (REPO / "visualization" / "compare.in").read_text(encoding="utf8")
for a, b in [("['臺大男八舍東側','景平公園','瑞湖陽光街口']", json.dumps(names, ensure_ascii=False)),
             ("1.42%", f"{gain:.2f}%"), ("62 場", f"{wins} 場"), ("ST-GNN", LABEL), ("模型預測", LABEL + " 預測")]:
    assert a in s, a
    s = s.replace(a, b)
data = [demo.build(h) for h in (7, 12, 17)]
content = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", r"<\/")
(root / OUT_NAME).write_text(s.replace("DATA_HERE", "const cases=" + content + ";"), encoding="utf8")
print("written", root / OUT_NAME, f"gain {gain:.2f}%  wins {wins}/{len(w)}")
