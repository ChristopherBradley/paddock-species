# Fields repeated between seasons, by IoU threshold and number of seasons

Written by `src/paddocks/consensus_grid.py` from the nine released maps (polygons of 5-300 ha). Each cell is the number of fields (connected groups of polygons from different seasons, every link at or above the IoU threshold) found in exactly that many seasons. Aggregate only.

| IoU | 1 seasons | 2 seasons | 3 seasons | 4 seasons | 5 seasons | 6 seasons | 7 seasons | 8 seasons | 9 seasons | found in >= 2 | found in >= 5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 1,224,190 | 241,741 | 152,547 | 117,309 | 100,869 | 92,437 | 91,005 | 97,020 | 122,791 | 1,015,719 | 504,122 |
| 0.6 | 1,395,138 | 276,704 | 169,613 | 126,268 | 104,401 | 92,477 | 86,684 | 87,452 | 99,502 | 1,043,101 | 470,516 |
| 0.7 | 1,584,316 | 302,268 | 178,901 | 129,335 | 103,747 | 89,263 | 81,196 | 78,686 | 83,024 | 1,046,420 | 435,916 |
| 0.8 | 1,851,078 | 316,158 | 179,288 | 126,498 | 99,380 | 83,640 | 74,656 | 70,696 | 69,793 | 1,020,109 | 398,165 |
| 0.9 | 2,578,672 | 300,448 | 157,515 | 108,598 | 83,917 | 69,817 | 61,006 | 55,422 | 49,653 | 886,376 | 319,815 |

GeoPackages (one per threshold, fields found in at least 2 seasons, medoid outline): `/scratch/xe2/cb8590/paddock-species-data/derived/v3/consensus_grid`

