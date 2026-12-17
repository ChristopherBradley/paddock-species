# Field boundaries and shelterbelts (paddocks layer)

Script `src/paddocks/boundary_shelter.py` (PBS, 4 x 14 cores, about 3.6 SU) and `src/paddocks/boundary_shelter_summary.py`. Tree and shelter layers: TERN deposit Sentinel-2 `shelter_categories` 2017-2025 (shelterbelts2). Tree cover on the boundary uses the 2025 layer.

## Fields

- All fields: 1,834,808 (48.1 M ha).
- Cropping fields (classified in 2 or more seasons, under 20% tree cover inside): 802,511 (29.5 M ha).

## Untreed boundary length, cropping fields (shared boundaries counted once)

- Total boundary: 1,737,937 km; within 10 m of tree cover: 318,649 km (18%).
- No tree cover within 10 m: 1,419,288 km
- Untreed runs of 100 m or more: 1,291,271 km
- No tree cover within 20 m: 1,134,081 km

Range: 1,134,081 to 1,419,288 km. Of the widest definition, 438,459 km is boundary shared with another mapped field (within 30 m), so an internal fence line.

## Belt area on untreed boundaries (length range x width)

- 5 m: 0.57 to 0.71 M ha (1.9% to 2.4% of the field area)
- 10 m: 1.13 to 1.42 M ha (3.8% to 4.8% of the field area)
- 20 m: 2.27 to 2.84 M ha (7.7% to 9.6% of the field area)
- 30 m: 3.40 to 4.26 M ha (11.5% to 14.4% of the field area)

## Shelter now and the upper bound from boundary belts (2025, farmland-weighted)

- Sheltered now: 16.5% of farmland in cropping fields.
- Unsheltered farmland within 100 m of an untreed boundary: 33.7%; within 200 m: 58.5%. No wind direction, so an upper bound.

## Sheltered share of farmland by crop group and season (cropping fields)

![](figures/v3/shelter_by_crop_paddocks.png)

| year | Canola | Cereal | Legume | Not classified |
|---|---|---|---|---|
| 2017 | 16.3 | 17.4 | 14.5 | 19.5 |
| 2018 | 17.5 | 16.5 | 16 | 16.9 |
| 2019 | 17.1 | 15.6 | 15.7 | 15.8 |
| 2020 | 15.8 | 14.5 | 13.4 | 17.8 |
| 2021 | 15.2 | 15.2 | 13.9 | 17.7 |
| 2022 | 15.4 | 16 | 15 | 19.9 |
| 2023 | 15.7 | 17.1 | 15.3 | 19 |
| 2024 | 16.7 | 16.3 | 15.9 | 18.1 |
| 2025 | 17 | 16.1 | 15.1 | 17.6 |

## Crop mix by shelter class, 2024 (share of field area)

![](figures/v3/crop_mix_by_shelter_paddocks.png)

| shelt_2024 | Canola | Cereal | Legume | field area (M ha) |
|---|---|---|---|---|
| <10% | 15 | 65.9 | 19.1 | 8.09 |
| 10-30% | 16.4 | 66.8 | 16.8 | 7.7 |
| 30-60% | 16.5 | 65.5 | 18 | 2.41 |
| >60% | 15.1 | 66.6 | 18.3 | 0.49 |

## By state, cropping fields

![](figures/v3/boundary_opportunity_paddocks.png)

| state | fields | area_Mha | U_r1_km | U_r2_km | U_run100_km | U_internal_km | sheltered_2025 | newshelt_200m |
|---|---|---|---|---|---|---|---|---|
| New South Wales | 277,165 | 9.51 | 484,904 | 393,324 | 442,211 | 151,320 | 15.9 | 60 |
| Western Australia | 190,069 | 8.56 | 395,100 | 310,396 | 360,269 | 104,905 | 17.5 | 56 |
| Victoria | 166,826 | 5.36 | 247,501 | 195,294 | 221,824 | 84,819 | 17.6 | 57.2 |
| South Australia | 111,913 | 4.01 | 190,468 | 156,918 | 176,232 | 65,549 | 14.6 | 61.7 |
| Queensland | 49,461 | 1.98 | 93,773 | 71,816 | 83,889 | 28,914 | 16.3 | 58 |
| Tasmania | 7,040 | 0.1 | 7,502 | 6,299 | 6,810 | 2,942 | 18.6 | 70.6 |
| Australian Capital Territory | 37 | 0 | 40 | 34 | 36 | 10 | 20.2 | 71.3 |

## Caveats

- Tree cover is the 2025 TERN Sentinel-2 layer at 10 m, so narrow or sparse rows can be missed.
- The consensus outline is one season's segmentation, so some outer boundaries follow roads or creeks that already carry trees just outside 20 m.
- Strip area is length x width. It ignores corners, gateways and laneways, and planting on a shared boundary takes land from both fields.