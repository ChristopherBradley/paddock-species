# National 9 km maps 2017-2025: aggregate summary

Written by `src/paddocks/multiyear_summary.py`. Aggregate only. Classified = `pred` set and `abstain_reason` empty or `no_crop_shape`.

## Per season

| season | polygons | classified | classified % | companion (good) | classified area (M ha) | canola / cereal / legume area share (%) | final gpkg (GB) |
|---|---:|---:|---:|---:|---:|---|---:|
| 2017 | 1,257,653 | 314,858 | 25.0 | 216,905 | 12.95 | 15.0 / 66.7 / 18.3 | 3.55 |
| 2018 | 1,053,010 | 306,143 | 29.1 | 243,711 | 12.72 | 16.0 / 65.2 / 18.8 | 3.12 |
| 2019 | 1,025,733 | 362,732 | 35.4 | 295,744 | 15.10 | 14.1 / 74.2 / 11.7 | 3.08 |
| 2020 | 999,096 | 429,579 | 43.0 | 300,563 | 18.96 | 11.8 / 74.9 / 13.4 | 3.11 |
| 2021 | 1,009,494 | 439,072 | 43.5 | 304,170 | 19.82 | 15.4 / 65.5 / 19.1 | 3.16 |
| 2022 | 944,916 | 412,388 | 43.6 | 259,443 | 19.21 | 17.4 / 62.1 / 20.4 | 2.95 |
| 2023 | 996,244 | 380,905 | 38.2 | 273,124 | 17.10 | 16.9 / 69.3 / 13.8 | 3.14 |
| 2024 | 1,010,627 | 429,951 | 42.5 | 344,416 | 19.58 | 15.4 / 66.6 / 17.9 | 3.17 |
| 2025 | 996,839 | 457,110 | 45.9 | 358,688 | 20.86 | 15.0 / 62.8 / 22.2 | 3.20 |

## Abstain reasons and polygon size

| season | area_below_min | no_crop_signal | too_few_observations | unsegmented_blob | median polygon area (ha) | median clear observations |
|---|---:|---:|---:|---:|---:|---:|
| 2017 | 499,886 | 373,085 | 63,695 | 6,129 | 7.3 | 20 |
| 2018 | 356,737 | 339,287 | 43,911 | 6,932 | 9.6 | 40 |
| 2019 | 329,276 | 285,457 | 41,081 | 7,187 | 10.5 | 42 |
| 2020 | 294,870 | 231,154 | 35,655 | 7,838 | 12.1 | 39 |
| 2021 | 304,839 | 219,769 | 37,239 | 8,575 | 11.7 | 37 |
| 2022 | 292,584 | 196,227 | 35,388 | 8,329 | 11.5 | 35 |
| 2023 | 308,586 | 258,993 | 39,103 | 8,657 | 11.4 | 41 |
| 2024 | 305,943 | 227,263 | 38,177 | 9,293 | 11.6 | 38 |
| 2025 | 286,922 | 205,396 | 37,642 | 9,769 | 12.5 | 48 |

## Polygons per tile relative to the other eight seasons

Ratio = a tile's polygon count that season / its median count over the other eight seasons.

| season | median ratio | tiles with ratio > 1.25 (%) | tiles with ratio < 0.8 (%) |
|---|---:|---:|---:|
| 2017 | 1.24 | 49.0 | 7.9 |
| 2018 | 1.03 | 24.1 | 14.7 |
| 2019 | 1.00 | 18.5 | 18.8 |
| 2020 | 0.98 | 12.0 | 23.9 |
| 2021 | 0.98 | 12.8 | 20.0 |
| 2022 | 0.93 | 10.4 | 29.8 |
| 2023 | 0.98 | 15.0 | 20.4 |
| 2024 | 0.99 | 14.3 | 20.0 |
| 2025 | 0.98 | 12.0 | 23.4 |

## Classified area against ABARES, by state

ABARES rows not flagged as forecast; statuses present: ['f', 'final', 's'].

| season | state-groups | canola median abs error (%) | cereal (%) | legume (%) | national map/ABARES area ratio (all groups) |
|---|---:|---:|---:|---:|---:|
| 2017 | 18 | 43.5 | 32.7 | 42.7 | 0.62 |
| 2018 | 18 | 69.5 | 45.8 | 49.6 | 0.68 |
| 2019 | 18 | 101.4 | 22.0 | 12.1 | 0.80 |
| 2020 | 18 | 40.9 | 39.1 | 35.3 | 0.82 |
| 2021 | 17 | 31.9 | 28.3 | 63.8 | 0.85 |
| 2022 | 17 | 35.9 | 26.7 | 62.7 | 0.82 |
| 2023 | 18 | 50.6 | 20.4 | 37.3 | 0.76 |
| 2024 | 17 | 17.8 | 28.9 | 15.6 | 0.80 |
| 2025 | 17 | 37.4 | 18.1 | 41.4 | 0.85 |

Area-weighted error (sum of |map - ABARES| over states / sum of ABARES) and national map/ABARES ratio per group:

| season | canola weighted error (%) | cereal (%) | legume (%) | canola ratio | cereal ratio | legume ratio |
|---|---:|---:|---:|---:|---:|---:|
| 2017 | 39.5 | 42.7 | 29.7 | 0.61 | 0.57 | 0.87 |
| 2018 | 21.1 | 44.3 | 42.9 | 0.96 | 0.56 | 1.31 |
| 2019 | 39.5 | 27.3 | 14.9 | 1.05 | 0.75 | 0.95 |
| 2020 | 23.1 | 24.7 | 28.3 | 0.85 | 0.78 | 1.12 |
| 2021 | 21.4 | 27.7 | 92.6 | 0.94 | 0.73 | 1.74 |
| 2022 | 26.0 | 30.7 | 91.7 | 0.86 | 0.69 | 1.81 |
| 2023 | 31.3 | 28.8 | 27.0 | 0.82 | 0.71 | 1.05 |
| 2024 | 14.8 | 29.3 | 29.0 | 0.88 | 0.74 | 1.09 |
| 2025 | 22.3 | 28.2 | 43.8 | 0.85 | 0.76 | 1.31 |

Canola over all state-seasons: median absolute error 41.6 % over 54 state-seasons (states with ABARES canola area > 0).

## Mapped classified area by state and season (ha)

| season | state | canola | cereal | legume |
|---|---|---:|---:|---:|
| 2017 | Australian Capital Territory | 0 | 118 | 0 |
| 2017 | New South Wales | 672,492 | 2,954,295 | 420,508 |
| 2017 | Queensland | 9,372 | 725,548 | 223,273 |
| 2017 | South Australia | 211,157 | 1,199,447 | 480,656 |
| 2017 | Tasmania | 6,031 | 6,396 | 10,978 |
| 2017 | Victoria | 374,135 | 1,864,162 | 544,720 |
| 2017 | Western Australia | 671,972 | 1,895,025 | 684,035 |
| 2018 | Australian Capital Territory | 0 | 124 | 0 |
| 2018 | New South Wales | 249,839 | 1,533,284 | 238,365 |
| 2018 | Queensland | 2,512 | 295,785 | 64,574 |
| 2018 | South Australia | 338,914 | 1,247,787 | 621,383 |
| 2018 | Tasmania | 4,944 | 17,171 | 15,592 |
| 2018 | Victoria | 418,843 | 1,971,475 | 615,459 |
| 2018 | Western Australia | 1,016,142 | 3,231,160 | 835,306 |
| 2019 | Australian Capital Territory | 31 | 332 | 0 |
| 2019 | New South Wales | 347,316 | 3,133,030 | 162,550 |
| 2019 | Northern Territory | 0 | 45 | 0 |
| 2019 | Queensland | 2,319 | 505,866 | 49,516 |
| 2019 | South Australia | 393,838 | 1,660,863 | 377,425 |
| 2019 | Tasmania | 8,602 | 24,030 | 20,816 |
| 2019 | Victoria | 585,961 | 2,596,576 | 543,231 |
| 2019 | Western Australia | 795,938 | 3,279,941 | 607,618 |
| 2020 | Australian Capital Territory | 0 | 124 | 27 |
| 2020 | New South Wales | 511,597 | 5,581,122 | 586,677 |
| 2020 | Queensland | 3,827 | 695,387 | 87,544 |
| 2020 | South Australia | 307,825 | 1,852,974 | 431,124 |
| 2020 | Tasmania | 5,513 | 23,726 | 7,718 |
| 2020 | Victoria | 458,948 | 2,511,675 | 706,952 |
| 2020 | Western Australia | 944,740 | 3,527,813 | 712,493 |
| 2021 | Australian Capital Territory | 0 | 38 | 44 |
| 2021 | New South Wales | 868,395 | 4,361,493 | 1,252,663 |
| 2021 | Queensland | 11,975 | 1,159,570 | 128,234 |
| 2021 | South Australia | 456,178 | 1,517,082 | 630,245 |
| 2021 | Tasmania | 5,216 | 31,464 | 21,158 |
| 2021 | Victoria | 477,501 | 1,939,172 | 1,088,829 |
| 2021 | Western Australia | 1,226,970 | 3,968,645 | 671,731 |
| 2022 | Australian Capital Territory | 0 | 27 | 68 |
| 2022 | New South Wales | 958,452 | 3,447,749 | 917,540 |
| 2022 | Queensland | 16,090 | 1,041,766 | 105,380 |
| 2022 | South Australia | 390,202 | 1,631,971 | 823,570 |
| 2022 | Tasmania | 7,570 | 18,104 | 31,002 |
| 2022 | Victoria | 657,592 | 2,217,675 | 911,150 |
| 2022 | Western Australia | 1,317,427 | 3,581,357 | 1,136,476 |
| 2023 | Australian Capital Territory | 0 | 30 | 0 |
| 2023 | New South Wales | 907,947 | 3,821,151 | 394,764 |
| 2023 | Northern Territory | 0 | 12 | 12 |
| 2023 | Queensland | 18,872 | 685,256 | 103,422 |
| 2023 | South Australia | 434,047 | 1,882,352 | 509,755 |
| 2023 | Tasmania | 4,734 | 23,312 | 16,186 |
| 2023 | Victoria | 551,026 | 2,283,190 | 729,525 |
| 2023 | Western Australia | 968,706 | 3,161,784 | 607,361 |
| 2024 | Australian Capital Territory | 0 | 43 | 0 |
| 2024 | New South Wales | 1,017,074 | 5,166,439 | 979,739 |
| 2024 | Northern Territory | 0 | 23 | 6 |
| 2024 | Queensland | 18,472 | 1,077,501 | 236,974 |
| 2024 | South Australia | 262,798 | 1,199,687 | 572,072 |
| 2024 | Tasmania | 9,580 | 25,546 | 24,298 |
| 2024 | Victoria | 508,214 | 2,050,277 | 831,623 |
| 2024 | Western Australia | 1,205,055 | 3,525,027 | 864,729 |
| 2025 | Australian Capital Territory | 0 | 55 | 133 |
| 2025 | New South Wales | 867,172 | 4,828,504 | 1,304,668 |
| 2025 | Northern Territory | 0 | 96 | 0 |
| 2025 | Queensland | 22,611 | 1,200,754 | 307,172 |
| 2025 | South Australia | 362,814 | 1,165,072 | 910,045 |
| 2025 | Tasmania | 8,112 | 30,630 | 36,483 |
| 2025 | Victoria | 505,399 | 2,088,900 | 1,330,508 |
| 2025 | Western Australia | 1,372,357 | 3,779,440 | 734,184 |
