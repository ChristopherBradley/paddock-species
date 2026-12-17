# Field boundaries against farmer-drawn AgriWebb paddocks (v3)

Script `src/paddocks/boundary_eval_v3.py`. Reference: AgriWebb paddock outlines drawn by farmers, 5,219 paddocks in 251 cells of 6 km inside the mapped tiles. Each layer is scored on the same paddocks, one season at a time, so FTW 2024 and FTW 2025 are never mixed. Aggregate-only; per-paddock rows are in the SENSITIVE detail file.

Columns: median_iou is the median over reference paddocks of the best IoU with any polygon of the layer. matched is the share with best IoU of 0.5 or more. over_seg is the share covered by two or more polygons that each hold at least 10% of the paddock. merged is the share whose main polygon is over 1.5 times the paddock area. cover is the median share of the paddock covered by the layer. bP, bR and bF are boundary precision, recall and F-score at 20 m, pooled over the paddocks in the row: recall is the share of the paddocks' boundary within 20 m of a layer boundary, precision the share of the layer's boundary inside those paddocks (buffered 20 m) that lies within 20 m of a reference boundary.

## Cropping paddocks of 5-300 ha (AgriWebb sowing or harvest record, n = 141)

![](figures/v3/boundary_eval_agriwebb.png)

| layer | paddocks | median_iou | matched | over_seg | merged | cover | bP | bR | bF |
|---|---|---|---|---|---|---|---|---|---|
| SAM 2024 | 141 | 0.39 | 41.8 | 5.0 | 13.5 | 74.5 | 64.5 | 44.3 | 52.5 |
| SAM 2025 | 141 | 0.19 | 36.2 | 6.4 | 9.2 | 22.0 | 62.6 | 37.4 | 46.8 |
| Consensus | 141 | 0.00 | 29.1 | 7.1 | 12.8 | 0.0 | 72.5 | 34.0 | 46.3 |
| Paddock layer | 141 | 0.67 | 59.6 | 14.2 | 8.5 | 85.1 | 71.3 | 59.7 | 65.0 |

## Reference paddocks of 5-300 ha (n = 3,044)

| layer | paddocks | median_iou | matched | over_seg | merged | cover | bP | bR | bF |
|---|---|---|---|---|---|---|---|---|---|
| SAM 2024 | 3,044 | 0.00 | 16.8 | 2.5 | 12.9 | 0.0 | 64.0 | 20.1 | 30.6 |
| SAM 2025 | 3,044 | 0.00 | 14.2 | 2.3 | 12.7 | 0.0 | 63.0 | 18.1 | 28.1 |
| Consensus | 3,044 | 0.00 | 9.9 | 2.5 | 10.5 | 0.0 | 69.3 | 13.0 | 21.9 |
| Paddock layer | 3,044 | 0.08 | 27.0 | 8.0 | 15.4 | 25.1 | 66.3 | 30.3 | 41.6 |

## All reference paddocks, any size

| layer | paddocks | median_iou | matched | over_seg | merged | cover | bP | bR | bF |
|---|---|---|---|---|---|---|---|---|---|
| SAM 2024 | 5,219 | 0.00 | 10.3 | 1.7 | 13.4 | 0.0 | 63.9 | 18.8 | 29.1 |
| SAM 2025 | 5,219 | 0.00 | 9.0 | 1.6 | 14.1 | 0.0 | 63.8 | 17.4 | 27.4 |
| Consensus | 5,219 | 0.00 | 5.8 | 2.1 | 9.9 | 0.0 | 71.0 | 11.9 | 20.3 |
| Paddock layer | 5,219 | 0.00 | 17.2 | 5.8 | 18.9 | 3.2 | 66.8 | 28.7 | 40.2 |

## Notes

- AgriWebb farms are mostly grazing enterprises; the median AgriWebb paddock is about 9 ha, below the 5 ha minimum of the maps for a quarter of paddocks.
- AgriWebb outlines are current (2025-26) farm maps, so the 2025 layers are the closest match in time.
- Boundary samples every 10 m; a sample counts as a hit when the other set has a sample within 20 m.