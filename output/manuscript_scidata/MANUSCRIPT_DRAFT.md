# Mapping Canola, Cereal and Legume Fields across Australia at 10 m resolution

Christopher Bradley, John Burley, Yasar Adeel Ansari, Justin Borevitz

* Repo is at: [https://github.com/ChristopherBradley/paddock-species](https://github.com/ChristopherBradley/paddock-species)
* Latest datasets are at: /g/data/xe2/cb8590/paddock-species-national-9km
* The Earth Engine App for 2024 is here. Will update to have all 9 years soon. [https://christopher-bradley-phd.projects.earthengine.app/view/paddock-species](https://christopher-bradley-phd.projects.earthengine.app/view/paddock-species)
* I’m hoping GRDC will actually be fine with us publishing this, since we need to send the draft to them to review first - fingers crossed.

# Abstract

We present a national dataset of canola, cereal and legume fields across Australia at 10 m, annual resolution. Fields were segmented from Sentinel-2 imagery using the Segment Anything Model, and classified into three groups. The classifier was a gradient-boosted model trained on 2,194 National Variety Trial records provided by the Grains and Research Development Corporation. Each polygon has a predicted class and confidence score, plus a yield estimate for cereals. The model was run for every year from 2017 to 2025 so we provide nine annual maps and a consensus layer showing a time-series of crop types for polygons that match between years. This layer has 504,122 fields with an average of 39,252 canola polygons, 176,141 cereal polygons, and 43,422 legume polygons per year. The crop compositions and total areas were compared against the Australian Bureau of Statistics sown-area statistics, and the Australia Bureau of Agricultural and Resource Economics and Sciences state-level sown area. Canola composition agrees with ABS within 7%, and the map calls 1.10-1.21 times the sown area ABS records.  Crop presence also agrees with WorldCereal at 76% of sampled fields for the year 2021. This is the first publicly available continental map of cropping polygons with classifications at 10 m resolution for Australia.

# Background & Summary

Australia’s grains is a major export industry with a gross production of XX tones and value of $26.7 billion in 2024-2025, which includes cereals, oilseeds and pulses (ABARES, 2025). Cereals (wWheat &, barley), canola and legumes are grown across a broad cropping belt that runs from central Queensland through New South Wales, Victoria, and South Australia to Western Australia. Knowing where each crop is grown in each season supports market forecasting, biosecurity planning, input supply, and research to improve production and crop rotations. The Australia Bureau of Statistics (ABS) publishes sown area and production statistics by region and state. Additionally, the Australia Bureau of Agricultural and Resource Economics and Sciences (ABARES) publishes state and national totals. However, no public dataset exists showing field-level cropping data across the whole Australian cropping belt.

Several products map cropland at national or global scale. WorldCereal (Van Tricht et al., 2023) provides global 10 m maps of temporary crops, maize and winter and spring cereals from Sentinel-1 and Sentinel-2. The maps are freely available, but the training data has a large gap over Australia (Boogard et al., 2023). The National Land Use Map (NLUM) from ABARES provides 250 m probability surfaces per commodity for 2020-2021 (ABARES, 2024). Two regional studies have classified crop types in Australia at 10 m. Sharma et al. (2026) mapped six crops in Western Australia from Sentinel-2 time series, and Al-Shammari et al. (2024) separated cereals from canola across the Murray-Darling Basin with Sentinel-1, Sentinel-2 and MODIS. Both report accuracies above 90% within their regions. However, neither paper points to a public release of its classified map, nor change over time, planting and harvest dates nor yield estimates.

We release a dataset that maps every segmented field in the Australian cropping belt for 2017 to 2025 using Sentinel-2 imagery time lapse data. Fields were segmented with the Segment Anything Model (SAM, Kirillov et al., 2023), then classified with a gradient-boosted model trained on GRDC National Variety Trial (NVT) records. Each polygon is assigned to one of three groups: canola, cereals (wheat, barley and oat) or legumes (chickpea, faba bean, field pea, lentil and lupin). Every polygon carries either a predicted class with confidence, or the reason it was not classified. Cereal polygons also carry a yield estimate.

We validated the maps against ABS sown-area statistics and compared them with WorldCereal and NLUM. Canola composition tracks ABS with r = 0.76 across 151 regions, and the map calls 1.10 times as much land crop as the ABS. The excess sits in the cereal and legume classes rather than canola. Technical Validation reports these comparisons in full, and Usage Notes describes the attributes a user can filter on to remove polygons that were unlikely to be cropped in that year.

# Methods

[Figures currently all auto-generated by claude, I might make some cleaner versions with QGIS & draw.io]
![Figure 1](../figures/Fig01_pipeline_example.png)
**Figure 1.** A) pipeline overview b) alongside an example map.

## Study extent and temporal scope

The national maps cover the Australian cropping belt as 15,968 tiles of 9 km (Fig. 2). A tile was kept if it contained at least one 250 m NLUM pixel whose probability of winter cereals, oilseeds or legumes exceeded 25%. The tiles therefore cover 129 M ha region, about five times the 24.6 M ha crop area that ABS records as sown to these crops in 2024. Every season from 2017 to 2025 was processed on this same grid. Results are reported in two units: the number of field polygons and their area in hectares. All geometry is stored in EPSG:3577 (GDA94 / Australian Albers).

[Maybe should mask everything to the GRDC cropping regions (they’re mostly unclassified anyway in figure 3 below)NAH I LIKE THE OUTLIER SCANS, MOSTLY ROGUE WHEAT ATTEMPTS IN WET BASINS OPPORTUNISTICALLY?]
![Figure 2](../figures/Fig02_study_area.png)
Figure 2. Study area. Grey cells are the 15,968 tiles of 9 km mapped in every season from 2017 to 2025. Orange outlines are the 151 SA2s used for the comparison with ABS sown area.

## Data sources

Sentinel-2 surface reflectance was read from Digital Earth Australia's analysis-ready products (`ga_s2am_ard_3`, `ga_s2bm_ard_3` and `ga_s2cm_ard_3`) through the National Computational Infrastructure datacube. Ground truth for the classifier and the yield model came from the GRDC National Variety Trials, obtained on 1 May 2025. The file records 4,479 trials of nine crops sown from 2017 to 2024 with valid coordinates. Each trial coordinate marks a corner of a small block of variety plots inside a commercial field. NVT protocol aims forrequires the surrounding field to be sown to the same crop within about two weeks of the trial (GRDC, XXXX). The field around a trial point is therefore a labelled sample of that crop.

The maps were compared against ABS sown-area statistics by Statistical Area Level 2 (SA2), the smallest region for which ABS publishes sown area, for 2022 to 2024. ABARES state-level sown area was used as an independent second reference series for regional comparison. The NLUM v7 250 m per-commodity probability surfaces for 2020-21 (ABARES, 2024) were used to select the 15,968 tiles of 9km x 9km mentioned above. They were also used as an independent comparison product for the ratio of the different crop groups. WorldCereal 2021 v100 (Van Tricht et al., 2023) was used as a fourth comparison product.

## Segmentation

Field boundaries were delineated with the Segment Anything Model (`vit_h` checkpoint, default parameters, Kirillov et al., 2023). SAM was run through the samgeo wrapper (Wu and Osco, 2023), following the PaddockTS workflow (JOSS paper reference XXX). The input to SAM for each tile was a three-band composite of the seasonal NDWI time series based on the leading Fourier components, as used in PaddockTS. Neighbouring tiles overlap by 350m, so a field near a tile edge is segmented more than once. Duplicate and partly-cut polygons along tile boundaries were merged into a single polygon.

A 3 km tile size was also tested and it (qualitatively) found additional good polygons but also additional bad polygons. It cut significantly more fields at tile edges (57% of classified polygons against 16% at 9 km). The 9 km tile size appeared correct more often on inspection and better matched the independent area totals. Hence the 9km tile size was chosen for the national runs. Future work could look into applying SAMGeo at multiple resolutions or offsets each year and merging the results..

Fields of the World (Kerner et al., 2024) was tested as an alternative boundary source. [Need more details and example comparisons with the fields of the world dataset]

## Feature construction

Each retained polygon was described by 153 field-median spectral features. Nine indices were computed from the Sentinel-2 time series imagery. They are NDVI (Rouse et al., 1974), NDYI (Sulik and Long, 2016), the canola flowering index (CFI, Tian et al., 2022), and six more indices demonstrated by Sharma et al. (2026): NDRE2, VI2, VI3, VDVI, VCI and EVI2. For each date, the spatial median was taken over cloud-masked pixels inside the polygon eroded by 10 m from the field boundary to reduce edge artifacts. A date contributed only if at least half the polygon's pixels were clear. The dates were then grouped into 13 bins of 20 consecutive days for each bin, from day 90 to day 350 of the year, corresponding to the typical winter season in Australia. The median value of the contributing dates was taken within each bin. Four whole-season summaries were added per index: the 10th and 90th percentiles, their difference (the amplitude) and the day of year of the peak. This gives 17 features per index and 153 total features.

## Labelling

Each NVT trial point was matched to the SAM polygon containing it, or to the nearest polygon within 50 m where no polygon contained it. The trial sites were often found by SAMGeo, but because these sites are small  and separated by bare soil, so we used the looked for the field identified by our segmentation approach surrounding each trial site to apply labels from NVT data those polygons instead. A match smaller than 10 ha was therefore replaced by a neighbour at least three times larger within 150 m. 3,439 trials had a matched polygon and a field time series. Trials were then dropped if compactness ratio (perimeter / sqrt(area)) was above 6, area was outside 5-300 ha or tree cover was above 20%. Trials with fewer than 15 clear observations across the calendar year were also dropped. These rules were set from a hand review of 100 sample sites.

A potential issue was that NVT sites often hold trials of several crops side by side in one field. To avoid this, tTrials that shared a polygon with a trial of a different crop group in the same year were removed because the category of such a field is unclear. We reduced the nine crops to the three groups which resolved 540 of the 788 shared-field conflicts. Also, crops within a group are often spectrally similar and hence harder to tell apart. A nine-species classifier on the same trials and features reached a macro F1 of only 0.36, against 0.89 for the three groups. After these filtering steps 2,194 trials remained for training and testing: 585 canola, 1,119 cereal and 490 legume.

## Classification

Crop groups were predicted by a `HistGradientBoostingClassifier` (scikit-learn, Pedregosa et al., 2011) on the 153 features described above. The classifier was trained class-balanced, with geographic location excluded from the features. It uses 400 boosting iterations at a learning rate of 0.06, and every other hyperparameter is at its scikit-learn default. The model was evaluated both spatially and temporally on 543 held-out trials (X%). The temporal split trained on trials sown 2022 or earlier and tested on 2023-2024. The classifier reached a macro F1 of 0.890 on the temporal split and 0.892 on the spatial split. We also trialled random forests, extra trees, logistic regression, fine-tuned Presto embeddings (Tseng et al., 2024) and Sentinel-1 backscatter as additional features. None beat the gradient-boosted model on the spectral indices alone (Technical Validation).

## Yield estimation

Cereal yield (wheat, barley and oat pooled) was estimated by a `HistGradientBoostingRegressor` trained on 1,119 cereal trials. It uses 51 features from the three indices NDVI, NDYI and CFI. This gave a spatial-transfer R² of 0.526. [Should double check and reference this] NVT trial yields exceed commercial field yields, so the model output was calibrated to ABS with a single national multiplicative factor of 0.6248. The factor was fitted on the 2022 ABS implied yield and checked on 2023 and 2024. The calibrated NVT median fell within 18% and 3% of the ABS figure in those years. Both the raw (NVT-equivalent) and the calibrated yield are provided on classified cereal polygons. Polygons merged across a tile boundary carry the yield of the larger polygon. Canola yield is not provided because an optical-only model was no better than a year-and-state mean (spatial-transfer R² 0.271 against 0.290). Adding Sentinel-1 backscatter raised canola R² to 0.371 and also improved the cereal model, but Sentinel-1 was not acquired nationally due to compute constraints. Legume yield was not provided due to the large variation in yields between different species (for example a median of 1.5 t/ha for chickpea against 3.1 t/ha for faba bean).

## Abstention rules

A polygon was classified only if it passed four checks, and otherwise carries the reason it failed. Polygons under 5 ha are marked `area_below_min`. Polygons over 300 ha are marked `unsegmented_blob`, since above that size SAM has usually merged several fields into one shape. Polygons with fewer than 10 clear observations during the X day annual window(?) are marked `too_few_observations`. Polygons whose NDVI amplitude (90th minus 10th percentile of the field-median series) is below 0.35 are marked `no_crop_signal`. The classifier was trained only on trial fields known to be cropped. This presence gate is therefore what separates cropped fields from pasture, forests and other landuse types may also present as segmented polygons that passpasses the size filter. The 0.35 threshold was fitted on the full 3,439 NVT trial fields before filtering, of which 91.6% pass it. Every polygon carries its NDVI amplitude, so a user can apply a different threshold if needed.

## Validation protocol

[I don’t really understand this, need to look in more detail]
Crop composition percentages and total area were compared against ABS sown area for 2024. The comparison used the 151 SA2s where the mapped tiles cover at least 50% of the SA2. A second check compared two ways of computing class shares, to test whether any composition error was an artefact of the decision rule. The first assigns each polygon wholly to its most probable class. The second credits each class with the polygon area multiplied by that class's probability. A sensitivity table reports classified area and composition error at five NDVI amplitude thresholds, to help inform different thresholds that may be useful for different purposes. Confidence intervals on area are not reported, as no probability sample of crop labels exists for Australia at the density needed to follow the method described in Olofsson et al. (2014).

The 2024 map was also compared at the pixel level with WorldCereal 2021 v100 and the NLUM v7 probability surfaces. [Seems like we might as well have just done all 1 million] The comparison used a random sample of 250,000 of the 1,010,627 field centroids, checking against the `temporarycrops` and `wintercereals` layers. NLUM was used to check whether polygons of each class sit on land NLUM rates as probable for that commodity. Finally, the map was scored at the 533 NVT trials from 2023 and 2024.

## Multi-year processing

The pipeline above was applied to every season from 2017 to 2025 on the same 15,968-tile grid. Polygons were matched between seasons where their IoU was at least 0.5. [I think I want to redo this finding any polygon that matches between at least 2 years, and then an attribute with the number of years that matched] A consensus layer was built from fields found in at least five of the nine seasons. The outline was taken from the season in which the field was largest. Each consensus field carries the crop group and confidence of its matched polygon in every season. The same 5-300 ha filter as the annual maps applies. The ABS comparison above was repeated for 2022 and 2023, the other seasons with SA2 sown-area statistics. Mapped state totals were compared with ABARES sown area for all nine seasons, excluding figures still flagged as forecasts. Crop sequences were counted on consensus fields classified in consecutive seasons.

# Data Records

The dataset is released as two products in GeoPackage format (EPSG:3577, GDA94 / Australian Albers), deposited at Zenodo under DOI XXX.

## Product 1: annual national maps, 2017-2025

Nine GeoPackages, one per season, share a single schema. Each row is one segmented field polygon. Fig. 2 shows the tile grid and the SA2s used for validation. Fig. 3 shows the 2024 map at national extent, rasterised to a 3 km majority-class grid. Individual fields are smaller than a printed pixel at that scale. Table 1 gives the totals per season.

**Table 1.** Annual national maps. Classified polygons carry a predicted class and the remainder carry an abstain reason.

| Season | Polygons | Classified polygons | Classified area (M ha) | File size |
| :---- | :---- | :---- | :---- | :---- |
| 2017 | 1,257,653 | 314,858 (25.0%) | 13.0 | 3.6 GB |
| 2018 | 1,053,010 | 306,143 (29.1%) | 12.7 | 3.1 GB |
| 2019 | 1,025,733 | 362,732 (35.4%) | 15.1 | 3.1 GB |
| 2020 | 999,096 | 429,579 (43.0%) | 19.0 | 3.1 GB |
| 2021 | 1,009,494 | 439,072 (43.5%) | 19.8 | 3.2 GB |
| 2022 | 944,916 | 412,388 (43.6%) | 19.2 | 3.0 GB |
| 2023 | 996,244 | 380,905 (38.2%) | 17.1 | 3.1 GB |
| 2024 | 1,010,627 | 429,951 (42.5%) | 19.6 | 3.2 GB |
| 2025 | 996,839 | 457,110 (45.9%) | 20.9 | 3.2 GB |

**Figure 3.** The 2024 national map on a 3 km grid. Each cell shows the most common class among its classified polygons, and grey cells hold no classified field.
![Figure 3](../figures/Fig03_national_map.png)

Each polygon carries the following attributes.

- `pred`: the predicted class (`Canola`, `Cereal` or `Legume`), or null where the polygon was not classified. [It should be fairly cheap to reclassify the abstained ones if we want - the expensive thing was the SAMGeo segmentations]
- `abstain_reason`: why a polygon was not classified, one of `area_below_min`, `no_crop_signal`, `too_few_observations` or `unsegmented_blob` (Methods). In 2024 these hold 305,943, 227,263, 38,177 and 9,293 polygons respectively. A fifth value, `no_crop_shape`, flags a classified polygon whose seasonal NDVI curve lacks a clear green-up and senescence, but was not used for filtering.
- `confidence`: the classifier's probability for the predicted class, and `p_canola`, `p_cereal` and `p_legume`, the probability of each class.
- `ndvi_amp`: the NDVI amplitude used by the presence gate, on every polygon.
- `yield_tha` and `yield_tha_calibrated`: raw (NVT-equivalent) and ABS-calibrated yield in tonnes per hectare, on cereal and legume polygons only.
- `area_ha`, `compactness`, `n_obs`, `clear_frac` and `treed_frac`: the polygon's area, compactness ratio, number of clear Sentinel-2 observations, mean clear fraction and estimated tree cover fraction.
- `year` and `stub`: the season and the tile the polygon came from.
- Provenance of the tile-overlap merge: `boundary_action`, `merge_n`, `class_conflict`, `raster_cut_m` and `overlap_merge_n`. `raster_cut_m` is the length of boundary within 30 m of the tile's raster edge, and `class_conflict` marks a field whose two tile views disagreed on class. Both can be used as quality flags.
- `geometry`: the field polygon.

A companion file for each season holds only the polygons with a class and an empty `abstain_reason`, with QGIS colour styling.

## Product 2: consensus field layer, 2017-2025

One GeoPackage holds one polygon per field that at least five of the nine annual segmentations agreed on, filtered to 5-300 ha. It contains 504,122 fields. Each carries `crop_<year>` and `conf_<year>` for every season from 2017 to 2025. It also records the number of seasons in which the field was found and classified, and the number of distinct crop groups it grew. [Should do some more experimentation on how to choose the ‘consensus’ polygon] The outline is one season's real segmentation rather than an average across seasons, since an averaged boundary matches no year's imagery.

## Model artefacts

The classifier (`group3_map_sharma6.joblib`) and the cereal and legume yield models (`cereal_yield.joblib` and `legume_yield.joblib`) are released with the data (Code Availability). A user can re-derive any prediction from the 153-feature field-median input described in Methods.

# Technical Validation

## Classifier accuracy

The classifier reaches a macro F1 of 0.890 under temporal transfer and 0.892 under spatial transfer (Table 2, Fig. 4). Both are scored on the fixed test set of 543 trials. Canola is detected at 89.0% recall at a 5% false-positive rate (average precision 0.935, ROC AUC 0.962). Legume is the weakest class in both splits, with precision 0.77 and 0.79. The main confusion is canola predicted as legume (19 of 155 true canola fields under temporal transfer, 16 under spatial transfer). The next is cereal predicted as legume (10 and 8 of 279). A five-species classifier trained on the 490 legume trials alone reached a macro F1 of 0.36 temporal and 0.34 spatial, against 0.20 for chance. The map therefore does not resolve legumes to species.

**Table 2.** Classifier accuracy by class and split, 543 fixed test trials sown in 2023-2024.

| Split (macro F1) | Class | Precision | Recall | F1 | n |
| :---- | :---- | :---- | :---- | :---- | :---- |
| Temporal (0.890) | Canola | 0.93 | 0.85 | 0.89 | 155 |
|  | Cereal | 0.96 | 0.95 | 0.96 | 279 |
|  | Legume | 0.77 | 0.89 | 0.83 | 109 |
| Spatial (0.892) | Canola | 0.91 | 0.88 | 0.89 | 155 |
|  | Cereal | 0.97 | 0.96 | 0.96 | 279 |
|  | Legume | 0.79 | 0.85 | 0.82 | 109 |

![Figure 4](../figures/Fig04_confusion_matrices.png)
**Figure 4.** Confusion matrices on the 543 fixed test trials. (a) Temporal transfer, macro F1 0.890. (b) Spatial transfer, macro F1 0.892.

[idk if it’s actually worth mentioning these other experiments or not]
The alternatives listed in Methods were scored on the same test set. On the nine indices, random forests reached a macro F1 of 0.857 temporal and 0.852 spatial. Extra trees reached 0.852 and 0.850. The gradient-boosted model reached 0.890 and 0.892 on the same rows. With only the three indices NDVI, NDYI and CFI, random forests (0.830, 0.820) and extra trees (0.823, 0.819) matched the gradient-boosted model (0.821, 0.823). Logistic regression on those three indices fell short (0.745, 0.768). Fine-tuned Presto embeddings scored 0.775 alone and 0.824 combined with the three indices. Adding Sentinel-1 backscatter to the final classifier lowered macro F1 by 0.023 (temporal) and 0.018 (spatial), concentrated in the legume class.

## Map accuracy at trial sites

[idk how much I trust the training dataset, so not sure how much of this will be model error vs mislabelled training sites]
The released pipeline was scored at the 533 test trials from 2023 and 2024. The classifier that was only trained on trials in 2022 or earlier was used for these evaluations. 122 sites had no segmented polygon and 62 fell in a polygon that abstained. On the 349 scored sites the map reached a macro F1 of 0.898 (canola 0.893, cereal 0.952, legume 0.848). The polygon containing a site was within a factor of two of the trial field's recorded area at 91% of sites.

## Composition and area against ABS

Neither ABS nor ABARES is ground truth. The two agencies' national sown-area figures differ by a median of 6.8% across the three seasons and three crop groups in Table 3.

**Table 3.** National sown area from the two official series.

| Year | Class | ABS area (ha) | ABARES area (ha) | Predicted area (ha) |
| :---- | :---- | :---- | :---- | :---- |
| 2022 | Canola | 4,356,211 | 3,900,000 | 3,347,333 |
| 2022 | Cereal | 16,732,981 | 17,229,002 | 11,938,649 |
| 2022 | Legume | 1,849,231 | 2,154,200 | 3,925,186 |
| 2023 | Canola | 3,714,767 | 3,507,000 | 2,885,332 |
| 2023 | Cereal | 14,508,085 | 16,633,296 | 11,857,087 |
| 2023 | Legume | 1,697,392 | 2,250,103 | 2,361,025 |
| 2024 | Canola | 3,671,196 | 3,438,500 | 3,021,193  |
| 2024 | Cereal | 17,627,545 | 17,733,000 | 13,044,543 |
| 2024 | Legume | 3,340,448 | 3,183,800 | 3,509,441 |

[I think might be better to have 3 of these, one per crop group]
![Figure 5](../figures/Fig05_abs_validation.png)
**Figure 5.** The 2024 map against ABS in 151 SA2 regions. (a) Canola share of classified area (r = 0.76). (b) Crop share of covered land (median ratio 1.10).

Across the 151 well-covered SA2s, the mapped canola share of crop area tracks the ABS share (Fig. 5). The correlation is r = 0.76 and the median absolute error in canola share is 4.3%. The mapped area of all three classes combined, however, is larger than the sown area ABS records with a median ratio of 1.10. Table 4 divides this over-call by class. Cereal and legumes have a larger area in our dataset compared to the ABS, and slightly less canola.

**Table 4.** Composition against ABS, 151 SA2s, 2024. Shares are medians over SA2s.

| Class | ABS share | Diluted share | Mapped share | Absorbed (%) |
| :---- | :---- | :---- | :---- | :---- |
| Canola | 19.2% | 17.4% | 13.7% | -3.7 |
| Cereal | 67.3% | 61.2% | 65.8% | +4.7 |
| Legume | 8.9% | 8.1% | 16.1% | +8.0 |

Table 5 re-scores the same polygons at five presence-gate thresholds. Raising the threshold to 0.50 removes 26% of classified area. It changes the canola share error by only 0.5% and the legume share error by 1.1%. Composition is therefore insensitive to the threshold while area is not.

**Table 5.** Sensitivity of the 2024 map to the NDVI amplitude threshold. Share errors are medians over the 151 SA2s.

| Threshold | Classified area (ha) | Canola share error (%) | Legume share error (%) |
| :---- | :---- | :---- | :---- |
| 0.25 | 19,575,177 | 5.7 | 9.1 |
| 0.30 | 19,575,177 | 5.7 | 9.1 |
| 0.35 (released) | 19,575,177 | 5.7 | 9.1 |
| 0.40 | 18,036,667 | 5.7 | 8.8 |
| 0.45 | 16,341,696 | 5.3 | 8.6 |
| 0.50 | 14,462,331 | 5.2 | 8.0 |

## Comparison with WorldCereal and NLUM

We compared WorldCereal 2021 with our 2021 crop predictions layer. Against WorldCereal's `temporarycrops` layer, the 2021 map agrees at 81.6% of 250,000 sampled centroids. 86.2% of abstained centroids are also no-crop in WorldCereal, and 75.5% of classified centroids are crop. Of the 71,527 centroids the 2021 map calls cereal, 62.5% are `wintercereals` in WorldCereal. WorldCereal is an independent product rather than ground truth, so this does not establish which product is right where they differ.

[idk if it’s really worth comparing against NLUM since it’s very low res at 250m, and we used it as a mask in the first place (although a mask for everything, not individual crops)]
Against NLUM, the median oilseed probability at canola centroids is 8.5 times the median at abstained centroids. The cereal ratio at cereal centroids is 1.5 and the legume ratio at legume centroids is 1.0. NLUM therefore rates the map's canola and cereal polygons as more probable for those commodities than abstained land, but not its legume polygons. NLUM's grazing layer supports the presence-gate reading from an unrelated source. The median grazing probability is 60.7% at abstained centroids against 16.9% at classified centroids. Abstained land is therefore concentrated on land NLUM rates as probable grazing country.

## Yield

The cereal yield model reaches a spatial-transfer root-mean-square error of 1.16 t/ha, 29% of the 3.97 t/ha median trial yield (Table 6, Fig. 6). The satellite features still reach an R² of 0.49. The ABS calibration factors were fitted for 2022. They reproduced the ABS implied yield within XXX% in 2023 and XXX% in 2024.

**Table 6.** Cereal yield models before calibration, pooling wheat, barley and oat.

| Split | Features | n | R² | RMSE (t/ha) |
| :---- | :---- | :---- | :---- | :---- |
| Temporal (train 2022 or earlier, test 2023-24) | Year and state baseline | 279 | -0.643 | 2.111 |
|  | Satellite features | 279 | 0.486 | 1.181 |
|  | Satellite, year and state | 279 | 0.501 | 1.163 |
| Spatial (five-fold `GroupKFold` on site) | Year and state baseline | 1,119 | 0.294 | 1.473 |
|  | Satellite features | 1,119 | 0.564 | 1.157 |
|  | Satellite, year and state | 1,119 | 0.566 | 1.154 |

![Figure 6](../figures/Fig06_yield.png)
**Figure 6.** The released cereal yield model. (a) R² before calibration for temporal and spatial transfer. (b) The calibrated NVT median against the ABS implied yield, 2022-2024.

## National multi-year maps

Figure 7 summarises the nine seasons. Classified share ranged from 25.0% (2017) to 45.9% (2025). Against ABS in the SA2 regions, mapped canola composition gave r = 0.79, 0.72 and 0.76 for 2022, 2023 and 2024. The median absolute error in canola share was 7.0%, 7.1% and 4.3%. The area ratio was 1.12, 1.21 and 1.10. Against ABARES state totals, the median absolute error of mapped canola area was 41.6% over 54 state-seasons. The ABS state totals are lower than ABARES in every season, at 0.62 to 0.85 of the ABARES area for the three groups combined.

The median IoU between a field's polygons in consecutive seasons was 0.93. A consensus field was found in a median of seven of the nine seasons. Of consensus fields classified in two consecutive seasons, 54.2% changed class. Canola was followed by cereal in 81.0% of cases and by canola in 10.2% (Fig. 7). Canola is normally grown as a break crop between cereals, so a high rate of repeated canola would likely point to classification error.

The 2017 map has 1,257,653 polygons (Table 1), and the median tile holds 1.24 times its polygon count in the other seasons. Its median polygon had 20 clear observations, against 35 to 48 in every other season, due to the Sentinel-2B satellite not being operational yet. Note this means 2017 fields are more fragmented, and its field counts are less comparable with later seasons.

[I didn’t realise how much we were underpredicting cereals compared to ABARES, I wonder if that’s more due to abstained polygons or unsegmented paddocks… Might want to look into updating the maps, or make this underprediction clearer earlier on.]
![Figure 7](../figures/Fig07_multiyear.png)
**Figure 7.** The nine national maps. (a) Mapped classified area alongside ABS and ABARES sown area by crop group, 2017-2025. (b) Class in the following season on consensus fields.

# Data Availability

The annual national maps and the consensus field layer described in Data Records are deposited at Zenodo under DOI XXX. The NVT training dataset is covered by a data use agreement, so the authors cannot directly share it. It can be requested from the GRDC using the form at (https://nvt.grdc.com.au/r-and-d-collaborative-partnership/resource-sharing). ABS and ABARES statistics, the NLUM probability surfaces and WorldCereal are public.

# Code Availability

The pipeline code (segmentation, labelling, classification, abstention, yield calibration, multi-year consensus and validation scripts) contains no site-level records and is released at https://github.com/ChristopherBradley/paddock-species. The classifier (`group3_map_sharma6.joblib`) and the two yield models (`cereal_yield.joblib` and `legume_yield.joblib`) used to produce the released data are included in the same repository.

# Author Contributions

C.B.: conceptualisation, software, writing. J.B.: conceptualisation, software, writing. Y.A.A.: software, writing. J.O.B.: funding acquisition, supervision, writing.

# Competing Interests

The authors declare no competing interests.

# Acknowledgements

We thank the Grains Research and Development Corporation and the National Variety Trials network for providing the training data that made the crop classifications possible. We also thank the National Computational Infrastructure for the compute allocation. Lastly, we thank Geoscience Australia for the Digital Earth Australia datacube and its analysis-ready Sentinel-2 products.

**AI Usage Statement? (Claude Code & Night Owl Research Agent (NORA))**

# References

[I haven’t read these yet.]
ABARES (2024). Land use of Australia 2010-11 to 2020-21: agricultural commodity probability surfaces, version 7 (NLUM v7, 250 m). Australian Bureau of Agricultural and Resource Economics and Sciences, Canberra. XXX

ABARES (2025). Agricultural commodities: September quarter 2025. Australian Bureau of Agricultural and Resource Economics and Sciences, Canberra. XXX

Al-Shammari, D., Fuentes, I., Whelan, B.M., Wang, C., Filippi, P. and Bishop, T.F.A. (2024). Combining Sentinel 1, Sentinel 2 and MODIS data for major winter crop type classification over the Murray Darling Basin in Australia. *Remote Sensing Applications: Society and Environment*, 34, 101200. doi:10.1016/j.rsase.2024.101200

Boogaard, H., Pratihast, A.K., Laso Bayas, J.C., Karanam, S., Fritz, S., Van Tricht, K., Degerickx, J. and Gilliams, S. (2023). Building a community-based open harmonised reference data repository for global crop mapping. *PLOS ONE*, 18(7), e0287731. doi:10.1371/journal.pone.0287731

GRDC (XXXX). National Variety Trials protocols. Grains Research and Development Corporation. XXX

Kerner, H., Chaudhari, S., Ghosh, A., Robinson, C., Ahmad, A., Choi, E., Joshi, N., Tadros, M., Malkin, N. and Ortiz, C. (2024). Fields of The World: a machine learning benchmark dataset for global agricultural field boundary segmentation. arXiv:2409.16252.

Kirillov, A., Mintun, E., Ravi, N., Mao, H., Rolland, C., Gustafson, L., Xiao, T., Whitehead, S., Berg, A.C., Lo, W.-Y., Dollár, P. and Girshick, R. (2023). Segment Anything. In *2023 IEEE/CVF International Conference on Computer Vision (ICCV)*, 3992-4003.

Newman, S.J. and Furbank, R.T. (2021). Explainable machine learning models of major crop traits from satellite-monitored continent-wide field trial data. *Nature Plants*, 7, 1354-1363. doi:10.1038/s41477-021-01001-0

Olofsson, P., Foody, G.M., Herold, M., Stehman, S.V., Woodcock, C.E. and Wulder, M.A. (2014). Good practices for estimating area and assessing accuracy of land change. *Remote Sensing of Environment*, 148, 42-57. doi:10.1016/j.rse.2014.02.015

PaddockTS (XXXX). XXX

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., Blondel, M., Prettenhofer, P., Weiss, R., Dubourg, V., Vanderplas, J., Passos, A., Cournapeau, D., Brucher, M., Perrot, M. and Duchesnay, É. (2011). Scikit-learn: machine learning in Python. *Journal of Machine Learning Research*, 12, 2825-2830.

Rouse, J.W., Haas, R.H., Schell, J.A. and Deering, D.W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. In *Third Earth Resources Technology Satellite-1 Symposium*, NASA SP-351, Vol. 1, 309-317.

Sharma, S., Eslick, H., Pires, R., Singh, B. and Tareque, H. (2026). Temporal sensitivity of in-season crop classification: an explainable multi-year Sentinel-2 analysis in Western Australia. *Remote Sensing*, 18(10), 1653. doi:10.3390/rs18101653

Sulik, J.J. and Long, D.S. (2016). Spectral considerations for modeling yield of canola. *Remote Sensing of Environment*, 184, 161-174. XXX

Tian, H., Chen, T., Li, Q., Mei, Q., Wang, S., Yang, M., Wang, Y. and Qin, Y. (2022). A novel spectral index for automatic canola mapping by using Sentinel-2 imagery. *Remote Sensing*, 14(5), 1113. XXX

Tseng, G., Cartuyvels, R., Zvonkov, I., Purohit, M., Rolnick, D. and Kerner, H. (2024). Lightweight, pre-trained transformers for remote sensing timeseries. arXiv:2304.14065.

Van Tricht, K., Degerickx, J., Gilliams, S., Zanaga, D., Battude, M., Grosu, A., Brombacher, J., Lesiv, M., Bayas, J.C.L., Karanam, S., Fritz, S., Becker-Reshef, I., Franch, B., Mollà-Bononad, B., Boogaard, H., Pratihast, A.K., Koetz, B. and Szantoi, Z. (2023). WorldCereal: a dynamic open-source system for global-scale, seasonal, and reproducible crop and irrigation mapping. *Earth System Science Data*, 15, 5491-5515. doi:10.5194/essd-15-5491-2023

Wu, Q. and Osco, L.P. (2023). samgeo: a Python package for segmenting geospatial data with the Segment Anything Model (SAM). *Journal of Open Source Software*, 8(89), 5663.
