#!/usr/bin/env bash
# Runs the steps after the main train.py run, in order. Logs go to results/after_log.txt.
set -e
cd "$(dirname "$0")"
echo "start $(date +%H:%M)"
python -u -W ignore train.py --variants M5 --tag _M5 --train_rows 2000000 --val_rows 500000
echo "M5 done $(date +%H:%M)"
python -u -W ignore baseline_linear.py
echo "linear done $(date +%H:%M)"
python -u -W ignore fleet_sim.py --model M5 --horizons 15,30,60
echo "fleet done $(date +%H:%M)"
python -u -W ignore analyze.py > results/analyze_log.txt
echo "analyze done $(date +%H:%M)"
python -u -W ignore export_demo.py --model M5 --days 2026-11-24,2026-11-28
echo "export done $(date +%H:%M)"
