#!/bin/bash
# Aligned evaluation (ST-GNN protocol), overnight run. Order: most needed first.
#   1 smoke test (tiny, catches errors before the long runs)
#   2 FINAL: 66 features, 6 M train rows, 15/30/60/120 min, persistence + historical average
#   3 FINAL re-applied every 15 min for the downstream uses (dispatch lists, fleet, demo)
#   4 fleet simulation on Nov 1-29
#   5 ablation M0..M5 and leave-one-out, 2 M train rows, 15/30/60 min
cd "$(dirname "$0")"
set -e
log() { echo "$(date '+%m-%d %H:%M:%S') $*" | tee -a results/run_log.txt; }

log "smoke"
python -u train_B.py --tag smoke --variants M0 --horizons 15 --train_rows 200000 --rounds 20 --baselines > results/smoke_log.txt 2>&1
log "FINAL"
python -u train_B.py --tag FINAL --variants FINAL --horizons 15,30,60,120 --train_rows 6000000 \
  --cls_lr 0.05 --patience 100 --rounds 4000 --baselines > results/final_log.txt 2>&1
log "features every 15 min for the test month"
python -u build_features_B.py 2026-11-01 2026-11-30 nov15 3 > work/features_nov15_log.txt 2>&1
log "predict15"
python -u predict15_B.py > results/predict15_log.txt 2>&1
log "fleet"
python -u fleet_sim_B.py --model FINAL --horizons 15,30,60 > results/fleet_log.txt 2>&1
log "ablation"
python -u train_B.py --tag ablation --variants M0,M1,M2,M3,M4,M4-B,M4-C,M4-D,M5 --horizons 15,30,60 \
  --train_rows 2000000 > results/ablation_log.txt 2>&1
log "done"
