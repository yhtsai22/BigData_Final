"""Geo-feature experiment (+60 min only): do threshold tags or counts beat the raw nearest distances of layer C?
Same setup as train_A.py run R (= lgbm M5: 66 features, 2M train rows, 1M val rows, lr 0.1, early stop 50,
profile lgbm/work/profile.npz, train 09-01..11-07, test 11-15..11-29), compare with results/metrics_R.csv at h=60.

Thresholds fixed before any model was run, from the distance distribution only:
  near_mrt_200   nearest MRT exit < 200 m        (19% of stations)
  near_school_100 nearest school of any level < 100 m (300 m would tag 80% of stations: too common to say anything)
  in_school      inside a university / high / junior high / elementary / special-school campus

  G1 tags only : layer C distances / counts replaced by the 3 tags (capacity, lat, lon kept)
  G2 dist+tags : M5 + the 3 tags
  G3 counts    : M5 + in_school, MRT exits within 300 / 500 m, MRT stations within 300 m,
                 school levels within 300 / 500 m (no school coordinate table, so levels not schools),
                 campus area of the nearest school (m2)
  C1 profile capacity (not geo; added 2026-12-20): M5 + mean capacity over the profile period and
                 capacity now / that mean, so the model can discount profiles built before a station was enlarged
Run-to-run noise: R reproduced lgbm M5 within 0.0012 bikes MAE at h = 60, so smaller differences mean nothing.
"""
import sys
import time
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "lgbm"))
sys.path.insert(0, str(HERE))
import train as base  # noqa: E402
from train_A import split_rows, take, FILES  # noqa: E402

DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
H = 60
base.WORK = HERE.parent / "lgbm" / "work"
RES = HERE / "results"

# ---- per station version: tags and counts ----
st = pd.read_parquet(DATA / "bike_station.parquet")
st["valid_from"] = pd.to_datetime(st.valid_from)
mrt = pd.read_parquet(DATA / "mrt_station.parquet")
R = 6_371_000.0
la1, lo1 = np.radians(st.PositionLat.to_numpy())[:, None], np.radians(st.PositionLon.to_numpy())[:, None]
la2, lo2 = np.radians(mrt.exit_lat.to_numpy())[None, :], np.radians(mrt.exit_lon.to_numpy())[None, :]
d = 2 * R * np.arcsin(np.sqrt(np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2))
st["mrt_exits_300m"] = (d < 300).sum(1)
st["mrt_exits_500m"] = (d < 500).sum(1)
names = mrt.station_name.to_numpy()
st["mrt_stations_300m"] = [len(set(names[row < 300])) for row in d]
lv = ["university", "high_school", "junior_high", "elementary"]
dist = np.stack([st[f"{x}_distance_m"].to_numpy(float) for x in lv], 1)
st["school_levels_300m"] = (dist < 300).sum(1)
st["school_levels_500m"] = (dist < 500).sum(1)
st["in_school"] = st[[f"in_{x}" for x in lv + ["special"]]].fillna(False).astype(bool).any(axis=1).astype(float)
area = {x: st[f"{x}_area_m2"].to_numpy(float) for x in lv + ["special"]}
st["nearest_school_area_m2"] = [area[l][i] if l in area else np.nan for i, l in enumerate(st.school_level)]
st["near_mrt_200"] = (st.mrt_distance_m < 200).astype(float)
st["near_school_100"] = (st.school_distance_m < 100).astype(float)
NEW = ["near_mrt_200", "near_school_100", "in_school", "mrt_exits_300m", "mrt_exits_500m", "mrt_stations_300m",
       "school_levels_300m", "school_levels_500m", "nearest_school_area_m2"]
uids = np.load(base.WORK / "grid.npz", allow_pickle=True)["station_uid"]
lut = st[["StationUID", "valid_from"] + NEW].sort_values("valid_from")

# C1: mean capacity over the profile period 2026-03-15 .. 08-29 (the days lgbm/build_profile.py averages over)
_days = pd.DataFrame([(u, d) for u in uids for d in pd.date_range("2026-03-15", "2026-08-29", freq="D")],
                     columns=["StationUID", "date"])
_days["date"] = _days.date.astype("datetime64[ns]")
_st = st[["StationUID", "valid_from", "BikesCapacity"]].copy()
_st["valid_from"] = _st.valid_from.astype("datetime64[ns]")
_days = pd.merge_asof(_days.sort_values("date"), _st.sort_values("valid_from"), left_on="date",
                      right_on="valid_from", by="StationUID")
PROF_CAP = _days.groupby("StationUID").BikesCapacity.mean().reindex(uids).to_numpy(np.float32)


def add_geo(df):
    df = df.reset_index(drop=True)
    q = pd.DataFrame({"row": np.arange(len(df)), "StationUID": uids[df.s_idx.to_numpy().astype(int)],
                      "date": df.t.dt.normalize().astype("datetime64[ns]")}).sort_values("date")
    lk = lut.copy()
    lk["valid_from"] = lk.valid_from.astype("datetime64[ns]")
    m = pd.merge_asof(q, lk, left_on="date", right_on="valid_from", by="StationUID", direction="backward")
    m = m.sort_values("row")
    for c in NEW:
        df[c] = m[c].to_numpy(np.float32)
    df["prof_cap"] = PROF_CAP[df.s_idx.to_numpy().astype(int)]
    df["cap_vs_prof"] = df.geo_BikesCapacity / df.prof_cap
    return df


# ---- data: identical rows and sampling to run R ----
L = base.layers(H)
cols = ["s_idx", "t_idx", f"y_ratio_h{H}", f"y_bikes_h{H}", f"y_empty_h{H}", f"y_full_h{H}", f"ok_h{H}",
        f"cap_h{H}"] + [f for k, v in L.items() if k != "P" for f in v]
r_tr, r_va, r_te = split_rows(FILES["sep_nov"], H, "2026-09-01")
pick = np.random.RandomState(0).choice(len(r_tr), 2_000_000, replace=False)
dd = take(FILES["sep_nov"], cols, np.concatenate([r_tr[pick], r_va, r_te]))
k, nv = len(pick), len(r_va)
tr, va_all, te = (add_geo(base.add_profile(x.reset_index(drop=True), H))
                  for x in (dd.iloc[:k], dd.iloc[k:k + nv], dd.iloc[k + nv:]))
del dd
va = va_all.sample(min(1_000_000, len(va_all)), random_state=0)
print(f"train {len(tr):,} val {len(va_all):,} test {len(te):,}", flush=True)
print("tag rates in test rows:", {c: round(float(te[c].mean()), 3) for c in NEW[:3]}, flush=True)

M5 = base.feats("M5", H)
C_DIST = ["geo_mrt_distance_m", "geo_mrt_stations_500m", "geo_school_distance_m", "geo_university_distance_m",
          "geo_high_school_distance_m", "geo_junior_high_distance_m", "geo_elementary_distance_m", "geo_in_university"]
TAGS = ["near_mrt_200", "near_school_100", "in_school"]
VERSIONS = {
    "G1_tags_only": [f for f in M5 if f not in C_DIST] + TAGS,
    "G2_dist_plus_tags": M5 + TAGS,
    "G3_counts": M5 + ["in_school", "mrt_exits_300m", "mrt_exits_500m", "mrt_stations_300m", "school_levels_300m",
                       "school_levels_500m", "nearest_school_area_m2"],
    "C1_profile_capacity": M5 + ["prof_cap", "cap_vs_prof"],
}
print("stations whose capacity now differs from the profile-period mean (test rows):",
      round(float((te.cap_vs_prof.sub(1).abs() > 0.01).mean()), 3), flush=True)
rows = []
for name, F in VERSIONS.items():
    for task in ("reg", "empty", "full"):
        t1 = time.time()
        if task == "reg":
            y_tr, y_va = tr[f"y_ratio_h{H}"] - tr.ratio_t, va[f"y_ratio_h{H}"] - va.ratio_t
            p = dict(base.PARAMS, objective="regression_l1", metric="l1")
        else:
            y_tr, y_va = tr[f"y_{task}_h{H}"].astype(int), va[f"y_{task}_h{H}"].astype(int)
            p = dict(base.PARAMS, objective="binary", metric="average_precision", learning_rate=0.1)
        m = lgb.train(p, lgb.Dataset(tr[F], y_tr), 2000, valid_sets=[lgb.Dataset(va[F], y_va)],
                      callbacks=[lgb.early_stopping(50, verbose=False)])
        pt = m.predict(te[F], num_iteration=m.best_iteration)
        if task == "reg":
            met = base.reg_metrics(te.ratio_t.to_numpy() + pt, te, H)
        else:
            pv = m.predict(va_all[F], num_iteration=m.best_iteration)
            thr = base.best_threshold(va_all[f"y_{task}_h{H}"].to_numpy().astype(int), pv)
            met = base.cls_metrics(te[f"y_{task}_h{H}"].to_numpy().astype(int), pt, thr)
        rows.append(dict(h=H, model=name, task=task, n_features=len(F), rounds=m.best_iteration,
                         secs=round(time.time() - t1), **met))
        print(f"{name:18s} {task:5s} feats={len(F)} rounds={m.best_iteration:4d} {time.time() - t1:4.0f}s  "
              + "  ".join(f"{a}={b:.4f}" for a, b in met.items()), flush=True)
        imp = pd.DataFrame({"feature": F, "gain": m.feature_importance("gain")})
        imp.to_csv(RES / f"importance_geo_{name}_{task}.csv", index=False)
        pd.DataFrame(rows).to_csv(RES / "metrics_geo.csv", index=False)
print("done")
