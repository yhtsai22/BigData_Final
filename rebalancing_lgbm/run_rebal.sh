#!/bin/bash
# LightGBM in the team's rebalancing simulator, detached from the Claude session.
cd "$(dirname "$0")"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> rebal_log.txt; }
log "predict"
python -u ../lgbm_aligned/predict_all_B.py > predict_log.txt 2>&1 || { log "predict failed"; exit 1; }
log "prepare"
python -u prepare_L.py --pred ../lgbm_aligned/results/preds_L_11.parquet > work_prepare_log.txt 2>&1 || { log "prepare failed"; exit 1; }
log "replay"
python -u run_L.py --policies history,current,15,30,60,120 > run_log.txt 2>&1 || { log "replay failed"; exit 1; }
log "demo"
python -u build_demo_L.py > demo_log.txt 2>&1 || { log "demo failed"; exit 1; }
log "done"
