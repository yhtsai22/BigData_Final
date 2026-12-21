"""Three-panel replay page (Persistence | LightGBM | ST-GNN, in English) from the team's template (compare3.in, a copy of
github.com/SkyUwU/youbike_rebalancing visualization/compare.in with a third panel).

  python build_demo3.py dump WORK OUT.json     panels of one forecast run (WORK = a prepare_L.py + run_L.py folder)
  python build_demo3.py page LGBM.json [GNN.json] OUT.html
Without GNN.json the ST-GNN panel shows "waiting for data". The example stations and the 81-window footer come from the
runs: LightGBM from rebalancing_lgbm/work, ST-GNN from the GNN run when given, else the team's results/main.csv.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "repos" / "youbike_rebalancing"
mode = sys.argv[1]

if mode == "dump":
    work, out = Path(sys.argv[2]).resolve(), Path(sys.argv[3])
    os.environ["YOUBIKE_WORK"] = str(work)
    sys.path.insert(0, str(REPO))
    import numpy as np
    import pandas as pd
    for h in ("07", "12", "17"):
        if not (work / f"v2_nov02_{h}_10x20_h60_km150" / "P50.npz").exists():
            subprocess.run([sys.executable, "replay.py", "--day", f"nov02_{h}", "--horizon", "60", "--km-cap", "150"],
                           cwd=REPO, check=True, env=os.environ)
    from visualization import build_demo as demo
    w = pd.read_csv(work / "lgbm_windows.csv").pivot(index="window", columns="policy", values="total")
    names = []
    for h in ("07", "12", "17"):
        tag = "nov02_" + h
        p = work / f"v2_{tag}_10x20_h60_km150"
        with np.load(p / "current.npz") as a, np.load(p / "P50.npz") as b, np.load(work / (tag + "_minute.npz")) as d:
            x, y, v = a["stock"][:-1], b["stock"][:-1], d["valid"][:-1]
            c = (d["bikes"] + d["docks"])[:-1]
            for mat, key in [(x, "current"), (y, "L60")]:
                assert (((mat == 0) | (mat == c)) & v).sum() == w.loc[tag, key], (tag, key)
            z = (((x == 0).astype(int) - (y == 0)) * v).sum(0)
            rank = np.argsort(z if h == "12" else -z)
            st = [s.split("_", 1)[-1] for s in d["names"]]
            names.append(st[next(i for i in rank if v[:, i].all() and st.count(st[i]) == 1)])
    cur = w["current"].sum()
    summary = dict(gain=100 * (1 - w["L60"].sum() / cur), wins=int((w["L60"] < w["current"]).sum()), n=len(w))
    data = [demo.build(int(h)) for h in ("07", "12", "17")]
    out.write_text(json.dumps(dict(cases=data, names=names, summary=summary), ensure_ascii=False, allow_nan=False), encoding="utf8")
    print("dumped", out, summary)
else:
    lg = json.loads(Path(sys.argv[2]).read_text(encoding="utf8"))
    gn = json.loads(Path(sys.argv[3]).read_text(encoding="utf8")) if len(sys.argv) == 5 else None
    out = Path(sys.argv[-1])
    # English station names (the replay's names are the Chinese ones; every one is in the demo's station list)
    stj = json.loads((HERE.parent / "lgbm" / "demo" / "data" / "stations.json").read_text(encoding="utf8"))
    zh2en = {z: (e or z) for z, e in zip(stj["name"], stj["name_en"])}
    cases = []
    for k, c in enumerate(lg["cases"]):
        if gn:
            g = gn["cases"][k]
            assert g["names"] == c["names"] and g["panels"][0]["total"] == c["panels"][0]["total"], "windows differ"
            mid = g["panels"][1]
        else:
            mid = {"missing": True}
        c = dict(c, panels=[c["panels"][0], c["panels"][1], mid], zh=c["names"], names=[zh2en.get(x, x) for x in c["names"]])
        cases.append(c)
    if gn:
        sg = gn["summary"]
        gtxt = f"ST-GNN (ensemble) {sg['gain']:.2f}% fewer, better in {sg['wins']}"
    else:
        import pandas as pd
        t = pd.read_csv(REPO / "results" / "main.csv").set_index("policy")
        gtxt = f"ST-GNN (ensemble) {t.loc['E60', 'gain_pct']:.2f}% fewer, better in {int(t.loc['E60', 'wins'])} (team's results table)"
    sl = lg["summary"]
    foot = (f"All {sl['n']} November windows, empty + full station-minutes vs persistence: LightGBM {sl['gain']:.2f}% fewer, "
            f"better in {sl['wins']}; {gtxt}.")
    s = (HERE / "compare3.in").read_text(encoding="utf8")
    for a, b in [("['臺大男八舍東側','景平公園','瑞湖陽光街口']", json.dumps([zh2en.get(x, x) for x in lg["names"]], ensure_ascii=False)), ("FOOTER_HERE", foot)]:
        assert a in s, a
        s = s.replace(a, b)
    content = json.dumps(cases, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace("</", r"<\/")
    out.write_text(s.replace("DATA_HERE", "const cases=" + content + ";"), encoding="utf8")
    print("page written", out, "(ST-GNN panel: " + ("data" if gn else "waiting") + ")")
