#!/bin/bash
# LightGBM rebalancing with November states under the "received" rule (lgbm_aligned/build_grid_recv.py), so every
# forecast starts from the simulator's own station state. Same saved models, same 81 windows; output: work_recv/.
cd "$(dirname "$0")"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a recv_log.txt; }
export YOUBIKE_WORK="$(pwd)/work_recv"
export PYTHONIOENCODING=utf-8
[ -f ../lgbm_aligned/work/grid_recv.npz ] || python -u ../lgbm_aligned/build_grid_recv.py > recv_grid_log.txt 2>&1 || { log "grid failed"; exit 1; }
log "features"; GRID_NPZ="$(cd ../lgbm_aligned/work && pwd -W 2>/dev/null || pwd)/grid_recv.npz" python -u ../lgbm_aligned/build_features_B.py 2026-11-01 2026-11-30 nov_recv 2 > recv_features_log.txt 2>&1 || { log "features failed"; exit 1; }
log "predict"; python -u ../lgbm_aligned/predict_all_B.py nov_recv > recv_predict_log.txt 2>&1 || { log "predict failed"; exit 1; }
log "prepare"; python -u prepare_L.py --pred ../lgbm_aligned/results/preds_L_11_nov_recv.parquet > recv_prepare_log.txt 2>&1 || { log "prepare failed"; exit 1; }
log "replay"
python -u run_L.py --policies history,current,60 --out part_a.csv > recv_run_a_log.txt 2>&1 & a=$!
python -u run_L.py --policies 15,30,120 --out part_b.csv > recv_run_b_log.txt 2>&1 & b=$!
wait $a || { log "replay a failed"; exit 1; }
wait $b || { log "replay b failed"; exit 1; }
python -c "
import pandas as pd
pd.concat([pd.read_csv('work_recv/part_a.csv'), pd.read_csv('work_recv/part_b.csv')]).sort_values(['window','policy']).to_csv('work_recv/lgbm_windows.csv', index=False)"
log "done"
