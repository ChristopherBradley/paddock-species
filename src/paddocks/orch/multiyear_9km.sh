#!/bin/bash
# The national crop-type map at 9 km for every year that is not 2024, driven as ONE run.
#
# WHY THIS RUNS AS A PBS JOB AND NOT ON A LOGIN NODE. NCI sets KillUserProcesses=yes, so every
# process in an SSH session's cgroup scope dies when that session ends -- nohup and setsid do not
# escape it, and that is exactly how the 2024 launcher died twice on 2026-09-10. A compute node
# can both qsub and see its own jobs in qstat (verified 2026-09-12, job 178839997), so the
# orchestrator lives inside a normalbw job that resubmits itself before its walltime runs out.
# It costs 1.25 SU/h -- about 30 SU a day, ~0.15 % of the run -- to make the run independent of
# any interactive session.
#
# EVERYTHING IS RECOMPUTED FROM DISK EVERY PASS. There is no in-memory progress state, so killing
# this job at any moment and starting it again loses nothing: every stage of run_national.sh is
# idempotent and skips work that already exists.
#
# TUNING WITHOUT A RESTART: $ORCH/config is sourced at the top of every pass.
# STOPPING: `touch $ORCH/STOP` -- the loop exits cleanly at the next pass, leaving live PBS jobs
# to finish. `touch $ORCH/HALT` additionally means "something is wrong"; the loop stops SUBMITTING
# but keeps reporting.
set -uo pipefail        # deliberately NOT -e: one failed qstat must never end a multi-day run

ORCH=/scratch/xe2/cb8590/paddock-species-data/derived/orch   # state; the code is in CODE
CODE=/home/147/cb8590/Projects/paddock-species/src/paddocks/orch
D=/scratch/xe2/cb8590/paddock-species-data/derived
SRC=/home/147/cb8590/Projects/paddock-species/src/paddocks
RN=$SRC/run_national.sh
PY=/g/data/xe2/John/geospatenv/bin/python
L=/scratch/xe2/cb8590/paddock-species-logs
GD=/g/data/xe2/cb8590/paddock-species-national-9km
LOG=$ORCH/orch.log

# ---- defaults; $ORCH/config overrides any of them, and is re-read every pass ----
YEARS="2023 2022 2025 2021 2020 2019 2018 2017"
MAXQ=190          # ceiling on TOTAL jobs of this user in the queue (PBS refuses releases near 200)
PSCAP=64          # ceiling on CONCURRENT presegment jobs -- the DEA datacube pooler, not PBS
MAXACTIVE=3       # years that may be worked on in one pass (bounds the per-pass python startups)
POLL=600
INODE_MIN=120000  # halt submitting below this many free scratch inodes
COST_REF=2538     # SU for one national year, measured on the 2024 9 km run
COST_TOL=1.35     # halt when billed SU exceeds this multiple of the measured-progress expectation
WALL_SOFT=$(( 22 * 3600 ))   # resubmit self after this long, inside a 24 h walltime

mkdir -p $ORCH $GD
[ -f $ORCH/config ] && . $ORCH/config

t0_file=$ORCH/started_at
[ -f $t0_file ] || date +%s > $t0_file
T0=$(cat $t0_file)
JOB_T0=$(date +%s)

say()  { echo "$(date +%FT%T) $*" | tee -a $LOG; }
note() { echo "$(date +%FT%T) $*" >> $LOG; }

# ---- one qstat per pass, reused by every guard below ----
qsnap() {
    QW=$(qstat -u cb8590 -w 2>/dev/null | awk 'NR>5')
    if [ -z "$QW" ]; then NQ=0; : > $ORCH/.qnames
    else NQ=$(printf '%s\n' "$QW" | grep -c .); printf '%s\n' "$QW" | awk '{print $4}' > $ORCH/.qnames; fi
    NPS=$(grep -cE '_ps_p[0-9]+$' $ORCH/.qnames); NPS=${NPS:-0}
    NSP=$(grep -cE '_sp_s[0-9]+$' $ORCH/.qnames); NSP=${NSP:-0}
}
live() { grep -qx "$1" $ORCH/.qnames 2>/dev/null; }

# ---- per-year environment. JOBPFX keeps years apart in qstat, which is what makes concurrent
#      years safe: run_national.sh's "is this piece already in flight?" guards match job NAMES.
yenv() {
    Y=$1
    export YEAR=$Y M=$D/national${Y}_9km JOBPFX="y${Y:2:2}_"
    export GRID_FROM=2024_9km NCHUNK=60
    # PER_SAM sizes each GPU job. 4 chunks (~1,064 tiles) was right for the 2024 run, which
    # measured 11.7-13.6 s/tile and so finished a group in ~3.6 h inside a 6 h walltime. THIS run
    # measures ~18.5 s/tile, which puts a 1,064-tile group at ~5.5 h plus startup -- close enough
    # to the wall that many jobs are killed near the end and have to be resubmitted to finish.
    # Halving the group to ~532 tiles puts it at ~2.7 h (3.8 h even at the worst observed 26
    # s/tile), removes the wall-hit risk entirely, doubles the number of schedulable units so they
    # backfill into a contended gpuvolta far more easily, and costs only one extra model-load
    # startup per group.
    #
    # ONLY FOR YEARS THAT HAVE NOT STARTED. Group k covers chunks [PER_SAM*k, PER_SAM*k+PER_SAM-1],
    # so changing PER_SAM re-cuts the membership: a tile already predicted under the old grouping
    # would sit in a different group's pred dir, its done_stubs.txt would not list it, and it would
    # be predicted a second time. 2023 and 2022 are already running at 4 and stay there.
    # STICKY PER YEAR. The group size is recorded the first time a year is seen and never re-derived.
    # The old test (`spjobs.txt` non-empty -> legacy size) keyed on a file the year's OWN first
    # submission creates, so every year flipped to the legacy size on its second pass (2026-09-13).
    mkdir -p $M/sam
    [ -s $M/sam/per_sam ] || echo "${PER_SAM_NEW:-4}" > $M/sam/per_sam
    export PER_SAM=$(cat $M/sam/per_sam)
    # Walltimes are config-overridable because they are a SCHEDULING lever, not just a safety
    # margin: NCI bills walltime USED, so asking for less costs nothing, and on a contended queue a
    # shorter request backfills into gaps a longer one cannot fit. On 2026-09-12 gpuvolta held 419
    # running and 441 queued jobs across all users while every one of our SAM+predict jobs asked for
    # 6 h to do ~3.6 h of work. Every stage is idempotent, so a job killed at walltime just resumes
    # in the next pass -- the downside of asking for too little is one requeue, not lost work.
    export PS_WALLTIME=${PS_WALLTIME_CFG:-10:00:00} PS_MEM=${PS_MEM_CFG:-8GB}
    # Walltime has to follow group size, because the two are no longer the same across years.
    # Measured 2026-09-13: a PER_SAM=4 group of 2023 used 05:01-05:56 of a 6 h request -- sp2
    # finished with FOUR MINUTES to spare -- and three groups that still carried an earlier 4:30
    # request were killed at the wall (exit -29) about 60 % done, burning ~490 SU that had to be
    # re-earned. A PER_SAM=2 group is half that, ~2.7-3.5 h. So 8 h for the big legacy groups and
    # 5 h for the small ones: billed on use, so the longer request costs nothing but scheduling,
    # and keeping the many small jobs at 5 h preserves their backfill advantage.
    if [ "${PER_SAM}" -ge 4 ]; then export SP_WALLTIME=${SP_WALLTIME_BIG:-08:00:00}
    else export SP_WALLTIME=${SP_WALLTIME_SMALL:-05:00:00}; fi
    export PRESEG_EXTRA="--output-crs EPSG:3577"
    export SAM_EXTRA="--prompt-image-only --fp16"
    export PREDICT_EXTRA="--no-zarr"
    export SP_NODEP=1
}

counts() {   # N NC NS NP for the current $M
    N=$(( $(wc -l < $M/aois.csv 2>/dev/null || echo 1) - 1 ))
    NC=$(find $M/samgeo -maxdepth 1 -name '*.tif' ! -name '*_segment.tif' 2>/dev/null | wc -l)
    NS=$(find $M/samgeo -maxdepth 1 -name '*_filt.gpkg' 2>/dev/null | wc -l)
    NP=$(cat $M/pred/sp*/done_stubs.txt 2>/dev/null | sort -u | wc -l)
}

# Append this year's submitted job ids to a ledger that survives passes. run_national.sh's
# `presegment` DELETES $M/chunkjobs.txt at the start of every pass, so that file alone names only
# the last pass's jobs and would undercount the year's cost; the ledger is a dedup'd union.
ledger() {
    # THE LIVE QUEUE IS THE PRIMARY SOURCE, not chunkjobs.txt. `presegment` opens with
    # `rm -f $M/chunkjobs.txt` and then re-adds only what THIS pass submitted, so a pass that
    # submits nothing (every chunk already live) leaves the file empty or absent and the ids are
    # gone. That is exactly what happened to 2023's first 60 jobs. Harvesting job ids by name
    # prefix from qstat cannot be erased that way, and JOBPFX makes the prefix unambiguous.
    #
    # NO `&&` AFTER THE PIPELINE EITHER. Under `set -o pipefail` an empty `grep` exits 1, which
    # short-circuited the `mv` and left the ledger unwritten -- silently, and the cost HALT guard
    # reads these ledgers, so it would never have fired.
    { awk '{print $2}' $M/chunkjobs.txt 2>/dev/null
      awk '{print $2}' $M/sam/spjobs.txt 2>/dev/null
      qstat -u cb8590 -w 2>/dev/null | awk -v p="^${JOBPFX}" 'NR>5 && $4 ~ p {print $1}'
      cat $ORCH/ledger_$1.txt 2>/dev/null
    } | sed 's/\..*//' | grep -E '^[0-9]+$' | sort -u > $ORCH/.led.$$ || true
    if [ -s $ORCH/.led.$$ ]; then mv -f $ORCH/.led.$$ $ORCH/ledger_$1.txt; else rm -f $ORCH/.led.$$; fi
}
add_job() { echo "$2" | sed 's/\..*//' >> $ORCH/ledger_$1.txt; }

free_inodes() {
    # lquota's xe2/scratch row is: xe2 scratch <used> TiB <quota> TiB <limit> TiB <iUsed> <iQuota> <iLimit>
    # -- free INODES is $10-$9. Inodes, not terabytes, are this run's binding constraint.
    lquota 2>/dev/null | awk '$1=="xe2" && $2=="scratch" {gsub(/,/,"",$9); gsub(/,/,"",$10); print $10-$9}'
}

# ---- one post-prediction stage (merge / boundary / overlaps): submit once, retry once, then halt.
#      `merge` in particular has no guard of its own -- merge_national.pbs opens with `rm -f $OUT`
#      and appends, so two live merges destroy the output. The live-name check is what prevents it.
stage() {   # $1 year  $2 subcommand  $3 expected output  $4 pbs job name
    local y=$1 sc=$2 out=$3 jn=$4 stamp=$ORCH/stamp_${1}_${2} tries out2
    # Live check FIRST: a non-empty output is not a finished one. merge_national.pbs appends chunk by
    # chunk, so with the checks the other way round `boundary` was launched during merge's final
    # write in 2023, 2022 and 2025 (2026-09-13; maps verified complete, saved by PBS start latency).
    live "$jn" && return 1
    [ -s "$out" ] && return 0
    tries=0; [ -f "$stamp" ] && tries=$(grep -c . "$stamp")
    if [ "$tries" -ge 2 ]; then
        say "HALT $y: $sc ran twice (jobs $(tr '\n' ' ' < $stamp)) and $out is still missing"
        touch $ORCH/HALT; return 1
    fi
    out2=$($RN $sc 2>&1)
    local jid; jid=$(printf '%s' "$out2" | grep -oE '[0-9]+\.gadi-pbs' | head -1 | sed 's/\..*//')
    if [ -z "$jid" ]; then
        say "$y $sc: submitted nothing -- $(printf '%s' "$out2" | tail -2 | tr '\n' ' ')"
        return 1
    fi
    echo "$jid" >> "$stamp"; add_job "$y" "$jid"
    say "$y $sc submitted ($jid -> $(basename $out))"
    return 1
}

# ---- the one destructive-looking step: publish the finished year to /g/data and mark it done ----
publish() {
    local y=$1 f ok=1
    for f in national_${y}_crops_final.gpkg national_${y}_crops_final_classified.gpkg \
             national_${y}_crops_final_good.gpkg; do
        [ -s "$M/$f" ] || { ok=0; continue; }
        if [ ! -s "$GD/$f" ] || [ "$(stat -c %s "$M/$f")" != "$(stat -c %s "$GD/$f")" ]; then
            cp -f "$M/$f" "$GD/$f.part" && mv -f "$GD/$f.part" "$GD/$f" || ok=0
        fi
    done
    [ "$ok" = 1 ] && { date +%FT%T > $ORCH/done_$y; say "$y DONE: final gpkgs copied to $GD"; }
}

# ---- single-instance lock --------------------------------------------------------------------
# The recovery instructions in output/MULTIYEAR_9KM_RUN.md say "if in doubt, qsub another one", so a
# second copy has to be harmless. Two live orchestrators would race on the merge/boundary/overlaps
# stamps, and a second `merge` beside a live one is actively destructive: merge_national.pbs opens
# with `rm -f $OUT` and then appends, so it would delete the file the first one is still writing.
# A newcomer therefore waits here until the incumbent's heartbeat goes stale -- which also means a
# crashed or node-failed orchestrator is taken over automatically rather than deadlocking.
ME=${PBS_JOBID:-pid$$}
while [ -f $ORCH/lock ]; do
    read -r holder hb < $ORCH/lock 2>/dev/null || break
    [ "$holder" = "$ME" ] && break
    age=$(( $(date +%s) - ${hb:-0} ))
    if [ "$age" -gt 900 ]; then say "taking over: lock held by $holder, heartbeat ${age}s stale"; break; fi
    say "another orchestrator ($holder) is live (heartbeat ${age}s) -- waiting rather than racing it"
    sleep 120
done
echo "$ME $(date +%s)" > $ORCH/lock
trap 'rm -f $ORCH/lock' EXIT

say "=== orchestrator pass-loop starting (pid $$, PBS ${PBS_JOBID:-none}) years: $YEARS ==="

while :; do
    [ -f $ORCH/config ] && . $ORCH/config
    echo "$ME $(date +%s)" > $ORCH/lock
    [ -f $ORCH/STOP ] && { say "STOP file present -- exiting (live jobs keep running)"; exit 0; }
    halted=0; [ -f $ORCH/HALT ] && halted=1
    qsnap
    FI=$(free_inodes); FI=${FI:-0}
    if [ "$FI" -lt "$INODE_MIN" ] && [ "$halted" = 0 ]; then
        say "HALT: only $FI free inodes on xe2 scratch (floor $INODE_MIN) -- stopping submission"
        touch $ORCH/HALT; halted=1
    fi

    active=0
    STATE_ROWS=""
    for y in $YEARS; do
        yenv $y
        if [ ! -f $M/aois.csv ]; then
            mkdir -p $M
            $RN grid  >> $LOG 2>&1 && $RN chunks >> $LOG 2>&1 && say "$y grid+chunks built"
        fi
        [ -f $M/aois.csv ] || { STATE_ROWS="$STATE_ROWS $y:nogrid"; continue; }
        counts
        if [ -f $ORCH/done_$y ]; then
            STATE_ROWS="$STATE_ROWS $y:done"; continue
        fi
        if [ "$active" -ge "$MAXACTIVE" ]; then
            STATE_ROWS="$STATE_ROWS $y:queued(${NC}/${N}c)"; continue
        fi
        active=$((active + 1))

        if [ "$halted" = 0 ]; then
            # sampredict FIRST: it is 82 % of the cost and the long pole, it only submits groups
            # whose composites already exist, and letting presegment fill the queue first would
            # starve it.
            if [ "$NP" -lt "$N" ] && [ "$NC" -gt 0 ]; then
                o=$(MAXQ=$MAXQ $RN sampredict 2>&1 | tail -1)
                case "$o" in *": 0 submitted,"*) note "$y sampredict: $o";; *) say "$y sampredict: $o";; esac
            fi
            # presegment SECOND, throttled by PSCAP rather than MAXQ: the ceiling that matters for
            # this stage is the shared DEA datacube connection pooler, not PBS. Passing
            # MAXQ=(jobs now)+(presegment slots left) makes run_national.sh's own `room` arithmetic
            # hand out exactly the slots PSCAP still allows.
            if [ "$NC" -lt "$N" ]; then
                qsnap
                room=$(( PSCAP - NPS )); [ $room -lt 0 ] && room=0
                lim=$(( NQ + room )); [ $lim -gt $MAXQ ] && lim=$MAXQ
                # KEEP SLOTS BACK FOR THE GPU STAGE. Without this, presegment is free to fill the
                # queue all the way to MAXQ, and then `sampredict` -- which runs earlier in the pass
                # but computes its own room as MAXQ minus the CURRENT queue -- finds room=0 and
                # submits nothing. The SAM+predict stage is 84 % of the run's cost and its jobs are
                # what everything else waits on, so starving it to run more presegment would be
                # exactly the wrong trade. MAXACTIVE years x 15 groups is the most GPU jobs that can
                # ever be pending at once, so reserving that many slots is sufficient and cheap.
                # Reserve only the GPU slots NOT ALREADY TAKEN. The first version of this line
                # reserved the full SP_RESERVE regardless of how many SAM+predict jobs were already
                # queued or running, so those jobs were counted twice -- once inside the live queue
                # total and once again in the reserve -- and presegment was throttled to 98 jobs
                # when its own PSCAP allowed 124. Jobs belonging to OTHER projects sharing this
                # user's queue squeeze presegment the same way, which is correct: MAXQ is a ceiling
                # on everything this user has in the queue, not on this run alone.
                need=$(( ${SP_RESERVE:-60} - NSP )); [ $need -lt 0 ] && need=0
                cap=$(( MAXQ - need )); [ $lim -gt $cap ] && lim=$cap
                if [ "$room" -gt 0 ]; then
                    o=$(MAXQ=$lim $RN presegment 2>&1 | tail -1)
                    case "$o" in *"submitted 0 presegment"*) note "$y presegment: $o";; *) say "$y presegment: $o";; esac
                fi
            fi
            ledger $y
            # the post-prediction chain, one step per pass, each gated on the previous output
            if [ "$NP" -ge "$N" ] && [ "$NS" -ge "$N" ]; then
                stage $y merge    $M/national_${y}_crops.gpkg          ${JOBPFX}merge_nat  &&
                stage $y boundary $M/national_${y}_crops_merged.gpkg   ${JOBPFX}boundary_n &&
                stage $y overlaps $M/national_${y}_crops_final.gpkg    ${JOBPFX}overlaps_n &&
                { if [ ! -s $M/national_${y}_crops_final_classified.gpkg ]; then
                      $RN classified >> $LOG 2>&1 && say "$y classified built"
                  fi
                  publish $y; }
            fi
        fi
        STATE_ROWS="$STATE_ROWS $y:c${NC}/s${NS}/p${NP}of${N}"
    done

    # ---- cost: billed so far vs what this much measured progress should have cost ----
    $PY $CODE/su_report.py $YEARS > $ORCH/.su.json 2>/dev/null
    read -r SU_TOT YRS_EQ EXP_SU PROJ_TOT <<< "$($PY - "$ORCH/.su.json" "$D" "$COST_REF" $YEARS <<'PYEOF'
import json, os, sys
sujson, D, ref = sys.argv[1], sys.argv[2], float(sys.argv[3])
years = sys.argv[4:]
su = json.load(open(sujson)) if os.path.exists(sujson) else {"years": [], "total_su": 0.0}
tot = su.get("total_su", 0.0)
# Progress in "year equivalents", weighted the way the 2024 run's SUs actually fell:
# presegment 16 %, SAM+predict 84 %.
eq = 0.0
for y in years:
    M = f"{D}/national{y}_9km"
    try:
        n = sum(1 for _ in open(f"{M}/aois.csv")) - 1
    except OSError:
        continue
    if n <= 0:
        continue
    import glob
    nc = len([p for p in os.scandir(f"{M}/samgeo")
              if p.name.endswith(".tif") and not p.name.endswith("_segment.tif")]) \
        if os.path.isdir(f"{M}/samgeo") else 0
    done = set()
    for f in glob.glob(f"{M}/pred/sp*/done_stubs.txt"):
        done |= set(open(f).read().split())
    eq += 0.16 * min(nc, n) / n + 0.84 * min(len(done), n) / n
exp = ref * eq
print(round(tot, 1), round(eq, 3), round(exp, 1), round(ref * len(years), 1))
PYEOF
)"
    if [ "$halted" = 0 ] && [ "$(echo "$YRS_EQ $SU_TOT $EXP_SU $COST_TOL" | awk '{print ($1>=0.3 && $3>0 && $2 > $4*$3) ? 1 : 0}')" = 1 ]; then
        say "HALT (cost): $SU_TOT SU billed for $YRS_EQ year-equivalents of progress; the 2024 run's rate predicts $EXP_SU SU. Over the ${COST_TOL}x tolerance -- stopping submission."
        touch $ORCH/HALT; halted=1
    fi

    # ---- the file the hourly status check and any future session read ----
    NOW=$(date +%s); EL=$(( NOW - T0 ))
    RATE=$(echo "$YRS_EQ $EL" | awk '{print ($1>0)? $2/$1 : 0}')
    $PY - > $ORCH/state.json <<PYEOF
import json
d = dict(updated="$(date +%FT%T)", pbs_jobid="${PBS_JOBID:-none}",
         years="$YEARS".split(), rows="$STATE_ROWS".split(),
         queue_total=$NQ, queue_presegment=$NPS, queue_sampredict=$NSP,
         maxq=$MAXQ, pscap=$PSCAP, maxactive=$MAXACTIVE,
         free_inodes=$FI, halted=$halted,
         su_billed=$SU_TOT, year_equivalents=$YRS_EQ, su_expected_at_this_progress=$EXP_SU,
         su_projected_all_years=$PROJ_TOT,
         elapsed_s=$EL, seconds_per_year_equivalent=round($RATE),
         eta_s=round($RATE * (len("$YEARS".split()) - $YRS_EQ)))
json.dump(d, open("/dev/stdout", "w"), indent=1)
PYEOF
    note "pass: $STATE_ROWS | q=$NQ (ps=$NPS sp=$NSP) | SU=$SU_TOT/$EXP_SU exp | eq=$YRS_EQ | inodes=$FI | halt=$halted"

    ndone=$(ls $ORCH/done_* 2>/dev/null | wc -l)
    nyears=$(echo $YEARS | wc -w)
    if [ "$ndone" -ge "$nyears" ]; then
        say "ALL YEARS COMPLETE: $ndone of $nyears. Total billed $SU_TOT SU over $(( EL / 3600 )) h."
        exit 0
    fi

    # ---- hand over to a fresh copy of myself before this job's walltime ends ----
    if [ $(( NOW - JOB_T0 )) -ge $WALL_SOFT ]; then
        nj=$(qsub $CODE/multiyear_9km.pbs 2>&1)
        say "walltime handover: submitted successor $nj"
        exit 0
    fi
    sleep $POLL
done
