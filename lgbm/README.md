# LightGBM pipeline: YouBike availability (+15 / +30 / +60 min)

Input: the processed data of 2026-12-11 (`processed_2026-12-11/`, see its `docs/processed.md`).
Period used: **2026-09-01 .. 2026-11-29**, the months with one record per station per minute. Before 2026-08-30 the
records are much sparser (median gap 10 min and a 90th percentile of 70 min in Dec 2025; 2 min / 12 min in May 2026), too
coarse for +15 min targets.

```bash
python build_grid.py        # ~5 min  -> work/grid.npz       5-min grid, [1,828 stations x 26,496 steps]
python build_features.py    # ~2 min  -> work/features.parquet  15.2 M rows (station x decision time), 93 columns
python train.py             # baselines + 8 LightGBM variants x 3 tasks x 3 horizons -> results/
```

## 1. Grid (`build_grid.py`)

- The value at grid point *t* is the **last record with `SrcUpdateTime` ≤ *t***. A record at 10:01 is first used at 10:05.
- Carried forward at most 30 min; after that the cell is empty (NaN).
- `ok` = `ServiceStatus` is 正常營運 (normal service).
- `capacity` = `BikesCapacity` of the station version valid on that date (`merge_asof` on `valid_from`).
- `work/grid.npz` holds `bikes`, `docks`, `ok`, `age_min`, `capacity` as [N, T] arrays, plus `station_uid` and `time`.
  It is also the node-by-time tensor an ST-GNN needs.

## 2. Features and targets (`build_features.py`)

A decision time *t* every 15 min. A row is kept when the station is in service at *t*. Every feature uses only data
known at *t*.

| Layer | Features |
|---|---|
| A history | ratio, bikes and docks at *t*; ratio changes over 5 to 60 min; 60-min rolling mean, std, min and max; count of empty and full steps in the last hour; ratio 1 day and 7 days ago, at *t* and at the target clock time |
| B calendar | time of day (sin, cos), day of week, weekend, holiday, off-day, AM and PM rush hours, target off-day |
| C geo & MRT | capacity, lat/lon, distance to the nearest MRT exit, MRT stations within 500 m, distance to the nearest school of each level, inside a university |
| D weather | observed rain over the last 1 h and 3 h, temperature, humidity and wind (nearest CODiS station, falling back to 466920); ECMWF forecast for the target hour from the newest run **published** by *t* (run time + 6 h 12 min), so leads are 8 to 13 h |
| E neighbors | over the 5 nearest stations: mean ratio, mean ratio change over 15 and 60 min, share empty, share full. Each station's position is taken on its first date in the period, so stations that open after 09-01 also get their real neighbors. Median distance: 138 m to the nearest neighbor, 302 m to the 5th |

Targets for h ∈ {15, 30, 60}: occupancy ratio at *t*+h, empty (bikes = 0) and full (docks = 0) at *t*+h. Rows whose
station is not in service at *t*+h are dropped.

Holidays (weekdays only, from the 115年 government calendar): 09-25 中秋, 09-28 教師節, 10-09 國慶補假,
10-26 光復節補假. **10-26 still has to be checked against the official calendar.**

## 3. Training and evaluation (`train.py`)

- **Split by time, no shuffling:** train 09-01..11-07, val 11-08..11-14 (early stopping, thresholds), test 11-15..11-29.
  A row stays in a split only if its target time *t*+h falls in the same split.
- **Baselines:** persistence (the value stays the same) and historical average (train-period mean per station ×
  off-day × 15-min slot of the target time).
- **Regression** learns ratio(*t*+h) − ratio(*t*) with an **L1 loss**. With L2, early stopping on MAE stopped at
  round 1, because most 15-min changes are 0. MAE and RMSE are reported in bikes.
- **Classification:** PR-AUC (empty and full are rare, at 7.7 % and 4.3 % of rows), and F1 at the threshold that is
  best on val. Persistence predicts "empty at *t*+h" when the station is empty at *t*.
- **Variants:** M0 = A, M1 = A+B, M2 = +C, M3 = +D, M4 = +E (full). Leave-one-out: M4−B, M4−C, M4−D (M4−E = M3).
- 2 M training rows sampled from 11.6 M, with a fixed seed. Hyperparameters are in `PARAMS`.

## Outputs (`results/`)

- `metrics.csv`: one row per horizon × model × task.
- `test_predictions_h{15,30,60}.parquet`: one row per (station, *t*) in the test set:
  `s_idx`, `t`, true values (`y_*`), `cap_h*`, current `ratio_t`, `bikes_t` and `docks_t`, and per model
  `{model}_ratio`, `{model}_p_empty` and `{model}_p_full` (`persistence_ratio`, `hist_avg_*`, `M0_*` .. `M4-D_*`).
  Window labels for rebalancing: `empty_min_next60` and `full_min_next60` (minutes empty or full in (*t*, *t*+60]),
  and `empty_min_15_60` and `full_min_15_60` (in (*t*+15, *t*+60], after a truck could arrive). Scenario columns:
  MRT distance, MRT stations within 500 m, rush hour, off-day, time of day, rain in the last hour, forecast rain,
  capacity.
  `s_idx` indexes `station_uid` in `work/grid.npz`. **This file is the input for the rebalancing evaluation.**
- `model_h*_*.txt` (M4 models) and `importance_h*_*.csv` (gain importance).
