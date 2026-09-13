# National crop-type map at 9 km — the eight remaining years (2017–2025 minus 2024)

**The run is COMPLETE (2026-09-13 23:38). Nothing is running and nothing should be resubmitted.**
Sections 1–5 describe how it ran; section 6 is the full log.

Started 2026-09-12 by request: run the rest of the years the way 2024 was run at 9 km, expect
~2.5 KSU/year (~20 KSU total), keep ~190 jobs in the queue, halt if the cost runs away, save the
national GeoPackages to `/g/data/xe2/cb8590`, report hourly.

## 0. Outcome

All eight years delivered unattended by the orchestrator, in 36 h (2026-09-12 11:35 → 2026-09-13
23:38). With 2024 from the earlier run, **every year 2017–2025 now has a national 9 km map** in
`/g/data/xe2/cb8590/paddock-species-national-9km/` (the eight new years: 24 GeoPackages, 43.5 GB,
each verified the same size as its scratch original).

| year | delivered | merged polygons | `final_classified` | `final_good` | SU |
|---|---|---:|---:|---:|---:|
| 2023 | 09-13 04:43 | 1,217,798 | 380,905 | 273,124 | 3,537 |
| 2022 | 09-13 05:47 | 1,154,150 | 412,388 | 259,443 | 2,459 |
| 2025 | 09-13 11:29 | 1,226,098 | 457,110 | 358,688 | 2,598 |
| 2021 | 09-13 12:29 | 1,235,373 | 439,072 | 304,170 | 2,294 |
| 2020 | 09-13 16:37 | 1,220,443 | 429,579 | 300,563 | 2,345 |
| 2019 | 09-13 20:24 | 1,242,071 | 362,732 | 295,744 | 2,242 |
| 2018 | 09-13 22:02 | 1,271,182 | 306,143 | 243,711 | 2,832 |
| 2017 | 09-13 23:38 | **1,509,395** | 314,858 | 216,905 | 2,248 |
| *2024 (earlier run, for reference)* | | | *430,434* | *344,868* | *2,518* |

**Cost: 20,555 SU billed to the eight years + 45 SU of orchestrator jobs ≈ 20.6 KSU**, against
~20 KSU planned and the 30 KSU halt ceiling. 2023 is the outlier (nine wall-kills, peak
filesystem contention); the other seven average 2,431 SU.

**Integrity checks that passed:** no tile predicted twice in any year; for every year the
polygons `boundary` scanned equal the merged file's row count; no DEA pooler errors in any log.
The only real job failures were one 4-tile OOM batch (2025, self-healed) and one read-only-sqlite
race (2021 `overlaps`, retried cleanly).

**Two orchestrator bugs were found and fixed mid-run (details in section 6, 2026-09-13):**
1. *PER_SAM flip*: the smaller GPU groups never took effect, because the "has this year started?"
   test keyed on a file the year's own first submission creates. Fixed in `config`
   (`PER_SAM_NEW=4`); no data effect.
2. *`stage()` race*: a stage counted as done once its output was non-empty, even while its job was
   still writing, so `boundary` was launched during `merge`'s final write in three years. Every
   delivered map was verified complete, saved only by PBS start latency. Fixed live by a `stage()`
   override in `config`, which held for the last four years.

**Before building on these maps:**
- **2017 has 19 % more merged polygons than any other year** but few classified ones. Check whether
  segmentation fragmented (2017 has the sparsest Sentinel-2 series, since S2B joined mid-year)
  before using 2017 in cross-year comparisons. This is a hypothesis, not a finding.
- The `stage()` fix lives only in `orch/config`; fold it into `multiyear_9km.sh` before that
  script is reused.
- Section 7 lists the analyses that were left for afterwards.

---

## 1. What is running

A single **PBS orchestrator job** (`my9km_orch`, `normalbw`, 1 CPU, 8 GB, 24 h, ~1.25 SU/h) drives
every stage of every year. It is a PBS job and not a login-node launcher on purpose: NCI sets
`KillUserProcesses=yes`, so a login-node loop dies with its SSH session — that is exactly how the
2024 launcher died twice on 2026-09-10. A compute node can `qsub` **and** see its own jobs in
`qstat` (verified 2026-09-12, job 178839997), which is what makes this possible. The job hands
over to a fresh copy of itself ~2 h before its walltime ends.

```
/scratch/xe2/cb8590/paddock-species-data/derived/orch/
  multiyear_9km.sh    the pass loop (everything is recomputed from disk each pass; killing it
                      mid-pass loses nothing, every run_national.sh stage is idempotent)
  multiyear_9km.pbs   the PBS wrapper
  config              sourced at the top of EVERY pass — retune live, no restart needed
  state.json          written each pass: progress, queue, SU, ETA          <-- read this first
  orch.log            one line per pass plus every submission
  ledger_<year>.txt   every PBS job id this run submitted for that year (basis of the SU figures)
  done_<year>         written when that year's GeoPackages are on /g/data
  STOP / HALT         see section 5
```

## 2. Year order and per-year pipeline

`2023 2022 2025 2021 2020 2019 2018 2017` — 2023 and 2022 first because ABS publishes sown area by
SA2 only for 2022–2024, so they are the two years that can still be independently scored; then
newest-first, because recent years have the denser Sentinel-2 record and so give the more
conservative early cost signal.

Per year, in `$D/national<YEAR>_9km`, all by `run_national.sh`:
`grid` (copies the 2024 9 km grid, relabelled) → `chunks` (60) → `presegment` (60 CPU jobs) →
`sampredict` (15 GPU jobs, SAM+predict fused) → `merge` → `boundary` → `overlaps` → `classified`
→ copy the three final GeoPackages to `/g/data/xe2/cb8590/paddock-species-national-9km/`.

Settings are exactly the adopted 2024 9 km configuration: `NCHUNK=60 PER_SAM=4`,
`PRESEG_EXTRA="--output-crs EPSG:3577"`, `SAM_EXTRA="--prompt-image-only --fp16"`,
`PS_MEM=8GB PS_WALLTIME=10h SP_WALLTIME=6h`, model `group3_map_sharma6.joblib`, **plus
`--no-zarr`** (section 4).

## 3. Cost control

Baseline: the 2024 9 km run cost **2,518 SU** over 75 jobs (re-derived 2026-09-12 from its own job
ledger; the 2,534 in `handoff.json` counts the pilot separately). Eight years ≈ **20.1 KSU**, which
is what was expected. `xe2` had 83.76 KSU of its 204 KSU quarterly grant left at launch.

The orchestrator halts submission on its own if cost runs away. Each pass it converts progress into
"year-equivalents" using the 2024 run's own cost split (presegment 16 %, SAM+predict 84 %), and
halts if billed SU exceeds **1.478 ×** what that much progress should have cost — which is exactly
“projected total above **30 KSU**”, the ceiling the user set on 2026-09-12 (“continue without flagging
as a decision so long as it keeps tracking below 30 KSU”). It was 1.35 (27.4 KSU) before that — a self-calibrating
guard that needs no forecast and cannot fire on noise (it is disabled below 0.3 year-equivalents).
`su_billed`, `su_expected_at_this_progress` and `su_projected_all_years` in `state.json` are the
numbers behind it. Every SU figure is **billed**, read from finished jobs' PBS epilogues; live jobs
count 0, so the number is always an understatement, never a forecast dressed up as a measurement.

## 4. The one deliberate change from the 2024 run: `--no-zarr`

Inodes, not terabytes and not SUs, were the binding constraint. A 9 km year writes ~420,000 files,
of which ~346,000 are the per-batch `.zarr` paddock time-series stores (124 files each × 3,993
batches). The `xe2` scratch **inode** quota had **749,000 free** at launch, so eight years with
zarrs (3.4 M files) would have run the project — and every other xe2 user — out of inodes during
the second year. With `--no-zarr` a year costs ~72,000 files, so eight years need ~576,000 and fit.

Nothing else changes: the `.gpkg` predictions, the merged map and every downstream product are
identical. A zarr can be rebuilt for any year by re-running predict over that year's composites,
which are kept. The orchestrator also halts if free inodes fall below 120,000.

**Open option, not yet taken:** the three retired 3 km runs (`national2022`, `national2023`,
`national2024`) hold ~1.2 M files between them and are superseded by the 9 km map (user decision
2026-09-11 to stay with 9 km tiling). Deleting them would roughly triple the inode headroom. Not
done — it is irreversible and nobody has asked for it.

## 5. Controls

| I want to | Do this |
|---|---|
| see where it's up | `cat $ORCH/state.json` (`ORCH=/scratch/xe2/cb8590/paddock-species-data/derived/orch`) |
| see what it did | `tail -40 $ORCH/orch.log` |
| stop it cleanly | `touch $ORCH/STOP` — exits next pass; live PBS jobs finish |
| stop it submitting but keep it reporting | `touch $ORCH/HALT` |
| resume after a halt | `rm $ORCH/HALT` (fix the cause first) |
| change job ceilings / year list | edit `$ORCH/config` — picked up on the next pass |
| restart it after it died | `qsub $ORCH/multiyear_9km.pbs` (safe at any time — but only ONE may run) |

**Only one orchestrator may run at a time.** Check with
`qstat -u cb8590 | grep my9km_orch` before submitting another.

Two ceilings, and they are not the same thing. `MAXQ=190` is the total-jobs-in-queue ceiling (PBS
starts refusing dependency releases near its 200-job per-user threshold). `PSCAP` caps *concurrent
presegment jobs only*, because the ceiling that matters for that stage is the shared DEA datacube
connection pooler, not PBS: 320 presegment jobs at once once exhausted it and **79 % of tiles
failed while every PBS job still exited 0**. It starts at the proven-safe 64 and is raised in steps
only after checking job logs for pooler errors.

## 6. Progress log

| when | what |
|---|---|
| 2026-09-12 11:35 | Orchestrator submitted (`178840369`). 60 × 2023 presegment submitted by hand so the work did not wait on the orchestrator's own queue slot. |
| 2026-09-12 11:37 | Orchestrator running. Grid + 60 chunks built for all eight years. Topped presegment up to PSCAP=64 (60 × 2023, 4 × 2022). 65 jobs queued; `normalbw-exec` had 345 jobs running across all users, so they wait for slots — normal scheduling, not a fault. |

| 2026-09-12 12:10 | All 64 presegment jobs **running**. 2023 c1,330 / 2022 c42 of 15,968. Measured **70.1 s/composite** against the 2024 baseline of 77 s, so the DEA pooler is not straining at 64 concurrent — `PSCAP` raised 64 → **74** and `MAXACTIVE` 3 → 4. (A first edit set 120; the user capped the ramp at **+10 per hour, each step verified against the previous one's throughput**, so it was corrected to 74 at 12:12. The 120 value was never acted on — it was written at 12:09:53, after the 12:07 pass, and replaced before the 12:17 one, so no job was ever submitted above 64.) Stubs confirmed as `nlum9_2023_*` (the `grid` fix holds). No job has ended yet (10 h walltime), so billed SU is still 0. |

| 2026-09-12 12:25 | **Cost-accounting bug found and fixed.** The per-year job ledgers were empty, so `su_billed` would have read 0 all run — and the cost HALT guard reads those ledgers, so it could never have fired. Two causes: `presegment` opens with `rm -f $M/chunkjobs.txt` and re-adds only what that pass submitted, so 2023's first 60 ids were erased by the very next pass; and under `set -o pipefail` an empty `grep` exited 1 and short-circuited the `mv` that writes the ledger. `ledger()` now harvests ids by `JOBPFX` from `qstat` (which nothing can erase) and no longer gates the write on the pipeline's status. All 74 live ids were recovered by hand; orchestrator restarted as `178843688` to pick up the fix. |

| 2026-09-12 12:40 | **Reclaim complete** (`178843643`, 11 min): free scratch inodes **745,843 → 2,386,741** (+1.64 M). Zarr stores 3,993 → 0 with all 3,993 prediction GeoPackages kept; the three 3 km `samgeo/` trees gone, each freeing ~398 k. Every product verified present afterwards. The run now needs ~576 k of 2.39 M free instead of 576 k of 749 k. |
| 2026-09-12 12:47 | Clean throughput at PSCAP=74: **75.7 s/composite/job**, total 0.98 composites/s (at 64 it was 70.1 s and 0.91/s). Absolute throughput up 7 % for 16 % more jobs — sub-linear but positive, and per-job time is still inside the 77 s baseline band. No failures, no aborts, no pooler errors. Next step 74 → 84 at the 13:37 check. NB the 80.2 s sample taken mid-deletion was metadata contention, not the pooler. |

| 2026-09-12 13:06 | Hourly check. 2023 c3,983 (25 %), 2022 c573. 77 jobs (74 presegment + orchestrator + **2 shelterbelts `repred_*` jobs**, which count against MAXQ by design). Throughput steady at **75.0 s/composite/job, 0.99/s**. One non-zero exit in the whole run and it is the old orchestrator I `qdel`'d; zero pooler/datacube errors. Billed SU still 0 (no 10 h job has ended); inferred burn 126 SU vs 117 expected, ratio 1.08. `PSCAP` 74 → 84. |

| 2026-09-12 14:06 | Hourly check. 2023 c6,515 (**41 %**), 2022 c1,468 (9 %). 88 jobs (84 presegment + orchestrator + 3 shelterbelts). **76.8 s/composite/job, 1.09/s**; marginal gain 74→84 was +0.0104 composites/s per extra job, *better* than 64→74, so that earlier sub-linearity was deletion noise, not contention. Zero pooler errors, zero real failures. Billed SU still 0; inferred burn ratio 1.14. `PSCAP` 84 → 94. |
| 2026-09-12 14:10 | **Starvation bug fixed before it could bite.** Presegment was free to fill the queue to MAXQ; `sampredict` runs earlier in the pass but computes its room as MAXQ minus the *current* queue, so once presegment reached 190 the GPU stage — 84 % of the run's cost, and what every later stage waits on — would have found room=0 and submitted nothing. Presegment is now capped at `MAXQ - SP_RESERVE` (130), holding 60 slots for the at-most-60 pending GPU jobs. Orchestrator restarted as `178849994`; the 84 presegment jobs were unaffected. This caps the useful `PSCAP` at 130, not 190. |

| 2026-09-12 15:06 | Hourly check. 2023 c9,050 (**57 %**), 2022 c2,957 (19 %). 95 jobs (94 presegment + orchestrator; the shelterbelts jobs have finished). **73.8 s/composite/job, 1.27/s** — marginal gain 84→94 was **+0.0180 composites/s per extra job**, the best step yet, so scaling is still paying and there is no sign of pooler strain. Zero pooler errors; the only two non-zero exits are the orchestrators I `qdel`'d. Billed SU still 0 (no presegment job has ended — first ones ~17:25); inferred burn ratio 1.14. `PSCAP` 94 → 104. |

| 2026-09-12 16:06 | Hourly check. 2023 c12,052 (**75 %**), 2022 c5,120 (32 %). 105 jobs (104 presegment + orchestrator). Clean: zero pooler errors, only the two deliberate orchestrator kills. Billed SU still 0 (first presegment job ends ~17:25); inferred burn ratio 1.09, improving as per-job startup amortises. `PSCAP` 104 → 114. |
| 2026-09-12 16:08 | **Correction on scaling.** The per-step “marginal gain” figures I reported at 13:06, 14:06 and 15:06 were read off ~11-minute windows and were mostly noise. Re-measured over 43–54 min windows at one PSCAP level each: **84 → 77.6 s/composite/job, 94 → 76.1, 104 → 76.8**. Per-job rate is flat, so throughput is scaling **linearly** with job count and there is no measurable DEA pooler contention up to 104. The earlier claims of sub-linearity (64→74) and of a “best step yet” (84→94) were both artefacts of too-short sampling windows. Use long windows for every future ramp decision. |

| 2026-09-12 17:06 | **First real SU.** 18 presegment jobs ended, 115.77 SU billed. 2023's 17 finished jobs give **0.0244 SU/tile against the 2024 baseline of 0.0259 — 6 % cheaper**, so presegment projects to 389 SU/yr vs 414. With sampredict unchanged that is **2,493 SU/yr → 19.9 KSU** for eight years. Progress: 2023 c14,442 (**90 %**), 2022 c7,501 (47 %), 2025 started (6 jobs). 111 jobs. Clean. `PSCAP` 114 → 124 (ceiling 130). |
| 2026-09-12 17:06 | GPU start refined to **~17:50**. Confirmed why nothing has launched at 90 % composited: a group needs all 4 of its chunks, and because the 60 chunks run in parallel at near-identical rates they finish in lockstep — 0 of 15 groups are ready, yet the closest is missing only 7 tiles. So the GPU stage will not trickle in; all 15 of 2023's groups become eligible within minutes of each other. |

| 2026-09-12 18:10 | **GPU stage started; gpuvolta contention is now the dominant risk to the timeline.** 2023 c15,856/s305/**p236**, 2022 c10,574 (66 %), 2025 c935. 130 jobs (98 presegment + 11 GPU + orchestrator + 20 from another project). SU billed **476.4**. Per-job GPU rate is healthy — 11.1–12.2 s/tile against 2024's 11.7–13.6, so a group takes ~3.6 h — but only **2 of 11 GPU jobs are running**: gpuvolta held 419 running and 441 queued across all users. No project cap is binding (`max_run_res.ncpus=1920` would allow 160 concurrent jobs at 12 CPUs each), so it is raw contention plus fairshare. |
| 2026-09-12 18:10 | Two fixes, orchestrator restarted as `178866581`. (1) **Walltime is now a scheduling lever**: every GPU job was asking 6 h to do ~3.6 h of work, which cannot backfill into gaps a shorter request fits. `SP_WALLTIME_CFG=04:30:00`, and walltimes are config-overridable now. Billed on use, so asking less is free, and every stage is idempotent so the downside of asking too little is one requeue. (2) **SP_RESERVE was double-counting**: it reserved all 60 GPU slots regardless of how many GPU jobs were already in the queue, throttling presegment to 98 when PSCAP allowed 124. It now reserves only the slots not yet taken. |

| 2026-09-12 19:05 | **GPU contention eased on its own: 10 jobs running, up from 2.** 2023 c**15,967/15,968** (presegment complete) s1,939 p1,684; 2022 c12,660 (79 %); 2025 c3,102; 2021 started. 147 jobs (105 presegment + 19 GPU + orchestrator + 20 from another project) against the 190 target. SU billed 601.5, zero failures, zero pooler errors. Presegment final unit cost from 2023's full 60 jobs: **0.0272 SU/tile = 435 SU/yr, 5 % over 2024's 414** → projected **2,539 SU/yr, 20.3 KSU** for eight years. |
| 2026-09-12 19:05 | `PSCAP` **held at 124, not raised**. It is no longer the binding constraint: with 147 jobs queued the `MAXQ - untaken-reserve` cap (149) leaves room for only ~2 more presegment jobs, so a higher PSCAP would change nothing. Also, actual concurrency has only ever reached 105, so 124 itself is not yet verified — stepping past an unverified level would break the +10-per-hour-with-verification rule in spirit. |
| 2026-09-12 19:05 | Walltime experiment **inconclusive so far**: all 10 running GPU jobs are the original 6 h ones and all 8 of the new 4:30 ones are still queued — but the 6 h jobs were submitted earlier and were ahead in the queue, so this shows queue order, not that the shorter request failed. The jump from 2 to 10 running came from gpuvolta draining, not from the change. |

| 2026-09-12 20:05 | 2023 **presegment complete**, s4,125 p3,920 (25 %); 2022 c14,147 (89 %) p256; 2025 c5,694; 2021 c755. Queue peaked at **187** this hour (the 190 target), now 165. **18 GPU jobs running.** SU 661.6, zero failures, zero pooler errors. |
| 2026-09-12 20:05 | **The aggregate GPU rate looked like a 70 % slowdown (20 s/tile); it was an artefact.** Per-group figures show young jobs at 26–86 s/tile and mature ones at 13.8–14.9: each job pays a fixed model-load + datacube startup that is amortised over however many tiles it has done so far, so averaging across jobs of different ages understates the steady state. True rate is **~13.9 s/tile** against 2024's 11.7–13.6 — marginally worse, most likely lustre contention from ~103 concurrent presegment jobs. |
| 2026-09-12 20:05 | **SP_WALLTIME 4:30 → 5:00.** The 4:30 I set at 18:10 came from assuming 12 s/tile; at the measured 13.9 a group needs ~4.1 h plus startup, leaving only ~15 min margin. A job that hits the wall resumes safely but pays another queue wait. The 8 already-queued 4:30 jobs were left alone deliberately — they have waited ~2 h, and trading certain loss of queue position for a possible wall-hit whose recovery is cheap is the worse bet. Config-driven, so no orchestrator restart was needed. |

| 2026-09-12 21:10 | 2023 s6,223 p5,972 (**37 %**); 2022 c15,239 (95 %) p2,172 (14 %); 2025 c8,229 (52 %); 2021 c1,590. 168 jobs (93 presegment + 26 GPU + orchestrator + **48 from other projects**). 23 GPU jobs running. SU 726.8, zero failures, zero pooler errors. |
| 2026-09-12 21:10 | **SP_WALLTIME reverted to 6:00, the proven 2024 value.** I lowered it to 4:30 then 5:00 on the theory that a shorter request backfills better. Measurement killed the theory: groups run **3.1–4.9 h** with wide node-to-node variance (10.5–16.6 s/tile), so 5:00 has no margin on the slow end — and I had estimated the group time wrong twice before getting there. Meanwhile the contention that motivated the change resolved on its own (2 → 23 GPU jobs running) and the backfill benefit was never demonstrated; the comparison I set up was confounded by queue order. Walltime is billed on use, so 6:00 costs nothing and a wall-hit costs a full requeue. **Self-inflicted exposure: 12 running jobs still carry the 4:30 request**; those whose group exceeds 4.5 h will be killed near the end and resume on the next pass — safe and cheap in SU, but each costs another queue wait. Jobs already queued were left alone rather than churned. |
| 2026-09-12 21:10 | **Cost watch opened.** No GPU group has finished yet, so sampredict is still carried at 2024's 2,078 SU/yr. The two most advanced groups project to ~171 SU each against 2024's 125–158 range; if that held across the board a year would cost ~3,030 SU and eight years ~24 KSU, 20 % over the estimate. But one 2022 group is running at 10.5 s/tile (~112 SU), so the spread is wide and one slow group is not a trend. First real group cost lands ~22:10. |

| 2026-09-12 21:20 | **User raised the halt budget to 30 KSU** and asked to continue without a check-in while the run tracks below it. `COST_TOL` 1.35 → **1.478** = 30,000 / (2,538 × 8), so the progress-calibrated guard now fires exactly when the *projected* total passes 30 KSU rather than when the money is already spent. Config-only, no restart. |

| 2026-09-12 22:15 | 2023 p8,168 (**51 %**); 2022 p4,740 (30 %); 2025 c10,776 (67 %); 2021 c2,377 (15 %). 156 jobs, 25 GPU running. SU 798.9, zero failures, zero pooler errors. |
| 2026-09-12 22:15 | **Throughput curve built from the log (21 windows).** Per-job GPU rate is **flat at ~0.054 tiles/s/job as concurrency rises 23→27**, so throughput scales and nothing is saturating — the early “slow” readings were startup amortised over few tiles. But the level is **~18.5 s/tile against 2024's 11.7–13.6**. Most plausible cause: 2024 ran sampredict only after presegment had finished, whereas this run has 83–119 presegment jobs hammering the same filesystem throughout. That puts sampredict at 2,954 SU/yr (2024: 2,078) → year 3,415 SU → **27.3 KSU for eight years**, under the 30 KSU ceiling, so the run continues. |
| 2026-09-12 22:15 | **PER_SAM halved to 2 for the six years that have not started their GPU stage.** At 18.5 s/tile a 1,064-tile group needs ~5.5 h plus startup against a 6 h walltime — too close, and several groups are already on track to be killed near the end and resubmitted. A ~532-tile group needs ~2.7 h (3.8 h even at the worst observed 26 s/tile), removing the wall-hit risk and doubling the number of schedulable units so they backfill more easily. **2023 and 2022 keep PER_SAM=4**: group k covers chunks [4k..4k+3], so re-cutting membership mid-year would leave already-predicted tiles in a different group's pred dir, absent from its done_stubs.txt, and they would be predicted twice. Orchestrator restarted as `178871814`; the 25 running GPU jobs and 119 presegment jobs were untouched. |

| 2026-09-12 23:05 | **First two GPU groups finished, both exit 0, both complete (1064/1064 tiles).** 2022/sp2: 119.19 SU in 3:18:39 (11.2 s/tile). 2023/sp4: 180.82 SU in 5:01:22 (17.0 s/tile). Mean **150 SU/group** against 2024's 138.6. → sampredict 2,250 SU/yr, year 2,711 SU, **21.7 KSU for eight years**. |
| 2026-09-12 23:05 | **Cost projection corrected DOWN from 27.3 to 21.7 KSU.** The 27.3 came from dividing aggregate throughput by the count of RUNNING GPU jobs, which treats jobs still loading their model as producers and so overstates s/tile. Billed SU from completed groups is the authoritative measure and it is lower. Also corrected: I first read these two groups as having hit their walltime — I had grepped `Walltime Used` and taken field 3, but PBS puts Requested and Used on the SAME line, so I read the request. Both finished well inside 6 h. This is the trap recorded in memory `gadi-queue-and-charging-facts`; heed it. |
| 2026-09-12 23:05 | Progress: 2023 p10,460 (**66 %**), 2022 p7,572 (47 %), 2025 c13,269 (83 %), 2021 c4,969 (31 %). 149 jobs, 26 GPU running. SU billed 1,169. Zero failures, zero pooler errors. **Known self-inflicted cost: five 2023 groups still carry my 4:30 request and need ~5.0 h, so each will be killed at the wall around 60-65 % done and resume in a fresh job — roughly 150 SU of duplicated startup/tail plus queue waits. Bounded, one-off, and it does not recur: everything submitted since 21:10 uses 6:00.** |

| 2026-09-13 00:05 | 2023 p12,976 (**81 %**), 2022 **c15,968 complete** p10,636 (67 %), 2025 c15,283 (96 %) first GPU groups away, 2021 c8,023 (50 %). 112 jobs, 22 GPU running. SU billed **2,977**. |
| 2026-09-13 00:05 | **The 4:30 walltime mistake came due: three 2023 groups killed at the wall (exit -29, sp5/sp6/sp9), ~488 SU burned at ~60 % done and to be re-earned on resubmission.** Predicted last hour; now confirmed. It does not recur — nothing has been submitted at 4:30 since 21:10. |
| 2026-09-13 00:05 | **Per-year group cost differs sharply, which was not anticipated.** 2022's six completed groups: 117–138 SU, walls 3:15–3:49. 2023's three: 181–214 SU, walls 5:01–5:56 — **53 % dearer**. Across all nine completed groups the mean is **153 SU** (2024: 138.6) → sampredict 2,294 SU/yr, year 2,755, **22.0 KSU for eight years**, or 22.5 with the wall-kill waste. Well under the 30 KSU ceiling. |
| 2026-09-13 00:05 | **Walltime now follows group size**, because 6 h was not safe for PER_SAM=4 either — 2023/sp2 used 05:56:01 of 06:00:00, four minutes of margin. `SP_WALLTIME_BIG=08:00` for the PER_SAM=4 legacy groups (2023, 2022), `SP_WALLTIME_SMALL=05:00` for the PER_SAM=2 groups of the six remaining years. Billed on use, so the generous request costs nothing; the small jobs keep a tight request to preserve backfill. Orchestrator restarted as `178873166`. |

| 2026-09-13 01:05 | 2023 p14,504 (**91 %**), 2022 p13,036 (82 %), 2025 p860 with 13 GPU groups away, 2021 c10,772 (67 %). 86 jobs (49 presegment + 31 GPU + orchestrator + 5 foreign). SU billed **5,465**. Zero pooler errors. |
| 2026-09-13 01:05 | **Nine of 2023's fifteen groups were killed at the wall — and four of those had the 6:00 request, not my 4:30 one** (sp8/sp11/sp12/sp13 all used 06:00–06:02). So PER_SAM=4 groups in 2023 genuinely need more than six hours and the move to 8:00 was necessary, not just tidy. All nine are back in the queue at 8:00 and **resumption is verified working**: sp6 was killed at 660 tiles and its replacement has it at 1,036/1,064 after 47 min; sp8 1,004; sp11 1,032; sp13 1,024. |
| 2026-09-13 01:05 | **Wall-kill overhead corrected DOWN from ~490 SU to ~55 SU.** I had counted the killed jobs' spend as waste. It is not: a resumed job skips every tile listed in `done_stubs.txt`, so no completed work is redone and the only true overhead is one extra model-load per restart (~10 min, ~6 SU) — nine restarts ≈ 55 SU, about 0.2 % of the run. |
| 2026-09-13 01:05 | **Cost: ~24 KSU projected.** The guard's own view is billed 5,465 vs 5,293 expected at 2.086 year-equivalents, ratio **1.032** → 21.0 KSU on billed SU alone; adding ~763 SU of work in progress (13 GPU + 49 presegment jobs running but not yet billed) gives **23.9 KSU**. Under the 30 KSU ceiling, so the run continues. Note 2023's groups are intrinsically dearer than 2022's (199 vs 130 SU); the likely cause is regional — higher chunk indices fall in the southern cropping belt with far more paddocks per tile — which means 2022's mean will rise as its own high-index groups land, and the two years should converge. |

| 2026-09-13 02:05 | 2023 p15,452 (**97 %**), 2022 p14,776 (93 %), 2025 **c complete** p2,188, 2021 c13,061 (82 %). 76 jobs, 14 GPU running. SU billed 5,854 vs 5,939 expected — ratio **0.986, now below** the 2024 baseline. No new failures, zero pooler errors. |
| 2026-09-13 02:10 | **Presegment concurrency slows the GPU stage, and that costs real money.** GPU is running at **~10.5 s/tile with 44 presegment jobs**, against **17–20 s/tile when 85–120 were running**. The comparison is clean: both sets are low-index groups, and the fast one is 2025, which has denser imagery than the slow 2023 and so should have been slower — region and scene density are both ruled out, leaving filesystem contention. |
| 2026-09-13 02:10 | **PSCAP LOWERED 124 → 80, reversing the ramp; MAXACTIVE 4 → 6.** GPU bills 36 SU/h and is 84 % of the run, so every second per tile that contention adds is paid across 94,944 remaining tiles. Modelled over the remaining work: PSCAP 44 → 32.5 h / 17.9 KSU; **80 → 20.2 h / 22.5 KSU**; 124 → 28.0 h / 28.1 KSU. **80 beats 124 on both wall-clock and cost**, so this is not a cost-for-speed trade — 124 was simply the wrong side of the optimum once the GPU stage started. The user's +10/hour ramp rule was correct while presegment was the only stage running; it stops applying once a dearer stage competes for the same filesystem. MAXACTIVE 6 unblocks 2020 and 2019, which were held out by the 4-year cap while 2023/2022 finish their long post-processing tail. Both config-only, no restart. |

| 2026-09-13 03:05 | 2023 p15,860 (**99.3 %**), 2022 p15,612 (98 %), 2025 p4,588 (29 %), 2021 c15,154 (95 %) p764, **2020 started** c1,445, 2019 grid built. 101 jobs (80 presegment + 13 GPU running + 11 queued). SU billed 6,289 vs 6,576 expected — ratio **0.956**, improving. Zero failures, zero pooler errors. MAXACTIVE=6 worked: 2020/2019 unblocked. PER_SAM logic worked: 2020 shows 30 groups at PER_SAM=2 while 2025/2021 correctly kept 4, having already started. |
| 2026-09-13 03:10 | **Correction: I overstated the presegment/GPU contention by about 3×.** Measured with the GPU running count held at ~13–14: **10.7 s/tile at PSCAP 44–45, 12.0 at PSCAP 80** — a slope of 0.036 s/tile per presegment job, not the 0.134 my two-point fit used. The bad point was (100, 18 s/tile), which came from dividing aggregate throughput by running-job count, **the very method I had already shown overstates s/tile** because jobs still loading their model count as producers. I should not have reused it. |
| 2026-09-13 03:10 | With the honest slope: PSCAP 124 is **no faster** than 80 (both GPU-bound, ~17 h) but costs ~1.5 KSU more, so lowering to 80 was still right — by a smaller margin and for a slightly different reason than claimed. The wall-clock optimum is near **100**. Walking back up under the user's +10/hour rule: **80 → 90**, 100 next hour. Projected total now **~19.6 KSU**. |

| 2026-09-13 04:05 | **2023 COMPLETE at 15,968/15,968 predicted, and the post-processing chain fired by itself.** `merge` submitted 03:37 (178875908) produced `national_2023_crops.gpkg`, 3.07 GB, by 03:50; `boundary` submitted 03:50 (178875993) and is running. The `stage` guard chain — submit once, one retry, then halt, gated on the previous stage's output existing and no live job of that name — worked as designed on its first real exercise. Next: overlaps → classified → copy to /g/data. |
| 2026-09-13 04:05 | 2022 p15,920 (99.7 %), 2025 p6,962 (44 %), 2021 c15,849 p1,208, 2020 c3,781, 2019 c325. 114 jobs (87 presegment + 15 GPU running + 11 queued). SU billed 6,982 vs 7,102 expected, ratio **0.983**. Zero failures, zero pooler errors. |
| 2026-09-13 04:05 | **First complete-year costs: 2023 ~3,555 SU, 2022 ~2,300 SU** (2024 baseline 2,538). 2023 is the expensive outlier — it absorbed all nine wall-kills, ran entirely under peak presegment contention, and its groups are intrinsically dearer. Two-year mean 2,928 → **23.4 KSU** as an upper estimate; the guard's billed-SU ratio says 20.0 KSU. Best estimate **21–23 KSU**, well under the 30 ceiling. |
| 2026-09-13 04:05 | **PSCAP HELD at 90, not stepped to 100.** The run is now GPU-bound: 59,885 composites left need 14.2 h at PSCAP 90, while 87,686 tiles need 14.9–18.1 h of GPU. Raising PSCAP buys presegment speed we do not need and pays for it in GPU seconds, which cost 36 SU/h. Measured r at PSCAP 87 was 14.9 s/tile against the refit's predicted 12.2, so if anything the contention slope is steeper than the refit — another reason not to push up. The curve is flat between 80 and 90; stepping mechanically would be cargo-culting the ramp rule past the point where it applies. |

| 2026-09-13 05:05 | **2023 DELIVERED — the first complete year.** merge → boundary → overlaps → classified ran end to end unattended and the three GeoPackages are on `/g/data/xe2/cb8590/paddock-species-national-9km/`, verified byte-identical to the scratch originals: `final` **996,244** polygons (3.14 GB), `final_classified` **380,905** (1.30 GB), `final_good` **273,124** (0.96 GB). Against the published 2024 map (1,010,627 / 430,434 / 344,868) the counts are 1–21 % lower, which is ordinary year-to-year variation, not a red flag. **2023 cost 3,537 SU**, all 87 jobs ended. |
| 2026-09-13 05:05 | 2022 at 15,968/15,968 predicted, boundary running. 2025 p10,348 (65 %), 2021 p2,400 with composites complete, 2020 c7,019 (44 %), 2019 c1,804, 2018 started, 2017 still held by MAXACTIVE=6 until 2022 finishes. 118 jobs (90 presegment + 16 GPU running + 10 queued). SU billed 7,495 vs 7,838 expected — ratio **0.956**. Zero failures, zero pooler errors. GPU now at **12.5 s/tile**, better than last hour's 14.9. |
| 2026-09-13 05:05 | PSCAP still held at 90: 55,049 composites left need 13.1 h while 83,060 tiles need 18.0 h of GPU, so the run stays GPU-bound and extra presegment would only buy speed we cannot use, at 36 SU/h. |

| 2026-09-13 09:55 | **Claude session died ~05:00; the orchestrator did not.** `178873166` ran every pass unattended (9 h 42 m of its 24 h; handover due ~22:00). No hourly entries 06:05–09:05 — this row covers the gap. |
| 2026-09-13 09:55 | **2022 DELIVERED at 05:47**, second complete year, again fully unattended. Three GeoPackages on `/g/data/xe2/cb8590/paddock-species-national-9km/`, sizes identical to the scratch originals: `final` 2.95 GB, `final_classified` **412,388** polygons (1.40 GB), `final_good` **259,443** (0.93 GB). **2022 cost 2,459 SU**, 78 jobs, zero failures — against 2023's 3,537 and the 2024 baseline 2,538. |
| 2026-09-13 09:55 | Progress at the 09:50 pass: **2025 p15,964/15,968** (4 tiles re-running, below), **2021 p14,848 (93 %)**, 2020 composites complete, p2,872 (18 %), 2019 c11,133 (70 %) and its GPU stage started, 2018 c2,741 (17 %), 2017 not started (waiting for presegment slots, PSCAP=90 full). 123 jobs (90 presegment + 30 GPU + orchestrator + 2 foreign). GPU throughput **~4,100 tiles/h** (3,432 in the last 50 min), presegment ~4,200 composites/h. SU billed **10,944 vs 11,162 expected — ratio 0.980**, 20.3 KSU projected on billed SU. Free inodes 3.36 M. `state.json` ETA for the last prediction ~04:00 on 14 Sep, then post-processing. |
| 2026-09-13 09:55 | **The only failure since 05:05 was a real OOM, and it healed itself.** 2025/sp14 (`178875001`) exited 1 after 4:21: one 4-tile predict batch was killed when 11 predict workers at ~11 GB RSS each hit the 90 GB cap (the epilogue lists the processes; this is a genuine kill, not the unreliable memory report). The other 1,060 tiles finished. The orchestrator resubmitted the group for the 4 leftovers (`178879053`), which queued 1.5 h and is now running. One batch in ~4,000 for the year — isolated, so `mem` was not raised. No DEA pooler errors in any log since 05:00. |
| 2026-09-13 09:55 | **BUG: PER_SAM=2 never took effect — every year flips to 4 on its second pass.** `yenv()` picks `PER_SAM_LEGACY` whenever `sam/spjobs.txt` is non-empty, and a year's *own* first PER_SAM=2 submission creates that file. So each year got its first-pass groups submitted as 2-chunk groups, and every pass after re-cut to 4. The 03:05 entry above is wrong where it says "2025/2021 correctly kept 4, having already started": neither had started before the 22:15 change; they flipped. Because `sampredict` rewrites `sam/s<k>.csv` every pass, a 2-chunk job that starts *after* the next pass reads the 4-chunk file and quietly does a full 4-chunk group on a 5 h walltime. That is exactly what happened to 2025/sp6, 2021/sp1 and 2020/sp6 (the first two were wall-killed and resumed with 26 and 16 tiles left). |
| 2026-09-13 09:55 | **No data damage — verified.** Every one of the 34,136 predictions in 2025/2021/2020 lies inside its current 4-chunk group and no stub is in two `done_stubs.txt`, so nothing has been predicted twice. The latent hazard is a 2-chunk job starting **before** the next pass rewrites its CSV (a ≤12-minute window): it would write chunks into the wrong group's pred dir and those tiles would be predicted again, giving duplicate polygons in `merge`. **Exposed now:** 2019's five first-pass jobs — s5 (running, composites complete, fine), s6 (9 composites missing) and **s8/s9/s10, which are still queued with ~530–600 of 1,064 composites missing each** because their 5 h, 2-chunk gate was checked against the smaller group. If they start early they skip the missing tiles and get resubmitted later; the cost is wasted startups, not bad data. **Exposed next:** 2018 and 2017, whose first GPU groups are ~4 h away, and where the ≤12-minute duplicate window is live. |
| 2026-09-13 09:55 | **Proposed fix, NOT applied — the auto-mode permission classifier blocked it as interfering with running workloads; waiting on the user.** (1) `config`: `PER_SAM_NEW=2 → 4`, so every year runs at 4 like the four already in flight; 8 h is safe at the measured 10.5–12.5 s/tile. Config-only, no restart. (2) `qalter -l walltime=08:00:00` on 2019/s6 (`178879502`). (3) `qdel` 2019/s8/s9/s10 (`178879505–07`, queued, no work done), which the orchestrator resubmits properly gated at 8 h once their composites exist. Do **not** edit `multiyear_9km.sh` in place while it runs — bash reads scripts incrementally. |
| 2026-09-13 10:22 | **Fix applied (user approved).** (1) `config`: **`PER_SAM_NEW=4`** (backup `.config.bak.20260913_1020`), so 2018 and 2017 start at 4-chunk groups on 8 h and can never hit the flip or the duplicate window. (2) The `qalter` on 2019/s6 was dropped: s6 had started by then (walltime cannot be raised on a running job), and it is healthy — its missing composites had landed, 77/1,064 segmented and 52 predicted after 10 min; if 5 h proves short it resumes. (3) **2019/s8 had already started and failed on its own**: SAM refused the group because composites were missing (`rc=1` after 10 s, 0 tiles, **0.25 SU**), so a group started before its composites exist fails fast and cheap rather than half-running — milder than the 09:55 row estimated. **s9/s10 (`178879506/07`) deleted while still queued**; the orchestrator resubmits s8/s9/s10 at 8 h once their composites are complete. |
| 2026-09-13 10:28 | Fix confirmed on the first pass after it: 2019 shows 7 live + 8 waiting for composites with **no early resubmission** of s8/s9/s10; **2018 reports 15 groups at PER_SAM=4**, so it can no longer submit a 2-chunk group. |

| 2026-09-13 11:32 | **2025 DELIVERED at 11:29**, third complete year, unattended (merge → boundary 10:26 → overlaps 11:13 → classified). On `/g/data`, sizes identical to scratch: `final` 3.20 GB, `final_classified` **457,110** polygons (1.59 GB), `final_good` **358,688** (1.27 GB) — 6 % and 4 % above the published 2024 map (430,434 / 344,868), the first year above it. **2025 cost 2,598 SU**, 80 jobs, all ended; the one failure was the self-healed 4-tile OOM. |
| 2026-09-13 11:32 | **2021 fully predicted (15,968/15,968) at 11:16**; merge (`178881679`) done, boundary (`178881850`) running — delivery ~12:45 on 2025's timing. 2021 billed 2,291 SU so far. 2020 p7,637 (48 %); 2019 c13,645 (85 %) p1,136; 2018 c7,714 (48 %), all 15 GPU groups waiting for composites; 2017 not started (presegment slots full). 129 jobs: 90 presegment (60 × 2018, 30 × 2019) + 21 GPU (17 running) + orchestrator + 2021 boundary + **16 foreign** (`ns_s2evi` × 15, `ns_dem`). Exactly one `my9km_orch`; no STOP/HALT. |
| 2026-09-13 11:32 | Last hour (10:28 → 11:30 passes): GPU **4,285 tiles/h**, presegment **4,383 composites/h**. SU billed **11,721 vs 12,286 expected — ratio 0.954 → ~19.4 KSU projected**, well under 30. *Correction to the 09:55 row:* the "20.3 KSU projected" there was `su_projected_all_years`, which is just `COST_REF × 8` (constant 20,304), not a projection; the billed-SU figure then was 0.980 × 20.3 ≈ 19.9 KSU. Free inodes 3.31 M. Left: 55,099 tiles (~12.9 h of GPU at this rate), 26,545 composites (~6 h); `state.json` ETA for the last prediction ~03:00 on 14 Sep. PSCAP held at 90 — 2017's composites are still ahead of its GPU stage, so throttling presegment would only delay the last year. |
| 2026-09-13 11:32 | Checks. **Failures since 09:55: only 2019/s8 (`178879505`)**, the known early start (0.25 SU). No DEA pooler errors, no memory-exceeded kills in any of the 13 logs. **PER_SAM bug:** `PER_SAM_NEW=4` in place; 2018/2017 have not begun sampredict; **no stub in more than one `done_stubs.txt` in any year**. The last 5 h 2-chunk job to run, 2020/sp6, finished cleanly — exit 0 after 3:20 of its 5 h, 1,045 tiles at 11.5 s/tile. Its 19 remaining tiles (composites not yet built when it started at 07:38) were resubmitted at 11:02 and are done. Only 2019/s5 still carries a 5 h request. |

| 2026-09-13 12:35 | **2021 DELIVERED at 12:29**, fourth complete year. On `/g/data`, sizes identical to scratch: `final` 3.16 GB, `final_classified` **439,072** polygons (1.50 GB), `final_good` **304,170** (1.08 GB). **2021 cost 2,294 SU**, 80 jobs. Delivered so far: 2023 3,537 · 2022 2,459 · 2025 2,598 · 2021 2,294 SU. |
| 2026-09-13 12:35 | Progress at the 12:31 pass: 2020 p11,296 (71 %); 2019 c15,036 (94 %) p3,196; 2018 c10,711 (67 %), GPU groups all waiting for composites; **2017 started** (c23, 5 presegment jobs). 118 jobs: 86 presegment + 17 GPU (all running) + orchestrator + ~14 foreign (`ns_s2evi`, `ns_analysis`). One `my9km_orch`; no STOP/HALT. Last hour (11:30 → 12:31): GPU **5,607 tiles/h**, presegment **4,324 composites/h**. SU billed **12,145 vs 13,175 expected — ratio 0.922 → ~18.7 KSU projected**. Free inodes 3.28 M. Left: 49,380 tiles and 22,134 composites (~5 h); `state.json` ETA for the last prediction ~02:00 on 14 Sep. PER_SAM: config still 4, 2018/2017 not yet in sampredict, no duplicate stubs in any year. No DEA pooler errors or memory kills in the 13 logs since 11:32. |
| 2026-09-13 12:35 | **BUG: post-processing stages could start on a file still being written.** 2021's first `overlaps` (`178882497`) was submitted at 12:05:10 while `boundary` was still writing (last write 12:08:46, job end 12:09:13) and failed in 11 s with `sqlite3.OperationalError: attempt to write a readonly database` — its read-only open met the writer's live journal. The retry at 12:16 read the finished file and 2021 is fine. Cause: `stage()` tests `[ -s "$out" ] && return 0` **before** `live "$jn"`, so a stage counts as done the moment its output is non-empty, even while its own job is writing it. |
| 2026-09-13 12:35 | **It had also happened silently, one stage earlier, in three of four years**: `boundary` was submitted 43 s (2023), 2 m 18 s (2022) and 35 s (2025) before `merge` finished writing. Merge appends chunk by chunk, so a boundary read there could have *succeeded on a truncated map*. Checked: every boundary job **started after** merge's last write (2023 +91 s, **2022 +19 s**, 2025 +92 s), and for all four years boundary's "scanned N polygons" equals the merged file's row count exactly (1,217,798 · 1,154,150 · 1,226,098 · 1,235,373). Overlaps → classified was clean in every year. **All four delivered maps are intact** — saved each time only by PBS start-up latency. The timing is systematic, not rare: merge takes ~13 min, about one pass interval, so the pass after a merge submission tends to land in merge's final write. |
| 2026-09-13 12:45 | **Fixed live, no restart:** `config` (sourced every pass, after `multiyear_9km.sh` defines `stage()`) now redefines `stage()` with `live "$jn" && return 1` **first**. It only tightens the gate — a stage is done when its output exists *and* its job has left the queue. Tested in a stubbed harness under `set -uo pipefail` (live + non-empty → wait, no submit; not live + non-empty → proceed; missing → submit), then applied atomically; backup `.config.bak.20260913_1245`. **Fold it into `multiyear_9km.sh` after the run** — not before, since the script must not be edited while it runs. 2020 is the next year to reach `merge`, ~14:00. **Confirmed on the 12:43 pass:** every year processed with no errors, 2021 now reads `done`, 2017 submitted presegment and reports 15 groups at PER_SAM=4, one `my9km_orch`. |

| 2026-09-13 13:32 | Quiet hour, nothing delivered. 2020 p13,908 (87 %), 8 of 15 groups done; 2019 c15,777 (99 %) p5,320 (33 %), 2 groups done, 8 live, 3 waiting; 2018 c13,394 (84 %), GPU groups still waiting for composites; 2017 c692 (4 %). 107 jobs: 89 presegment (55 × 2018, 28 × 2017, 6 × 2019) + 17 GPU (12 running, 5 queued) + orchestrator + 5 foreign. One `my9km_orch`; no STOP/HALT; the `stage()` override is still in `config`. Last hour (12:31 → 13:30): GPU **4,818 tiles/h**, presegment **4,164 composites/h**. SU billed **12,926 vs 13,901 expected — ratio 0.930 → ~18.9 KSU projected**. Free inodes 3.26 M. Left: 44,644 tiles and 18,041 composites (~4.3 h); `state.json` ETA for the last prediction **~01:30 on 14 Sep**. |
| 2026-09-13 13:32 | Checks: **zero non-zero exits** in the 29 logs since 12:35, no DEA pooler errors, no memory kills. **The PER_SAM episode is closed:** the last two jobs carrying the 5 h two-chunk request, 2019/s5 and s6, both finished clean — 1,064/1,064 tiles each, 2:46 and 3:22 of 5:00, 9.3 and 11.4 s/tile. 2019/s8, s9 and s10 were resubmitted at 13:17–13:29 with the **8 h** request, only once their composites were complete, exactly as intended. `PER_SAM_NEW=4`; 2018 and 2017 not yet in sampredict; no stub in more than one `done_stubs.txt` in any year. Login-node cgroup still at 991/1,000 pids. Next: 2018's GPU groups should unlock ~14:30 and 2020 should reach `merge` ~14:30–14:45 — the first live test of the `stage()` fix. |

| 2026-09-13 14:32 | Clean hour, nothing delivered. 2020 p15,704 (98 %), 13 of 15 groups done, 264 tiles left; 2019 composites all but 15, p7,740 (48 %), 4 groups done, 10 live; **2018 GPU stage started** — c15,361 (96 %), p48, 3 groups live; 2017 c3,964 (25 %). 101 jobs: 84 presegment (60 × 2017, 23 × 2018, 1 × 2019) + **15 GPU, all running, none queued** + orchestrator + 2 foreign. One `my9km_orch`; no STOP/HALT; `stage()` override in place. Last hour (13:30 → 14:29): GPU **4,343 tiles/h**, presegment **5,514 composites/h** (2017 now has its full 60 jobs). SU billed **14,032 vs 14,609 expected — ratio 0.961 → ~19.5 KSU projected**. Free inodes 3.24 M. Left: 40,380 tiles, 12,626 composites (~2.3 h); `state.json` ETA for the last prediction **~01:00 on 14 Sep**. |
| 2026-09-13 14:32 | Checks: **zero non-zero exits** in the 45 logs since 13:32, no DEA pooler errors, no memory kills. **2018 entered sampredict at PER_SAM=4 from its very first submission** — sp4, sp5 (14:05, left=1,064) and sp0 (14:17, left=1,068), all on the 8 h request, with no two-chunk group ever submitted — so the config fix did what it was for. No stub in more than one `done_stubs.txt` in any year. 2020 has not reached `merge` yet, so the `stage()` fix is still untested live; expected before the 15:07 check. Login-node cgroup at 988/1,000 pids. |

| 2026-09-13 15:32 | **2020 fully predicted (15,968/15,968); `merge` (`178885607`) ran 15:17:31–15:29:15, exit 0.** 2019 composites complete, p10,680 (67 %), 7 groups done, 8 live; 2018 c15,872 (99 %) p1,796 (11 %), 14 groups submitted, all 4-chunk; 2017 c8,614 (54 %). 87 jobs: 63 presegment (60 × 2017, 3 × 2018) + 22 GPU (18 running, 4 queued) + orchestrator + 1 foreign. One `my9km_orch`; no STOP/HALT. Last hour (14:29 → 15:29): GPU **4,997 tiles/h**, presegment **5,223 composites/h**. SU billed **14,835 vs 15,399 expected — ratio 0.963 → ~19.6 KSU projected**. Free inodes 3.21 M. Left: 35,428 tiles, 7,450 composites (~1.4 h); `state.json` ETA for the last prediction **~00:20 on 14 Sep**. Checks: zero non-zero exits in 27 logs since 14:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`. |
| 2026-09-13 15:32 | **The `stage()` fix was exercised for real and held.** Merge appends chunk by chunk through its whole run (its log: "merged 25 … 50 … 75 chunks …"), and the 15:29 pass evaluated 2020 at ~15:27:55, when merge was ~88 % through: output non-empty, job still live. **The original gate would have submitted `boundary` on that partial map; the fixed one waited.** Merge's last write was 15:29:12. **`boundary` (`178885981`) was then submitted on the next pass, at 15:39:17** — 10 minutes after merge ended, on the complete file, with no retry needed. |

| 2026-09-13 16:32 | 2020 in post-processing: `boundary` ended 16:22:24 (exit 0, scanned **1,220,443** polygons = the merged file's row count exactly); `overlaps` (`178887095`) submitted 16:25:02, **after** boundary ended — the fixed gate held on its second hand-off too. Delivery expected ~16:50. 2019 p12,920 (81 %), 7 groups done, 8 live; 2018 composites all but 3, p4,696 (29 %), 14 live, 1 waiting; 2017 c12,955 (81 %), GPU not started. 71 jobs: 48 presegment (all 2017) + 22 GPU (all running) + 2020 overlaps + orchestrator. One `my9km_orch`; no STOP/HALT. Last hour (15:29 → 16:26): GPU **5,393 tiles/h**, presegment **4,653 composites/h**. |
| 2026-09-13 16:32 | SU billed **14,886 vs 16,195 expected — ratio 0.919**, but read that as lag, not savings: billed rose only 50 SU this hour because almost nothing ended while 22 GPU jobs (~790 SU/h between them) ran unbilled. On the steadier ~0.95 trend of the last few hours, ~19.3 KSU projected — under 30 either way. Free inodes 3.18 M. Left: 30,288 tiles, 3,016 composites (~40 min); `state.json` ETA for the last prediction **~23:45 tonight**. Checks: zero non-zero exits in 17 logs since 15:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`, 2017 not yet in sampredict. Login-node cgroup 985/1,000 pids. |

| 2026-09-13 17:32 | **2020 DELIVERED at 16:37**, fifth complete year and the first to run the whole chain under the fixed `stage()` gate. merge → boundary → overlaps → classified each started only after the previous job had ended (overlaps ended 16:33:03, classified built 16:37:16). On `/g/data`, sizes identical to scratch: `final` 3.11 GB, `final_classified` **429,579** polygons (1.45 GB), `final_good` **300,563** (1.05 GB). **2020 cost 2,345 SU.** |
| 2026-09-13 17:32 | **Cost, bottom-up from the five delivered years:** 2023 3,537 · 2022 2,459 · 2025 2,598 · 2021 2,294 · 2020 2,345 = **13,233 SU**. Without the 2023 outlier (wall-kills, peak contention) the mean is 2,424/yr, so three more years ≈ 7.3 KSU → **~20.5 KSU total**, under 30. This is more trustworthy than the guard's ratio, which reads 15,502 vs 16,994 = 0.912 but lags while 24 GPU jobs run unbilled. |
| 2026-09-13 17:32 | Progress at 17:25: 2019 p14,992 (94 %), 11 groups done, 4 live; 2018 p7,636 (48 %), all 15 groups live; **2017 GPU stage started** — c15,433 (97 %), p484, 9 groups live, 6 waiting, **all 9 submissions 4-chunk** (left=1,064/1,068). 47 jobs: 17 presegment (2017 tail) + 28 GPU (24 running, 4 queued) + orchestrator. One `my9km_orch`; no STOP/HALT. Last hour (16:26 → 17:25): GPU **5,614 tiles/h**; presegment 2,534 composites/h, winding down with only 535 composites left. Free inodes 3.16 M. Left: 24,792 tiles; `state.json` ETA for the last prediction **~23:15 tonight**. Checks: zero non-zero exits in 38 logs since 16:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`. Orchestrator handover due ~22:10 (24 h job started 00:09), about an hour before the last prediction. |

| 2026-09-13 18:32 | Clean hour, nothing delivered. At 18:22: 2019 p15,788 (99 %), 14 groups done, 1 live — `merge` expected within the hour; 2018 p10,484 (66 %), 1 done, 14 live; 2017 p2,896 (18 %), 14 groups live. **All presegment is finished**: 2017 read c15,967 at 18:22 because its last composite landed just after that pass; a recount at 18:32 finds all 15,968, and no tile is marked FAILED in any 2017 presegment timing log, so the one waiting group goes out on the next pass. 30 jobs: 29 GPU (27 running, 2 queued) + orchestrator. One `my9km_orch` (`178873166`); no STOP/HALT. Last hour (17:25 → 18:22): GPU **6,369 tiles/h**, the best rate of the run, now that no presegment competes for the filesystem. SU billed 16,137 vs 17,815 expected (0.906, lagging — 27 GPU jobs unbilled); bottom-up projection unchanged at ~20.5 KSU. Free inodes 3.14 M. Left: 18,736 tiles; `state.json` ETA for the last prediction **~22:40**. Checks: zero non-zero exits in 21 logs since 17:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`, all 14 of 2017's GPU submissions 4-chunk. |

| 2026-09-13 19:32 | **2019 fully predicted (15,968/15,968); in post-processing.** `merge` (`178889472`) submitted 19:07:07, ran to 19:20:09 (last write 19:20:05), exit 0; the ~19:17 pass found it still live and waited; `boundary` (`178889855`) submitted 19:29:03, after merge ended — third clean hand-off under the fixed gate. Delivery expected ~20:45. 2018 p13,960 (87 %), 4 groups done, 11 live; 2017 p7,108 (45 %), all 15 live (the last group went out as expected). 27 jobs: 25 GPU (all running) + 2019 boundary + orchestrator. One `my9km_orch` (`178873166`); no STOP/HALT. Last 68 min (18:22 → 19:30): GPU **6,969 tiles/h**, a new high. SU billed 16,748 vs 18,862 expected (0.888, lagging — 25 GPU jobs unbilled); 2019 so far 2,239 SU; bottom-up projection still ~20.5 KSU. Free inodes 3.11 M. Left: 10,868 tiles; `state.json` ETA for the last prediction **~22:00**, so 2018's and 2017's post-processing will straddle the orchestrator handover (~22:10). Checked that this is safe: `classified` runs inline in the orchestrator, but the handover happens only **after a complete pass** (`qsub` successor, then `exit 0`, and the EXIT trap frees the lock so the successor does not wait), never mid-stage. The successor sources the same `config`, so both overrides carry across. Checks: zero non-zero exits in the 6 logs since 18:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`, all 15 of 2017's GPU submissions 4-chunk. |

| 2026-09-13 20:32 | **2019 DELIVERED at 20:24**, sixth complete year. Every hand-off waited for the previous job to end (merge ended 19:20:09 → boundary submitted 19:29:03; boundary ended 20:02:32 → overlaps submitted 20:13:07; overlaps ended 20:20:58 → classified 20:24:47). Boundary scanned **1,242,071** polygons, exactly the merged row count. On `/g/data`, sizes identical to scratch: `final` 3.08 GB, `final_classified` **362,732** polygons (1.17 GB, the lowest of the six years so far), `final_good` **295,744** (0.97 GB). **2019 cost 2,242 SU** (its ledger's two un-ended ids are the s9/s10 jobs deleted while queued, which never ran and bill nothing). Six years delivered for **15,475 SU**. |
| 2026-09-13 20:32 | At 20:26: 2018 p15,760 (99 %), 12 groups done, 3 live; 2017 p10,500 (66 %), 1 done, 14 live. 17 jobs: 16 GPU (all running) + orchestrator. One `my9km_orch` (`178873166`); no STOP/HALT. Last hour (19:30 → 20:26): GPU 5,541 tiles/h, tapering as groups finish. SU billed 18,209 vs 19,554 expected (0.931); bottom-up ~20.6 KSU projected (2018 ~2.7 KSU once its 3 live groups bill, 2017 ~2.4). Free inodes 3.09 M. Left: 5,676 tiles; `state.json` ETA for the last prediction **~21:40**. Checks: zero non-zero exits in 11 logs since 19:32, no pooler errors, no memory kills, no duplicate stubs in any year, `PER_SAM_NEW=4`. Login-node cgroup 900/1,000 pids. |

| 2026-09-13 21:32 | **2018 fully predicted; in post-processing.** `merge` (`178891646`) submitted 20:47:51, ended 21:04:22 (14:01, exit 0) with **1,271,182** polygons — the most of any year; `boundary` (`178891927`) submitted 21:08:57, after merge ended, and is running (its "scanned" count reaches the log only at job end, so the row-count match is checked next hour). Delivery expected ~22:30. **2018 has cost 2,829 SU**, the dearest year after 2023, consistent with its larger polygon count. 2017 p14,328 (90 %), 7 groups done, 8 live. 10 jobs: 8 GPU (all 2017, all running) + 2018 boundary + orchestrator. One `my9km_orch` (`178873166`, 21:22 of walltime used); no STOP/HALT. Last hour (20:26 → 21:30): GPU 3,765 tiles/h, tapering as groups finish. SU billed **19,479 vs 20,088 expected (0.970)**; bottom-up ~20.6 KSU projected. Free inodes 3.07 M. Left: 1,640 tiles; `state.json` ETA for the last prediction **~21:50**. **Handover due at the first pass end after 22:09:44** (22 h since the 00:09:44 start). Checks: zero non-zero exits in 9 logs since 20:32, no pooler errors, no memory kills, no duplicate stubs in 2018 or 2017, `PER_SAM_NEW=4`. |

| 2026-09-13 22:32 | **2018 DELIVERED at 22:02**, seventh complete year. Hand-offs all waited: boundary ended 21:44:55 having scanned **1,271,182** polygons, exactly the merged row count → overlaps submitted 21:51:06, ended 21:59:35 → classified 22:02:14. On `/g/data`, sizes identical to scratch: `final` 3.12 GB, `final_classified` **306,143** polygons (0.97 GB), `final_good` **243,711** (0.79 GB). Most segmented polygons of any year yet the fewest classified; 2018 was a severe drought year across eastern Australia, which would fit, but that is an explanation, not a check. **2018 cost 2,832 SU.** Seven years delivered for **18,307 SU**. |
| 2026-09-13 22:32 | **Orchestrator handover worked.** `178873166` finished its pass, submitted its successor at 22:13:44 and exited 0 (22:13:48, 27.6 SU for its 22 h). The successor `178895040` started 90 s later (22:15:16), holds the lock, and is the only `my9km_orch`; its first pass ran normally with both config overrides in force. |
| 2026-09-13 22:32 | **2017 fully predicted (15,968/15,968) — every tile of all eight years is now predicted.** All 2017 GPU jobs have ended; `merge` (`178895256`) submitted 22:26:25 and running. Delivery expected ~00:05, after which the orchestrator should log `ALL YEARS COMPLETE` and exit. 19 jobs: orchestrator + 2017 merge + **17 foreign** (`ns_zones` × 15, `ns_analysis` × 2). No STOP/HALT. SU billed **20,551** — per year 2023 3,537 · 2022 2,459 · 2025 2,598 · 2021 2,294 · 2020 2,345 · 2019 2,242 · 2018 2,832 · 2017 2,244 (GPU complete, post-processing still to bill ~3 SU). The guard's ratio is 1.012 at 8.0 year-equivalents, exactly on the 2024 baseline. **Final total ≈ 20.6 KSU** plus ~50 SU of orchestrator jobs, against the 30 KSU ceiling and the ~20 KSU planned. Free inodes 3.06 M. Checks: zero non-zero exits in 11 logs since 21:32, no pooler errors, no memory kills, no duplicate stubs in 2017. |

| 2026-09-13 23:32 | 2017 in its last post-processing stage. `merge` ended 22:39:18 → `boundary` (`178895482`) submitted 22:46:43, ended 23:25:28, having scanned **1,509,395** polygons, exactly the merged row count → `overlaps` (`178896949`) submitted 23:27:36, running. Delivery expected ~23:45–00:00. **2017 has 19 % more segmented polygons than any other year** (next highest: 2018's 1,271,182). Worth a look once it is classified: 2017 is the year Sentinel-2B joined, so its time series is the sparsest in the archive, and a thinner series could fragment segmentation. That is a hypothesis, not a finding. 8 jobs: orchestrator (`178895040`, the only one) + 2017 overlaps + 6 foreign. No STOP/HALT. SU billed 20,554. Free inodes 3.06 M. Checks: zero non-zero exits in 2 logs since 22:32, no pooler errors; **final duplicate sweep across all six years that used sampredict under this run (2025, 2021, 2020, 2019, 2018, 2017): zero stubs in more than one `done_stubs.txt`**; `PER_SAM_NEW=4`. |

| 2026-09-13 23:38 | **2017 DELIVERED at 23:38:34 — eighth and last year. `ALL YEARS COMPLETE: 8 of 8. Total billed 20554.8 SU over 36 h.`** Overlaps ended 23:35:52 → classified 23:38:24, so the gate held to the end. On `/g/data`, sizes identical to scratch: `final` 3.55 GB (the largest year), `final_classified` **314,858** polygons (1.04 GB), `final_good` **216,905** (0.74 GB). **2017 cost 2,248 SU.** The orchestrator (`178895040`) exited 0 and the queue holds none of this run's jobs. Orchestrator jobs across the run billed 44.7 SU (1.11 + 2.00 + 4.96 + 4.94 + 2.36 + 27.58 + 1.74). **Run total ≈ 20,600 SU.** Hourly monitoring stopped. Summary in section 0; `handoff.json` updated to `MULTIYEAR_9KM_RUN_COMPLETE`. |
| 2026-09-13 12:45 | **Login-node pressure (not the run):** this user's login-node cgroup was at **991 of 1,000 pids** and 3.68 of 4 GB, and a `fork` failed mid-check. The orchestrator is a PBS job and unaffected, but hourly checks and VS Code are. Holding it: 7 Claude processes (paddock-species ×3, including one from Sat 10:12; agriwebb ×2; shelterbelts2; nora_shelter) and 4 VS Code extension hosts, each with a 49-thread `pet` server. Left for the user to close — none were killed. |

## 6b. Scratch inode survey (2026-09-12)

Counted with `find -xdev` over every top-level directory of `/scratch/xe2/cb8590`. The project's
`xe2` scratch quota is 6,803,000 inodes with ~6,053,000 used across all xe2 users; **~3.7 M of
that is this user's**.

| files | directory | note |
|---:|---|---|
| 1,304,370 | `barra_trees_s4_aus_noxy_df_4326_2020/` | shelterbelts, not this project. All `.tif`, written 2026-09-01. **Its sibling years hold 710–892 files each**, so this one is an outlier by three orders of magnitude — worth a look before anything here is deleted. |
| 526,376 | `paddock-species-data/derived/national2024_9km/` | the live 9 km product; ~346,000 of these are the per-batch `.zarr` stores |
| 399,540 | `paddock-species-data/derived/national2024/` | retired 3 km run |
| 398,956 | `paddock-species-data/derived/national2023/` | retired 3 km run |
| 398,907 | `paddock-species-data/derived/national2022/` | retired 3 km run |
| 184,007 | `lidar/` | |
| 134,305 | `barra_trees_s4_ag_noxy_df_4326_2025/` | siblings hold 743–892 each |
| 74,347 | `gch_v2_ag_indices/` | |
| 61,435 | `elvis-shelterbelts/` | |
| 56,877 | `paddock-species-data/derived/map100/` | Riverina pilot |

**The 3 km runs contain no `.zarr` stores at all** — checked directly: `national2022/pred` is empty,
`national2023/pred` holds 320 files and `national2024/pred` 374, none of them zarr. The 3 km
pipeline used `predict`, which wrote GeoPackages only. Every zarr in the project is in the 9 km
2024 run (3,993 stores, ~346,000 files) plus 17 in `benchksu/` and `zarr_pilot/`. So there was
nothing to delete under that heading and nothing was deleted.

What the 3 km runs actually hold is ~398,000 files each of per-tile **composites and segmentations**
— intermediates, not products. The merged GeoPackages the manuscript still cites (the 3 km vs 9 km
class-agreement comparison) are single files and survive deleting the tiles.

**Reclaimed (user decision 2026-09-12, job `178843643`, `orch/reclaim_inodes.pbs`):** the 3,993 zarr
stores of the 2024 9 km run (~346,000 files) and `national{2022,2023,2024}/samgeo` (~1,196,000
files) — **~1.54 M inodes**, roughly tripling the headroom for this run.

Kept, and asserted present before the job deletes anything: `national_2023_crops.gpkg`,
`national_2024_crops.gpkg`, `national_2024_crops_classified.gpkg` (the style source
`run_national.sh classified` reads), `fig_extract/national_2024_centroids.csv`, every `aois.csv`,
and all 3,993 of the 9 km run's prediction GeoPackages. A grep over the pipeline confirmed nothing
reads the 3 km `samgeo/` trees.

Two things to know about what was given up. `national2022` had **no** merged GeoPackage — its 3 km
prediction stage never ran — so that year's 3 km composites are simply gone; 2022 is being rebuilt
at 9 km in this run anyway. And the 3 km composites cost ~6.6 KSU/year to build, so this is
irreversible in the practical sense, justified by the 2026-09-11 decision to keep 9 km tiling for
every year.

## 7. Not part of this run (do afterwards)

- ABS SA2 comparison for 2022 and 2023 (`abs_national.pbs` with `PRED=.../national_<Y>_crops_final.gpkg`,
  `ABS_EXTRA='--count-as-classified no_crop_shape'`) — the only two new years ABS can score.
- `compare_national.pbs` per year; cross-year consistency; GEE upload; the manuscript's three
  `*_multiyear_TEMPLATE.md` sections.
