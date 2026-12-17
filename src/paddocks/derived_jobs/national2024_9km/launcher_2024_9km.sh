#!/bin/bash
# Launcher for the 2024 national run at 9 km (user decision 2026-09-10): waits until fewer than
# 10 shelterbelts jobs are in the queue, then drives presegment -> sampredict -> merge ->
# boundary -> summary through run_national.sh, re-running the idempotent stages every cycle.
# Halts (and says so) instead of looping on a stage that stops making progress.
# Progress lines go to validation/waiter.log (watched by the session) and to $M/launcher.log.
export M=/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km
export YEAR=2024 NCHUNK=60 PER_SAM=4 PS_WALLTIME=10:00:00 PS_MEM=8GB SP_WALLTIME=06:00:00
export PRESEG_EXTRA="--output-crs EPSG:3577" SAM_EXTRA="--prompt-image-only --fp16" SP_NODEP=1
D=/scratch/xe2/cb8590/paddock-species-data/derived; V=$D/benchksu/validation; L=/scratch/xe2/cb8590/paddock-species-logs
RN=/home/147/cb8590/Projects/paddock-species/src/paddocks/run_national.sh
PY=/g/data/xe2/John/geospatenv/bin/python
LOG=$M/launcher.log
say() { echo "run2024_9km: $*" | tee -a $LOG >> $V/waiter.log; }
note() { echo "$(date +%FT%T) $*" >> $LOG; }
shelter() { ids=$(qstat -u cb8590 2>/dev/null | awk 'NR>5 {print $1}'); [ -z "$ids" ] && { echo 0; return; }; qstat -f $ids 2>/dev/null | grep -c 'Output_Path.*shelterbelts' || true; }
counts() { N=$(( $(wc -l < $M/aois.csv) - 1 ))
  NC=$(find $M/samgeo -maxdepth 1 -name '*.tif' ! -name '*_segment.tif' 2>/dev/null | wc -l)
  NS=$(find $M/samgeo -maxdepth 1 -name '*_filt.gpkg' 2>/dev/null | wc -l)
  NP=$(cat $M/pred/sp*/done_stubs.txt 2>/dev/null | sort -u | wc -l)
  QPS=$(qstat -u cb8590 2>/dev/null | grep -c ' ps_p' || true); QSP=$(qstat -u cb8590 2>/dev/null | grep -c ' sp_s' || true); }
mkdir -p $M/samgeo $M/pred
sleep 120
# ---- gate 3: wait for the shelterbelts queue to drain below 10 jobs ----
last=0
while :; do sb=$(shelter); if [ "$sb" -lt 10 ]; then break; fi
  now=$(date +%s); if [ $((now - last)) -ge 3600 ]; then say "waiting for gate 3: $sb shelterbelts jobs in queue ($(date +%H:%M))"; last=$now; fi
  sleep 600; done
say "LAUNCH $(date +%FT%T): $sb shelterbelts jobs in queue (<10). presegment NCHUNK=$NCHUNK PS_WALLTIME=$PS_WALLTIME; sampredict PER_SAM=$PER_SAM SP_NODEP=1"
# ---- stages ----
ps_pass=0; ps_stuck=0; last_nc=-1; last_np=-1; sp_stuck=0; merged=0; bounded=0; last_prog=0
while :; do
  counts
  # presegment: keep submitting until every composite exists; a pass that submits nothing while
  # composites are still missing and no ps job is live means failures -> at most 3 such passes
  if [ "$NC" -lt "$N" ] && [ "$QPS" -eq 0 ]; then
    if [ "$NC" -eq "$last_nc" ]; then ps_stuck=$((ps_stuck + 1)); else ps_stuck=0; fi; last_nc=$NC
    if [ $ps_stuck -ge 3 ]; then say "HALT: composites stuck at $NC/$N after 3 presegment passes with no live job -- needs a human (repair?)"; exit 1; fi
    out=$($RN presegment 2>&1 | tail -1); ps_pass=$((ps_pass + 1)); note "presegment pass $ps_pass: $out"; say "presegment pass $ps_pass ($NC/$N composites): $out"
  fi
  # sampredict: submit every group whose composites are complete and that is neither done nor live
  if [ "$NP" -lt "$N" ]; then
    out=$($RN sampredict 2>&1 | tail -1); note "sampredict: $out"
    case "$out" in *" 0 submitted,"*) ;; *) say "sampredict: $out";; esac
    if [ "$QSP" -eq 0 ] && [ "$NC" -eq "$N" ]; then
      if [ "$NP" -eq "$last_np" ]; then sp_stuck=$((sp_stuck + 1)); else sp_stuck=0; fi
      if [ $sp_stuck -ge 4 ]; then say "HALT: predicted stuck at $NP/$N with all composites built and no live sp job -- needs a human"; exit 1; fi
    fi
    last_np=$NP
  fi
  # merge -> boundary -> summary once everything is predicted
  if [ "$NP" -ge "$N" ] && [ "$NS" -ge "$N" ]; then
    if [ $merged -eq 0 ]; then out=$($RN merge 2>&1 | tail -2 | tr '\n' ' '); merged=1; say "all $N tiles predicted; merge submitted: $out"
    elif [ -s $M/national_2024_crops.gpkg ] && [ $bounded -eq 0 ] && ! qstat -u cb8590 2>/dev/null | grep -q 'merge'; then
      out=$($RN boundary 2>&1 | tail -1); bounded=1; say "merged file ready; boundary submitted: $out"
    elif [ $bounded -eq 1 ] && [ -s $M/national_2024_crops_merged.gpkg ] && ! qstat -u cb8590 2>/dev/null | grep -q 'boundary'; then
      $RN summary > $M/summary_2024.txt 2>&1; su=$($RN cost 2>/dev/null | tail -1)
      say "RUN COMPLETE $(date +%FT%T): merged + boundary done; summary in $M/summary_2024.txt; $su"; exit 0
    fi
  fi
  now=$(date +%s); if [ $((now - last_prog)) -ge 7200 ]; then
    say "progress $(date +%H:%M): composites $NC/$N, segmented $NS/$N, predicted $NP/$N; queue ps=$QPS sp=$QSP; shelterbelts=$(shelter); $($RN cost 2>/dev/null | tail -1)"; last_prog=$now; fi
  sleep 900
done
