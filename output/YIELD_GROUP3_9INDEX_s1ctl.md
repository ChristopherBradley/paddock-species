# Yield from the paddock-median series

- features: indices + bands (153 columns)
- target: NVT single-site yield, averaged over varieties within a trial
- **this is trial yield under trial management, not commercial paddock yield** — see the module docstring
- on the temporal split the year+state baseline collapses to **state only**: 2023 and 2024 are unseen in training, so their year dummies are all-zero. That is the real operational situation — you cannot know a season's effect in advance — so it is the honest bar, but it is a weaker bar than the spatial one.

## Cereal

- 1089 trials, yield 4.01 t/ha median, sd 1.76, range 0.33-9.20

- pooled species: Wheat 791 (72.6%), Barley 220 (20.2%), Oat 78 (7.2%)

### temporal transfer — train <=2022, test 2023-24

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 253 | **-0.789** | — | 2.197 | 1.851 | 0.025 | 0.101 |
| satellite features | 253 | **0.477** | +1.266 | 1.188 | 0.923 | 0.711 | 0.696 |
| satellite + year/state | 253 | **0.466** | +1.255 | 1.201 | 0.953 | 0.723 | 0.693 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 1089 | **0.320** | — | 1.451 | 1.111 | 0.568 | 0.586 |
| satellite features | 1089 | **0.545** | +0.225 | 1.187 | 0.921 | 0.740 | 0.742 |
| satellite + year/state | 1089 | **0.569** | +0.249 | 1.155 | 0.883 | 0.756 | 0.760 |

## Canola

- 571 trials, yield 2.37 t/ha median, sd 0.88, range 0.14-4.70

- pooled species: Canola 571 (100.0%)

### temporal transfer — train <=2022, test 2023-24

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 144 | **-0.282** | — | 0.780 | 0.600 | 0.140 | 0.186 |
| satellite features | 144 | **-0.025** | +0.256 | 0.698 | 0.539 | 0.404 | 0.409 |
| satellite + year/state | 144 | **0.027** | +0.309 | 0.680 | 0.543 | 0.418 | 0.422 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 571 | **0.290** | — | 0.745 | 0.597 | 0.550 | 0.514 |
| satellite features | 571 | **0.279** | -0.011 | 0.750 | 0.604 | 0.544 | 0.542 |
| satellite + year/state | 571 | **0.333** | +0.043 | 0.722 | 0.580 | 0.584 | 0.584 |

## Legume

- 473 trials, yield 1.95 t/ha median, sd 1.14, range 0.07-6.52

- pooled species: Chickpea 122 (25.8%), Field Pea 114 (24.1%), Lupin 81 (17.1%), Faba Bean 79 (16.7%), Lentil 77 (16.3%)

### temporal transfer — train <=2022, test 2023-24

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 100 | **-0.495** | — | 1.176 | 0.974 | 0.172 | 0.090 |
| satellite features | 100 | **0.329** | +0.824 | 0.788 | 0.586 | 0.616 | 0.651 |
| satellite + year/state | 100 | **0.412** | +0.907 | 0.738 | 0.544 | 0.662 | 0.703 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 473 | **0.108** | — | 1.080 | 0.862 | 0.363 | 0.365 |
| satellite features | 473 | **0.402** | +0.294 | 0.884 | 0.673 | 0.651 | 0.660 |
| satellite + year/state | 473 | **0.422** | +0.314 | 0.869 | 0.659 | 0.663 | 0.672 |

