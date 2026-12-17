# Yield from the paddock-median series

- features: indices + bands + s1 (204 columns)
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
| satellite features | 253 | **0.488** | +1.278 | 1.175 | 0.914 | 0.721 | 0.706 |
| satellite + year/state | 253 | **0.499** | +1.289 | 1.162 | 0.901 | 0.728 | 0.718 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 1089 | **0.320** | — | 1.451 | 1.111 | 0.568 | 0.586 |
| satellite features | 1089 | **0.599** | +0.279 | 1.114 | 0.869 | 0.774 | 0.778 |
| satellite + year/state | 1089 | **0.604** | +0.284 | 1.107 | 0.860 | 0.777 | 0.783 |

## Canola

- 571 trials, yield 2.37 t/ha median, sd 0.88, range 0.14-4.70

- pooled species: Canola 571 (100.0%)

### temporal transfer — train <=2022, test 2023-24

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 144 | **-0.282** | — | 0.780 | 0.600 | 0.140 | 0.186 |
| satellite features | 144 | **0.145** | +0.427 | 0.637 | 0.478 | 0.489 | 0.473 |
| satellite + year/state | 144 | **0.161** | +0.443 | 0.631 | 0.483 | 0.497 | 0.505 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 571 | **0.290** | — | 0.745 | 0.597 | 0.550 | 0.514 |
| satellite features | 571 | **0.354** | +0.064 | 0.710 | 0.567 | 0.610 | 0.601 |
| satellite + year/state | 571 | **0.349** | +0.059 | 0.713 | 0.572 | 0.607 | 0.599 |

## Legume

- 473 trials, yield 1.95 t/ha median, sd 1.14, range 0.07-6.52

- pooled species: Chickpea 122 (25.8%), Field Pea 114 (24.1%), Lupin 81 (17.1%), Faba Bean 79 (16.7%), Lentil 77 (16.3%)

### temporal transfer — train <=2022, test 2023-24

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 100 | **-0.495** | — | 1.176 | 0.974 | 0.172 | 0.090 |
| satellite features | 100 | **0.335** | +0.830 | 0.784 | 0.591 | 0.607 | 0.632 |
| satellite + year/state | 100 | **0.367** | +0.862 | 0.765 | 0.574 | 0.634 | 0.666 |

### spatial transfer — 5-fold GroupKFold on site

| arm | n | R2 | gain over baseline | RMSE t/ha | MAE | Pearson r | Spearman rho |
|---|---|---|---|---|---|---|---|
| year+state baseline | 473 | **0.108** | — | 1.080 | 0.862 | 0.363 | 0.365 |
| satellite features | 473 | **0.417** | +0.309 | 0.873 | 0.669 | 0.657 | 0.665 |
| satellite + year/state | 473 | **0.419** | +0.311 | 0.872 | 0.670 | 0.659 | 0.663 |

