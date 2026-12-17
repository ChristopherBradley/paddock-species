#!/bin/bash
# waiter A: composites -> fx2 SAM job
( L=/scratch/xe2/cb8590/paddock-species-logs
  until [ -f $L/178485124.gadi-pbs.OU ] && [ -f $L/178485126.gadi-pbs.OU ]; do sleep 60; done
  cd /home/147/cb8590/Projects/paddock-species/src/paddocks
  echo "fx2 $(qsub -N fx2 -l walltime=00:45:00 -v RUNFILE=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/aois/fix_runs2.txt bench/bench_sam.pbs)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt
  echo "fx2 submitted $(date)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/waiters.log ) &
# waiter B: fx1 -> predict on ov2000 and p9 polygons
( L=/scratch/xe2/cb8590/paddock-species-logs
  until [ -f $L/178485182.gadi-pbs.OU ]; do sleep 60; done
  cd /home/147/cb8590/Projects/paddock-species/src/paddocks
  for arm in ov2000:8GB:03:00:00 p9:8GB:02:00:00; do IFS=: read name mem h m s <<< "$arm"; mkdir -p /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name
    echo "pred_fx_$name $(qsub -q normalbw -l mem=$mem -l walltime=$h:$m:$s -N pred_$name -v "AOIS=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/aois/$name.csv,POLYDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/fx_$name,MODEL=/scratch/xe2/cb8590/paddock-species-data/derived/models/group3_map_sharma6.joblib,OUT=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name/pred.gpkg,EXTRA_ARGS=--max-area-ha 300 --crop-gate-amp 0.35 --crop-gate-shape /scratch/xe2/cb8590/paddock-species-data/derived/models/phenology_gate.joblib --shape-gate-skip-classes Canola Cereal Legume --yield-model /scratch/xe2/cb8590/paddock-species-data/derived/models/cereal_yield.joblib --zarr-out /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name/pred.zarr" bench/bench_predict.pbs)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt; done
  echo "fx1 predicts submitted $(date)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/waiters.log ) &
wait
