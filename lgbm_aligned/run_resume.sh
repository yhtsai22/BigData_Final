#!/bin/bash
# Resume after the interrupted overnight run: FINAL at 60 / 120 min, then the ablation. Fleet and demo now follow the
# team's rebalancing project (github.com/SkyUwU/youbike_rebalancing), so fleet_sim_B / predict15_B are not run here.
cd "$(dirname "$0")"
log() { echo "$(date '+%m-%d %H:%M:%S') $*" >> results/run_log.txt; }
log "resume FINAL 60,120"
python -u train_B.py --tag FINAL --variants FINAL --horizons 60,120 --train_rows 6000000 \
  --cls_lr 0.05 --patience 100 --rounds 4000 --baselines --append > results/final_log2.txt 2>&1 || { log "FINAL failed"; exit 1; }
log "ablation"
python -u train_B.py --tag ablation --variants M0,M1,M2,M3,M4,M4-B,M4-C,M4-D,M5 --horizons 15,30,60 \
  --train_rows 2000000 > results/ablation_log.txt 2>&1 || { log "ablation failed"; exit 1; }
log "done"
