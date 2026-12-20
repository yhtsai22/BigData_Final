"""Aligned copy of lgbm/fleet_sim.py: same rules, run on the whole test month of the ST-GNN protocol (Nov 1-29)
with the aligned FINAL forecasts every 15 min (results/pred15_h<h>.parquet from predict15_B.py).

Step 5: fleet rebalancing simulation driven by forecasts (design adopted from the team's Greedy simulator).

Replays the real test days (2026-11-01 .. 11-29) station by station on the 5-minute grid. A fleet of trucks moves
bikes; a station's simulated bikes = its real bikes + the net bikes trucks have brought (offset), kept within
[0, real bikes + real free docks]. Stockout station-minutes (empty + full) are counted every 5 minutes.

Scenes: each test day x 3 periods (07:00-10:30, 12:00-15:30, 17:00-20:30), each scene starts with no offsets.
Every 15 minutes, idle trucks get tasks by Greedy:
  - a station predicted below 20 % full (at t + h) needs bikes, above 80 % has bikes to spare
  - task = drop bikes at a needing station, or pick up at a spare one; amount brings the forecast to 50 %
  - score = bikes moved per minute of the trip (drive + handling); a trip longer than 30 min is not taken
  - on arrival the truck moves what the real (simulated) station allows: no more bikes than are there, no more
    than its free docks
Policies differ only in the forecast that drives them:
  none          no trucks (lower bound)
  persistence   forecast = bikes now
  lgbm_h{h}     LightGBM forecast of bikes at t + h (plus the offset trucks already made)
  oracle_h{h}   the real bikes at t + h (plus the offset): perfect foresight, upper bound for that horizon

Output: results/fleet_scenes.csv (one row per scene x policy), results/tables/fleet_summary.csv
"""
import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
RES = ROOT / "results"
(RES / "tables").mkdir(parents=True, exist_ok=True)

N_TRUCKS, TRUCK_CAP, START_LOAD = 10, 20, 10
SPEED_KMH, ROAD_FACTOR = 20.0, 1.3              # straight-line km x 1.3 = road km
HANDLE_FIXED, HANDLE_PER_BIKE = 2.0, 0.5        # minutes per stop, per bike
MAX_TRIP_MIN, MAX_FLEET_KM = 30.0, 150.0
LOW, HIGH, TARGET = 0.2, 0.8, 0.5
PERIODS = [("07:00", "10:30"), ("12:00", "15:30"), ("17:00", "20:30")]
DECIDE_EVERY = 3                                # grid steps (15 min)

ap = argparse.ArgumentParser()
ap.add_argument("--model", default="FINAL")
ap.add_argument("--horizons", default="15,30,60")
ap.add_argument("--days", default="")           # default: all test days
ap.add_argument("--log_days", default="2026-11-24,2026-11-28", help="days whose trips are saved for the demo")
args = ap.parse_args()
H = [int(h) for h in args.horizons.split(",")]

g = np.load(ROOT.parent / "lgbm_expA" / "work" / "grid.npz", allow_pickle=True)
bikes, docks, ok = g["bikes"], g["docks"], g["ok"]
times = pd.DatetimeIndex(g["time"])
N, T = bikes.shape
total = bikes + docks                            # usable docks at each step

# station positions (first version) -> distance matrix in road km
DATA = Path(r"c:/Users/sandy/Desktop/BigData/Project/processed_2026-12-11/processed_2026-12-11/data/processed")
st = pd.read_parquet(DATA / "bike_station.parquet").sort_values("valid_from").groupby("StationUID").first() \
    .reindex(g["station_uid"])
lat, lon = np.radians(st.PositionLat.to_numpy()), np.radians(st.PositionLon.to_numpy())
x = np.c_[np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)]
KM = 6371 * np.arccos(np.clip(x @ x.T, -1, 1)) * ROAD_FACTOR
KM[np.isnan(KM)] = 1e9

# forecasts: pred_bikes[h] as [N, T] arrays (NaN where none), filled at the decision times
pred = {}
for h in H:
    p = pd.read_parquet(RES / f"pred15_h{h}.parquet")
    col = f"{args.model}_ratio"
    arr = np.full((N, T), np.nan, np.float32)
    ti = times.get_indexer(pd.DatetimeIndex(p.t))
    arr[p.s_idx.to_numpy(), ti] = (p[col].to_numpy() * p[f"cap_h{h}"].to_numpy()).astype(np.float32)
    pred[h] = arr
    print(f"loaded {args.model} forecasts h={h}: {len(p):,} rows")


def run_scene(i0, i1, policy, h, rng_seed=0, log=None):
    """Simulate grid steps i0..i1 (exclusive). Returns stockout minutes and fleet stats.
    log (a dict) collects the trips and the stockout counts per step, for the demo page."""
    off = np.zeros(N, np.float32)
    rng = np.random.default_rng(rng_seed)
    alive = np.where(ok[:, i0] & ~np.isnan(bikes[:, i0]))[0]
    pos = rng.choice(alive, N_TRUCKS, replace=False)      # same start for every policy (same seed)
    load = np.full(N_TRUCKS, START_LOAD, np.float32)
    busy_until = np.full(N_TRUCKS, i0, np.int64)            # grid step when the truck is free again
    pending = []                                             # (arrive_step, truck, station, +drop / -pick)
    km_used, moved = 0.0, 0.0
    empty_min = full_min = 0.0
    for i in range(i0, i1):
        # arrivals: apply the move the real station allows
        for task in [t for t in pending if t[0] == i]:
            _, k, s, amt = task
            if np.isnan(bikes[s, i]) or not ok[s, i]:
                continue
            simb = np.clip(bikes[s, i] + off[s], 0, total[s, i])
            if amt > 0:
                q = min(amt, load[k], total[s, i] - simb)
                off[s] += q; load[k] -= q
            else:
                q = min(-amt, simb, TRUCK_CAP - load[k])
                off[s] -= q; load[k] += q
            moved += q
        pending = [t for t in pending if t[0] != i]
        # decisions
        if policy != "none" and (i - i0) % DECIDE_EVERY == 0:
            idle = [k for k in range(N_TRUCKS) if busy_until[k] <= i]
            if idle:
                if policy == "persistence":
                    f = bikes[:, i] + off
                elif policy.startswith("lgbm"):
                    f = pred[h][:, i] + off
                else:  # oracle: real bikes at t + h
                    j = min(i + h // 5, T - 1)
                    f = bikes[:, j] + off
                cap = total[:, i]
                valid = ok[:, i] & ~np.isnan(f) & (cap > 0)
                r = np.where(valid, f / np.where(cap > 0, cap, 1), np.nan)
                need = np.where(valid & (r < LOW), np.round(TARGET * cap - f), 0)      # bikes to drop
                spare = np.where(valid & (r > HIGH), np.round(f - TARGET * cap), 0)    # bikes to pick up
                taken = {t[2] for t in pending}
                cand_drop, cand_pick = np.where(need > 0)[0], np.where(spare > 0)[0]
                while idle and (len(cand_drop) or len(cand_pick)) and km_used < MAX_FLEET_KM:
                    best = None
                    for k in idle:
                        for kind, cs in (("drop", cand_drop), ("pick", cand_pick)):
                            if not len(cs):
                                continue
                            amt = np.minimum(need[cs], load[k]) if kind == "drop" else np.minimum(spare[cs], TRUCK_CAP - load[k])
                            drive = KM[pos[k], cs] / SPEED_KMH * 60
                            trip = drive + HANDLE_FIXED + HANDLE_PER_BIKE * amt
                            sc = np.where((amt > 0) & (trip <= MAX_TRIP_MIN), amt / trip, -1)
                            if taken:
                                sc[np.isin(cs, list(taken))] = -1
                            j = int(np.argmax(sc))
                            if sc[j] > 0 and (best is None or sc[j] > best[0]):
                                best = (sc[j], k, int(cs[j]), kind, float(amt[j]), float(trip[j]))
                    if best is None:
                        break
                    _, k, s, kind, amt, trip = best
                    arrive = i + max(1, int(np.ceil((trip - HANDLE_FIXED - HANDLE_PER_BIKE * amt) / 5)))
                    pending.append((arrive, k, s, amt if kind == "drop" else -amt))
                    if log is not None:
                        log.setdefault("trips", []).append(dict(step=i - i0, arrive=arrive - i0, truck=k,
                                                                 src=int(pos[k]), dst=s, kind=kind, amount=amt))
                    busy_until[k] = i + int(np.ceil(trip / 5))
                    km_used += KM[pos[k], s]
                    pos[k] = s                      # the load changes on arrival
                    taken.add(s)
                    idle.remove(k)
        # count stockouts at this step (5 minutes each)
        live = ok[:, i] & ~np.isnan(bikes[:, i])
        simb = np.clip(bikes[live, i] + off[live], 0, total[live, i])
        empty_min += 5 * np.sum(simb == 0)
        full_min += 5 * np.sum(simb == total[live, i])
        if log is not None:
            log.setdefault("empty", []).append(int(np.sum(simb == 0)))
            log.setdefault("full", []).append(int(np.sum(simb == total[live, i])))
    return dict(empty_min=empty_min, full_min=full_min, bikes_moved=moved, fleet_km=km_used)


days = sorted({d for d in times[(times >= "2026-11-01") & (times < "2026-11-30")].normalize()})
if args.days:
    days = [pd.Timestamp(d) for d in args.days.split(",")]
policies = [("none", 0), ("persistence", 0)] + [(f"lgbm_h{h}", h) for h in H] + [(f"oracle_h{h}", h) for h in H]
rows, logs, skipped = [], {}, []
t0 = time.time()
# scenes with a data gap are left out (as in the team's simulator): every 5-min step must have at least 80 % of
# the median number of live stations in the test period
live_n = (ok & ~np.isnan(bikes)).sum(axis=0)
test_steps = (times >= "2026-11-01") & (times < "2026-11-30")
min_live = 0.8 * np.median(live_n[test_steps])
for d in days:
    for a, b in PERIODS:
        i0 = times.get_loc(d + pd.Timedelta(a + ":00"))
        i1 = times.get_loc(d + pd.Timedelta(b + ":00"))
        if live_n[i0:i1].min() < min_live:
            skipped.append(f"{d.date()} {a}")
            continue
        for name, h in policies:
            lg = {} if str(d.date()) in args.log_days.split(",") else None
            r = run_scene(i0, i1, name, h, log=lg)
            rows.append(dict(day=d.date(), period=a, policy=name, **r))
            if lg is not None:
                logs.setdefault(str(d.date()), {}).setdefault(a, {})[name] = lg
    print(d.date(), f"{time.time() - t0:.0f}s", flush=True)

print("skipped scenes (data gap):", skipped)
(RES / "tables" / f"fleet_skipped_{args.model}.txt").write_text("\n".join(skipped), encoding="utf-8")
df = pd.DataFrame(rows)
df["stockout_min"] = df.empty_min + df.full_min
df.to_csv(RES / f"fleet_scenes_{args.model}.csv", index=False)

base = df[df.policy == "none"].set_index(["day", "period"]).stockout_min
pers = df[df.policy == "persistence"].set_index(["day", "period"]).stockout_min
out = []
for (name, h) in policies:
    s = df[df.policy == name].set_index(["day", "period"])
    for per in ["all"] + [p for p, _ in PERIODS]:
        m = s if per == "all" else s[s.index.get_level_values("period") == per]
        b = base.reindex(m.index)
        pr = pers.reindex(m.index)
        out.append(dict(policy=name, period=per, scenes=len(m), empty_min=m.empty_min.sum(), full_min=m.full_min.sum(),
                        stockout_min=m.stockout_min.sum(),
                        reduction_vs_none=1 - m.stockout_min.sum() / b.sum(),
                        reduction_vs_persistence=1 - m.stockout_min.sum() / pr.sum(),
                        wins_vs_persistence=int((m.stockout_min < pr).sum()),
                        bikes_moved=m.bikes_moved.sum(), fleet_km=m.fleet_km.sum()))
summ = pd.DataFrame(out)
summ.to_csv(RES / "tables" / f"fleet_summary_{args.model}.csv", index=False)
import json
(RES / f"fleet_logs_{args.model}.json").write_text(json.dumps(logs, default=float), encoding="utf-8")
print(summ[summ.period == "all"].round(4).to_string(index=False))
