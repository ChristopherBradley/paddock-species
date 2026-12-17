#!/bin/bash
# Waits for the three predict-only top-up jobs, scores both products at the test sites
# (per year + pooled), then writes output/VALIDATION_9KM.md. Aggregate only in the report.
L=/scratch/xe2/cb8590/paddock-species-logs
B=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu
V=$B/validation
PY=/g/data/xe2/John/geospatenv/bin/python
REPO=/home/147/cb8590/Projects/paddock-species
for n in val_top9_2023 val_top3_2023 val_top3_2024; do
  J=$(grep "^$n " $B/jobs.txt | tail -1 | awk '{print $2}' | cut -d. -f1)
  until [ -f $L/$J.gadi-pbs.OU ]; do sleep 120; done
  echo "$n ($J) finished $(date): $(grep -E 'Exit Status|done in' $L/$J.gadi-pbs.OU | tr -s ' ' | tr '\n' ';')" >> $V/waiter.log
done
cd $REPO/src/paddocks
ev() { # ev <name> <aois> <year-or-pooled> <pred globs...>
  local name=$1 aois=$2 y=$3; shift 3
  local yr=""; [ "$y" != "pooled" ] && yr="--year $y"
  $PY eval_map_at_sites.py --sites $V/sites_SENSITIVE.csv --pred "$@" --aois $aois $yr --name $name \
      --out-json $V/${name%%_*}_$y.json --out-sites $V/${name%%_*}_${y}_sites_SENSITIVE.csv > $V/${name%%_*}_$y.log 2>&1 \
      || echo "EVAL FAILED $name" >> $V/waiter.log
}
for y in 2023 2024; do
  ev eval3_prod3 $V/aois3_$y.csv $y "$V/pred3_$y/p_*.gpkg"
  ev eval9_p9_3577 $V/aois9_$y.csv $y "$V/pred9_$y/p_*.gpkg"
done
ev eval3_prod3 $V/aois3_2024.csv pooled "$V/pred3_2023/p_*.gpkg" "$V/pred3_2024/p_*.gpkg"
ev eval9_p9_3577 $V/aois9_2024.csv pooled "$V/pred9_2023/p_*.gpkg" "$V/pred9_2024/p_*.gpkg"
echo "evals done $(date)" >> $V/waiter.log
# the block-arm geometry scoring runs separately; give it up to 2 h to land, then report regardless
for i in $(seq 1 60); do grep -q '"p9_3577"' $B/decision/geometry_decision.json 2>/dev/null && break; sleep 120; done
$PY bench/validation_report.py --val $V --bench $B --decision $B/decision/geometry_decision.json \
    --out $REPO/output/VALIDATION_9KM.md > $V/report.log 2>&1 && echo "report written $(date)" >> $V/waiter.log \
    || echo "REPORT FAILED $(date) -- see $V/report.log" >> $V/waiter.log
