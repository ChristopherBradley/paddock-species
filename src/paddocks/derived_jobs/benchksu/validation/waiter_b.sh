#!/bin/bash
L=/scratch/xe2/cb8590/paddock-species-logs
J=$(grep "^ps_p9_3577 " /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt | tail -1 | awk '{print $2}' | cut -d. -f1)
until [ -f $L/$J.gadi-pbs.OU ]; do sleep 60; done
cd /home/147/cb8590/Projects/paddock-species/src/paddocks; mkdir -p /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_p9_3577
echo "sp_p9_3577 $(qsub -l walltime=01:00:00 -N sp_p9b -v "AOIS=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/aois/p9_3577.csv,OUTDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/tiles_3577,PREDDIR=/scratch/xe2/cb8590/paddock-species-data/derived/benchksu/pred_p9_3577,MODEL=/scratch/xe2/cb8590/paddock-species-data/derived/models/group3_map_sharma6_le2022.joblib,WORKERS=4,SAM_EXTRA=--prompt-image-only --fp16,EXTRA_ARGS=--max-area-ha 300 --crop-gate-amp 0.35 --crop-gate-shape /scratch/xe2/cb8590/paddock-species-data/derived/models/phenology_gate.joblib --shape-gate-skip-classes Canola Cereal Legume --yield-model /scratch/xe2/cb8590/paddock-species-data/derived/models/cereal_yield.joblib" sampredict.pbs)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/jobs.txt
echo "block sampredict submitted $(date)" >> /scratch/xe2/cb8590/paddock-species-data/derived/benchksu/validation/waiter.log
