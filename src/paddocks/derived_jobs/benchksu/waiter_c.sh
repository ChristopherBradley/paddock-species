#!/bin/bash
L=/scratch/xe2/cb8590/paddock-species-logs
until grep -q "^fx2 " /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt; do sleep 60; done
JID=$(grep "^fx2 " /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt | tail -1 | awk '{print $2}' | cut -d. -f1)
until [ -f $L/$JID.gadi-pbs.OU ]; do sleep 60; done
cd /home/147/cb8590/Projects/paddock-species/src/paddocks
for arm in ov2500:8GB:03:00:00 p9ov1000:12GB:02:00:00 p9ov2000:16GB:02:00:00; do IFS=: read name mem h m s <<< "$arm"; mkdir -p /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name
  echo "pred_fx_$name $(qsub -q normalbw -l mem=$mem -l walltime=$h:$m:$s -N pred_$name -v "AOIS=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/aois/$name.csv,POLYDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/fx_$name,MODEL=/scratch/xe2/cb8590/paddock-species-data/derived/models/group3_map_sharma6.joblib,OUT=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name/pred.gpkg,EXTRA_ARGS=--max-area-ha 300 --crop-gate-amp 0.35 --crop-gate-shape /scratch/xe2/cb8590/paddock-species-data/derived/models/phenology_gate.joblib --shape-gate-skip-classes Canola Cereal Legume --yield-model /scratch/xe2/cb8590/paddock-species-data/derived/models/cereal_yield.joblib --zarr-out /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_fx_$name/pred.zarr" bench/bench_predict.pbs)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt; done
echo "fx2 predicts submitted $(date)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/waiters.log
