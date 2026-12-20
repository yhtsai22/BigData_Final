#!/usr/bin/env bash
# Experiment A chain (CPU only). Waits for build_grid_A.py to finish, then profile -> features -> 4 training runs.
set -e
cd "$(dirname "$0")"
until grep -q "N, T =" work/grid_log.txt 2>/dev/null; do sleep 20; done
echo "grid done $(date +%H:%M)"
python -u -I -W ignore build_profile_A.py > work/profile_log.txt 2>&1
echo "profile done $(date +%H:%M)"
python -u -I -W ignore build_features_A.py 2026-06-01 2026-09-01 jun_aug > work/features_jun_aug_log.txt 2>&1
echo "features jun_aug done $(date +%H:%M)"
python -u -I -W ignore build_features_A.py 2026-09-01 2026-12-01 sep_nov > work/features_sep_nov_log.txt 2>&1
echo "features sep_nov done $(date +%H:%M)"
python -u -W ignore train_A.py --tag R  --profile ../lgbm/work --files sep_nov > results/log_R.txt 2>&1
echo "R done $(date +%H:%M)"
python -u -W ignore train_A.py --tag A0 --files sep_nov > results/log_A0.txt 2>&1
echo "A0 done $(date +%H:%M)"
python -u -W ignore train_A.py --tag A  --files jun_aug,sep_nov --train_start 2026-06-01 > results/log_A.txt 2>&1
echo "A done $(date +%H:%M)"
python -u -W ignore train_A.py --tag A+ --files jun_aug,sep_nov --train_start 2026-06-01 --train_rows 0 > results/log_Aplus.txt 2>&1
echo "A+ done $(date +%H:%M)"
