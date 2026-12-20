"""Export test-period predictions for the demo page (demo/).

  demo/data/stations.json   stations (name, lat, lon, capacity, MRT distance) and MRT stations
  demo/data/<day>.json      one test day, 06:00-23:45 every 15 min, for every station:
                              actual bikes / docks at t (06:00 .. 00:45, so t + 60 min can be revealed)
                              predicted bikes at t+15/30/60, P(empty), P(full) at t+15/30/60
                              minutes empty / full during (t+15, t+60]  (rebalancing truth)
                            packed as base64 Uint8 arrays [time][station], 255 = no value
  demo/data/summary.json    headline test metrics, read from results/metrics*.csv

Usage: python export_demo.py --model M5 --days 2026-11-24,2026-11-28
"""
import argparse
import base64
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
RES = ROOT / "results"
OUT = ROOT / "demo" / "data"
OUT.mkdir(parents=True, exist_ok=True)
H = [15, 30, 60]

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="M5")
ap.add_argument("--days", default="2026-11-24,2026-11-28")
args = ap.parse_args()
M = args.model

g = np.load(ROOT / "work" / "grid.npz", allow_pickle=True)
uids, gtime = g["station_uid"], pd.DatetimeIndex(g["time"])
N = len(uids)

# ---- stations
st = pd.read_parquet(DATA / "bike_station.parquet")
st = st.sort_values("valid_from").groupby("StationUID").last().reindex(uids)
name = st.StationNameZh_tw.fillna("").str.replace("YouBike2.0_", "", regex=False)
name_en = st.StationNameEn.fillna("").str.replace("YouBike2.0_", "", regex=False)
mrt = pd.read_parquet(DATA / "mrt_station.parquet").groupby("station_name").first().reset_index()
mrt = mrt[(mrt.station_lat.between(24.95, 25.22)) & (mrt.station_lon.between(121.42, 121.66))]
stations = {
    "uid": uids.tolist(),
    "name": name.tolist(), "name_en": name_en.tolist(),
    "lat": st.PositionLat.round(5).tolist(), "lon": st.PositionLon.round(5).tolist(),
    "cap": st.BikesCapacity.fillna(0).astype(int).tolist(),
    "mrt_m": st.mrt_distance_m.round(0).fillna(-1).astype(int).tolist(),
    "mrt": {"name": mrt.station_name.tolist(), "lines": mrt.lines.fillna("").tolist(),
            "lat": mrt.station_lat.round(5).tolist(), "lon": mrt.station_lon.round(5).tolist()},
}
(OUT / "stations.json").write_text(json.dumps(stations, ensure_ascii=False), encoding="utf-8")

# ---- predictions
pred = {}
for h in H:
    p = pd.read_parquet(RES / f"test_predictions_h{h}.parquet")
    f5 = RES / f"test_predictions_h{h}_{M}.parquet"
    if f"{M}_ratio" not in p and f5.exists():
        p = p.merge(pd.read_parquet(f5, columns=["s_idx", "t", f"{M}_ratio", f"{M}_p_empty", f"{M}_p_full"]),
                    on=["s_idx", "t"], how="left")
    pred[h] = p.set_index(["t", "s_idx"])


def pack(a):
    a = np.where(np.isnan(a), 255, np.clip(np.round(a), 0, 254)).astype(np.uint8)
    return base64.b64encode(a.tobytes()).decode()


for day in args.days.split(","):
    d0 = pd.Timestamp(day)
    dec = pd.date_range(d0 + pd.Timedelta(hours=6), d0 + pd.Timedelta(hours=23, minutes=45), freq="15min")
    act_t = pd.date_range(dec[0], dec[-1] + pd.Timedelta(hours=1), freq="15min")
    gi = gtime.get_indexer(act_t)
    ok = g["ok"][:, gi]
    bikes = np.where(ok, g["bikes"][:, gi], np.nan).T          # [time, station]
    docks = np.where(ok, g["docks"][:, gi], np.nan).T
    out = {"day": day, "model": M, "times": [t.strftime("%H:%M") for t in dec],
           "actual_times": [t.strftime("%H:%M") for t in act_t], "n": N,
           "bikes": pack(bikes), "docks": pack(docks)}
    idx = pd.MultiIndex.from_product([dec, np.arange(N)], names=["t", "s_idx"])
    for h in H:
        p = pred[h].reindex(idx)
        cap = p[f"cap_h{h}"].to_numpy()
        out[f"pb{h}"] = pack((np.clip(p[f"{M}_ratio"].to_numpy(), 0, 1) * cap).reshape(len(dec), N))
        out[f"pe{h}"] = pack(100 * p[f"{M}_p_empty"].to_numpy().reshape(len(dec), N))
        out[f"pf{h}"] = pack(100 * p[f"{M}_p_full"].to_numpy().reshape(len(dec), N))
        if h == 60:
            out["em"] = pack(p["empty_min_15_60"].to_numpy().reshape(len(dec), N))
            out["fm"] = pack(p["full_min_15_60"].to_numpy().reshape(len(dec), N))
            out["obs_rain"] = [float(x) if x == x else None for x in
                               p["obs_rain_1h"].groupby(level="t").median().reindex(dec).to_numpy()]
    # fleet simulation logs (fleet_sim.py): trips and stockout counts per 5-min step, per period and policy
    flog = RES / f"fleet_logs_{M}.json"
    if flog.exists():
        fl = json.loads(flog.read_text(encoding="utf-8")).get(day, {})
        keep = ["none", "persistence", "lgbm_h60", "oracle_h60"]
        out["fleet"] = {per: {p: v for p, v in pols.items() if p in keep} for per, pols in fl.items()}
    (OUT / f"{day}.json").write_text(json.dumps(out), encoding="utf-8")
    print(day, "written", round((OUT / f'{day}.json').stat().st_size / 1e6, 2), "MB")

# ---- headline metrics
met = pd.read_csv(RES / "metrics.csv")
for tag in ["M5", "FINAL"]:
    if (RES / f"metrics_{tag}.csv").exists():
        met = pd.concat([met, pd.read_csv(RES / f"metrics_{tag}.csv").query(f"model == 'lgbm_{tag}'")])
met["model"] = met.model.str.replace("lgbm_", "", regex=False)
summ = {"model": M, "rows": []}
for h in H:
    for m in ["persistence", "hist_avg", "M0", "M4", "M5"] + ([M] if M not in ("M4", "M5") else []):
        r = met[(met.h == h) & (met.model == m)].set_index("task")
        if not {"reg", "empty", "full"} <= set(r.index):
            continue
        summ["rows"].append(dict(h=h, model=m, mae=round(r.loc["reg", "mae_bikes"], 3),
                                 empty_ap=round(r.loc["empty", "pr_auc"], 3), full_ap=round(r.loc["full", "pr_auc"], 3)))
reb = RES / "tables" / "rebalancing_all.csv"
if reb.exists():
    r = pd.read_csv(reb)
    r = r[r.proactive & (r.K == 50)]
    summ["rebalancing_K50"] = r[["task", "policy", "precision", "minutes_covered", "share_of_oracle"]].round(3).to_dict("records")
fs = RES / "tables" / f"fleet_summary_{M}.csv"
if fs.exists():
    f = pd.read_csv(fs)
    summ["fleet"] = f[f.period == "all"][["policy", "scenes", "stockout_min", "reduction_vs_none",
                                          "reduction_vs_persistence", "wins_vs_persistence"]].round(4).to_dict("records")
(OUT / "summary.json").write_text(json.dumps(summ), encoding="utf-8")
print("summary written")
