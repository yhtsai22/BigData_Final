python -u -W ignore fleet_sim.py --model M5 --horizons 15,30,60
echo "fleet done $(date +%H:%M)"
python -u -W ignore analyze.py > results/analyze_log.txt
echo "analyze done $(date +%H:%M)"
python -u -W ignore export_demo.py --model M5 --days 2026-11-24,2026-11-28
echo "export done $(date +%H:%M)"
