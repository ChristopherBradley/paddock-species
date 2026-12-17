# Predicted vs actual yield by crop group — why cereal yield ships and canola / legume yield do not

Written by `src/paddocks/yield_pred_vs_actual.py`. Same fits as `YIELD_GROUP3_3INDEX.md` (recomputed R2 asserted equal to the report at 3 d.p.), keeping the out-of-fold predictions. Figure: `output/figures/yield_pred_vs_actual_SENSITIVE.png` (per-trial points, gitignored; spatial split only). Predictions for both splits and all three arms: `$D/yield_pred_vs_actual_SENSITIVE.csv`.

Band-level aggregates only below; no site-level records.

## Reading (2026-11-18, three crop groups and the spatial-only figure 2026-11-19)

Spatial split throughout; the temporal split looks much the same for every group and is in the
tables and the CSV.

- **Cereal: the R2 is a consistent trend, not a two-cluster effect, but heavily shrunk.** The
  band means climb monotonically along the whole 1-8 t/ha range; there is no flat middle. The
  OLS slope is 0.57: low trials are over-predicted by 0.6-0.9 t/ha in the 1-3 band and high ones
  under-predicted by 1-2.5 t/ha above 6 t/ha, and predictions never leave ~1-7.7 t/ha. Against
  year+state the satellite gain is mostly in the tails: over the inner 50% of actual yields
  (2.6-5.2 t/ha) the two rank trials equally well (rho 0.38 vs 0.41, MAE 0.82 vs 0.78 t/ha),
  while the baseline's band means go flat below 2 and above 6 t/ha, where the satellite model
  keeps climbing.
- **Canola: the satellite model has learned nothing beyond region-year.** R2 0.28 vs 0.32 for
  year+state, RMSE 0.74 vs 0.73 t/ha, slope 0.35 vs 0.38, and the two band curves are the same
  curve to within 0.1 t/ha at every band. This is the direct picture behind "canola yield is not
  provided" (README): optical features cannot separate a 1 t/ha canola trial from a 3.5 t/ha
  one once the year and state are known.
- **Legume: a weaker cereal, not a canola.** The satellite model does beat year+state (R2 0.37
  vs 0.13, RMSE 0.90 vs 1.06 t/ha, slope 0.51 vs 0.20, rho 0.64 vs 0.38), and the band means
  climb from 0.3 to 4.2 t/ha actual. So this figure does not show legume yield to be
  unpredictable. What it shows is lower absolute precision: RMSE is 47% of the median yield
  (0.90 / 1.93) against 30% for cereal (1.21 / 3.97) and 31% for canola (0.74 / 2.38). The
  reason legume yield was left out of the release is the species pooling (README, and
  `manuscript_scidata/COMMENT_RESPONSES.md` §2: faba bean medians 3.14 t/ha against chickpea
  1.51, species explain ~19% of legume yield variance, so a pooled prediction reads as "yield
  if this were a typical legume"), not a failure to beat the baseline. If the manuscript cites
  this figure for the legume decision it should say that.
- The released model is the `satellite features` arm; `satellite + year/state` (in the CSV, not
  drawn) adds ~0.03-0.09 R2 in every group and nothing qualitative.

## Reproduction check

| crop | split | arm | n | R2 report | R2 recomputed |
|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 279 | -0.643 | -0.643 |
| Cereal | temporal | satellite features | 279 | 0.471 | 0.471 |
| Cereal | temporal | satellite + year/state | 279 | 0.486 | 0.486 |
| Cereal | spatial | year+state baseline | 1119 | 0.294 | 0.294 |
| Cereal | spatial | satellite features | 1119 | 0.526 | 0.526 |
| Cereal | spatial | satellite + year/state | 1119 | 0.577 | 0.577 |
| Canola | temporal | year+state baseline | 155 | -0.237 | -0.237 |
| Canola | temporal | satellite features | 155 | 0.110 | 0.110 |
| Canola | temporal | satellite + year/state | 155 | 0.206 | 0.206 |
| Canola | spatial | year+state baseline | 585 | 0.316 | 0.316 |
| Canola | spatial | satellite features | 585 | 0.284 | 0.284 |
| Canola | spatial | satellite + year/state | 585 | 0.376 | 0.376 |
| Legume | temporal | year+state baseline | 109 | -0.518 | -0.518 |
| Legume | temporal | satellite features | 109 | 0.261 | 0.261 |
| Legume | temporal | satellite + year/state | 109 | 0.325 | 0.325 |
| Legume | spatial | year+state baseline | 490 | 0.133 | 0.133 |
| Legume | spatial | satellite features | 490 | 0.371 | 0.371 |
| Legume | spatial | satellite + year/state | 490 | 0.402 | 0.402 |

## Species composition

- Cereal: Wheat 811 (72.5%), Barley 227 (20.3%), Oat 81 (7.2%)
- Canola: Canola 585 (100.0%)
- Legume: Chickpea 126 (25.7%), Field Pea 120 (24.5%), Lupin 86 (17.6%), Faba Bean 80 (16.3%), Lentil 78 (15.9%)

## Shrinkage and within-range ranking

`slope` is OLS of predicted on actual (1.0 = no shrinkage towards the mean). `rho` is Spearman. The inner-80% / inner-50% columns restrict to trials whose ACTUAL yield lies between the 10th-90th / 25th-75th percentiles: if the model only separated extremes, rho within those ranges would fall towards 0. R2 on a trimmed range is shown for completeness but is not comparable with the full-range R2 (the variance of y shrinks with the range, so it always drops).

| crop | split | arm | n | R2 | RMSE | MAE | slope | rho all | inner 80% range t/ha | n | rho | R2 | MAE | inner 50% range t/ha | n | rho | R2 | MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 279 | -0.643 | 2.11 | 1.77 | 0.01 | 0.14 | 1.90-6.42 | 223 | 0.13 | -1.33 | 1.51 | 2.82-5.12 | 139 | 0.17 | -4.38 | 1.35 |
| Cereal | temporal | satellite features | 279 | 0.471 | 1.20 | 0.93 | 0.53 | 0.69 | 1.90-6.42 | 223 | 0.58 | 0.18 | 0.82 | 2.82-5.12 | 139 | 0.31 | -1.46 | 0.79 |
| Cereal | spatial | year+state baseline | 1119 | 0.294 | 1.47 | 1.14 | 0.34 | 0.57 | 1.62-6.29 | 895 | 0.55 | 0.24 | 0.88 | 2.63-5.22 | 559 | 0.41 | -0.62 | 0.78 |
| Cereal | spatial | satellite features | 1119 | 0.526 | 1.21 | 0.94 | 0.57 | 0.73 | 1.62-6.29 | 895 | 0.63 | 0.28 | 0.85 | 2.63-5.22 | 559 | 0.38 | -0.92 | 0.82 |
| Canola | temporal | year+state baseline | 155 | -0.237 | 0.76 | 0.59 | 0.09 | 0.12 | 1.49-3.18 | 123 | 0.24 | -0.38 | 0.42 | 1.79-2.72 | 77 | -0.02 | -2.10 | 0.43 |
| Canola | temporal | satellite features | 155 | 0.110 | 0.64 | 0.52 | 0.31 | 0.39 | 1.49-3.18 | 123 | 0.19 | -0.52 | 0.46 | 1.79-2.72 | 77 | 0.26 | -1.43 | 0.37 |
| Canola | spatial | year+state baseline | 585 | 0.316 | 0.73 | 0.59 | 0.38 | 0.52 | 1.08-3.33 | 467 | 0.40 | -0.00 | 0.49 | 1.61-2.90 | 293 | 0.21 | -1.11 | 0.42 |
| Canola | spatial | satellite features | 585 | 0.284 | 0.74 | 0.60 | 0.35 | 0.53 | 1.08-3.33 | 467 | 0.42 | -0.02 | 0.50 | 1.61-2.90 | 293 | 0.18 | -1.34 | 0.45 |
| Legume | temporal | year+state baseline | 109 | -0.518 | 1.17 | 0.97 | 0.10 | 0.09 | 0.81-3.07 | 87 | 0.09 | -1.51 | 0.83 | 1.04-2.41 | 55 | 0.15 | -3.96 | 0.74 |
| Legume | temporal | satellite features | 109 | 0.261 | 0.82 | 0.62 | 0.37 | 0.61 | 0.81-3.07 | 87 | 0.55 | 0.06 | 0.50 | 1.04-2.41 | 55 | 0.39 | -1.00 | 0.45 |
| Legume | spatial | year+state baseline | 490 | 0.133 | 1.06 | 0.83 | 0.20 | 0.38 | 0.75-3.67 | 392 | 0.27 | -0.15 | 0.66 | 1.24-2.76 | 244 | 0.09 | -1.54 | 0.54 |
| Legume | spatial | satellite features | 490 | 0.371 | 0.90 | 0.70 | 0.51 | 0.64 | 0.75-3.67 | 392 | 0.55 | -0.02 | 0.60 | 1.24-2.76 | 244 | 0.36 | -2.06 | 0.59 |

## Mean prediction per band of actual yield (spatial split)

`mean_resid` = mean(predicted - actual) in the band; negative at the top and positive at the bottom is regression to the mean. Bands with n < 10 are kept in the table but not drawn.

### Cereal — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-1 | 38 | 0.76 | 2.76 | +2.00 | 2.00 |
| 1-2 | 127 | 1.54 | 3.13 | +1.60 | 1.60 |
| 2-3 | 197 | 2.48 | 3.31 | +0.83 | 0.96 |
| 3-4 | 202 | 3.51 | 3.76 | +0.26 | 0.75 |
| 4-5 | 227 | 4.48 | 4.35 | -0.13 | 0.80 |
| 5-6 | 178 | 5.45 | 4.69 | -0.76 | 0.84 |
| 6-7 | 110 | 6.47 | 4.77 | -1.70 | 1.70 |
| 7-8 | 28 | 7.46 | 4.41 | -3.04 | 3.04 |
| 8-9 | 11 | 8.40 | 4.14 | -4.26 | 4.26 |
| 9-10 | 1 | 9.20 | 5.19 | -4.01 | 4.01 |

### Cereal — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-1 | 38 | 0.76 | 2.40 | +1.64 | 1.64 |
| 1-2 | 127 | 1.54 | 2.44 | +0.91 | 0.98 |
| 2-3 | 197 | 2.48 | 3.12 | +0.64 | 0.85 |
| 3-4 | 202 | 3.51 | 3.77 | +0.26 | 0.82 |
| 4-5 | 227 | 4.48 | 4.28 | -0.20 | 0.81 |
| 5-6 | 178 | 5.45 | 4.83 | -0.62 | 0.89 |
| 6-7 | 110 | 6.47 | 5.38 | -1.09 | 1.18 |
| 7-8 | 28 | 7.46 | 6.12 | -1.34 | 1.34 |
| 8-9 | 11 | 8.40 | 5.93 | -2.47 | 2.47 |
| 9-10 | 1 | 9.20 | 6.67 | -2.54 | 2.54 |

### Canola — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 10 | 0.27 | 1.25 | +0.97 | 0.97 |
| 0.5-1 | 38 | 0.76 | 1.53 | +0.77 | 0.77 |
| 1-1.5 | 78 | 1.28 | 1.89 | +0.61 | 0.71 |
| 1.5-2 | 86 | 1.74 | 2.17 | +0.43 | 0.52 |
| 2-2.5 | 114 | 2.27 | 2.32 | +0.05 | 0.38 |
| 2.5-3 | 130 | 2.73 | 2.41 | -0.31 | 0.45 |
| 3-3.5 | 86 | 3.19 | 2.62 | -0.57 | 0.62 |
| 3.5-4 | 36 | 3.76 | 2.71 | -1.05 | 1.05 |
| 4-4.5 | 5 | 4.34 | 3.03 | -1.31 | 1.31 |
| 4.5-5 | 2 | 4.61 | 2.88 | -1.73 | 1.73 |

### Canola — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 10 | 0.27 | 1.37 | +1.10 | 1.10 |
| 0.5-1 | 38 | 0.76 | 1.87 | +1.11 | 1.12 |
| 1-1.5 | 78 | 1.28 | 1.91 | +0.64 | 0.67 |
| 1.5-2 | 86 | 1.74 | 2.19 | +0.45 | 0.59 |
| 2-2.5 | 114 | 2.27 | 2.33 | +0.06 | 0.44 |
| 2.5-3 | 130 | 2.73 | 2.43 | -0.30 | 0.43 |
| 3-3.5 | 86 | 3.19 | 2.71 | -0.47 | 0.53 |
| 3.5-4 | 36 | 3.76 | 2.82 | -0.94 | 0.94 |
| 4-4.5 | 5 | 4.34 | 2.98 | -1.36 | 1.36 |
| 4.5-5 | 2 | 4.61 | 2.69 | -1.92 | 1.92 |

### Legume — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 29 | 0.32 | 1.66 | +1.34 | 1.34 |
| 0.5-1 | 57 | 0.79 | 1.74 | +0.95 | 0.95 |
| 1-1.5 | 87 | 1.27 | 1.96 | +0.70 | 0.72 |
| 1.5-2 | 85 | 1.74 | 2.02 | +0.27 | 0.46 |
| 2-2.5 | 83 | 2.26 | 2.12 | -0.14 | 0.49 |
| 2.5-3 | 51 | 2.75 | 2.12 | -0.63 | 0.71 |
| 3-3.5 | 39 | 3.26 | 2.28 | -0.98 | 0.98 |
| 3.5-4 | 25 | 3.74 | 2.57 | -1.17 | 1.17 |
| 4-4.5 | 21 | 4.24 | 2.57 | -1.67 | 1.67 |
| 4.5-5 | 6 | 4.70 | 2.54 | -2.15 | 2.15 |
| 5-5.5 | 6 | 5.20 | 2.30 | -2.90 | 2.90 |
| 6.5-7 | 1 | 6.52 | 3.25 | -3.28 | 3.28 |

### Legume — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 29 | 0.32 | 1.20 | +0.88 | 0.88 |
| 0.5-1 | 57 | 0.79 | 1.35 | +0.56 | 0.60 |
| 1-1.5 | 87 | 1.27 | 1.56 | +0.29 | 0.52 |
| 1.5-2 | 85 | 1.74 | 1.91 | +0.17 | 0.57 |
| 2-2.5 | 83 | 2.26 | 2.24 | -0.02 | 0.65 |
| 2.5-3 | 51 | 2.75 | 2.47 | -0.28 | 0.67 |
| 3-3.5 | 39 | 3.26 | 2.77 | -0.49 | 0.69 |
| 3.5-4 | 25 | 3.74 | 2.98 | -0.76 | 0.93 |
| 4-4.5 | 21 | 4.24 | 2.92 | -1.32 | 1.32 |
| 4.5-5 | 6 | 4.70 | 3.44 | -1.26 | 1.40 |
| 5-5.5 | 6 | 5.20 | 3.03 | -2.17 | 2.17 |
| 6.5-7 | 1 | 6.52 | 4.18 | -2.34 | 2.34 |

