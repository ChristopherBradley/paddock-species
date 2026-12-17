# Multi-year paddock layer (boundary persistence)

Script `src/paddocks/paddock_layer.py` (method in its docstring), PBS 4 x 14 cores plus a rerun of 1,433 cells after a bug fix, about 12 SU. Output `/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg`, layer `paddocks`. Report script `src/paddocks/paddock_layer_report.py`.

## Size and coverage

- Paddocks: 1,834,808, 48.1 M ha. Median 9.1 ha (quartiles 3.5 and 27.4 ha).
- Classified as canola, cereal or legume in at least one season: 1,087,857 (35.1 M ha).
- In at least two seasons: 877,804 (30.7 M ha). These are the cropping paddocks used below.
- Never classified: 746,951 (13.0 M ha), mostly pasture and other land that SAM outlined in at least two seasons.

![](figures/v3/paddock_layer_summary.png)

| seasons classified | paddocks | area_Mha |
|---|---|---|
| 0 | 746,951 | 13.0 |
| 1 | 210,053 | 4.4 |
| 2 | 191,860 | 5.2 |
| 3 | 144,659 | 4.7 |
| 4 | 125,126 | 4.3 |
| 5 | 111,637 | 4.1 |
| 6 | 96,222 | 3.6 |
| 7 | 82,054 | 3.3 |
| 8 | 71,591 | 3.0 |
| 9 | 54,655 | 2.4 |

## Label and segmentation status per season, cropping paddocks

Share of cropping paddocks (%) with each label, and the segmentation status among paddocks present that season.

| season | Canola | Cereal | Legume | NoCrop | Unclassified | Mixed | None | single (% of present) | split (% of present) | merged (% of present) |
|---|---|---|---|---|---|---|---|---|---|---|
| 2017 | 5.6 | 27.5 | 6.4 | 16.3 | 3.5 | 0.3 | 40.4 | 66.5 | 3.4 | 30.1 |
| 2018 | 6.3 | 26.1 | 7.6 | 18.9 | 3.2 | 0.2 | 37.7 | 68.1 | 2.6 | 29.3 |
| 2019 | 6.7 | 35.1 | 5.5 | 13.5 | 3.1 | 0.2 | 36.0 | 69.0 | 2.2 | 28.8 |
| 2020 | 6.5 | 41.9 | 7.0 | 9.7 | 3.1 | 0.2 | 31.5 | 70.4 | 2.1 | 27.5 |
| 2021 | 9.1 | 37.6 | 11.3 | 9.0 | 3.3 | 0.2 | 29.7 | 68.6 | 2.0 | 29.4 |
| 2022 | 9.6 | 33.8 | 11.4 | 8.5 | 3.1 | 0.2 | 33.4 | 66.7 | 1.9 | 31.4 |
| 2023 | 8.2 | 37.3 | 6.8 | 13.0 | 3.3 | 0.2 | 31.2 | 66.3 | 1.8 | 31.9 |
| 2024 | 9.0 | 38.6 | 10.2 | 10.1 | 3.5 | 0.2 | 28.3 | 66.6 | 1.8 | 31.6 |
| 2025 | 9.4 | 38.2 | 13.5 | 7.3 | 3.4 | 0.2 | 28.0 | 65.8 | 1.9 | 32.3 |

- Paddocks split in at least one season: 11.9%; merged into a larger polygon in at least one season: 62.8%.

## Crop sequences, cropping paddocks

Crop group in the next season, % of 2,269,254 consecutive classified pairs (rows: this season).

| index | Canola | Cereal | Legume |
|---|---|---|---|
| Canola | 11.1 | 79.4 | 9.5 |
| Cereal | 18.0 | 62.2 | 19.8 |
| Legume | 16.0 | 65.3 | 18.7 |

Most common 3-season sequences (1,388,648 runs of 3 classified seasons):

| sequence | share (%) |
|---|---|
| Cereal - Cereal - Cereal | 24.4 |
| Cereal - Canola - Cereal | 11.4 |
| Cereal - Legume - Cereal | 9.0 |
| Cereal - Cereal - Legume | 7.7 |
| Cereal - Cereal - Canola | 7.6 |
| Canola - Cereal - Cereal | 7.6 |
| Legume - Cereal - Cereal | 6.1 |
| Canola - Cereal - Canola | 3.7 |

Most common 4-season sequences (911,495 runs of 4 classified seasons):

| sequence | share (%) |
|---|---|
| Cereal - Cereal - Cereal - Cereal | 15.3 |
| Cereal - Cereal - Canola - Cereal | 7.1 |
| Cereal - Canola - Cereal - Cereal | 6.3 |
| Cereal - Cereal - Legume - Cereal | 5.2 |
| Cereal - Legume - Cereal - Cereal | 4.9 |
| Cereal - Cereal - Cereal - Legume | 3.8 |
| Cereal - Cereal - Cereal - Canola | 3.8 |
| Canola - Cereal - Canola - Cereal | 3.5 |

Crop groups grown on paddocks classified in 5 or more seasons (416,159): 1 group 12.7%, 2 groups 49.9%, 3 groups 37.4%.

## Against the consensus layer

- Consensus layer: 504,122 fields (IoU >= 0.5 in at least 5 of 9 seasons, 5-300 ha). Paddock layer: 1,834,808 paddocks, of which 877,804 are classified in 2 or more seasons.
- The paddock layer keeps fields that were split or merged in some seasons, which the IoU rule drops or chains into a neighbour.

## Not yet done

- NoCrop is one label for every paddock below the presence gate. Splitting it into bare fallow and green pasture needs the season's NDVI curve per paddock (one feature pass, see NEXT_STEPS).