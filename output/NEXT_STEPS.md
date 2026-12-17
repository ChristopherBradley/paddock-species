# Where the project stands, and what to do next

Rewritten 2026-11-19. The previous version (2026-08-27 evening, written before the nine-index
classifier, the 9 km re-run and the multi-year run) is `output/archive/NEXT_STEPS_2026-08-27_evening.md`.
Older history: `output/archive/NEXT_STEPS_2026-08-25_full.md`, `NEXT_STEPS_2026-08-27_full.md`.

> **Update 2026-12-08 (v3 doc).** The manuscript is now
> [NVT Cropping Polygons v3 (tracked changes)](https://docs.google.com/document/d/1LAfvHy6KI9y9ibaiEKmfscE10RSO8QvH3ftB8FxM9PQ/edit),
> every edit a suggestion. It removes yield, makes the multi-year paddock layer Product 2
> (`PADDOCK_LAYER.md`, `/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg`),
> adds season-matched FTW and AgriWebb boundary checks (`BOUNDARY_EVAL_V3.md`) and a shelterbelt Usage
> Notes section (`BOUNDARY_SHELTER_PADDOCKS.md`). If the yield removal is accepted, section 2 below
> (nine-index yield re-score) is no longer needed. Decisions and next steps:
> `manuscript_scidata/V3_CHANGES.md`. ePaddocks opinion: `EPADDOCKS_ASSESSMENT.md`.

> **One paragraph.** All nine national 9 km maps (2017-2025) are finished and on `/g/data`,
> with a consensus layer and private Earth Engine assets. The manuscript lives in the Google Doc
> "NVT Cropping Polygons" and the latest round of comment responses (2026-11-18) is waiting for
> Chris's pass. Two compute jobs remain. First, the user decided on 2026-11-19 to redo the yield
> predictions with the nine-index model, for cereals and legumes, which is a predict-only
> re-score of about 5.5 KSU across the nine seasons and must run before the scratch inputs
> expire around 20 February 2027. Second, the 2026 season, about 2.6 KSU, can run from
> mid-January 2027 once DEA holds mid-December imagery. Nothing can be published, submitted or
> put in a public viewer until GRDC has approved it, and the NVT agreement expires around
> April 2027.

---

## 1. Where things stand (2026-11-19)

**Maps.** Nine seasons at 9 km, `/g/data/xe2/cb8590/paddock-species-national-9km/national_<Y>_crops_final.gpkg`
with `_classified` and `_good` variants, plus `national_consensus_2017_2025.gpkg` (504,122
fields). The multi-year run finished 2026-09-13 for 20.6 KSU (`MULTIYEAR_9KM_RUN.md`), 2024 for
2.5 KSU before it (`NATIONAL_2024_9KM_RESULTS.md`). Earth Engine holds every year and the
consensus layer as private assets. The public app was deleted on 2026-09-21 pending GRDC review.

**Models.** The classifier is `group3_map_sharma6.joblib`, 153 features from nine indices (macro
F1 0.890 temporal, 0.892 spatial). The yield model in every map is `cereal_yield.joblib`, the
51-feature NDVI/NDYI/CFI model (spatial R² 0.526, RMSE 1.21 t/ha). No legume or canola yield is
in the maps. Models are not released (user decision 2026-09-21).

**Manuscript.** The Google Doc is the ground truth and `output/manuscript_scidata/MANUSCRIPT_DRAFT.md`
is its mirror as of 2026-09-14. `GDOC_COMMENT_RESPONSES.md` (2026-11-18) answers John's and
Justin's comments in Doc order, with Ctrl+F find strings and replacement text. Its "six things
that change what the paper claims" are the first thing to read.

**GRDC.** The NVT licence (RS25-06) requires GRDC review of every publication and viewer, at least
ten business days, and expires about April 2027, when clause 6.4(b) requires the NVT resources to
be destroyed. CC BY needs explicit consent. See the memory `grdc-publication-agreement`.

**Budget.** xe2 has 131.7 KSU available for 2026.q4 as of today (grant 204, used 72). The
quarter ends 31 December 2026. /g/data for xe2 is 98% full (138.8 of 141.2 TiB), so check
headroom before copying another set of national GeoPackages there.

## 2. Decision: redo yield with the nine-index model, cereals and legumes

Chris decided this on 2026-11-19. The maps currently carry the 51-feature cereal model although
the nine-index refit was validated on 2026-09-11, because the multi-year run was launched under
option B of `COMMENT_RESPONSES.md` §3 (ship now, keep 51 features). That was a choice, not an
oversight, and the plan below replaces it.

### 2.1 Why

Same rows, same splits, satellite features only, spatial transfer (`YIELD_GROUP3_3INDEX.md`,
`YIELD_GROUP3_9INDEX.md`, scatter plots in `YIELD_PRED_VS_ACTUAL.md` and
`YIELD_PRED_VS_ACTUAL_9INDEX.md`):

| crop | n | year+state baseline R² | 51 features R² / RMSE | 153 features R² / RMSE |
|---|---:|---:|---|---|
| Cereal | 1119 | 0.294 | 0.526 / 1.21 t/ha | **0.564 / 1.16 t/ha** |
| Legume | 490 | 0.133 | 0.371 / 0.90 t/ha | **0.458 / 0.84 t/ha** |
| Canola | 585 | 0.316 | 0.284 / 0.74 t/ha | 0.299 / 0.73 t/ha |

Canola stays out: optical features do not beat year and state, and Sentinel-1, which lifts it to
0.354, was not acquired nationally. Legume yield goes in with the species-pooling caveat from
`COMMENT_RESPONSES.md` §2 (faba bean medians 3.14 t/ha against chickpea 1.51, so a pooled
prediction reads as "yield if this were a typical legume"). Legume RMSE is 43% of the median
yield against 30% for cereal.

### 2.2 Code changes first (no SU)

**Status 2026-12-11: items 1, 2, 3 (run_national.sh only) and 6 are in the code, uncommitted;
items 4 and 5 are written as `src/paddocks/fit_yield_153.pbs` and `src/paddocks/smoke_predict_153.pbs`,
not submitted.** New models are `cereal_yield_153.joblib` and `legume_yield_153.joblib`, so the
51-feature `cereal_yield.joblib` stays as the record of the released maps. Every output is now
stamped with its models (`provenance.py`), `ndvi_amp` goes on every polygon
(`--amp-all-polygons`), and `output/LAYER_PROVENANCE.md` lists which released layer needs re-running.
The orchestrator is unchanged: it hard-codes `$M/pred` and has no predict-only path, so drive the
re-score with `run_national.sh` (`PRED=... SP_NODEP=1 ORCH_EXTRA=--no-sam`, see its header).

1. `fit_yield_model.py` reads only the `--indices` files. Add the `--bands` /
   `--bands-keep-families` pathway, the same assembly as `train_yield.py` and
   `yield_pred_vs_actual.py`, so it fits on the classifier's 153 columns and records them in
   the bundle.
2. `predict_tile.py` takes one `--yield-model` and scores only polygons whose class matches it.
   Make it take a cereal and a legume model and score each class with its own.
3. `run_national.sh` `PREDICT_ARGS` passes both models. The multi-year orchestrator
   (`orch/multiyear_9km.sh`) needs the two live fixes from `orch/config` folded in first
   (`PER_SAM_NEW=4` and the `stage()` job-gone check, see `MULTIYEAR_9KM_RUN.md` §0).
4. Refit `cereal_yield.joblib` and `legume_yield.joblib` on `keep_reviewed`, 153 columns, one
   job like `yield_refit.pbs` (about 1 SU). The ABS calibration factor is withdrawn, so nothing
   to refit there.
5. Smoke-test one real tile and check `n_feat_present` equals 153 before any batch job. A
   two-source bundle predicts garbage, not an error, when one source is missing (memory
   `multi-source-model-bundle-silent-nan`).
6. While the predict stage is open, write the 153 per-polygon features to a parquet beside each
   tile's GeoPackage (`COMMENT_RESPONSES.md` §3 item 4). The features are the expensive part
   and are discarded today. With them kept, any later yield change is a re-score costing almost
   nothing instead of this 5 KSU pass.

### 2.3 The run: predict-only, per season

The SAM polygons for every season are on scratch (`derived/national<Y>_9km/samgeo/*_filt.gpkg`,
63,948 files for 2024), so SAM and presegment do not run again. Predict re-reads the DEA datacube
(ten bands, DOY 90-350, EPSG:3577) for each of the 15,968 parent tiles and re-scores the
polygons. The invocation exists in `sampredict.pbs`:

    qsub -q normalbw -l ncpus=4,ngpus=0,mem=34GB -v "...,WORKERS=4,ORCH_EXTRA=--no-sam" sampredict.pbs

Per season: 60 chunks of predict-only, then merge, boundary, overlaps, classified, the
union-yield backfill (`backfill_union_yield.pbs`) and the copy to `/g/data`. Keep the current nine
GeoPackages until the new ones pass the integrity checks in `MULTIYEAR_9KM_RUN.md` §0, then
delete one set.

### 2.4 Cost estimate: about 5.5 KSU for nine seasons

| item | basis | SU |
|---|---|---:|
| predict, one season | 15,968 tiles at 93 s per tile per worker (`FUSED_PREDICT_BENCHMARK.md`, normalbw), 4 workers in a 34 GB job billed as 4.25 cores at 1.25 SU/h = 5.3 SU/h, so 0.034 SU per tile | ~550 |
| cross-check | `BENCH_KSU.md` "predict on bw8 only", one national year | 522 |
| merge, boundary, overlaps, classified, one season | 2024: merge + boundary 3.7 SU, the rest small | ~20 |
| nine seasons | 9 x ~570 | ~5,100 |
| one-chunk benchmark before the run | 267 parents | ~10 |
| union-yield backfill, all seasons | job 178931394 | 1 |
| ABARES/ABS yield comparison and Fig. 6 | `gdoc_comment_analyses.pbs` | 1 |
| **plan** | | **~5.5 KSU** |
| halt ceiling | the orchestrator's 1.35x rule | 7.5 KSU |

Note the 2023 season cost 1.4x the others in the multi-year run under filesystem contention, so
7 KSU is the plausible worst case. Benchmark one chunk first and stop if the projection exceeds
0.65 KSU per season.

### 2.5 Deadline: the scratch inputs expire around 20 February 2027

The `samgeo`, `chunks`, `pred` and `sam` trees for all nine seasons have access times of
2026-11-12, from the touch run NCI objected to (HELP-211897). NCI quarantines files 100 days
after last access, so they reach the limit around 2027-02-20. Do not touch, read or copy them
to reset that clock. Run the re-score before then, or, if they are quarantined first, restore
them with `nci-file-expiry recover` and then run. Without the SAM polygons the redo becomes a
full season each (section 3 cost, nine times).

### 2.6 After the run

- Google Doc: Table 6, the yield paragraph in Technical Validation, Methods R² 0.526, Fig. 6,
  Data Records (`yield_tha` on cereal and legume polygons) and the Usage Notes legume sentence.
  Items 21 and 44 of `GDOC_COMMENT_RESPONSES.md` currently correct the Doc back to the 51-feature
  numbers. After the redo the Doc's nine-index numbers are the right ones, so do these edits
  after the run, not before.
- `README.md` yield paragraph and Fig. 6 regenerated with `Fig06_yield.py`.
- Earth Engine annual assets carry no yield columns, so nothing to re-upload unless yield is
  wanted in the viewer.
- Code Availability in the Doc still says the yield models are released. They are not (user
  decision 2026-09-21). Fix that sentence in the same pass.

## 3. The 2026 season

### 3.1 When

Predict reads DOY 90 to 350, so the 2026 season needs imagery to 16 December 2026 in DEA's ARD
collections (`ga_s2am_ard_3`, `ga_s2bm_ard_3`, `ga_s2cm_ard_3`), which land days to weeks after
acquisition. Start mid-January 2027. Do the yield redo (section 2) first so 2026 is scored once,
with both yield models.

Two things to settle before then. The NVT agreement expires about April 2027 and clause 6.4(b)
then requires destroying the NVT resources. The 2026 map needs only the trained models, but
whether retained models count as derived NVT resources is a question for GRDC, not something to
assume. And `module load dea/20231204` must still exist on gadi, or the datacube reads need
re-testing on the replacement.

### 3.2 How

The same pipeline as the multi-year run, with the orchestrator fixes folded in: `grid` from the
2024 9 km lattice (`GRID_FROM=2024_9km`), 60 chunks, presegment on normalbw, `sampredict` on
gpuvolta with `PER_SAM=4` and `--no-zarr`, then merge, boundary, overlaps, classified and the
copy to `/g/data`. Then `abs_national.pbs` once ABS publishes 2026 sown area (about two years
later), `compare_national.pbs`, the consensus layer rebuilt for 2017-2026 and the GEE upload.

### 3.3 Cost estimate: about 2.6 KSU

| stage | basis (2024 9 km run, `NATIONAL_2024_9KM_RESULTS.md` §6) | SU |
|---|---|---:|
| presegment (composites) | 59 jobs + p006, normalbw | 414 |
| SAM + predict | 15 gpuvolta groups | 2,079 |
| merge + boundary | | 4 |
| overlaps, classified, copy | small CPU jobs | ~20 |
| comparisons (ABS x4, compare) | | 11 |
| consensus rebuild and GEE upload | 2026-09-14 jobs | ~5 |
| **plan** | | **~2.55 KSU** |

The seven ordinary seasons of the multi-year run averaged 2,431 SU and the 2023 season cost
3,537 under filesystem contention, so plan 2.6 KSU with a 3.6 KSU ceiling. Scratch inodes, not
SU, were the binding constraint last time. With `--no-zarr` a season writes about 72k files.

## 4. Other open items, in order

1. **Manuscript.** Work through `GDOC_COMMENT_RESPONSES.md` in the Doc, EDIT and DECIDE items
   first. Hold the yield-dependent items (21, 44, Table 6, Usage Notes legume sentence) until
   section 2 is done. Then re-export the Doc to `MANUSCRIPT_DRAFT.md` and commit.
2. **GRDC.** Send the paper for review at least ten business days before any submission. Ask for
   CC BY 4.0 consent (fallback CC BY-NC, which rules out Scientific Data). Keep the shelterbelt
   framing. Everything, including the Earth Engine app and a DOI deposit, waits for sign-off.
   Aim to submit before the agreement expires in April 2027.
3. **Dataset DOI** after GRDC approval.
4. **2017 polygon count.** 1,509,395 merged polygons, 19% above any other year, with fewer
   classified. Sparse Sentinel-2 (S2B joined mid-2017) fragmenting segmentation is a hypothesis
   only. Check before using 2017 in cross-year comparisons.
5. **Scratch hygiene.** The training tables (`samgeo/ts_v2`, `samgeo/bands_ts`,
   `s1_paddock_ts_SENSITIVE.csv`, `keep_arms`, `nvt_trials_labeled.csv`) and `derived/models`
   are on scratch and regenerable only at cost (the S1 download alone was 91 SU). Copy what is
   worth keeping to `/g/data/xe2/cb8590/paddock-species-data/` as part of real work, never as a
   way to reset access times. The nine `national<Y>_9km` trees can be deleted once section 2
   is done.
6. **Uncommitted work.** Since commit `de74437` (2026-09-14): the ABS calibration withdrawal
   (`YIELD_CALIBRATION.md`, `drop_calibrated_yield.pbs`, `drop_gpkg_column.py`), the regenerated
   Figs 1, 3, 5, 6 and 7 with the darker cereal colour in `_style.py`, the Fig. 3 minority-share
   variants, the FTW comparison scripts and examples, `gdoc_comment_analyses.py` and its report,
   `GDOC_COMMENT_RESPONSES.md`, the yield predicted-vs-actual script and reports, the two S1
   yield reports and this file. Commit when Chris asks. Nothing sensitive is tracked: the
   per-trial figures and CSVs carry `_SENSITIVE` in their names.

## 5. Where the artefacts are

| artefact | location |
|---|---|
| classifier | `derived/models/group3_map_sharma6.joblib` (153 features) |
| yield model in the maps | `derived/models/cereal_yield.joblib` (51 features) |
| national maps, nine seasons | `/g/data/xe2/cb8590/paddock-species-national-9km/national_<Y>_crops_final{,_classified,_good}.gpkg` |
| consensus layer | same folder, `national_consensus_2017_2025.gpkg` |
| per-season scratch trees (SAM polygons, predictions) | `derived/national<Y>_9km/{samgeo,chunks,pred,sam,compare,gee_stage}` |
| 9 km grid | `derived/national2024_9km/aois.csv` (15,968 parents, reused by every season) |
| training tables | `derived/samgeo/ts_v2/`, `derived/samgeo/bands_ts/`, `derived/s1_paddock_ts_SENSITIVE.csv`, `derived/keep_arms/`, `derived/nvt_trials_labeled.csv` |
| yield out-of-fold predictions | `derived/yield_pred_vs_actual{,_9index,_9index_s1}_SENSITIVE.csv` |
| Earth Engine | `projects/ee-christopher-bradley/assets/paddock_species_national_<Y>_9km_crops`, `..._consensus_2017_2025/p000-p019`, all private; viewer `src/paddocks/gee/visualise_national_crops.js` |
| manuscript | Google Doc "NVT Cropping Polygons"; mirror `output/manuscript_scidata/MANUSCRIPT_DRAFT.md` |
| orchestrator | `src/paddocks/orch/` (`multiyear_9km.sh`, `config`), state in `derived/orch/state.json` |
| the long history | `output/archive/`, `output/PROJ_NOTES.md` |

`derived` is `/scratch/xe2/cb8590/paddock-species-data/derived`.

## 6. Reports, in reading order

`README.md` → `MULTIYEAR_9KM_RUN.md` (the nine maps and their cost) → `NATIONAL_2024_9KM_RESULTS.md`
(the 2024 run and its ABS score) → `manuscript_scidata/GDOC_COMMENT_RESPONSES.md` (what the paper
should say now) → `manuscript_scidata/COMMENT_RESPONSES.md` §2-3 (legume yield, the yield refit
options) → `YIELD_PRED_VS_ACTUAL.md`, `YIELD_PRED_VS_ACTUAL_9INDEX.md`,
`YIELD_PRED_VS_ACTUAL_9INDEX_S1.md` (why cereal and legume yield ship and canola does not) →
`YIELD_GROUP3_9INDEX.md` (the refit) → `GROUP3_MODEL_shipped_plus_sharma6_VALIDATION.md` (the
classifier) → `YIELD_CALIBRATION.md` (withdrawn calibration, kept as the record).
