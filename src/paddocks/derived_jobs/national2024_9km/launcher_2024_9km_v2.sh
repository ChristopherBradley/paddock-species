#!/bin/bash
# 2024 national run at 9 km, option 2 (user decision 2026-09-10): ONE production-size slice now
# (presegment chunk p000 -> one SAM+predict job on it), measure its SU, project the year; then when
# fewer than 10 shelterbelts jobs remain, start the full run if the projection is <= 4,000 SU,
# otherwise halt for re-evaluation. Milestones -> validation/waiter.log (watched) + $M/launcher.log.
export M=/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km
export YEAR=2024 NCHUNK=60 PS_WALLTIME=10:00:00 PS_MEM=8GB SP_WALLTIME=06:00:00
export PRESEG_EXTRA="--output-crs EPSG:3577" SAM_EXTRA="--prompt-image-only --fp16" SP_NODEP=1
D=/scratch/xe2/cb8590/paddock-species-data/derived; V=$D/benchksu/validation; L=/scratch/xe2/cb8590/paddock-species-logs
SRC=/home/147/cb8590/Projects/paddock-species/src/paddocks; RN=$SRC/run_national.sh; PY=/g/data/xe2/John/geospatenv/bin/python
LOG=$M/launcher.log; CH=$M/chunks; POLY=$M/samgeo
say() { echo "run2024_9km: $*" | tee -a $LOG >> $V/waiter.log; }
note() { echo "$(date +%FT%T) $*" >> $LOG; }
shelter() { ids=$(qstat -u cb8590 2>/dev/null | awk 'NR>5 {print $1}'); [ -z "$ids" ] && { echo 0; return; }; qstat -f $ids 2>/dev/null | grep -c 'Output_Path.*shelterbelts' || true; }
su_of() { grep 'Service Units' $L/$1.gadi-pbs.OU 2>/dev/null | awk '{print $3}'; }
exit_of() { grep 'Exit Status' $L/$1.gadi-pbs.OU 2>/dev/null | awk '{print $3}'; }
counts() { N=$(( $(wc -l < $M/aois.csv) - 1 ))
  NC=$(find $POLY -maxdepth 1 -name '*.tif' ! -name '*_segment.tif' 2>/dev/null | wc -l)
  NS=$(find $POLY -maxdepth 1 -name '*_filt.gpkg' 2>/dev/null | wc -l)
  NP=$(cat $M/pred/sp*/done_stubs.txt 2>/dev/null | sort -u | wc -l)
  QPS=$(qstat -u cb8590 2>/dev/null | grep -c ' ps_p' || true); QSP=$(qstat -u cb8590 2>/dev/null | grep -c ' sp_s' || true); }
mkdir -p $POLY $M/pred; cd $SRC
NT=$(( $(wc -l < $CH/p000.csv) - 1 ))
# ---------------- phase A: the one-chunk production slice ----------------
if [ ! -s $M/pilot_result.txt ]; then
  JPS=$(qsub -l mem=$PS_MEM -l walltime=$PS_WALLTIME -v "AOIS=$CH/p000.csv,OUTDIR=$POLY,PRESEG_EXTRA=$PRESEG_EXTRA" -N ps_p000 presegment.pbs); JPS=${JPS%%.*}
  echo "p000 $JPS" >> $M/chunkjobs.txt
  say "PILOT $(date +%FT%T): presegment ps_p000 submitted ($JPS, $NT parents, normalbw 8 GB, 10 h); SAM+predict follows when its composites land"
  until [ -f $L/$JPS.gadi-pbs.OU ]; do sleep 300; done
  NC0=$($PY -c "import pandas as pd,os; s=pd.read_csv('$CH/p000.csv').stub; print(sum(os.path.exists('$POLY/'+x+'.tif') for x in s))")
  say "PILOT: ps_p000 finished $(date +%H:%M): exit $(exit_of $JPS), $(su_of $JPS) SU, composites $NC0/$NT ($(grep 'presegment:' $L/$JPS.gadi-pbs.OU | tail -1))"
  if [ "$NC0" -lt "$NT" ]; then say "HALT: pilot chunk has $NC0/$NT composites -- needs a human before the SAM+predict job"; exit 1; fi
  out=$(PER_SAM=1 $RN sampredict 2>&1 | tail -1); note "sampredict PER_SAM=1: $out"
  JSP=$(grep '^sp_s0 ' $M/sam/spjobs.txt | tail -1 | awk '{print $2}')
  [ -n "$JSP" ] || { say "HALT: sampredict submitted nothing ($out)"; exit 1; }
  say "PILOT: SAM+predict sp_s0 submitted ($JSP, $NT parents, gpuvolta 11 workers, 6 h)"
  until [ -f $L/$JSP.gadi-pbs.OU ]; do sleep 300; done
  NP0=$(sort -u $M/pred/sp0/done_stubs.txt 2>/dev/null | wc -l)
  SUPS=$(su_of $JPS); SUSP=$(su_of $JSP); EX=$(exit_of $JSP)
  read -r PROJ PERT SPT <<< "$($PY - <<PYEOF
n=$NT; sups=float("$SUPS" or 0); susp=float("$SUSP" or 0); np_=$NP0
per_tile = (sups + susp) / max(np_, 1)
print(round(per_tile * 15968 + 50), round(per_tile, 4), round(susp / max(np_, 1), 4))
PYEOF
)"
  echo "ps_p000 $JPS $SUPS SU composites $NC0/$NT; sp_s0 $JSP $SUSP SU exit $EX predicted $NP0/$NT; per tile $PERT SU (sp $SPT); projected year $PROJ SU" > $M/pilot_result.txt
  say "PILOT RESULT $(date +%FT%T): $(cat $M/pilot_result.txt) | orchestrator: $(grep 'done in' $L/$JSP.gadi-pbs.OU | tail -1)"
  if [ "$EX" != "0" ] || [ "$NP0" -lt "$NT" ]; then say "HALT: pilot SAM+predict exit $EX, $NP0/$NT predicted -- needs a human"; exit 1; fi
fi
PROJ=$(grep -o 'projected year [0-9]*' $M/pilot_result.txt | awk '{print $3}')
# ---------------- gate 3: shelterbelts queue below 10 ----------------
last=0
while :; do sb=$(shelter); [ "$sb" -lt 10 ] && break
  now=$(date +%s); if [ $((now - last)) -ge 3600 ]; then say "waiting for gate 3: $sb shelterbelts jobs ($(date +%H:%M)); pilot projection $PROJ SU"; last=$now; fi
  sleep 600; done
if [ "$PROJ" -gt 4000 ]; then say "HALT: projection $PROJ SU > 4,000 with the queue now at $sb shelterbelts jobs -- re-evaluate compute options before the full run"; exit 2; fi
say "LAUNCH $(date +%FT%T): projection $PROJ SU <= 4,000 and $sb shelterbelts jobs in queue -> full 2024 run (presegment remaining chunks; sampredict PER_SAM=4)"
export PER_SAM=4
# ---------------- full run ----------------
ps_pass=0; ps_stuck=0; last_nc=-1; last_np=-1; sp_stuck=0; merged=0; bounded=0; last_prog=0
while :; do
  counts
  if [ "$NC" -lt "$N" ] && [ "$QPS" -eq 0 ]; then
    if [ "$NC" -eq "$last_nc" ]; then ps_stuck=$((ps_stuck + 1)); else ps_stuck=0; fi; last_nc=$NC
    if [ $ps_stuck -ge 3 ]; then say "HALT: composites stuck at $NC/$N after 3 presegment passes with no live job -- needs a human (repair?)"; exit 1; fi
    out=$($RN presegment 2>&1 | tail -1); ps_pass=$((ps_pass + 1)); say "presegment pass $ps_pass ($NC/$N composites): $out"
  fi
  if [ "$NP" -lt "$N" ]; then
    out=$($RN sampredict 2>&1 | tail -1); note "sampredict: $out"
    case "$out" in *": 0 submitted,"*) ;; *) say "sampredict: $out";; esac
    if [ "$QSP" -eq 0 ] && [ "$NC" -eq "$N" ]; then
      if [ "$NP" -eq "$last_np" ]; then sp_stuck=$((sp_stuck + 1)); else sp_stuck=0; fi
      if [ $sp_stuck -ge 4 ]; then say "HALT: predicted stuck at $NP/$N with all composites built and no live sp job -- needs a human"; exit 1; fi
    fi
    last_np=$NP
  fi
  if [ "$NP" -ge "$N" ] && [ "$NS" -ge "$N" ]; then
    if [ $merged -eq 0 ]; then out=$($RN merge 2>&1 | tail -2 | tr '\n' ' '); merged=1; say "all $N tiles predicted; merge submitted: $out"
    elif [ -s $M/national_2024_crops.gpkg ] && [ $bounded -eq 0 ] && ! qstat -u cb8590 2>/dev/null | grep -q 'merge_nat'; then
      out=$($RN boundary 2>&1 | tail -1); bounded=1; say "merged file ready; boundary submitted: $out"
    elif [ $bounded -eq 1 ] && [ -s $M/national_2024_crops_merged.gpkg ] && ! qstat -u cb8590 2>/dev/null | grep -q 'boundary_n'; then
      $RN summary > $M/summary_2024.txt 2>&1; su=$($RN cost 2>/dev/null | tail -1)
      say "RUN COMPLETE $(date +%FT%T): merged + boundary done; summary in $M/summary_2024.txt; $su"; exit 0
    fi
  fi
  now=$(date +%s); if [ $((now - last_prog)) -ge 7200 ]; then
    say "progress $(date +%H:%M): composites $NC/$N, segmented $NS/$N, predicted $NP/$N; queue ps=$QPS sp=$QSP; shelterbelts=$(shelter); $($RN cost 2>/dev/null | tail -1)"; last_prog=$now; fi
  sleep 900
done
