#!/bin/bash
# Add the team's ST-GNN forecasts to the demo once the file arrives.
#   bash add_stgnn.sh /path/to/preds_F_11.parquet
# 1 rider view: ST-GNN columns (replaces the red placeholder)
# 2 dispatch: rebuild the 81 windows with the ST-GNN forecasts, replay persistence and ST-GNN +60, check the totals
#   against the team's results/main.csv (E60 = 2,251,912 for the ensemble file), fill the ST-GNN panel.
set -e
cd "$(dirname "$0")"
P="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
GNN_PREDS="$P" python -W ignore ../lgbm_aligned/export_demo_rider.py
export YOUBIKE_WORK="$(pwd)/work_gnn"
python -u prepare_L.py --pred "$P" > work_gnn_prepare_log.txt 2>&1
python -u run_L.py --policies history,current,60 --out lgbm_windows.csv
python - <<'PY'
import pandas as pd
w = pd.read_csv("work_gnn/lgbm_windows.csv"); t = pd.read_csv("../../repos/youbike_rebalancing/results/main.csv").set_index("policy")
got = int(w[w.policy == "L60"].total.sum())
print("ST-GNN +60 total:", got, " team E60:", int(t.loc["E60", "total"]), " team S60:", int(t.loc["S60", "total"]))
PY
python -W ignore build_demo3.py dump work_gnn work_gnn/panels_gnn.json
python build_demo3.py page work_recv/panels_lgbm.json work_gnn/panels_gnn.json ../lgbm/demo/dispatch/index.html
echo "ST-GNN added to the demo"
