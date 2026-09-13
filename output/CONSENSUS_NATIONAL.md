# National consensus field layer, 2017-2025

Written by `src/paddocks/national_consensus.py` from the nine released 9 km maps. Aggregate only.

- Polygons considered (5-300 ha, all seasons): 6,242,287
- Edges at IoU >= 0.5: 12,313,725
- **Consensus fields (found in >= 5 of 9 seasons): 504,122**
- Total consensus area: 26.88 M ha
- Seasons found per field: median 7, mean 7.10
- Seasons classified per field: median 5
- Fields holding two members from one season (IoU chaining): 10,305 (2.0 %)
- Median IoU between a field's polygons in consecutive seasons: 0.932 (n = 2,510,312 season pairs)

## Classified consensus fields per season

| season | canola | cereal | legume | classified | share of consensus fields classified (%) |
|---|---:|---:|---:|---:|---:|
| 2017 | 29,631 | 136,236 | 32,417 | 198,284 | 39.3 |
| 2018 | 31,144 | 132,279 | 36,616 | 200,039 | 39.7 |
| 2019 | 32,478 | 178,049 | 27,023 | 237,550 | 47.1 |
| 2020 | 33,903 | 214,523 | 36,677 | 285,103 | 56.6 |
| 2021 | 45,968 | 191,851 | 56,203 | 294,022 | 58.3 |
| 2022 | 49,013 | 173,011 | 55,529 | 277,553 | 55.1 |
| 2023 | 41,132 | 183,414 | 34,223 | 258,769 | 51.3 |
| 2024 | 44,693 | 189,488 | 48,801 | 282,982 | 56.1 |
| 2025 | 45,307 | 186,418 | 63,310 | 295,035 | 58.5 |
| mean | 39,252 | 176,141 | 43,422 | 258,815 | |

## Crop sequences on fields classified in consecutive seasons

- Season pairs: 1,448,724; class changed in 54.2 %
- After canola: cereal 81.0 %, canola 10.2 %, legume 8.7 % (n = 242,435)

| from \ to | Canola | Cereal | Legume |
|---|---:|---:|---:|
| Canola | 10.2 | 81.0 | 8.7 |
| Cereal | 18.6 | 61.6 | 19.9 |
| Legume | 15.9 | 66.2 | 18.0 |

Canola is normally a break crop between cereals, so repeated canola is more likely classification error than agronomy.

