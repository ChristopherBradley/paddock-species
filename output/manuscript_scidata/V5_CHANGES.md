# NVT Cropping Polygons, v5 (2026-12-11)

Google Doc: https://docs.google.com/document/d/1qZLfhx1AA741qd0y1SntPY1J-J5a_6W70PB_NKcLgUw/edit (same folder as v4). The v4 doc is unchanged.

## How v5 is built

- Source: the Drive docx export of v4 on 2026-12-11. It holds your accepted v4 changes (Abstract to Methods), your
  direct edits and your new comments. Threads you resolved are not in Google's export, so they do not come back.
- Every paragraph with a v5 edit is a word-level diff against your text, authored "Claude v5", with one "Why:"
  comment listing its reasons. Paragraphs with pending v4 suggestions and no v5 edit keep their "Claude v4" marks.
- Every thread you commented on in this round has one reply. Justin's notes are now a single comment on the
  Background & Summary heading, starting "Justin:", with no preamble. The old thread is dropped.
- Code: `src/manuscript_v5/build_v5.py` (edits), `replies_v5.py` (replies and reasons), `dump_threads.py` (thread
  list of an export). The word-diff engine is `src/manuscript_v4/rediff.py`. Rebuild:

      DOCX_SKILL=<docx skill dir> /g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python \
          src/manuscript_v5/build_v5.py output/manuscript_scidata/v5_tracked/v4_unpacked <work dir> \
          output/manuscript_scidata/v5_tracked/NVT_v5_TRACKED.docx

## What changed

**"Field" throughout.** Every "paddock" is now "field", including "field layer" for Product 2. PaddockTS and
ePaddocks keep their names.

**Legume yield is back.** Methods give the legume model (490 trials, spatial-transfer R² 0.458 against 0.133 for
a year-and-state mean, RMSE 0.84 t/ha), with the species-pooling caveat. The abstract reports the R² values as
you asked: cereal 56%, legume 46%. Also changed: yield_tha on cereal and legume polygons, "yield models" in Model
artefacts and Code Availability, one legume sentence in Technical Validation and one in Usage Notes.

**NLUM is no longer a comparison.** Removed: the grazing check, the composition comparison in Data sources, the
NLUM paragraph and heading in Technical Validation, and NLUM in the Background summary. NLUM still selects the
tiles. WorldCereal stays and becomes the third comparison product.

**"Error" becomes "difference"** wherever the map is compared with ABS or ABARES: Comparisons, Table 5, the ABS and
multi-year results, the yield comparison and the abstract. "Error" stays for RMSE against trial yields, label
error and classification error.

**ABS and ABARES sources.** Two new sentences in Data sources. Since 2022-23, ABS crop area comes from satellite
crop maps made by Digital Agriculture Services plus levy records, so the ABS series is itself a model output.
ABARES figures are its own estimates from seasonal conditions and industry contacts. New reference ABS (2025).
`abs_fetch.py` and `abares_fetch.py` called ABS a census or survey, which is corrected.

**Smaller fixes.**
- "independent" is gone from the 3 km tile test ("closer to the ABS area totals").
- "respectively" removed.
- The protocol's five days, without "about".
- The 100-site review moved before the rules.
- The two ABS sentences combined into one.
- "against ABS sown area in each SA2".
- WorldCereal "version 1.0.0".
- John's "X day annual window" placeholder filled: day 90 to day 350 of the year.
- "Every polygon carries its NDVI amplitude" (the v4 suggestion is withdrawn).

## Code and data (your comment on "the same 153 features")

The code now does what the v5 text says. Nothing was submitted or committed, and nothing was written under /g/data.

- **Two yield models.** `fit_yield_model.py` fits cereal and legume models on the same 153 features as the
  crop-type classifier (`--bands`), and refuses canola. `predict_tile.py --yield-model` takes both, and each
  model scores only its own class. A single model still behaves as before.
- **ndvi_amp on every polygon** (`--amp-all-polygons`, on in `run_national.sh`). Free for too_few_observations
  polygons, where it was already computed and discarded. For the size-filtered polygons it needs a wider read:
  roughly 5% more time per tile, more where a tile had no classified polygon. The smoke test measures it.
- **Which method made each layer.** Every GeoPackage now carries a stamp in its own metadata: classifier, yield
  models, settings, git commit (`src/paddocks/provenance.py`; `ogrinfo -so` shows it). `merge_national.pbs`
  refuses to merge a season whose batches mix models. `output/LAYER_PROVENANCE.md` lists every released layer,
  how it was made and whether it needs re-running: the nine annual maps and their classified/good copies do,
  the consensus and multi-year layers do not, unless the re-score changes a crop type.
- **too_few_observations window.** Fewer than 10 dates with at least 50% of the polygon clear, between day 90
  and day 350 of the year (31 Mar to 16 Dec). This matches the v5 text.
- **Per-polygon features** (`--write-features`): one parquet of the 153 features per batch, about 36,000
  files over nine seasons (about 2% of the inodes left on xe2 scratch).
- **Bugs fixed on the way.** `predict_tile.py --help` crashed; a batch with no classified polygon exited 1 after
  writing; size-filtered polygons were dropped on tiles with no 10-observation polygon. In the released maps a
  polygon reconciled from cereal to canola kept its cereal yield; merges and the backfill now take yield only from
  a piece of the same class.
- **Checked** on synthetic tiles and training tables: same columns in the same order as the validated assembly,
  51-feature predictions identical to before, class and probabilities unchanged. `merge_tile_boundaries.py` and
  `backfill_union_yield.py` are compiled and reviewed but not yet run on real data.

**Ready to submit:** `src/paddocks/fit_yield_153.pbs` fits both models (about 0.3 SU), then
`src/paddocks/smoke_predict_153.pbs` tests one tile against the old settings and the released 2024 map (about
0.5 SU). Then the nine-season re-score through `run_national.sh` (about 5.5 KSU). Commit the code first: the
stamps record the git commit and currently say "dirty".

## Checks you asked about

- **Canola composition 4-7%.** It is a median difference across SA2s per season (7.0%, 7.1% and 4.3%), so the
  abstract now says "differs from ABS by a median of 4-7% in 2022-2024". The 88-96% is the area-weighted ratio
  and is right.
- **Justin's yield sums.** On the released maps, national cereal production follows ABARES with r = 0.91 and is
  within 7% in six of nine seasons. Part of this is two biases cancelling: area at 53-74% of ABARES and yield at
  1.3-2.1 times ABARES. WA and SA production is 0.4-0.6 of ABARES.
- **John and "A potential issue".** He never commented on that wording. His comment was on "the three groups".
- **100 sample sites.** The review in the repo (`output/REVIEW_CALIBRATION.md`) sampled 96 trials and has verdicts
  on 60. Check which review the sentence means.

## Decisions for you

1. **Boundary reference.** You asked for automatically digitised outlines that you then check. The plan is in the
   reply on John's segmentation thread: 300 random points, high-resolution chips, SAM point prompts, my check,
   then yours in QGIS. It is not started. Esri's terms need checking before traced outlines are published.
2. **Cadastre.** It gives a partial check only (lot lines). I suggest running it after the digitised sample, NSW
   first.
3. **WorldCereal.** It stays as a comparison. Say if "only ABS and ABARES" meant dropping it too.
4. **The shelterbelt sentence in Background.** It would read better last in its paragraph. Not changed.

## Next steps

- Review v5 from Technical Validation on: the v4 suggestions there are still pending.
- Commit the code, then run `fit_yield_153.pbs` and `smoke_predict_153.pbs` (under 1 SU together).
- 153-feature yield re-score for cereals and legumes before the scratch inputs expire around 2027-02-20
  (`output/NEXT_STEPS.md` section 2, about 5.5 KSU). It also gives ndvi_amp on every polygon.
- GRDC sign-off before anything is published.
