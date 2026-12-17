# Analyses for the Google Doc comments, 2026-09-14

Written by `src/paddocks/gdoc_comment_analyses.py`. Aggregate only, no trial data. Read alongside `output/manuscript_scidata/GDOC_COMMENT_RESPONSES.md`.

## Trends over nine seasons against ABARES (national)

Pearson r across seasons between mapped classified area and ABARES sown area, and how often the year-on-year change has the same sign. ABARES forecast rows are excluded.

| group | seasons | pearson_r | same_direction | map_mean_Mha | abares_mean_Mha |
|---|---|---|---|---|---|
| Canola | 9 | 0.83 | 5 of 8 | 2.64 | 3.08 |
| Cereal | 9 | 0.90 | 7 of 8 | 11.69 | 16.66 |
| Legume | 9 | 0.62 | 3 of 8 | 3.03 | 2.43 |

| season | Canola map (M ha) | Canola ABARES (M ha) | Cereal map (M ha) | Cereal ABARES (M ha) | Legume map (M ha) | Legume ABARES (M ha) | legume share map (%) | legume share ABARES (%) | canola share map (%) | canola share ABARES (%) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2017 | 1.95 | 3.17 | 8.65 | 15.10 | 2.36 | 2.71 | 18.25 | 12.92 | 15.01 | 15.11 |
| 2018 | 2.03 | 2.12 | 8.30 | 14.89 | 2.39 | 1.82 | 18.80 | 9.66 | 15.97 | 11.26 |
| 2019 | 2.13 | 2.03 | 11.20 | 14.98 | 1.76 | 1.85 | 11.67 | 9.80 | 14.14 | 10.79 |
| 2020 | 2.23 | 2.61 | 14.19 | 18.23 | 2.53 | 2.26 | 13.36 | 9.80 | 11.78 | 11.31 |
| 2021 | 3.05 | 3.25 | 12.98 | 17.88 | 3.79 | 2.17 | 19.14 | 9.30 | 15.37 | 13.95 |
| 2022 | 3.35 | 3.90 | 11.94 | 17.23 | 3.93 | 2.15 | 20.43 | 9.25 | 17.43 | 16.75 |
| 2023 | 2.89 | 3.51 | 11.86 | 16.63 | 2.36 | 2.25 | 13.80 | 10.05 | 16.87 | 15.66 |
| 2024 | 3.02 | 3.44 | 13.05 | 17.73 | 3.51 | 3.18 | 17.93 | 13.07 | 15.43 | 14.12 |
| 2025 | 3.14 | 3.70 | 13.09 | 17.24 | 4.62 | 3.49 | 22.17 | 14.29 | 15.05 | 15.15 |

## SA2 area ratio: median against area-weighted

Same 50%-covered SA2s as the manuscript. `area_weighted_ratio` is total mapped crop area over total ABS sown area spread over the covered fraction. Note `cover` is rounded to a whole percent in the source report.

| year | sa2s | median_ratio | area_weighted_ratio | share_ratio_above_1 | mapped_Mha | abs_expected_Mha |
|---|---|---|---|---|---|---|
| 2022 | 151 | 1.12 | 0.93 | 56% | 17.57 | 18.97 |
| 2023 | 149 | 1.21 | 0.96 | 67% | 15.84 | 16.56 |
| 2024 | 151 | 1.10 | 0.88 | 57% | 18.16 | 20.63 |

## Consensus layer: seasons, crop groups and sequences

### n_seasons_found

| n_seasons_found | fields | share (%) |
|---|---|---|
| 5 | 100,869 | 20.0 |
| 6 | 92,437 | 18.3 |
| 7 | 91,005 | 18.1 |
| 8 | 97,020 | 19.2 |
| 9 | 122,791 | 24.4 |

### n_seasons_classified

| n_seasons_classified | fields | share (%) |
|---|---|---|
| 0 | 78,237 | 15.5 |
| 1 | 22,346 | 4.4 |
| 2 | 24,320 | 4.8 |
| 3 | 34,120 | 6.8 |
| 4 | 49,999 | 9.9 |
| 5 | 81,894 | 16.2 |
| 6 | 68,856 | 13.7 |
| 7 | 58,304 | 11.6 |
| 8 | 49,153 | 9.8 |
| 9 | 36,893 | 7.3 |

### n_crop_groups

| n_crop_groups | fields | share (%) |
|---|---|---|
| 0 | 78,237 | 15.5 |
| 1 | 116,320 | 23.1 |
| 2 | 194,210 | 38.5 |
| 3 | 115,355 | 22.9 |

### Most common 3-season sequences (every run of 3 consecutive classified seasons, n = 947,572)

| sequence | windows | share (%) |
|---|---|---|
| Ce-Ce-Ce | 227,752 | 24.0 |
| Ce-Ca-Ce | 111,249 | 11.7 |
| Ce-L-Ce | 86,781 | 9.2 |
| Ca-Ce-Ce | 74,205 | 7.8 |
| Ce-Ce-Ca | 73,788 | 7.8 |
| Ce-Ce-L | 73,137 | 7.7 |
| L-Ce-Ce | 57,589 | 6.1 |
| Ca-Ce-Ca | 35,593 | 3.8 |
| L-Ce-L | 28,437 | 3.0 |
| Ca-Ce-L | 25,699 | 2.7 |
| Ce-L-Ca | 19,770 | 2.1 |
| L-Ca-Ce | 19,522 | 2.1 |

### Most common 4-season sequences (every run of 4 consecutive classified seasons, n = 634,816)

| sequence | windows | share (%) |
|---|---|---|
| Ce-Ce-Ce-Ce | 96,162 | 15.1 |
| Ce-Ce-Ca-Ce | 46,605 | 7.3 |
| Ce-Ca-Ce-Ce | 41,563 | 6.5 |
| Ce-Ce-L-Ce | 33,374 | 5.3 |
| Ce-L-Ce-Ce | 31,280 | 4.9 |
| Ce-Ce-Ce-Ca | 24,377 | 3.8 |
| Ce-Ce-Ce-L | 23,646 | 3.7 |
| Ca-Ce-Ca-Ce | 22,621 | 3.6 |
| Ce-Ca-Ce-Ca | 22,137 | 3.5 |
| Ca-Ce-Ce-Ce | 20,344 | 3.2 |
| L-Ce-Ce-Ce | 19,145 | 3.0 |
| Ca-Ce-Ce-Ca | 19,075 | 3.0 |

- `Ce-Ca-L-Ce`: 3,015 windows (0.47%)
- `Ce-L-Ca-Ce`: 11,461 windows (1.81%)
- `Ce-Ca-Ce-L`: 12,913 windows (2.03%)
- `Ca-Ce-L-Ce`: 10,317 windows (1.63%)

### Seasons between canola crops on the same field (any two canola seasons in sequence, unclassified seasons in between are allowed)

| gap (seasons) | pairs | share (%) |
|---|---|---|
| 1 | 24,834 | 16.8 |
| 2 | 46,771 | 31.7 |
| 3 | 37,130 | 25.1 |
| 4 | 20,186 | 13.7 |
| 5 | 8,966 | 6.1 |
| 6 | 5,851 | 4.0 |
| 7 | 2,820 | 1.9 |
| 8 | 1,191 | 0.8 |

Fields ever classified as each group: Canola 205,520 (40.8%), Cereal 417,362 (82.8%), Legume 227,923 (45.2%).

## 2024 area by outcome and state against ABARES

Tile-centre state assignment. Blob polygons carry no NDVI amplitude in 93% of cases, so how much of their area is crop cannot be read from the map.

| state | area_below_min (M ha) | classified (M ha) | no_crop_signal (M ha) | too_few_observations (M ha) | unsegmented_blob (M ha) | ABARES (three groups) (M ha) | ABARES minus classified (M ha) |
|---|---|---|---|---|---|---|---|
| New South Wales | 0.22 | 7.17 | 2.00 | 0.16 | 1.65 | 6.83 | -0.35 |
| Queensland | 0.18 | 1.33 | 1.40 | 0.12 | 0.77 | 1.53 | 0.20 |
| South Australia | 0.11 | 2.04 | 1.15 | 0.11 | 0.54 | 3.82 | 1.78 |
| Victoria | 0.09 | 3.38 | 1.08 | 0.06 | 0.43 | 3.64 | 0.26 |
| Western Australia | 0.20 | 5.59 | 1.66 | 0.21 | 1.21 | 8.52 | 2.92 |

## Where the missing crop area sits (national, all groups)

Area of every polygon in each final map by outcome. `ndvi_amp >= 0.35` marks abstained polygons that would have passed the presence gate (blobs and small polygons carry an amplitude only where it was computed). The last two columns compare classified area with ABARES sown area for the three groups.

| season | classified (M ha) | no_crop_signal (M ha) | unsegmented_blob (M ha) | too_few_observations (M ha) | area_below_min (M ha) | all polygons (M ha) | unsegmented_blob with ndvi_amp >= 0.35 (M ha) | too_few_observations with ndvi_amp >= 0.35 (M ha) | area_below_min with ndvi_amp >= 0.35 (M ha) | ABARES all groups (M ha) | ABARES minus classified (M ha) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2017 | 12.95 | 11.02 | 3.02 | 0.97 | 1.32 | 29.28 | 0.07 | 0.00 | 0.00 | 20.98 | 8.03 |
| 2018 | 12.72 | 11.33 | 3.53 | 0.73 | 0.95 | 29.26 | 0.06 | 0.00 | 0.00 | 18.83 | 6.11 |
| 2019 | 15.10 | 9.61 | 3.72 | 0.73 | 0.88 | 30.04 | 0.07 | 0.00 | 0.00 | 18.86 | 3.76 |
| 2020 | 18.96 | 7.39 | 3.92 | 0.63 | 0.79 | 31.70 | 0.13 | 0.00 | 0.00 | 23.11 | 4.15 |
| 2021 | 19.82 | 6.81 | 4.33 | 0.65 | 0.82 | 32.42 | 0.15 | 0.00 | 0.00 | 23.30 | 3.49 |
| 2022 | 19.21 | 6.17 | 4.16 | 0.63 | 0.78 | 30.95 | 0.14 | 0.00 | 0.00 | 23.28 | 4.07 |
| 2023 | 17.10 | 9.21 | 4.31 | 0.69 | 0.83 | 32.14 | 0.12 | 0.00 | 0.00 | 22.39 | 5.29 |
| 2024 | 19.58 | 7.34 | 4.62 | 0.66 | 0.82 | 33.02 | 0.16 | 0.00 | 0.00 | 24.36 | 4.78 |
| 2025 | 20.86 | 6.83 | 4.86 | 0.68 | 0.77 | 33.99 | 0.18 | 0.00 | 0.00 | 24.43 | 3.57 |

## Cereal production and yield against ABARES and ABS

Mapped production is the sum over classified cereal polygons of area times yield. ABARES and ABS figures pool wheat, barley and oats, the same crops as the yield model. ABS covers 2022-2024 only. ABARES forecast rows are excluded.

| season | map cereal area (M ha) | ABARES W+B+O area (M ha) | map production, calibrated (Mt) | map production, raw (Mt) | ABARES W+B+O production (Mt) | ABS W+B+O production (Mt) | map yield, calibrated (t/ha) | ABARES yield (t/ha) | ABS yield (t/ha) |
|---|---|---|---|---|---|---|---|---|---|
| 2017 | 8.65 | 15.92 | 20.22 | 32.36 | 31.42 |  | 2.34 | 1.97 |  |
| 2018 | 8.30 | 15.78 | 17.96 | 28.75 | 27.55 |  | 2.17 | 1.75 |  |
| 2019 | 11.20 | 15.72 | 23.85 | 38.17 | 25.75 |  | 2.13 | 1.64 |  |
| 2020 | 14.19 | 19.20 | 34.71 | 55.56 | 48.47 |  | 2.45 | 2.52 |  |
| 2021 | 12.98 | 18.67 | 33.96 | 54.36 | 52.35 |  | 2.62 | 2.80 |  |
| 2022 | 11.94 | 17.92 | 34.38 | 55.02 | 56.27 | 55.65 | 2.88 | 3.14 | 3.22 |
| 2023 | 11.86 | 17.26 | 28.54 | 45.69 | 37.78 | 39.73 | 2.41 | 2.19 | 2.64 |
| 2024 | 13.05 | 18.42 | 31.75 | 50.82 | 48.69 | 49.66 | 2.43 | 2.64 | 2.66 |
| 2025 | 13.09 | 18.05 | 31.59 | 50.56 | 54.31 |  | 2.41 | 3.01 |  |

State-seasons with ABARES cereal area above 200,000 ha: n = 45. Mapped calibrated yield against ABARES implied yield: r = 0.72, median absolute error 14.9%, median signed error +2.6%. Mapped production against ABARES production: r = 0.78. National yield across 9 seasons: r = 0.86.

| season | state | map yield (t/ha) | ABARES yield (t/ha) | map / ABARES production | map / ABARES area |
|---|---|---|---|---|---|
| 2017 | New South Wales | 2.39 | 1.59 | 1.13 | 0.75 |
| 2018 | New South Wales | 2.22 | 0.85 | 1.18 | 0.45 |
| 2019 | New South Wales | 1.99 | 0.88 | 2.18 | 0.96 |
| 2020 | New South Wales | 2.73 | 3.08 | 0.85 | 0.96 |
| 2021 | New South Wales | 2.94 | 3.18 | 0.81 | 0.87 |
| 2022 | New South Wales | 3.07 | 2.86 | 0.80 | 0.75 |
| 2023 | New South Wales | 2.49 | 2.13 | 1.03 | 0.88 |
| 2024 | New South Wales | 2.71 | 3.22 | 0.84 | 1.00 |
| 2025 | New South Wales | 2.48 | 3.04 | 0.81 | 0.99 |
| 2017 | Queensland | 2.14 | 1.22 | 1.60 | 0.92 |
| 2018 | Queensland | 2.00 | 1.01 | 1.05 | 0.53 |
| 2019 | Queensland | 1.59 | 0.92 | 1.53 | 0.88 |
| 2020 | Queensland | 1.83 | 1.66 | 0.60 | 0.55 |
| 2021 | Queensland | 2.32 | 2.43 | 0.92 | 0.96 |
| 2022 | Queensland | 2.48 | 2.66 | 0.85 | 0.92 |
| 2023 | Queensland | 1.92 | 1.56 | 0.93 | 0.76 |
| 2024 | Queensland | 2.30 | 2.51 | 0.88 | 0.96 |
| 2025 | Queensland | 2.23 | 2.63 | 0.93 | 1.10 |
| 2017 | South Australia | 2.38 | 2.06 | 0.48 | 0.41 |
| 2018 | South Australia | 2.25 | 1.70 | 0.59 | 0.45 |
| 2019 | South Australia | 2.31 | 1.66 | 0.81 | 0.58 |
| 2020 | South Australia | 2.60 | 2.21 | 0.74 | 0.63 |
| 2021 | South Australia | 2.41 | 2.30 | 0.52 | 0.50 |
| 2022 | South Australia | 3.11 | 3.37 | 0.49 | 0.53 |
| 2023 | South Australia | 2.36 | 2.30 | 0.64 | 0.62 |
| 2024 | South Australia | 2.06 | 1.42 | 0.60 | 0.41 |
| 2025 | South Australia | 2.40 | 2.42 | 0.40 | 0.40 |
| 2017 | Victoria | 2.64 | 2.50 | 0.82 | 0.78 |
| 2018 | Victoria | 2.36 | 1.56 | 1.23 | 0.81 |
| 2019 | Victoria | 2.71 | 2.66 | 1.00 | 0.98 |
| 2020 | Victoria | 2.78 | 3.04 | 0.90 | 0.98 |
| 2021 | Victoria | 2.90 | 2.80 | 0.83 | 0.80 |
| 2022 | Victoria | 3.40 | 3.50 | 0.88 | 0.91 |
| 2023 | Victoria | 3.01 | 3.30 | 0.84 | 0.92 |
| 2024 | Victoria | 2.66 | 2.33 | 0.96 | 0.84 |
| 2025 | Victoria | 2.72 | 3.09 | 0.75 | 0.86 |
| 2017 | Western Australia | 2.01 | 2.06 | 0.31 | 0.32 |
| 2018 | Western Australia | 2.00 | 2.35 | 0.42 | 0.49 |
| 2019 | Western Australia | 1.78 | 1.65 | 0.56 | 0.52 |
| 2020 | Western Australia | 1.79 | 2.13 | 0.45 | 0.53 |
| 2021 | Western Australia | 2.29 | 2.81 | 0.46 | 0.57 |
| 2022 | Western Australia | 2.38 | 3.17 | 0.41 | 0.54 |
| 2023 | Western Australia | 2.00 | 1.82 | 0.54 | 0.49 |
| 2024 | Western Australia | 2.06 | 2.86 | 0.37 | 0.52 |
| 2025 | Western Australia | 2.21 | 3.26 | 0.38 | 0.56 |

## Raw (NVT-equivalent) yield predicted on mapped cereal polygons

The training trials ranged from 0.33 to 9.20 t/ha with a median of 3.97 t/ha (YIELD_GROUP3_3INDEX.md).

| season | polygons | p01 | p05 | p50 | p95 | p99 | min | max | below_1_tha | above_8_tha |
|---|---|---|---|---|---|---|---|---|---|---|
| 2017 | 220,205 | 1.70 | 2.24 | 4.08 | 5.81 | 6.46 | 0.63 | 8.36 | 0.0% | 0.0% |
| 2018 | 201,408 | 1.43 | 1.93 | 3.85 | 6.03 | 6.60 | 0.58 | 8.07 | 0.1% | 0.0% |
| 2019 | 270,854 | 1.12 | 1.70 | 3.69 | 5.89 | 6.62 | 0.52 | 8.38 | 0.5% | 0.0% |
| 2020 | 326,356 | 1.54 | 2.14 | 4.24 | 6.28 | 6.92 | 0.59 | 8.18 | 0.1% | 0.0% |
| 2021 | 288,854 | 1.85 | 2.44 | 4.47 | 6.50 | 7.12 | 0.82 | 8.30 | 0.0% | 0.0% |
| 2022 | 259,113 | 2.05 | 2.86 | 4.92 | 6.55 | 7.10 | 0.90 | 8.71 | 0.0% | 0.0% |
| 2023 | 273,377 | 1.48 | 2.09 | 4.22 | 6.09 | 6.77 | 0.63 | 8.09 | 0.1% | 0.0% |
| 2024 | 289,524 | 1.77 | 2.36 | 4.27 | 5.94 | 6.56 | 0.72 | 8.27 | 0.0% | 0.0% |
| 2025 | 290,106 | 1.66 | 2.23 | 4.20 | 6.09 | 6.70 | 0.70 | 8.17 | 0.0% | 0.0% |

## Per-class shares against ABS, 2024, the manuscript's 50%-covered SA2s

Recomputed from the final 2024 classified map by polygon centroid. The as-published canola row reproduces the manuscript (13.7% against 19.2%, r = 0.76). n = 151.

| ABS_grouping | cls | map_median | abs_median | r | median_abs_error |
|---|---|---|---|---|---|
| as published (no oats, no field peas) | Canola | 13.73 | 19.16 | 0.76 | 4.34 |
| as published (no oats, no field peas) | Cereal | 65.81 | 67.26 | 0.79 | 6.06 |
| as published (no oats, no field peas) | Legume | 16.13 | 8.95 | 0.61 | 7.10 |
| with oats in cereal | Canola | 13.73 | 17.81 | 0.76 | 3.79 |
| with oats in cereal | Cereal | 65.81 | 69.13 | 0.79 | 6.00 |
| with oats in cereal | Legume | 16.13 | 8.46 | 0.62 | 6.68 |
| with field peas in legume | Canola | 13.73 | 19.16 | 0.76 | 4.34 |
| with field peas in legume | Cereal | 65.81 | 67.00 | 0.79 | 5.60 |
| with field peas in legume | Legume | 16.13 | 9.28 | 0.60 | 6.60 |
| with both | Canola | 13.73 | 17.79 | 0.76 | 3.91 |
| with both | Cereal | 65.81 | 68.87 | 0.79 | 5.54 |
| with both | Legume | 16.13 | 8.72 | 0.61 | 6.66 |
