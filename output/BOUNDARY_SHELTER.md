# Field boundaries and shelterbelts (consensus layer)

Script `src/paddocks/boundary_shelter.py` (PBS, 4 x 14 cores, about 3.6 SU) and `src/paddocks/boundary_shelter_summary.py`. Tree and shelter layers: TERN deposit Sentinel-2 `shelter_categories` 2017-2025 (shelterbelts2). Tree cover on the boundary uses the 2025 layer.

## Fields

- All fields: 504,122 (26.9 M ha).
- Cropping fields (classified in 2 or more seasons, under 20% tree cover inside): 375,982 (22.5 M ha).

## Untreed boundary length, cropping fields (shared boundaries counted once)

- Total boundary: 1,192,182 km; within 10 m of tree cover: 219,546 km (18%).
- No tree cover within 10 m: 972,636 km
- Untreed runs of 100 m or more: 895,372 km
- No tree cover within 20 m: 779,411 km

Range: 779,411 to 972,636 km. Of the widest definition, 188,810 km is boundary shared with another mapped field (within 30 m), so an internal fence line.

## Belt area on untreed boundaries (length range x width)

- 5 m: 0.39 to 0.49 M ha (1.7% to 2.2% of the field area)
- 10 m: 0.78 to 0.97 M ha (3.5% to 4.3% of the field area)
- 20 m: 1.56 to 1.95 M ha (6.9% to 8.6% of the field area)
- 30 m: 2.34 to 2.92 M ha (10.4% to 12.9% of the field area)

## Shelter now and the upper bound from boundary belts (2025, farmland-weighted)

- Sheltered now: 15.8% of farmland in cropping fields.
- Unsheltered farmland within 100 m of an untreed boundary: 29.5%; within 200 m: 54.1%. No wind direction, so an upper bound.

## Sheltered share of farmland by crop group and season (cropping fields)

![](figures/v3/shelter_by_crop_consensus.png)

| year | Canola | Cereal | Legume | Not classified |
|---|---|---|---|---|
| 2017 | 16.3 | 17.2 | 14.4 | 18 |
| 2018 | 17.3 | 16.1 | 15.7 | 15.5 |
| 2019 | 16.6 | 15.2 | 15.3 | 14.3 |
| 2020 | 15.6 | 14.4 | 13.3 | 16.5 |
| 2021 | 15 | 14.9 | 13.7 | 16.3 |
| 2022 | 15.3 | 15.9 | 14.9 | 18.8 |
| 2023 | 15.7 | 16.7 | 15 | 17.6 |
| 2024 | 16.5 | 16 | 15.6 | 16.7 |
| 2025 | 16.8 | 15.9 | 14.9 | 15.9 |

## Crop mix by shelter class, 2024 (share of field area)

![](figures/v3/crop_mix_by_shelter_consensus.png)

| shelt_2024 | Canola | Cereal | Legume | field area (M ha) |
|---|---|---|---|---|
| <10% | 15.2 | 65.8 | 19 | 6.71 |
| 10-30% | 16.5 | 66.7 | 16.8 | 7.17 |
| 30-60% | 16.9 | 65.4 | 17.7 | 1.98 |
| >60% | 15.6 | 66 | 18.4 | 0.35 |

## By state, cropping fields

![](figures/v3/boundary_opportunity_consensus.png)

| state | fields | area_Mha | U_r1_km | U_r2_km | U_run100_km | U_internal_km | sheltered_2025 | newshelt_200m |
|---|---|---|---|---|---|---|---|---|
| New South Wales | 138,988 | 7.51 | 350,768 | 286,628 | 324,155 | 70,125 | 15.4 | 56.5 |
| Western Australia | 86,704 | 6.3 | 261,835 | 205,886 | 241,115 | 40,327 | 16.9 | 51 |
| Victoria | 73,563 | 4.18 | 163,341 | 129,679 | 148,549 | 38,387 | 16.1 | 52.5 |
| South Australia | 45,903 | 2.77 | 114,866 | 93,861 | 106,948 | 24,686 | 13.9 | 56 |
| Queensland | 27,445 | 1.71 | 76,290 | 58,757 | 69,530 | 14,157 | 16.2 | 54.8 |
| Tasmania | 3,373 | 0.08 | 5,525 | 4,590 | 5,065 | 1,126 | 18.3 | 66.4 |
| Australian Capital Territory | 6 | 0 | 11 | 9 | 10 | 1 | 13 | 58 |

## Caveats

- Tree cover is the 2025 TERN Sentinel-2 layer at 10 m, so narrow or sparse rows can be missed.
- The consensus outline is one season's segmentation, so some outer boundaries follow roads or creeks that already carry trees just outside 20 m.
- Strip area is length x width. It ignores corners, gateways and laneways, and planting on a shared boundary takes land from both fields.