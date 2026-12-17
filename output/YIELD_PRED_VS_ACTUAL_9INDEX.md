# Predicted vs actual yield by crop group — why cereal yield ships and canola / legume yield do not

Written by `src/paddocks/yield_pred_vs_actual.py` (153 satellite features: indices + bands, families ndre2 vi2 vi3 vdvi vci evi2_sharma). Same fits as `YIELD_GROUP3_9INDEX.md` (recomputed R2 asserted equal to the report at 3 d.p.), keeping the out-of-fold predictions. Figure: `output/figures/yield_pred_vs_actual_9index_SENSITIVE.png` (per-trial points, gitignored; spatial split only). Predictions for both splits and all three arms: `$D/yield_pred_vs_actual_9index_SENSITIVE.csv`.

Band-level aggregates only below; no site-level records.

## Reading (2026-11-19)

Same rows, splits and arms as `YIELD_PRED_VS_ACTUAL.md`, but the satellite arm uses the crop
classifier's feature set (three shipped indices plus the six Sharma et al. index families from
the band series, 153 columns) instead of the 51 columns the released `cereal_yield.joblib`
uses. This is "what the classifier's features would give", not what shipped. Spatial split.

- **Cereal: a modest gain, same shape.** R2 0.564 vs 0.526, RMSE 1.16 vs 1.21 t/ha, slope
  0.59 vs 0.57. Within the inner 50% of actual yields rho rises from 0.38 to 0.41, which is
  exactly the year+state baseline's 0.41: the extra features close the gap in the middle but
  do not open a lead there.
- **Canola: still nothing beyond region-year.** R2 0.299 vs the baseline's 0.316, RMSE 0.73 vs
  0.73 t/ha, same band curve. The red-edge families do not change the canola verdict.
- **Legume: the largest gain.** R2 0.458 vs 0.371 on three indices, RMSE 0.84 vs 0.90 t/ha
  (43% of the median yield, against 47%), slope 0.53 vs 0.51, inner-50% rho 0.42 vs 0.36.
  This is the 0.458 already quoted in `manuscript_scidata/COMMENT_RESPONSES.md` §2. The
  species-pooling caveat there still applies, and it is the stated reason legume yield is not
  released.
- `satellite + year/state` adds nothing on this feature set (cereal 0.566, canola 0.322,
  legume 0.451), so the nine-index features already carry the region-year signal.

## Reproduction check

| crop | split | arm | n | R2 report | R2 recomputed |
|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 279 | -0.643 | -0.643 |
| Cereal | temporal | satellite features | 279 | 0.486 | 0.486 |
| Cereal | temporal | satellite + year/state | 279 | 0.501 | 0.501 |
| Cereal | spatial | year+state baseline | 1119 | 0.294 | 0.294 |
| Cereal | spatial | satellite features | 1119 | 0.564 | 0.564 |
| Cereal | spatial | satellite + year/state | 1119 | 0.566 | 0.566 |
| Canola | temporal | year+state baseline | 155 | -0.237 | -0.237 |
| Canola | temporal | satellite features | 155 | 0.007 | 0.007 |
| Canola | temporal | satellite + year/state | 155 | 0.012 | 0.012 |
| Canola | spatial | year+state baseline | 585 | 0.316 | 0.316 |
| Canola | spatial | satellite features | 585 | 0.299 | 0.299 |
| Canola | spatial | satellite + year/state | 585 | 0.322 | 0.322 |
| Legume | temporal | year+state baseline | 109 | -0.518 | -0.518 |
| Legume | temporal | satellite features | 109 | 0.426 | 0.426 |
| Legume | temporal | satellite + year/state | 109 | 0.402 | 0.402 |
| Legume | spatial | year+state baseline | 490 | 0.133 | 0.133 |
| Legume | spatial | satellite features | 490 | 0.458 | 0.458 |
| Legume | spatial | satellite + year/state | 490 | 0.451 | 0.451 |

## Species composition

- Cereal: Wheat 811 (72.5%), Barley 227 (20.3%), Oat 81 (7.2%)
- Canola: Canola 585 (100.0%)
- Legume: Chickpea 126 (25.7%), Field Pea 120 (24.5%), Lupin 86 (17.6%), Faba Bean 80 (16.3%), Lentil 78 (15.9%)

## Shrinkage and within-range ranking

`slope` is OLS of predicted on actual (1.0 = no shrinkage towards the mean). `rho` is Spearman. The inner-80% / inner-50% columns restrict to trials whose ACTUAL yield lies between the 10th-90th / 25th-75th percentiles: if the model only separated extremes, rho within those ranges would fall towards 0. R2 on a trimmed range is shown for completeness but is not comparable with the full-range R2 (the variance of y shrinks with the range, so it always drops).

| crop | split | arm | n | R2 | RMSE | MAE | slope | rho all | inner 80% range t/ha | n | rho | R2 | MAE | inner 50% range t/ha | n | rho | R2 | MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 279 | -0.643 | 2.11 | 1.77 | 0.01 | 0.14 | 1.90-6.42 | 223 | 0.13 | -1.33 | 1.51 | 2.82-5.12 | 139 | 0.17 | -4.38 | 1.35 |
| Cereal | temporal | satellite features | 279 | 0.486 | 1.18 | 0.92 | 0.57 | 0.71 | 1.90-6.42 | 223 | 0.61 | 0.17 | 0.82 | 2.82-5.12 | 139 | 0.36 | -1.38 | 0.79 |
| Cereal | spatial | year+state baseline | 1119 | 0.294 | 1.47 | 1.14 | 0.34 | 0.57 | 1.62-6.29 | 895 | 0.55 | 0.24 | 0.88 | 2.63-5.22 | 559 | 0.41 | -0.62 | 0.78 |
| Cereal | spatial | satellite features | 1119 | 0.564 | 1.16 | 0.91 | 0.59 | 0.75 | 1.62-6.29 | 895 | 0.65 | 0.33 | 0.81 | 2.63-5.22 | 559 | 0.41 | -0.76 | 0.78 |
| Canola | temporal | year+state baseline | 155 | -0.237 | 0.76 | 0.59 | 0.09 | 0.12 | 1.49-3.18 | 123 | 0.24 | -0.38 | 0.42 | 1.79-2.72 | 77 | -0.02 | -2.10 | 0.43 |
| Canola | temporal | satellite features | 155 | 0.007 | 0.68 | 0.54 | 0.35 | 0.43 | 1.49-3.18 | 123 | 0.28 | -0.75 | 0.49 | 1.79-2.72 | 77 | 0.29 | -2.26 | 0.44 |
| Canola | spatial | year+state baseline | 585 | 0.316 | 0.73 | 0.59 | 0.38 | 0.52 | 1.08-3.33 | 467 | 0.40 | -0.00 | 0.49 | 1.61-2.90 | 293 | 0.21 | -1.11 | 0.42 |
| Canola | spatial | satellite features | 585 | 0.299 | 0.73 | 0.59 | 0.37 | 0.55 | 1.08-3.33 | 467 | 0.42 | -0.03 | 0.50 | 1.61-2.90 | 293 | 0.14 | -1.51 | 0.46 |
| Legume | temporal | year+state baseline | 109 | -0.518 | 1.17 | 0.97 | 0.10 | 0.09 | 0.81-3.07 | 87 | 0.09 | -1.51 | 0.83 | 1.04-2.41 | 55 | 0.15 | -3.96 | 0.74 |
| Legume | temporal | satellite features | 109 | 0.426 | 0.72 | 0.56 | 0.52 | 0.67 | 0.81-3.07 | 87 | 0.60 | 0.13 | 0.47 | 1.04-2.41 | 55 | 0.44 | -1.06 | 0.46 |
| Legume | spatial | year+state baseline | 490 | 0.133 | 1.06 | 0.83 | 0.20 | 0.38 | 0.75-3.67 | 392 | 0.27 | -0.15 | 0.66 | 1.24-2.76 | 244 | 0.09 | -1.54 | 0.54 |
| Legume | spatial | satellite features | 490 | 0.458 | 0.84 | 0.63 | 0.53 | 0.70 | 0.75-3.67 | 392 | 0.60 | 0.15 | 0.54 | 1.24-2.76 | 244 | 0.42 | -1.33 | 0.49 |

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
| 0-1 | 38 | 0.76 | 2.32 | +1.56 | 1.56 |
| 1-2 | 127 | 1.54 | 2.37 | +0.84 | 0.92 |
| 2-3 | 197 | 2.48 | 3.09 | +0.60 | 0.79 |
| 3-4 | 202 | 3.51 | 3.74 | +0.24 | 0.76 |
| 4-5 | 227 | 4.48 | 4.26 | -0.22 | 0.79 |
| 5-6 | 178 | 5.45 | 4.88 | -0.58 | 0.86 |
| 6-7 | 110 | 6.47 | 5.43 | -1.04 | 1.12 |
| 7-8 | 28 | 7.46 | 6.01 | -1.45 | 1.45 |
| 8-9 | 11 | 8.40 | 5.97 | -2.44 | 2.44 |
| 9-10 | 1 | 9.20 | 6.03 | -3.17 | 3.17 |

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
| 0-0.5 | 10 | 0.27 | 1.38 | +1.10 | 1.10 |
| 0.5-1 | 38 | 0.76 | 1.74 | +0.98 | 0.98 |
| 1-1.5 | 78 | 1.28 | 1.82 | +0.54 | 0.59 |
| 1.5-2 | 86 | 1.74 | 2.11 | +0.37 | 0.55 |
| 2-2.5 | 114 | 2.27 | 2.35 | +0.08 | 0.40 |
| 2.5-3 | 130 | 2.73 | 2.35 | -0.37 | 0.50 |
| 3-3.5 | 86 | 3.19 | 2.68 | -0.50 | 0.55 |
| 3.5-4 | 36 | 3.76 | 2.73 | -1.03 | 1.03 |
| 4-4.5 | 5 | 4.34 | 3.02 | -1.32 | 1.32 |
| 4.5-5 | 2 | 4.61 | 2.46 | -2.15 | 2.15 |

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
| 0-0.5 | 29 | 0.32 | 1.17 | +0.85 | 0.85 |
| 0.5-1 | 57 | 0.79 | 1.31 | +0.52 | 0.57 |
| 1-1.5 | 87 | 1.27 | 1.58 | +0.31 | 0.47 |
| 1.5-2 | 85 | 1.74 | 1.90 | +0.16 | 0.48 |
| 2-2.5 | 83 | 2.26 | 2.26 | -0.00 | 0.52 |
| 2.5-3 | 51 | 2.75 | 2.50 | -0.26 | 0.65 |
| 3-3.5 | 39 | 3.26 | 2.75 | -0.52 | 0.68 |
| 3.5-4 | 25 | 3.74 | 3.19 | -0.55 | 0.79 |
| 4-4.5 | 21 | 4.24 | 2.97 | -1.28 | 1.28 |
| 4.5-5 | 6 | 4.70 | 3.45 | -1.24 | 1.43 |
| 5-5.5 | 6 | 5.20 | 3.18 | -2.03 | 2.03 |
| 6.5-7 | 1 | 6.52 | 4.20 | -2.32 | 2.32 |

