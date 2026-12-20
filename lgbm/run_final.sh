#!/usr/bin/env bash
# Final integrated run: M5 features, every training row, classifier lr 0.05, then fleet simulation, analysis, demo.
set -e
cd "$(dirname "$0")"
echo "start $(date +%H:%M)"
python -u -W ignore train.py --variants FINAL --tag _FINAL --train_rows 100000000 --val_rows 1000000 --cls_lr 0.05 --patience 100 --rounds 4000
echo "final model done $(date +%H:%M)"
python -u -W ignore fleet_sim.py --model FINAL --horizons 15,30,60
echo "fleet done $(date +%H:%M)"
python -u -W ignore analyze.py > results/analyze_log.txt
echo "analyze done $(date +%H:%M)"
python -u -W ignore export_demo.py --model FINAL --days 2026-11-24,2026-11-28
echo "export done $(date +%H:%M)"
