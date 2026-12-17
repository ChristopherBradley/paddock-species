# ALOS-2 L-band as a stand-in for NISAR: coverage gate and restricted test

Written 26 November 2026, following option C of `output/NISAR_CROPS_PLAN.md`. Aggregate only, with no site-level
records. Per-trial counts are in `/scratch/xe2/cb8590/paddock-species-data/derived/lband/lband_coverage_per_trial_SENSITIVE.csv`.

## 1. Result

The step 0 gate failed on both of its criteria. At the user's request, steps 1 to 7 then ran on the 696 covered
trials only. L-band improved none of the four models there (section 6).

| Gate criterion | Required | Measured |
|---|---|---|
| Median acquisitions per reviewed-good trial-season, day 90 to 350 | at least 3 | 0 |
| Fixed test rows with at least one acquisition | at least 80% | 68.0% (369 of 543) |

Most trial-seasons have either no ALOS-2 ScanSAR acquisition or a usable series of six or more. Of the 2,194
reviewed-good trials, 57.8% have none in their season and 30.0% have six or more. Coverage therefore cannot
support a comparison against the current baselines, which are scored on all 2,194 rows and all 543 test rows.

## 2. Data checked

The source was the Earth Engine collection `JAXA/ALOS/PALSAR-2/Level2_2/ScanSAR`. It runs from 4 August 2014 to
18 October 2026. Scenes carry HH, HV, a local incidence angle layer (LIN) and a quality mask (MSK).

- 4,477 scenes touch an Australia-wide box (112 to 154°E, 44 to 10°S) between 2017 and 2024. They fall on 1,858
  distinct dates.
- 4,249 of them are ScanSAR WBD, 223 are ScanSAR WBS and 5 are labelled WBD.
- The AWS Open Data bucket (`s3://jaxaalos2/palsar2/L2.2/`) holds L2.2 folders for Africa and Asia, plus a 2025
  folder. It has no Oceania folder, so it adds no Australian 2017-2024 scenes.

The Earth Engine query was the same Australia-wide box every time. Scene footprints were intersected with the trial
locations on gadi, so no trial geometry, TrialCode, crop, date or yield left NCI. An acquisition counts once per
date, because adjacent frames of one pass overlap.

Note this means the counts are an upper bound. They use the scene footprint polygons, not the valid pixels inside
them. One test download from a cell well away from any trial lay inside a 2020 footprint but held only zeros.

## 3. Coverage by year and state

Acquisitions per reviewed-good trial between day 90 and day 350 of its own season:

| Year | Trials | Median | With at least 1 (%) | With at least 3 (%) |
|---|---|---|---|---|
| 2017 | 252 | 0 | 38.1 | 26.6 |
| 2018 | 205 | 0 | 29.3 | 29.3 |
| 2019 | 243 | 0 | 2.1 | 2.1 |
| 2020 | 325 | 0 | 44.6 | 43.7 |
| 2021 | 307 | 0 | 42.7 | 42.7 |
| 2022 | 319 | 0 | 37.6 | 37.6 |
| 2023 | 265 | 2 | 55.8 | 47.5 |
| 2024 | 278 | 3 | 79.5 | 52.5 |
| All | 2,194 | 0 | 42.2 | 36.3 |

| State | Trials | Median | With at least 1 (%) | With at least 3 (%) |
|---|---|---|---|---|
| NSW | 700 | 6 | 72.7 | 67.0 |
| QLD | 149 | 2 | 55.7 | 49.7 |
| VIC | 392 | 0 | 46.2 | 39.8 |
| SA | 483 | 0 | 19.7 | 17.0 |
| WA | 470 | 0 | 12.3 | 3.4 |

The fixed test rows (2023 and 2024) are better covered than the training years, with a median of 3. Of them, 68.0%
have at least one acquisition and 50.1% have at least three. Widening the window to the whole calendar year raises
the share with any acquisition only from 42.2% to 46.0%, so the day 90 to 350 window is not the cause.

The gaps come from JAXA's acquisition plan, which images different swaths in different years. The table counts
the distinct in-season dates on which a scene touched at least one trial location in each state.

| State | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|---|---|---|
| NSW | 19 | 25 | 0 | 11 | 11 | 7 | 15 | 13 |
| QLD | 0 | 0 | 0 | 11 | 11 | 7 | 14 | 16 |
| VIC | 24 | 35 | 0 | 7 | 6 | 6 | 6 | 4 |
| SA | 32 | 45 | 18 | 6 | 0 | 0 | 5 | 4 |
| WA | 19 | 20 | 19 | 7 | 0 | 0 | 7 | 2 |

These are dates on which some part of a state's trial network was imaged, not dates for every trial. In 2017 and
2018 the many SA and WA dates fell on a few swaths, which is why the median SA and WA trial still has none.
In-season acquisitions over trials are spread from April to December, with the most in October and November.

## 4. What a restricted test could still answer

The 797 reviewed-good trials with at least three in-season acquisitions could support a within-subset comparison.
It would compare optical with optical plus L-band on those rows only. It would not test against the published
baselines, and the covered rows are mostly NSW and the 2020-2024 seasons.

| Crop | Train (2022 or earlier) | Test (2023-24) |
|---|---|---|
| Wheat | 224 | 103 |
| Barley | 36 | 36 |
| Oat | 21 | 7 |
| Canola | 150 | 78 |
| Chickpea | 29 | 12 |
| Faba Bean | 21 | 17 |
| Field Pea | 20 | 8 |
| Lentil | 11 | 6 |
| Lupin | 13 | 5 |
| All | 525 | 272 |

Five of the nine species would have 12 or fewer test rows, so per-class F1 for the legumes would be noise. The
three-group classifier, cereal yield (146 test rows) and canola yield (78 test rows) are the arms that could still
be read.

Two download designs fit, with different privacy positions:

| Design | Sent to Google | Requests | Volume | copyq cost |
|---|---|---|---|---|
| Fixed 0.25° grid cells that contain a trial | Which 25km cells hold a trial, no polygon or attribute | about 3,000 | about 16 GB | about 5-15 SU |
| Every agricultural 0.25° cell under every in-season scene | Nothing trial-derived | about 80,600 | about 420 GB | about 40-80 SU |

One Earth Engine `computePixels` request for a 0.25° cell of HH, HV and MSK took 3.3 seconds and returned 7.4 MB.
The cost range assumes copyq's 4 SU per hour, with 1 to 4 requests in flight. The 2,966 agricultural cells are the
0.25° cells that hold any tile of the 2024 national map grid. The first design is coarser than the Sentinel-1 AOI
boxes sent to Planetary Computer with approval on 8 August 2026. It is still a trial-derived box, so the plan
requires the user's confirmation first.

Modelling would add about 3 SU, the cost of `s1_vs_latest.pbs`.

## 5. Decision

Option C as written ends here. ALOS-2 ScanSAR covers too few NVT trial-seasons to test L-band against the current
baselines.

On 26 November 2026 the user chose to run the restricted test of section 4 with the fixed 0.25° grid. That choice
also approves sending Google which 0.25° cells hold a trial. The gate stays failed. Every L-band number below is
a within-subset comparison and is labelled with its row count.

Option B (AgriWebb 2026 paddocks with NISAR) becomes possible in late December 2026 and is unaffected by this
result.

## 6. Restricted test results

### 6.1 Result

ALOS-2 L-band did not improve any of the four models on the covered trials. Every 95% interval for optical plus
L-band against optical included zero, in both splits. The largest gain was +0.178 R² for canola yield in the
temporal split (-0.004 to +0.354). It reversed to -0.036 in the spatial split.

### 6.2 Harness check

This harness reproduces the current `train_species.py` exactly. On all 2,194 reviewed-good rows it gave temporal
macro F1 0.890 (three groups) and 0.364 (species), and cereal yield R² 0.486, all matching the published values.
Spatial gave 0.877, 0.324 and 0.563, against published 0.892, 0.328 and 0.564.

The published group3 command (`train_group3_shipped_plus_sharma6.pbs`) rerun on 26 November also gives 0.877
spatial, with 1 or 4 threads. scikit-learn (1.4.0) and the feature files are unchanged since August. However
`tune_hyperparams.py` scored the same model at 0.8923 spatial on 12 September. The cause is still open. A test of
whether HGB's spatial score depends on row order is running (job 185290944, `order_test.py` in the session
scratchpad). The L-band comparisons are paired within this harness, so the gap does not bias them.

### 6.3 Rows

Paddock medians were taken over the same chosen polygons as the Sentinel-1 features, eroded by one 25m pixel.

- 926 reviewed-good trials had at least one in-season scene footprint. 831 of them kept at least one usable
  acquisition and 696 kept three or more.
- 7,490 trial-dates were read. 1,645 (22.0%) had fewer than 10 valid pixels and were dropped. None had an
  implausible median.
- 403 of the 3,035 downloaded cell-dates (13.3%) held no valid pixels. This confirms that the footprint counts in
  section 3 are an upper bound.
- The median trial kept 6 acquisitions. 591 trials had one between day 230 and day 290.

Keep A is the 696 trials with at least three acquisitions. 487 are from training years and 209 are fixed test rows,
against the 797 and 272 that section 4 expected from footprints. The test rows hold 83 wheat, 63 canola, 26 barley,
12 faba bean, 7 chickpea, 7 oat, 5 field pea, 4 lupin and 2 lentil. Keep B is keep A intersected with the
Sentinel-1 keep set, which removes one training trial.

### 6.4 Optical against optical plus L-band (keep A)

Every arm was fitted on identical rows with the published model settings. The shuffled arms permute the 13
L-band columns across trials. They show what 13 uninformative columns do to the same model. Differences come from
a paired bootstrap over test rows (2,000 resamples).

Temporal split (train 2022 or earlier, test 2023-24). The classifiers are scored on 209 rows, cereal yield on 116
and canola yield on 63.

| Model | Metric | Optical | Optical + L-band | Difference (95% interval) | Shuffled L-band, 5 permutations | L-band only |
|---|---|---|---|---|---|---|
| Three groups | macro F1 | 0.860 | 0.860 | 0.000 (0.000 to 0.000) | 0.856 to 0.875 | 0.334 |
| Nine species | macro F1 | 0.439 | 0.385 | -0.054 (-0.117 to +0.020) | 0.327 to 0.441 | 0.122 |
| Cereal yield | R² | 0.345 | 0.283 | -0.061 (-0.157 to +0.019) | 0.290 to 0.371 | -0.062 |
| Canola yield | R² | -0.473 | -0.295 | +0.178 (-0.004 to +0.354) | -0.496 to -0.378 | -0.981 |

Spatial split (5-fold GroupKFold on site). The classifiers are scored on the same 209 rows, cereal yield on all
374 rows and canola yield on all 208.

| Model | Metric | Optical | Optical + L-band | Difference (95% interval) | Shuffled L-band, 5 permutations | L-band only |
|---|---|---|---|---|---|---|
| Three groups | macro F1 | 0.872 | 0.862 | -0.010 (-0.042 to +0.018) | 0.859 to 0.879 | 0.451 |
| Nine species | macro F1 | 0.398 | 0.385 | -0.013 (-0.065 to +0.041) | 0.285 to 0.426 | 0.150 |
| Cereal yield | R² | 0.425 | 0.411 | -0.014 (-0.045 to +0.019) | 0.408 to 0.430 | 0.081 |
| Canola yield | R² | 0.214 | 0.177 | -0.036 (-0.093 to +0.018) | 0.158 to 0.215 | -0.098 |

Optical plus L-band fell inside the shuffled range in six of the eight comparisons. It was below all five
permutations for cereal yield in the temporal split and above all five for canola yield in the temporal split.
Each comparison has a one in six chance of landing above all five permutations. One high and one low in eight is
therefore what chance alone gives.

- RMSE moved with R². Temporal cereal yield RMSE rose from 1.160 to 1.213 t/ha. Temporal canola yield RMSE fell
  from 0.728 to 0.682 t/ha.
- The flowering arm adds the acquisition nearest day 260. It changed the eight scores by -0.070 to +0.127, and
  every interval again included zero.
- L-band alone was weak. Its three-group macro F1 was 0.334 temporal and 0.451 spatial, against 0.860 and 0.872
  for optical.

Per-class F1 in the temporal split moved in both directions. Canola F1 was 0.87 with and without L-band. Five
species have 7 or fewer test rows, so their F1 values change by 0.1 to 0.3 with one or two rows.

| Crop | Test rows | Optical | Optical + L-band |
|---|---|---|---|
| Wheat | 83 | 0.80 | 0.77 |
| Canola | 63 | 0.87 | 0.87 |
| Barley | 26 | 0.00 | 0.12 |
| Faba Bean | 12 | 0.42 | 0.33 |
| Chickpea | 7 | 0.36 | 0.32 |
| Oat | 7 | 0.00 | 0.00 |
| Field Pea | 5 | 0.25 | 0.14 |
| Lupin | 4 | 0.57 | 0.57 |
| Lentil | 2 | 0.67 | 0.33 |

### 6.5 L-band on top of Sentinel-1 (keep B, 695 trials)

| Model | Split | Optical | + S1 | + L-band | + S1 + L-band |
|---|---|---|---|---|---|
| Three groups | temporal | 0.856 | 0.909 | 0.863 | 0.901 |
| Three groups | spatial | 0.863 | 0.876 | 0.871 | 0.880 |
| Nine species | temporal | 0.397 | 0.456 | 0.424 | 0.453 |
| Nine species | spatial | 0.297 | 0.305 | 0.343 | 0.321 |
| Cereal yield | temporal | 0.345 | 0.399 | 0.283 | 0.375 |
| Cereal yield | spatial | 0.425 | 0.474 | 0.411 | 0.473 |
| Canola yield | temporal | -0.473 | -0.918 | -0.295 | -0.942 |
| Canola yield | spatial | 0.214 | 0.235 | 0.177 | 0.209 |

Sentinel-1 raised the three-group temporal macro F1 by 0.052 (+0.023 to +0.088). It was the only interval in the
whole test that excluded zero. Adding L-band on top of Sentinel-1 changed the eight scores by -0.026 to +0.016, and
every interval included zero.

Note this means a 209-row subset can reverse a full-row result. On all 543 test rows, Sentinel-1 lowered the same
optical model's temporal macro F1 by 0.023 (`S1_VS_LATEST_MODEL.md`).

### 6.6 Noise on these rows

Keep A and keep B differ by one training trial, and the model is deterministic. With the same 153 optical
features, species macro F1 moved from 0.439 to 0.397 temporal and from 0.398 to 0.297 spatial. The three-group
score moved by 0.004 and 0.009. The spatial changes also include a reshuffle of the site folds. A species
difference of 0.05 on these rows is therefore within what one training row produces. The shuffled arms agree,
spanning 0.114 in temporal species macro F1.

### 6.7 Why L-band adds little here

The extraction does recover a crop signal. Over the season the median HV was -21.0 dB for canola, -24.9 dB for
cereals and -25.5 dB for legumes. Near flowering (day 230 to 290) canola HV was -18.0 dB, against -23.8 dB for
cereals and -23.3 dB for legumes. However optical already separates canola, with F1 0.87 on these rows. Cereals
and legumes differ by only 0.5 dB near flowering, so L-band cannot resolve the cereal and legume confusion that
limits the classifiers.

Acquisition timing also differs between training and test years. The median acquisition fell between day 240 and
day 250 in every year from 2017 to 2023 (no 2019 trial kept an acquisition). In 2024 it fell on day 153. No 2024
trial had an acquisition between day 230 and day 290, against 73% to 100% of trials in the other years. Split by
test year, L-band alone gave a three-group macro F1 of 0.392 in 2023 and 0.248 in 2024.

The 2023 test rows show where L-band might still matter. On the 33 canola test rows from 2023, L-band alone gave
R² 0.285 for yield, against -0.104 for optical. This is a post-hoc split of 33 rows, so I do not treat it as a
result. It is the comparison to repeat once every season has acquisitions near flowering.

### 6.8 Cost

The test cost 5.57 SU, below the 8-18 SU estimate. The download took 2.01 SU (plus 0.06 for the smoke test), the
comparison 3.31 SU and the harness diagnostic 0.19 SU. The row-order test adds about 0.2 SU.

### 6.9 What this means for option B

ALOS-2 ScanSAR is not worth more compute for the NVT models. This test cannot separate L-band itself from ALOS-2's
gaps. Seasons are missing, and in 2024 no acquisition fell near flowering. NISAR's 12-day repeat removes both gaps, so
option B remains the real test. Three things carry over from this run:

- the paddock extraction in `src/paddocks/lband_extract.py`, which needs only a NISAR reader in place of the ALOS-2 mask
- the shuffled L-band arms, which option B needs as its null because its cross-validation will also be small
- a canola yield comparison near flowering, stated in advance rather than found by splitting test years
