# Figure manifest, Scientific Data draft

**Updated 2026-09-14.** Seven figures, numbered as in
`output/manuscript_scidata/MANUSCRIPT_DRAFT.md`, all rebuilt from the final 9 km products. The
August figures (3 km national run, 100 km Riverina block, the 0.821/0.823 classifier and the
presence-gate experiment) were removed and are in git history.

Rebuild any figure on a gadi login node, each in under a minute:

```bash
cd output/figures/scripts
/g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python Fig03_national_map.py
```

`_style.py` holds the shared class colours and save helper. `_abs_report.py` parses the per-SA2
tables of `ABS_COMPARISON_NATIONAL_<year>_9km.md`. Scripts parse report tables rather than
copying numbers in, and assert the counts they expect (543 test trials, 151 SA2s, 1,010,627
polygons), so a changed report fails loudly instead of plotting stale values.

| Fig | File | Source | Checked against the draft |
|---|---|---|---|
| 1 | `Fig01_pipeline_example` | `derived/national2024_9km/national_2024_crops_final.gpkg`, tile `nlum9_2024_r314_c396` | pipeline stages follow Methods |
| 2 | `Fig02_study_area` | `derived/national2024_9km/aois.csv`, `ABS_COMPARISON_NATIONAL_2024_9km.md`, SA2 shapefile | 15,968 tiles, 151 SA2s |
| 3 | `Fig03_national_map` | `derived/national2024_9km/compare/national_2024_centroids.csv` (centroids of the final map) | 1,010,627 polygons, 429,951 classified |
| 4 | `Fig04_confusion_matrices` | `GROUP3_MODEL_shipped_plus_sharma6.md` | Table 2, macro F1 0.890 / 0.892 |
| 5 | `Fig05_abs_validation` | `ABS_COMPARISON_NATIONAL_2024_9km.md` | r 0.76, median area ratio 1.10 |
| 6 | `Fig06_yield` | `YIELD_cereal_pooled.md`, `YIELD_CALIBRATION.md` | Table 7 R², factor 0.6248, 2023 and 2024 checks |
| 7 | `Fig07_multiyear` | `derived/multiyear/national_classified_area.csv` (area_ha sums of the final maps), ABARES `Australia` rows, `ABS_COMPARISON_NATIONAL_2024_9km.md`, `CONSENSUS_NATIONAL.md` | map/ABARES ratio 0.62-0.85, Table 3 ABS and mapped areas, canola then cereal 81.0% |

## Choices a reader of the figure may ask about

- **Fig 1 shows exactly one tile.** Any window wider than the 9 km grid pitch contains tile
  edges, and a few straight cuts along them survive the tile-overlap merge. The draft reports
  that rate rather than the hero panel illustrating it.
- **Fig 3 takes the majority among classified polygons only.** Counting abstained polygons
  greys out most of the belt (96k of 136k cells), because the 306k small `area_below_min`
  polygons outnumber fields by count.
- **Fig 5 prints r and the area ratio but not the canola median absolute error.** The per-SA2
  table is rounded to 0.1%, and the error recomputed from it is 4.4% against the report's 4.3%.
- **Fig 6 shows the 51-feature cereal model only.** That is the model the national maps were
  scored with (`models/cereal_yield.joblib`). No legume yield model was applied, and in every
  season checked (2017, 2024, 2025) no legume or canola polygon carries a yield.
- **No figure plots NVT trial locations or per-trial yields** (GRDC data-use agreement).
