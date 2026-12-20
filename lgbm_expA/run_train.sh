#!/usr/bin/env bash
# Experiment A training runs (grid, profile and features already built by run_all.sh). CPU only.
set -e
cd "$(dirname "$0")"
for spec in "R --profile ../lgbm/work --files sep_nov" "A0 --files sep_nov" \
            "A --files jun_aug,sep_nov --train_start 2026-06-01" \
            "A+ --files jun_aug,sep_nov --train_start 2026-06-01 --train_rows 0"; do
  set -- $spec; tag=$1; shift
  python -u -W ignore train_A.py --tag "$tag" "$@" > "results/log_${tag/+/plus}.txt" 2>&1
  echo "$tag done $(date +%H:%M)"
done
