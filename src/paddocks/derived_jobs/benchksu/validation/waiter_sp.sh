#!/bin/bash
L=/scratch/xe2/cb8590/paddock-species-logs
until [ -f $L/178505610.gadi-pbs.OU ] && [ -f $L/178505611.gadi-pbs.OU ] && [ -f $L/178505612.gadi-pbs.OU ] && [ -f $L/178505613.gadi-pbs.OU ]; do sleep 90; done
cd /home/147/cb8590/Projects/paddock-species/src/paddocks
for y in 2023 2024; do mkdir -p /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/pred9_$y
  echo "val_sp9_$y $(qsub -l walltime=02:00:00 -N vsp9_$y -v "AOIS=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/aois9_$y.csv,OUTDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/tiles9,PREDDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/pred9_$y,MODEL=/scratch/xe2/cb8590/paddock-species-data/derived/models/group3_map_sharma6_le2022.joblib,WORKERS=11,SAM_EXTRA=--prompt-image-only --fp16,EXTRA_ARGS=--max-area-ha 300 --crop-gate-amp 0.35 --crop-gate-shape /scratch/xe2/cb8590/paddock-species-data/derived/models/phenology_gate.joblib --shape-gate-skip-classes Canola Cereal Legume --yield-model /scratch/xe2/cb8590/paddock-species-data/derived/models/cereal_yield.joblib" sampredict.pbs)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt
done
echo "sampredict submitted $(date)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/waiter.log
