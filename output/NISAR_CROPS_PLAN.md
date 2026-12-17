# NISAR and L-band radar for crop species and yield: plan

Written 26 November 2026 in the shelterbelts3 session that tested NISAR on tree belts. The tree result, the NISAR
archive facts and the national cost estimates are in
`/home/147/cb8590/Projects/shelterbelts3/output/NISAR_TREE_BELTS_AND_CROPS.md`. This file holds the crop part, for a
new session in this repo to carry out. The user chose option C (section 3) on 26 November 2026.

Aggregate only. Nothing in this file is site-level, and nothing written while following it may be either, unless the
file name carries `_SENSITIVE`.

## 1. Why NISAR itself cannot be tested yet

NISAR improved the Sentinel-2 tree classifier on the 381 NSW lidar validation tiles, raising F1 from 89.9% to 91.3%.
Sentinel-1 in the same role added 0.3-0.5%. The question here is whether L-band does anything similar for crop
species and yield.

The NVT labels cannot answer that with NISAR data.

- The NVT trials in this repo were sown in 2017-2024. The last were harvested in early 2025.
- The earliest NISAR GCOV granule over Australia is dated 20 November 2025. Only 158 granules are dated before June
  2026, against about 1,080 a month since. ASF's first public release holds observations from 17 June 2026 onward, and
  ASF expects to add the earlier record by the end of 2026. That backfill would help options A and B, which use the
  2026 season, but it cannot reach the 2017-2024 labels.
- No labelled growing season therefore has any NISAR data.

Two other label sources were checked.

- **AgriWebb.** The 24 August 2026 export has crop types recorded on 1,868 paddocks between March and August 2026. Of
  these, 33 are wheat, 34 barley, 91 oat, 43 canola or rape, 7 field pea, 4 faba bean and 1 lupin. None are chickpea
  or lentil, and 33 are recorded as mixes with pasture species. The export has no 2026 yields, because it predates
  harvest.
- **Season timing.** The crop features use 20-day bins from day of year 90 to 350 (`BIN_START, BIN_END, BIN_STEP`
  in the feature code). A 2026 Sentinel-2 feature set therefore cannot be complete before 16 December 2026.

## 2. Options

| Option | What it answers | Earliest | Cost | Needs |
|---|---|---|---|---|
| A. NVT 2026 trials with NISAR | The full nine-species and yield comparison | mid-2027 | about 150-300 SU | NVT 2026 data. Licence RS25-06 covers the 2017-2024 data only and expires about April 2027, so this needs a new request or a variation. |
| B. AgriWebb 2026 paddocks with NISAR | Wheat, barley, oat and canola on farms, Sentinel-2 against Sentinel-2 + NISAR with cross-validation grouped by farm. Yield only after a post-harvest export. | late December 2026 | about 100-150 SU | Approval to use AgriWebb for this. NISAR must be read as whole granules, so no farm location is revealed through byte ranges. |
| C. ALOS-2 L-band as a stand-in, on the existing NVT rows | Whether L-band adds to the nine-species and yield models, against the current baselines with the current labels | now | to be costed in step 0 | ALOS-2 PALSAR-2 ScanSAR. See section 3 for data access and privacy. |

Option C is first because it is the only option that tests L-band against the current baselines with the current
labels. A gain in C would justify the data request behind option A.

## 3. Option C in detail

### 3.1 Question and baselines

Does adding L-band HH and HV backscatter to the current optical models improve crop species or yield prediction on the
existing NVT rows? Every arm must use identical rows, splits and fixed test rows. This is the same discipline as
`S1_VS_LATEST_MODEL.md` and `S1_MODEL.md` section 2.

| Model (no radar) | Temporal transfer | Spatial transfer | Report |
|---|---|---|---|
| Nine species, macro F1 | 0.364 | 0.328 | `SPECIES_MODEL_9index.md` |
| Three groups, shipped + sharma6, macro F1 | 0.890 | 0.892 | `GROUP3_MODEL_shipped_plus_sharma6.md` |
| Same, on the 2,133 rows with Sentinel-1 | 0.887 | 0.886 | `S1_VS_LATEST_MODEL.md` |
| Cereal yield, nine-index (153 features), R² | 0.486 | 0.564 | `YIELD_GROUP3_9INDEX.md` |
| Cereal yield, released 51-feature model, R² | 0.431 | 0.514 | `S1_VS_LATEST_MODEL.md` (same rows as its S1 arm) |
| Canola yield, 51 indices, R² | 0.083 | 0.271 | `CANOLA_YIELD_s1ctl.md` (same rows as its S1 arm) |
| Canola yield, 51 indices + Sentinel-1, R² | 0.212 | 0.371 | `CANOLA_YIELD_s1.md` |

What Sentinel-1 did here is the comparison that matters most.

- **Classifiers.** Sentinel-1 lowered the three-group classifier from 0.887 to 0.864 macro F1. The loss came from feature dilution: 51 extra columns
  on 1,636 training rows.
- **Yield.** It raised cereal yield R² by 0.034-0.092.

L-band responds to biomass and stem structure more than C-band does, so yield is the more promising target.

### 3.2 Data

ALOS-2 PALSAR-2 ScanSAR Level 2.2, as described on the Earth Engine catalog page:

- 25m normalised backscatter (gamma0) from the 350km broad-area mode.
- Orthorectified and slope-corrected with the AW3D30 DSM, CEOS CARD4L compatible.
- Bands HH, HV, a local incidence angle layer and a quality mask.
- Digital numbers convert as gamma0 (dB) = 10 log10(DN²) - 83.0.
- Free to use with attribution, under the JAXA G-Portal terms.

Access routes:

- Earth Engine collection `JAXA/ALOS/PALSAR-2/Level2_2/ScanSAR`
  ([catalog](https://developers.google.com/earth-engine/datasets/catalog/JAXA_ALOS_PALSAR-2_Level2_2_ScanSAR)).
- JAXA's open-data page ([JAXA EORC](https://www.eorc.jaxa.jp/ALOS/en/dataset/alos_open_and_free_e.htm)) also lists
  AWS Open Data. Note this may hold only L1.1 and L2.1, which lack slope correction. Check whether L2.2 is there.

Not yet checked, and checked in step 0:

- the date range of the collection (cached catalog pages list end dates from 2024 to 2026)
- how many acquisitions fall in each NVT region between day 90 and day 350 of each year from 2017 to 2024.

JAXA's background mission plan revisits most land every few weeks to months, not every 12 days, so expect sparse
time series.

### 3.3 Privacy and licence

NVT trial coordinates, TrialCodes, crops, dates and yields are under the NDA. In order of preference:

1. **No trial geometry leaves gadi.** Query and export by large region boxes, such as whole cropping-belt cells or
   states. Download the HH, HV and mask rasters and compute paddock medians on gadi. This is what the NISAR tree test
   did with ASF.
2. **Bounding boxes only.** This is what `s1_download.py` sent to Planetary Computer for Sentinel-1 with the user's
   approval of 2026-08-08. Option C was offered with this requirement, but confirm once with the user before the first
   request that carries a trial-derived box to Google or AWS.
3. **Never** upload trial polygons, TrialCodes, crop, dates or yields to Earth Engine or anywhere else. That rules out
   `reduceRegions` over trial polygons in Earth Engine.

GRDC licence RS25-06 requires the NVT data to be destroyed about April 2027, so option C has to finish before then. The
research is framed as the crop layer for the shelterbelt analysis (see memory `grdc-publication-agreement`).

### 3.4 Steps

The steps mirror the Sentinel-1 pipeline (`s1_download.py`, `s1_extract.py`, `make_keep_s1both.py`,
`train_species.py --s1`, `train_yield.py`, `s1_vs_latest.pbs`) so the L-band arm describes the same ground.

0. **Feasibility gate (login node or one small job).** List the collection's acquisitions by region box, with no trial
   geometry. Intersect the footprints with the AOIs locally on gadi. Count acquisitions per trial-season between day
   90 and 350, by year and state.

   Report the counts in a short aggregate file, together with a download cost estimate. Proceed only if the median
   trial-season has at least 3 acquisitions and at least 80% of the 543 fixed test rows have at least one.

   If the gate fails, stop. Write the counts up as the result, since sparse L-band coverage is itself the answer.
1. **Download (copyq, the only queue with internet).** Use region rasters for the acquisitions that touch any AOI,
   saved to /scratch. Smoke-test the literal script with `--limit` first.
2. **Extract (normalbw).** For each trial, use the same chosen polygon from the review package (`poly_id`) as the S2
   and S1 features.
   - Erode the polygon so a 25m pixel does not mix in the neighbouring field. Erode by about one pixel and record the
     choice.
   - Take the median in dB of HH, HV and HV-HH for each acquisition.
   - Drop masked and nodata pixels, and keep the pixel count.
   - Output in the `s1_extract.py` schema, keyed by TrialCode, named `*_SENSITIVE`.
3. **Features.** The revisit is sparse, so do not use the 13 twenty-day bins. Use a compact season summary: median,
   maximum, minimum and range of HH, HV and HV-HH over day 90-350, plus the number of acquisitions. That is 12-15
   columns, which avoids the dilution that hurt Sentinel-1. As a second arm, add the value nearest the flowering
   window if coverage allows.
4. **Keep set.** Build `keep_lbandboth` the way `make_keep_s1both.py` builds `keep_s1both`. Score every arm,
   including the optical-only baseline, on the rows that every arm can answer, and state the row count wherever a
   score is quoted. Join L-band LEFT, as `--s1` does, so rows without L-band become NaN features rather than
   disappearing.
5. **Arms.**
   - Optical only, optical + L-band, and L-band only.
   - Optical + Sentinel-1 and optical + Sentinel-1 + L-band, where `keep_s1both` overlaps.
   - Each for the nine-species and three-group classifiers, cereal yield (pooled wheat, barley and oat) and canola yield.
   - Use the temporal split (train 2022 or earlier, test 2023-24) and five-fold GroupKFold on site.
6. **Significance.** HGB is deterministic, so seeds give zero spread (memory `hgb-deterministic-use-bootstrap`). Use a
   paired bootstrap over test rows for every difference.
7. **Report** to `output/LBAND_ALOS2_PROXY.md`, aggregate only. Give per-class F1 for the nine species, since the
   legume species are where optical features fail. Also give yield R² and RMSE, and the coverage counts from step 0.

### 3.5 Practical notes

- Put `NUMPY_MADVISE_HUGEPAGE=0` in every PBS script (memory `numpy-hugepage-thp-stalls-on-gadi`).
- Quote SU before scaling, and smoke-test first. The Sentinel-1 comparison job (`s1_vs_latest.pbs`) cost 3.06 SU, so the
  modelling is cheap. Download is the unknown that step 0 measures.
- Follow `CLAUDE.md` for commits, report locations and the `_SENSITIVE` naming.
- Write prose in the house style (`~/Projects/shelterbelts2/WRITING_STYLE.md`).

## 4. Lessons from the NISAR tree test that carry over

- **Polarisation.** HV carried almost all the tree information, and the HH/HV ratio carried none for trees (AUC
  0.47-0.66). For crops the ratio may still matter, because cereals and broadleaf pulses depolarise differently.
- **Empty data.** Some NISAR windows passed the validity mask but held empty data near -150dB. Check ALOS-2 medians
  for the same kind of failure, and drop acquisitions with implausible values.
- **Geolocation.** L-band placed tree canopy within 0-4m of the lidar, while Sentinel-1 was displaced 10m toward the
  sensor. Paddock medians after erosion are insensitive to offsets of this size.
- **Option A data.** For option A later:
  - NISAR is read with `/home/147/cb8590/Projects/shelterbelts3/analysis/nisar_trees_first_test/nisar_io.py`, which reads the token from
    `~/.earthdata_token` (never print it or the signed URL).
  - The Australia-wide granule list is `/scratch/xe2/cb8590/nisar_crops_20261126/granules_aus.csv`.
  - Download whole granules rather than reading over HTTP with h5py. Whole files came at 60-84 MB/s, while h5py reads
    were slower and fetched 2-6.5 times the bytes. Whole-granule reads also reveal no site locations.
  - These scratch files expire about 100 days after last use.

## 5. Published L-band crop evidence

I found no published crop-type or yield study with real NISAR data and an accuracy assessment (searched 26 November
2026). The DOIs below were checked against Crossref.

- **Simulated NISAR.** Kraatz et al. (2021, Earth and Space Science, doi:10.1029/2020EA001363) reached 85% crop/non-crop
  accuracy with UAVSAR-simulated NISAR. Anconitano et al. (2024, Remote Sensing 16:1975, doi:10.3390/rs16111975) met
  NISAR's 80% crop-area target only with L-band HV at 100m.
- **PALSAR against C-band.** McNairn et al. (2009, IEEE TGRS, doi:10.1109/TGRS.2009.2026052) found PALSAR alone at 70%
  against 80% for C-band. The two together reached 88.7%.
- **By crop.** Kraatz et al. (2021, Agronomy, doi:10.3390/agronomy11020273) found Sentinel-1 ahead of PALSAR for
  crop area overall (83.5% against 73.2%). L-band was much better for corn and much worse for soybean.
- **Yield and Australia.** No head-to-head L-band and C-band study of crop yield or biomass was found, and no
  Australian L-band crop study.
