# Predicted vs actual yield by crop group — why cereal yield ships and canola / legume yield do not

Written by `src/paddocks/yield_pred_vs_actual.py` (204 satellite features: indices + bands, families ndre2 vi2 vi3 vdvi vci evi2_sharma + Sentinel-1 vv/vh/vh-vv). Same fits as `YIELD_GROUP3_9INDEX_s1.md` (recomputed R2 asserted equal to the report at 3 d.p.), keeping the out-of-fold predictions. Figure: `output/figures/yield_pred_vs_actual_9index_s1_SENSITIVE.png` (per-trial points, gitignored; spatial split only). Predictions for both splits and all three arms: `$D/yield_pred_vs_actual_9index_s1_SENSITIVE.csv`.

Band-level aggregates only below; no site-level records.

## Reading (2026-11-19)

Rows restricted to the 2,133 trials with Sentinel-1 coverage (`keep_s1both`: 1,089 cereal,
571 canola, 473 legume), so all three arms are on the same trials and the two satellite rows
differ only by the three Sentinel-1 series (VV, VH, VH/VV; 51 columns). The no-S1 arm is
asserted against `YIELD_GROUP3_9INDEX_s1ctl.md`, the S1 arm against `YIELD_GROUP3_9INDEX_s1.md`.
Spatial split.

- **Cereal: Sentinel-1 adds about as much as the six extra indices did.** R2 0.545 -> 0.599,
  RMSE 1.19 -> 1.11 t/ha, slope 0.58 -> 0.61, inner-50% rho 0.43 -> 0.48. For the first time a
  satellite arm ranks mid-range cereal trials better than year+state (0.48 vs 0.42).
- **Canola: Sentinel-1 is what lifts it above the baseline.** Optical alone 0.279 (baseline
  0.290); with S1 0.354, RMSE 0.75 -> 0.71 t/ha, slope 0.37 -> 0.45. Still the weakest of the
  three in relative terms (RMSE 30% of the 2.37 t/ha median, now the same ratio as cereal), and
  within the inner 50% the ranking is still near-random (rho 0.23). This is the
  `CANOLA_YIELD_s1.md` result on the nine indices instead of three, and the README's "Sentinel-1
  raised it to 0.371" refers to the three-index version on these same rows.
- **Legume: Sentinel-1 adds almost nothing.** R2 0.402 -> 0.417, RMSE 0.88 -> 0.87 t/ha,
  identical slope and within-range rho. The nine optical indices already carry what S1 would
  add here, which is the opposite of the classification result, where S1 helped legume
  identity most.
- Sentinel-1 was not acquired nationally (`SENTINEL1_VALUE.md`: ~8,000 SU to download at the
  3 km design), so none of this is in the released maps; it is the case for acquiring it if a
  canola yield layer is ever wanted.

## Reproduction check

| crop | split | arm | n | R2 report | R2 recomputed |
|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 253 | -0.789 | -0.789 |
| Cereal | temporal | satellite features (no s1) | 253 | 0.477 | 0.477 |
| Cereal | temporal | satellite features | 253 | 0.488 | 0.488 |
| Cereal | temporal | satellite + year/state | 253 | 0.499 | 0.499 |
| Cereal | spatial | year+state baseline | 1089 | 0.320 | 0.320 |
| Cereal | spatial | satellite features (no s1) | 1089 | 0.545 | 0.545 |
| Cereal | spatial | satellite features | 1089 | 0.599 | 0.599 |
| Cereal | spatial | satellite + year/state | 1089 | 0.604 | 0.604 |
| Canola | temporal | year+state baseline | 144 | -0.282 | -0.282 |
| Canola | temporal | satellite features (no s1) | 144 | -0.025 | -0.025 |
| Canola | temporal | satellite features | 144 | 0.145 | 0.145 |
| Canola | temporal | satellite + year/state | 144 | 0.161 | 0.161 |
| Canola | spatial | year+state baseline | 571 | 0.290 | 0.290 |
| Canola | spatial | satellite features (no s1) | 571 | 0.279 | 0.279 |
| Canola | spatial | satellite features | 571 | 0.354 | 0.354 |
| Canola | spatial | satellite + year/state | 571 | 0.349 | 0.349 |
| Legume | temporal | year+state baseline | 100 | -0.495 | -0.495 |
| Legume | temporal | satellite features (no s1) | 100 | 0.329 | 0.329 |
| Legume | temporal | satellite features | 100 | 0.335 | 0.335 |
| Legume | temporal | satellite + year/state | 100 | 0.367 | 0.367 |
| Legume | spatial | year+state baseline | 473 | 0.108 | 0.108 |
| Legume | spatial | satellite features (no s1) | 473 | 0.402 | 0.402 |
| Legume | spatial | satellite features | 473 | 0.417 | 0.417 |
| Legume | spatial | satellite + year/state | 473 | 0.419 | 0.419 |

## Species composition

- Cereal: Wheat 791 (72.6%), Barley 220 (20.2%), Oat 78 (7.2%)
- Canola: Canola 571 (100.0%)
- Legume: Chickpea 122 (25.8%), Field Pea 114 (24.1%), Lupin 81 (17.1%), Faba Bean 79 (16.7%), Lentil 77 (16.3%)

## Shrinkage and within-range ranking

`slope` is OLS of predicted on actual (1.0 = no shrinkage towards the mean). `rho` is Spearman. The inner-80% / inner-50% columns restrict to trials whose ACTUAL yield lies between the 10th-90th / 25th-75th percentiles: if the model only separated extremes, rho within those ranges would fall towards 0. R2 on a trimmed range is shown for completeness but is not comparable with the full-range R2 (the variance of y shrinks with the range, so it always drops).

| crop | split | arm | n | R2 | RMSE | MAE | slope | rho all | inner 80% range t/ha | n | rho | R2 | MAE | inner 50% range t/ha | n | rho | R2 | MAE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Cereal | temporal | year+state baseline | 253 | -0.789 | 2.20 | 1.85 | 0.01 | 0.10 | 1.94-6.45 | 201 | 0.08 | -1.66 | 1.62 | 2.91-5.30 | 127 | 0.12 | -5.88 | 1.48 |
| Cereal | temporal | satellite features (no s1) | 253 | 0.477 | 1.19 | 0.92 | 0.57 | 0.70 | 1.94-6.45 | 201 | 0.58 | 0.12 | 0.83 | 2.91-5.30 | 127 | 0.35 | -1.81 | 0.80 |
| Cereal | temporal | satellite features | 253 | 0.488 | 1.17 | 0.91 | 0.54 | 0.71 | 1.94-6.45 | 201 | 0.59 | 0.18 | 0.81 | 2.91-5.30 | 127 | 0.30 | -1.60 | 0.78 |
| Cereal | spatial | year+state baseline | 1089 | 0.320 | 1.45 | 1.11 | 0.35 | 0.59 | 1.65-6.32 | 871 | 0.57 | 0.28 | 0.86 | 2.63-5.26 | 545 | 0.42 | -0.53 | 0.75 |
| Cereal | spatial | satellite features (no s1) | 1089 | 0.545 | 1.19 | 0.92 | 0.58 | 0.74 | 1.65-6.32 | 871 | 0.65 | 0.31 | 0.82 | 2.63-5.26 | 545 | 0.43 | -0.86 | 0.81 |
| Cereal | spatial | satellite features | 1089 | 0.599 | 1.11 | 0.87 | 0.61 | 0.78 | 1.65-6.32 | 871 | 0.69 | 0.39 | 0.77 | 2.63-5.26 | 545 | 0.48 | -0.64 | 0.75 |
| Canola | temporal | year+state baseline | 144 | -0.282 | 0.78 | 0.60 | 0.10 | 0.19 | 1.49-3.18 | 114 | 0.33 | -0.47 | 0.44 | 1.79-2.73 | 72 | 0.02 | -2.41 | 0.46 |
| Canola | temporal | satellite features (no s1) | 144 | -0.025 | 0.70 | 0.54 | 0.34 | 0.41 | 1.49-3.18 | 114 | 0.28 | -0.77 | 0.48 | 1.79-2.73 | 72 | 0.26 | -2.13 | 0.42 |
| Canola | temporal | satellite features | 144 | 0.145 | 0.64 | 0.48 | 0.39 | 0.47 | 1.49-3.18 | 114 | 0.31 | -0.49 | 0.42 | 1.79-2.73 | 72 | 0.26 | -1.75 | 0.37 |
| Canola | spatial | year+state baseline | 571 | 0.290 | 0.74 | 0.60 | 0.37 | 0.51 | 1.07-3.34 | 457 | 0.39 | -0.05 | 0.51 | 1.61-2.90 | 285 | 0.21 | -1.13 | 0.43 |
| Canola | spatial | satellite features (no s1) | 571 | 0.279 | 0.75 | 0.60 | 0.37 | 0.54 | 1.07-3.34 | 457 | 0.44 | -0.02 | 0.51 | 1.61-2.90 | 285 | 0.20 | -1.54 | 0.47 |
| Canola | spatial | satellite features | 571 | 0.354 | 0.71 | 0.57 | 0.45 | 0.60 | 1.07-3.34 | 457 | 0.50 | 0.02 | 0.49 | 1.61-2.90 | 285 | 0.23 | -1.66 | 0.48 |
| Legume | temporal | year+state baseline | 100 | -0.495 | 1.18 | 0.97 | 0.08 | 0.09 | 0.81-3.24 | 80 | 0.12 | -1.38 | 0.82 | 1.05-2.43 | 50 | 0.09 | -4.02 | 0.71 |
| Legume | temporal | satellite features (no s1) | 100 | 0.329 | 0.79 | 0.59 | 0.51 | 0.65 | 0.81-3.24 | 80 | 0.57 | -0.03 | 0.50 | 1.05-2.43 | 50 | 0.39 | -1.78 | 0.50 |
| Legume | temporal | satellite features | 100 | 0.335 | 0.78 | 0.59 | 0.48 | 0.63 | 0.81-3.24 | 80 | 0.56 | 0.05 | 0.48 | 1.05-2.43 | 50 | 0.38 | -1.25 | 0.46 |
| Legume | spatial | year+state baseline | 473 | 0.108 | 1.08 | 0.86 | 0.19 | 0.36 | 0.74-3.68 | 377 | 0.24 | -0.21 | 0.69 | 1.27-2.80 | 237 | 0.07 | -1.62 | 0.56 |
| Legume | spatial | satellite features (no s1) | 473 | 0.402 | 0.88 | 0.67 | 0.52 | 0.66 | 0.74-3.68 | 377 | 0.55 | -0.02 | 0.59 | 1.27-2.80 | 237 | 0.37 | -1.80 | 0.55 |
| Legume | spatial | satellite features | 473 | 0.417 | 0.87 | 0.67 | 0.51 | 0.66 | 0.74-3.68 | 377 | 0.56 | 0.04 | 0.58 | 1.27-2.80 | 237 | 0.37 | -1.69 | 0.54 |

## Mean prediction per band of actual yield (spatial split)

`mean_resid` = mean(predicted - actual) in the band; negative at the top and positive at the bottom is regression to the mean. Bands with n < 10 are kept in the table but not drawn.

### Cereal — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-1 | 37 | 0.76 | 2.73 | +1.98 | 1.98 |
| 1-2 | 121 | 1.54 | 3.10 | +1.56 | 1.56 |
| 2-3 | 189 | 2.47 | 3.30 | +0.83 | 0.93 |
| 3-4 | 195 | 3.51 | 3.77 | +0.26 | 0.74 |
| 4-5 | 220 | 4.48 | 4.36 | -0.12 | 0.78 |
| 5-6 | 177 | 5.45 | 4.71 | -0.74 | 0.80 |
| 6-7 | 110 | 6.47 | 4.78 | -1.68 | 1.68 |
| 7-8 | 28 | 7.46 | 4.53 | -2.93 | 2.93 |
| 8-9 | 11 | 8.40 | 4.22 | -4.18 | 4.18 |
| 9-10 | 1 | 9.20 | 5.20 | -4.00 | 4.00 |

### Cereal — satellite features (no s1)

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-1 | 37 | 0.76 | 2.46 | +1.70 | 1.70 |
| 1-2 | 121 | 1.54 | 2.43 | +0.89 | 0.96 |
| 2-3 | 189 | 2.47 | 3.02 | +0.55 | 0.80 |
| 3-4 | 195 | 3.51 | 3.72 | +0.21 | 0.79 |
| 4-5 | 220 | 4.48 | 4.34 | -0.15 | 0.80 |
| 5-6 | 177 | 5.45 | 4.88 | -0.57 | 0.86 |
| 6-7 | 110 | 6.47 | 5.38 | -1.08 | 1.13 |
| 7-8 | 28 | 7.46 | 6.19 | -1.27 | 1.27 |
| 8-9 | 11 | 8.40 | 5.99 | -2.41 | 2.41 |
| 9-10 | 1 | 9.20 | 6.13 | -3.07 | 3.07 |

### Cereal — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-1 | 37 | 0.76 | 2.16 | +1.40 | 1.40 |
| 1-2 | 121 | 1.54 | 2.38 | +0.84 | 0.92 |
| 2-3 | 189 | 2.47 | 3.04 | +0.57 | 0.79 |
| 3-4 | 195 | 3.51 | 3.78 | +0.27 | 0.75 |
| 4-5 | 220 | 4.48 | 4.42 | -0.07 | 0.76 |
| 5-6 | 177 | 5.45 | 4.99 | -0.46 | 0.76 |
| 6-7 | 110 | 6.47 | 5.42 | -1.05 | 1.10 |
| 7-8 | 28 | 7.46 | 6.11 | -1.35 | 1.35 |
| 8-9 | 11 | 8.40 | 6.09 | -2.31 | 2.31 |
| 9-10 | 1 | 9.20 | 6.41 | -2.79 | 2.79 |

### Canola — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 10 | 0.27 | 1.22 | +0.95 | 0.95 |
| 0.5-1 | 38 | 0.76 | 1.49 | +0.73 | 0.73 |
| 1-1.5 | 77 | 1.28 | 1.94 | +0.66 | 0.77 |
| 1.5-2 | 83 | 1.74 | 2.17 | +0.42 | 0.52 |
| 2-2.5 | 109 | 2.27 | 2.34 | +0.08 | 0.40 |
| 2.5-3 | 127 | 2.72 | 2.44 | -0.29 | 0.44 |
| 3-3.5 | 84 | 3.19 | 2.61 | -0.58 | 0.61 |
| 3.5-4 | 36 | 3.76 | 2.67 | -1.09 | 1.09 |
| 4-4.5 | 5 | 4.34 | 2.89 | -1.45 | 1.45 |
| 4.5-5 | 2 | 4.61 | 2.87 | -1.74 | 1.74 |

### Canola — satellite features (no s1)

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 10 | 0.27 | 1.33 | +1.06 | 1.06 |
| 0.5-1 | 38 | 0.76 | 1.78 | +1.02 | 1.02 |
| 1-1.5 | 77 | 1.28 | 1.85 | +0.57 | 0.60 |
| 1.5-2 | 83 | 1.74 | 2.08 | +0.34 | 0.53 |
| 2-2.5 | 109 | 2.27 | 2.39 | +0.12 | 0.45 |
| 2.5-3 | 127 | 2.72 | 2.42 | -0.31 | 0.47 |
| 3-3.5 | 84 | 3.19 | 2.73 | -0.46 | 0.56 |
| 3.5-4 | 36 | 3.76 | 2.76 | -1.00 | 1.00 |
| 4-4.5 | 5 | 4.34 | 2.72 | -1.62 | 1.62 |
| 4.5-5 | 2 | 4.61 | 2.29 | -2.32 | 2.32 |

### Canola — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 10 | 0.27 | 1.17 | +0.90 | 0.90 |
| 0.5-1 | 38 | 0.76 | 1.69 | +0.93 | 0.93 |
| 1-1.5 | 77 | 1.28 | 1.72 | +0.44 | 0.49 |
| 1.5-2 | 83 | 1.74 | 2.08 | +0.34 | 0.54 |
| 2-2.5 | 109 | 2.27 | 2.40 | +0.14 | 0.51 |
| 2.5-3 | 127 | 2.72 | 2.50 | -0.22 | 0.42 |
| 3-3.5 | 84 | 3.19 | 2.77 | -0.42 | 0.54 |
| 3.5-4 | 36 | 3.76 | 2.86 | -0.90 | 0.90 |
| 4-4.5 | 5 | 4.34 | 3.06 | -1.28 | 1.28 |
| 4.5-5 | 2 | 4.61 | 2.62 | -1.99 | 1.99 |

### Legume — year+state baseline

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 29 | 0.32 | 1.68 | +1.37 | 1.37 |
| 0.5-1 | 54 | 0.79 | 1.79 | +1.00 | 1.01 |
| 1-1.5 | 81 | 1.28 | 2.01 | +0.74 | 0.74 |
| 1.5-2 | 81 | 1.74 | 2.02 | +0.28 | 0.48 |
| 2-2.5 | 82 | 2.26 | 2.11 | -0.16 | 0.51 |
| 2.5-3 | 48 | 2.76 | 2.14 | -0.62 | 0.72 |
| 3-3.5 | 39 | 3.26 | 2.28 | -0.98 | 0.99 |
| 3.5-4 | 25 | 3.74 | 2.52 | -1.22 | 1.22 |
| 4-4.5 | 21 | 4.24 | 2.55 | -1.70 | 1.70 |
| 4.5-5 | 6 | 4.70 | 2.50 | -2.20 | 2.20 |
| 5-5.5 | 6 | 5.20 | 2.39 | -2.81 | 2.81 |
| 6.5-7 | 1 | 6.52 | 3.15 | -3.37 | 3.37 |

### Legume — satellite features (no s1)

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 29 | 0.32 | 1.19 | +0.88 | 0.88 |
| 0.5-1 | 54 | 0.79 | 1.38 | +0.59 | 0.62 |
| 1-1.5 | 81 | 1.28 | 1.60 | +0.32 | 0.52 |
| 1.5-2 | 81 | 1.74 | 1.93 | +0.19 | 0.55 |
| 2-2.5 | 82 | 2.26 | 2.23 | -0.03 | 0.62 |
| 2.5-3 | 48 | 2.76 | 2.52 | -0.24 | 0.61 |
| 3-3.5 | 39 | 3.26 | 2.76 | -0.50 | 0.68 |
| 3.5-4 | 25 | 3.74 | 3.14 | -0.60 | 0.74 |
| 4-4.5 | 21 | 4.24 | 3.07 | -1.17 | 1.18 |
| 4.5-5 | 6 | 4.70 | 3.36 | -1.33 | 1.42 |
| 5-5.5 | 6 | 5.20 | 3.11 | -2.10 | 2.10 |
| 6.5-7 | 1 | 6.52 | 4.22 | -2.31 | 2.31 |

### Legume — satellite features

| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |
|---|---|---|---|---|---|
| 0-0.5 | 29 | 0.32 | 1.13 | +0.82 | 0.82 |
| 0.5-1 | 54 | 0.79 | 1.39 | +0.60 | 0.62 |
| 1-1.5 | 81 | 1.28 | 1.59 | +0.31 | 0.53 |
| 1.5-2 | 81 | 1.74 | 1.88 | +0.15 | 0.55 |
| 2-2.5 | 82 | 2.26 | 2.22 | -0.04 | 0.58 |
| 2.5-3 | 48 | 2.76 | 2.43 | -0.33 | 0.62 |
| 3-3.5 | 39 | 3.26 | 2.73 | -0.53 | 0.66 |
| 3.5-4 | 25 | 3.74 | 3.12 | -0.62 | 0.78 |
| 4-4.5 | 21 | 4.24 | 2.97 | -1.28 | 1.28 |
| 4.5-5 | 6 | 4.70 | 3.39 | -1.30 | 1.40 |
| 5-5.5 | 6 | 5.20 | 3.20 | -2.00 | 2.00 |
| 6.5-7 | 1 | 6.52 | 4.20 | -2.32 | 2.32 |

