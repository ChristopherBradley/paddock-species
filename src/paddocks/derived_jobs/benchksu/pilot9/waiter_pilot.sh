#!/bin/bash
# Gate-2 pilot: after both presegment jobs land, run SAM+predict co-scheduled on the block, then
# write output/PILOT_9KM_COST.md. Progress lines go to validation/waiter.log (watched).
L=/scratch/xe2/cb8590/paddock-species-logs
D=/scratch/xe2/cb8590/paddock-species-data/derived; B=$D/benchksu; P=$B/pilot9; V=$B/validation
PY=/g/data/xe2/John/geospatenv/bin/python; REPO=/home/147/cb8590/Projects/paddock-species
jid() { grep "^$1 " $B/jobs.txt | tail -1 | awk '{print $2}' | cut -d. -f1; }
for n in pilot_ps_a pilot_ps_b; do J=$(jid $n); until [ -f $L/$J.gadi-pbs.OU ]; do sleep 120; done
  echo "pilot: $n ($J) finished $(date +%H:%M): $(grep -E 'presegment:|Exit Status|Service Units' $L/$J.gadi-pbs.OU | tr -s ' ' | tr '\n' ';')" >> $V/waiter.log; done
nb=$(find $P/tiles -maxdepth 1 -name 'nlum9_2024_*.tif' ! -name '*_segment*' | wc -l)
if [ "$nb" -lt 40 ]; then echo "pilot: only $nb composites built -- NOT submitting SAM+predict" >> $V/waiter.log; exit 1; fi
cd $REPO/src/paddocks
GATES="--max-area-ha 300 --crop-gate-amp 0.35 --crop-gate-shape $D/models/phenology_gate.joblib --shape-gate-skip-classes Canola Cereal Legume --yield-model $D/models/cereal_yield.joblib"
J=$(qsub -l walltime=01:00:00 -N pilot_sp -v "AOIS=$P/pilot_aois.csv,OUTDIR=$P/tiles,PREDDIR=$P/pred,MODEL=$D/models/group3_map_sharma6.joblib,WORKERS=11,SAM_EXTRA=--prompt-image-only --fp16,EXTRA_ARGS=$GATES" sampredict.pbs)
echo "pilot_sp $J" >> $B/jobs.txt; echo "pilot: SAM+predict submitted $J at $(date +%H:%M) on $nb composites" >> $V/waiter.log
J=${J%%.*}; until [ -f $L/$J.gadi-pbs.OU ]; do sleep 120; done
echo "pilot: SAM+predict ($J) finished $(date +%H:%M): $(grep -E 'done in|Exit Status|Service Units' $L/$J.gadi-pbs.OU | tr -s ' ' | tr '\n' ';')" >> $V/waiter.log
$PY bench/pilot_cost.py --pilot $P --jobs $B/jobs.txt --out $REPO/output/PILOT_9KM_COST.md > $P/pilot_cost.log 2>&1 \
  && echo "pilot: PILOT_9KM_COST.md written $(date +%H:%M): $(grep -E '^\- Full national year' $REPO/output/PILOT_9KM_COST.md | cut -c1-200)" >> $V/waiter.log \
  || echo "pilot: COST REPORT FAILED -- see $P/pilot_cost.log" >> $V/waiter.log
