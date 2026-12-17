# Figure captions, Scientific Data draft

Numbered as in `output/manuscript_scidata/MANUSCRIPT_DRAFT.md`. Every number is printed by the
figure's script from its source file (`FIGURE_MANIFEST.md`). All maps are in EPSG:3577
(GDA94 / Australian Albers).

**Figure 1.** Pipeline overview and an example of the released map. (a) Stages of the pipeline,
in the order described in Methods. (b) One 9 km tile of the 2024 map in the Riverina, New South
Wales (147.15°E, 34.77°S). The tile holds 161 field polygons clipped to its extent: 102 cereal,
22 canola, 18 legume and 19 not classified.

**Figure 2.** Study area. Grey cells are the 15,968 tiles of 9 km mapped in every season from
2017 to 2025. Orange outlines are the 151 SA2s at least 50% covered by the tiles, which were used
for the comparison with ABS sown area.

**Figure 3.** The 2024 national map of 1,010,627 field polygons on a 3 km grid. Each cell shows
the most common class among its classified polygons. Grey cells hold polygons of which none were
classified. Individual fields are smaller than one printed cell at this scale.

**Figure 3b.** The 2024 national map on a 3 km grid, cropped to the cropping belt, with each cell
showing the most common class among its classified polygons and no minority override (Fig. 3
colours a cell canola or legume once they reach 25% of its polygons). Grey cells hold polygons of
which none were classified. The inset shows the individual field polygons of the Yorke Peninsula
(136.9-138.6°E, 33.5-35.4°S), where legume is 35.0% of the 7,652 classified polygons against 17.7%
of the 429,951 nationally. The 2025 variant (`Fig03b_national_map_majority_2025`) shows the same
for the 2025 map of 996,839 polygons: legume is 43.5% of the inset's 9,185 classified polygons and
21.7% of the 457,110 nationally.

**Figure 4.** Confusion matrices of the classifier on the 543 fixed test trials sown in 2023 and
2024. (a) Temporal transfer, trained on trials sown in 2022 or earlier, macro F1 0.890. (b)
Spatial transfer, five-fold GroupKFold grouped by trial site, macro F1 0.892. Each cell gives
the number of trials and the percentage of that row's crop group.

**Figure 5.** The 2024 map against ABS sown area in the 151 SA2s at least 50% covered by the
tiles. (a) Mapped canola share of classified area against the ABS canola share of crop area
(r = 0.76). (b) Share of the covered land the map classifies as crop against the share ABS
records as sown (median ratio 1.10). Dashed lines mark 1:1.

**Figure 6.** The released cereal yield model, on the 51 features of NDVI, NDYI and CFI. (a) R²
before calibration by feature set, for temporal transfer (pale, trained on trials sown in 2022 or
earlier and tested on 2023-2024) and spatial transfer (dark, five-fold GroupKFold grouped by trial
site), 1,119 trials. On the temporal split the year and state baseline reduces to state alone,
because the test seasons are not in the training data. (b) The NVT cereal median multiplied by the
calibration factor of 0.6248, fitted on 2022, against the ABS implied yield. Labels give the
difference from ABS in the two check years.

**Figure 7.** The nine national maps. (a) National area by crop group from 2017 to 2025: mapped
classified area, ABARES sown area and ABS sown area for 2022 to 2024. Mapped area covers the 9 km
tiles only and excludes polygons that abstained. (b) Class in the following season for consensus
fields classified in two consecutive seasons, over 1,448,724 season pairs. Each row sums to 100%.
