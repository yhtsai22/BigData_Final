#!/bin/bash
# Add the team's ST-GNN forecasts to the demo once the file arrives.
#   bash add_stgnn.sh /path/to/preds_F_11.parquet
# 1 rider view: ST-GNN columns (replaces the red placeholder)
# 2 dispatch: rebuild the 81 windows with the ST-GNN forecasts, replay persistence and ST-GNN +60, check against the
#   team's results/main.csv (E60 = 2,251,912 if this is the ensemble file), build the persistence-vs-ST-GNN page.
set -e
cd "$(dirname "$0")"
P="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
GNN_PREDS="$P" python -W ignore ../lgbm_aligned/export_demo_rider.py
export YOUBIKE_WORK="$(pwd)/work_gnn"
python -u prepare_L.py --pred "$P" > work_gnn_prepare_log.txt 2>&1
python -u run_L.py --policies history,current,60 --out lgbm_windows.csv
MODEL_LABEL="ST-GNN (Ensemble)" OUT_NAME="YouBike-compare-STGNN.html" python -u build_demo_L.py
cp work_gnn/YouBike-compare-STGNN.html ../lgbm/demo/dispatch/stgnn.html
echo "ST-GNN added to the demo"
