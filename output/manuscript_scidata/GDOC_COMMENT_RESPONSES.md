# Responses to the Google Doc comments and bracket notes

For: the "NVT Cropping Polygons" Google Doc as of 2026-09-14 20:38 (mirrored in `MANUSCRIPT_DRAFT.md`, commit `de74437`).
This file is new and separate from the older `COMMENT_RESPONSES.md`, which answered the 2026-09-11 round.

**How to use it.** Items run in the order they appear in the Doc, so you can work down the Doc from top to bottom.
Each item gives the text to search for in the Doc (Ctrl+F), the comment, my answer, and where a change is needed the replacement text in a quote block, written to `WRITING_STYLE.md`.
Numbers new to this round come from `output/GDOC_COMMENT_ANALYSES.md` (script `src/paddocks/gdoc_comment_analyses.py`, PBS job 178977080, 0.68 SU).
The Drive connector does not say which phrase each Google comment is attached to. I matched them by content, and "(anchor uncertain)" marks the ones I am not sure of.

Tags: **EDIT** needs a change in the Doc. **DECIDE** needs your call first. **ANSWER** needs no change, so the comment can be resolved once read.

---

## Start here: six things that change what the paper claims

1. **The "1.10 times" over-call is a median that hides an under-call** (items 4, 9, 38). Weighted by area, the same 151 SA2s have 0.88 (2024), 0.93 (2022) and 0.96 (2023) of the ABS sown area. Lightly cropped SA2s are over-called (median ratio 2.08 in the lowest third by ABS crop share) and heavily cropped SA2s are under-called (0.79 in the top third). Nationally the map has 0.62 to 0.85 of the ABARES area.
2. **The Doc attributes the 0.62-0.85 ratio to ABS instead of the map** (item 45). The sentence "The ABS state totals are lower than ABARES in every season, at 0.62 to 0.85 of the ABARES area" should say the mapped area is 0.62 to 0.85 of ABARES. This is probably why the cereal shortfall came as a surprise.
3. **Table 6 and the Yield paragraph carry the nine-index model's numbers**, but the released yield model is the three-index one (items 21, 44). Methods (R² 0.526) and Fig. 6 are already correct.
4. **Validation protocol describes a check whose result is no longer in the paper** (item 26). This is the "two ways of computing class shares" sentence, whose table was removed.
5. **`legume_yield.joblib` does not exist** (items 34, 48). No legume yield model was fitted for the maps, and the attribute list also says yield is on "cereal and legume polygons".
6. **WorldCereal was compared with the 2021 map, not 2024** (item 27). Validation protocol says 2024 and quotes the 2024 polygon count.

## Checklist

- [ ] 1 Abstract typos (EDIT)
- [ ] 2 "nominal yield", Justin (EDIT, optional)
- [ ] 3 "this seems low?", Justin (EDIT)
- [ ] 4 Abstract validation sentences (EDIT)
- [ ] 5 Background opening sentence, "XX tones" (EDIT)
- [ ] 6 "has a large gap", John, resolved (EDIT)
- [ ] 7 "probability surfaces", John (EDIT)
- [ ] 8 "90% within their regions", John (EDIT)
- [ ] 9 "classified map", John (EDIT)
- [ ] 10 "every segmented field", John (EDIT)
- [ ] 11 "composition", Justin (EDIT)
- [ ] 12 "the map calls 1.10 times", John (EDIT)
- [ ] 13 Figures auto-generated, bracket (ANSWER)
- [ ] 14 Mask to GRDC regions, bracket (DECIDE)
- [ ] 15 Data sources wording, "independent", John and Justin (EDIT)
- [ ] 16 "WorldCereal 2021 v100" "added", John (ANSWER)
- [ ] 17 Segmentation performance, John, and FTW bracket (EDIT)
- [ ] 18 "demonstrated by Sharma", John (ANSWER)
- [ ] 19 Labelling: "found", two-week rule, three groups, John (EDIT)
- [ ] 20 "(X%)" (EDIT)
- [ ] 21 "51 features" and "[Should double check and reference this]", John (EDIT)
- [ ] 22 Calibration rationale, John (EDIT)
- [ ] 23 "due to compute constraints", John (EDIT)
- [ ] 24 Abstention rules: "X day window", NDVI amplitude placement, John (EDIT)
- [ ] 25 Validation protocol opening sentence (EDIT)
- [ ] 26 "[I don't really understand this]" (EDIT)
- [ ] 27 WorldCereal protocol and "[all 1 million]" (EDIT)
- [ ] 28 Multi-year: "[redo at least 2 years]" (DECIDE)
- [ ] 29 "how many polygons match between years?", Justin (EDIT)
- [ ] 30 "[cheap to reclassify the abstained ones]" (ANSWER plus EDIT)
- [ ] 31 Attribute list fixes (EDIT)
- [ ] 32 "Product 2:" why, John (EDIT)
- [ ] 33 Consensus outline sentence and "[how to choose the consensus polygon]", John (DECIDE)
- [ ] 34 Model artefacts (EDIT)
- [ ] 35 "[worth mentioning these other experiments]" (DECIDE)
- [ ] 36 "[how much I trust the training dataset]" (EDIT)
- [ ] 37 Table 3 mapped areas (EDIT)
- [ ] 38 "[3 of these, one per crop group]" and the ABS area sentences (EDIT)
- [ ] 39 Table 4 columns (EDIT)
- [ ] 40 ABS crop grouping: oats and field peas (DECIDE)
- [ ] 41 WorldCereal 2022, Justin (ANSWER)
- [ ] 42 "[worth comparing against NLUM]" (DECIDE)
- [ ] 43 Yield sums against published data, Justin (EDIT)
- [ ] 44 Yield paragraph and Table 6 numbers (EDIT)
- [ ] 45 ABARES sentence in National multi-year maps (EDIT)
- [ ] 46 "[underpredicting cereals]" (EDIT)
- [ ] 47 Sentinel-2B sentence (EDIT)
- [ ] 48 Code Availability (EDIT)
- [ ] 49 AI Usage Statement (DECIDE)
- [ ] 50 References (EDIT)

---

# Abstract

### 1. Typos (EDIT)
**Find:** "Grains and Research Development Corporation" and "the Australia Bureau of Agricultural"

Replace with "Grains Research and Development Corporation" and "the Australian Bureau of Agricultural". The Background has "The Australia Bureau of Statistics" and "the Australia Bureau of Agricultural" too.

### 2. "yield" (Justin: "nominal? does it learn from length and extent of greenness? maybe 'observational yield'") (EDIT, optional) (anchor uncertain)
**Answer.** Yes, it learns from greenness. Its 51 inputs are NDVI, NDYI and CFI, each as 13 medians over 20-day bins from day 90 to day 350. Each index also has four whole-season summaries: the 10th and 90th percentiles, the amplitude and the day of the peak. That covers how green the field got, when it peaked and how long it stayed green. It is still empirical, since it is fitted to trial yields, not a crop growth model. Naming it for its source avoids sounding mechanistic.

**Find:** "plus a yield estimate for cereals"
> plus a satellite-estimated yield for cereals

### 3. "43,422 legume polygons per year" (Justin: "this seems low? does our change over time reflect the area change over time?") (EDIT) (anchor uncertain)
**Answer, part 1.** The numbers are low because they count consensus fields only. That is the 504,122 fields found in at least five of nine seasons and within 5-300 ha. The annual maps average 56,963 canola, 268,866 cereal and 66,697 legume polygons per season, and 392,526 classified polygons in total.

**Answer, part 2.** Mapped national area follows ABARES across the nine seasons with r = 0.90 for cereal, 0.83 for canola and 0.62 for legume. The year-on-year change has the same sign in 7 of 8 steps for cereal, 5 of 8 for canola and 3 of 8 for legume. So cereal and canola trends are usable, and the legume trend is weak.

**Find:** "This layer has 504,122 fields with an average of"
> This layer has 504,122 fields found in at least five seasons. An average of 39,252 are classified as canola, 176,141 as cereal and 43,422 as legume each season.

Optional, for National multi-year maps (item 45):
> Across the nine seasons, mapped national area tracks ABARES with r = 0.90 for cereal, 0.83 for canola and 0.62 for legume.

### 4. Validation sentences (EDIT)
**Find:** "The crop compositions and total areas were compared against"

**Why.** "1.10-1.21 times" is the median SA2 ratio (item 12). "76%" is the share of our classified centroids that WorldCereal calls crop, while overall presence agreement is 81.6%. The sentence also names the ABARES comparison without giving its result.

Replace everything from "The crop compositions and total areas" to "for the year 2021." with:
> The crop shares and total areas were compared against sown-area statistics from two agencies. These were the Australian Bureau of Statistics (ABS) and the Australian Bureau of Agricultural and Resource Economics and Sciences (ABARES). The canola share agrees with ABS within a median of 7% in about 150 regions from 2022 to 2024. Mapped crop area is 88-96% of the ABS sown area in those regions, and 62-85% of the national ABARES area. WorldCereal marks 76% of our classified fields in 2021 as temporary crops.


---

# Background & Summary

### 5. Opening sentence (EDIT)
**Find:** "Australia’s grains is a major export industry with a gross production of XX tones"

ABARES's June 2026 crop report workbook gives 60.5 million tonnes of winter crop production for 2024-25. That total is wheat 34.1, barley 13.3, canola 6.4, oats 1.3 and pulses 5.3 Mt. "wWheat &, barley" looks like a merged suggestion.
> Australia’s grains industry is a major export industry, with a gross value of $26.7 billion in 2024-2025 (ABARES, 2025). Winter crop production was 60.5 million tonnes in that season, including cereals, oilseeds and pulses (ABARES, 2026). Cereals (wheat and barley), canola and legumes are grown across a broad cropping belt ...

Add ABARES (2026) to References (item 50).

### 6. "has a large gap over Australia" (John: "?", resolved) (EDIT)
The in-text citation is spelled "Boogard" but the reference is "Boogaard". I have not read the paper to confirm the gap claim, so check it before submission.
> The maps are freely available, but their reference data contain few samples from Australia (Boogaard et al., 2023).

### 7. "probability surfaces" (John: "probability of what? ... what is this based on?") (EDIT)
**Answer.** From the NLUM v7 descriptive metadata: each surface gives the probability of one commodity in a 250 m cell for 2020-21. The surfaces come from the SPREAD II algorithm (Knapp 2016). It spreads the ABS 2020-21 agricultural census for each SA2 across agricultural land, using MODIS NDVI time profiles, actual evapotranspiration, rainfall and MODIS water index layers. Note this means NLUM is built from ABS census data. It is therefore not independent of the ABS comparison (item 15).

**Find:** "provides 250 m probability surfaces per commodity for 2020-2021 (ABARES, 2024)."
> The National Land Use Map (NLUM) from ABARES gives the probability of each agricultural commodity in every 250 m cell for 2020-21 (ABARES, 2024).

Add to Data sources after the NLUM sentence:
> These surfaces spread the 2020-21 ABS agricultural census across each SA2 using MODIS vegetation profiles and climate layers.

### 8. "90% within their regions" (John: "could be worth elaborating on this") (EDIT)
**Answer.** From the lit review (both papers read in full in July):
- **Sharma et al. (2026):** 92.8% overall accuracy for six classes in Western Australia, 2020-2024, with leave-one-year-out testing.
- **Al-Shammari et al. (2024):** 87-99% at unseen sites but 70-92% in unseen seasons, Murray-Darling Basin 2017-2019. Their canola accuracy fell to 45% in the 2018 drought.

"Above 90%" is therefore only true for Al-Shammari's easier test.

**Find:** "Both report accuracies above 90% within their regions."
> Sharma et al. (2026) reached 93% overall accuracy when predicting unseen seasons. Al-Shammari et al. (2024) reached 87-99% at unseen sites, but 70-92% in unseen seasons.

### 9. "classified map" (John: "or train/test/val data (?)") (EDIT)
**Answer.** Both papers' Data Availability statements say the data are confidential or proprietary, so John's addition is supported. Separately, the Doc says neither paper provides "planting and harvest dates". Our dataset does not carry sowing or harvest dates either, so that part implies something we do not release.

**Find:** "However, neither paper points to a public release of its classified map"
> However, neither study released its classified maps or training data, and neither provides yield estimates.

### 10. "every segmented field" (John: "reword ... a dataset of agricultural field boundaries and annual cropping activities within them") (EDIT)
**Find:** "We release a dataset that maps every segmented field"
> We release a dataset of agricultural field boundaries across the Australian cropping belt, with the crop group grown in each field from 2017 to 2025.

The next sentence ("Fields were segmented with the Segment Anything Model ...") already says Sentinel-2, so "using Sentinel-2 imagery time lapse data" can go.

### 11. "composition" (Justin: "what does composition mean here? ... i bet your accuracy for canola is top shelf ... what is the excess, over reporting canola planting?? or maybe fields where drought or grazing prevented clear yellow flowering") (EDIT)
**Answer.**
- **What composition means:** the share of classified crop area in each group, per SA2.
- **Canola is not the excess.** It is under-called: 13.7% of mapped crop area against 19.2% in ABS. The excess share is legume (16.1% against 8.9%).
- **Canola accuracy at trial fields is high:** F1 0.89, average precision 0.935. The main confusion is canola called legume (19 of 155).
- **Justin's flowering explanation has support.** In `CANOLA_FLOWERING_AUDIT.md`, the flowering index alone detected only 53% of 605 reviewed canola fields. 19% showed no flowering anywhere in the field. Al-Shammari et al. (2024) also lost canola accuracy in the 2018 drought.

So weakly flowering canola is a likely part of the canola under-call.

**Find:** "Canola composition tracks ABS" (and "Canola composition agrees" in the Abstract)

Write "the canola share of classified area" instead of "canola composition". Define the term once in Validation protocol (item 25).

### 12. "the map calls 1.10 times as much land crop as the ABS" (John: "Not clear at this point what 'the map' refers to") (EDIT)
**Answer.** It is the 2024 map, 151 SA2s, median ratio. Weighted by area the ratio is 0.88. The spread follows how much cropping each SA2 has: the lowest third by ABS crop share has a median ratio of 2.08, and the top third 0.79. "The excess sits in cereal and legume" only holds for shares. In hectares, mapped cereal is 74% of the ABS cereal area nationally.

**Find:** "Canola composition tracks ABS with r = 0.76 across 151 regions"

Replace the two sentences ending "rather than canola." with:
> In 2024 the canola share of classified area tracks ABS with r = 0.76 across 151 regions. Mapped crop area in those regions is 88% of the ABS sown area. Lightly cropped regions are over-called and heavily cropped regions are under-called. Legume is the largest share error, at 16% of classified area against 9% in ABS.

The first sentence of that paragraph says "We validated the maps against ABS ... and compared them with WorldCereal and NLUM". See item 15 for the wording.

---

# Methods

### 13. "[Figures currently all auto-generated by claude ...]" (ANSWER)
If you only redraw two:
- **Fig. 1:** the pipeline diagram gains most from draw.io.
- **Fig. 3:** the national map gains most from QGIS, with state outlines and a proper legend.

The scatter plots (Figs 4-7) are reproducible from `output/figures/scripts/` and are fine as they are.

Separately, the Fig. 1 caption reads "A) pipeline overview b) alongside an example map."
> **Figure 1.** (a) Pipeline overview. (b) Example of the classified map.

### 14. "[Maybe should mask everything to the GRDC cropping regions ... NAH I LIKE THE OUTLIER SCANS ...]" (DECIDE)
**Answer.** The outlying tiles add very little classified area. In 2024 the Northern Territory has 29 ha and Tasmania 0.06 M ha, and Queensland's 1.33 M ha is close to ABARES's 1.53 M ha. Masking now would remove polygons from all nine released maps and change every national number in the paper.

My recommendation is to keep the grid, as Justin suggests, and delete the bracket. If you want the outliers flagged, a GRDC region attribute on each polygon is a cheap addition, but the GRDC region boundaries would be needed first.

**Also find:** "The tiles therefore cover 129 M ha region" and delete "region".

### 15. Data sources: "independent second reference series" (John: "not sure whether this is really independent validation, or if 'independent comparison' is a better term"; Justin: "independent reference series for regional validation?") (EDIT)
**Answer.** One convention would fix every instance: "validation" for scoring against NVT trials, "comparison" for ABS, ABARES, NLUM and WorldCereal. ABS and ABARES are independent of the map, but not of each other, and NLUM is built from the ABS census (item 7). Scientific Data requires the "Technical Validation" heading, so that heading stays.

Find and replace:
- **Background:** "We validated the maps against ABS sown-area statistics and compared them with WorldCereal and NLUM."
  > We compared the maps against ABS and ABARES sown-area statistics, WorldCereal and NLUM.
- **Data sources:** "ABARES state-level sown area was used as an independent second reference series for regional comparison."
  > ABARES state-level sown area was used as a second reference series.
- **Data sources:** "They were also used as an independent comparison product for the ratio of the different crop groups."
  > They were also used to compare the shares of the three crop groups.
- **Data sources:** "was used as a fourth comparison product"
  > was used as a further comparison product.
- **Data Records:** "the SA2s used for validation"
  > the SA2s used for the ABS comparison.
- **Segmentation:** "better matched the independent area totals"
  > better matched the ABS area totals.

**Also find:** "NVT protocol aims forrequires" and pick one. The previous draft said "requires".

### 16. "WorldCereal 2021 v100" (John: "added") (ANSWER) (anchor uncertain)
No change needed. It reads as John noting an addition he made.

### 17. Segmentation performance (John: "a reviewer would ask about the performance of the segmentation approach ... Could refer to Ferreira et al 2025 ... comparisons to the Fields of the World polygons") and "[Need more details and example comparisons with the fields of the world dataset]" (EDIT)
**Answer.** The FTW comparison already exists (`output/FTW_COMPARISON.md`, 557 NVT trials sown in 2024), and an earlier draft had a paragraph on it.

I use only the numbers that do not depend on the size filter. The released SAM map was filtered to 5-300 ha during production and FTW was not, so any "passes the filter" rate favours SAM.

The trial-site check in Technical Validation is also evidence about segmentation. The polygon was within a factor of two of the trial field's recorded area at 91% of sites. However, no polygon was found at 122 of 533 sites.

The reference is Ferreira, L.B., Martins, V.S., Aires, U.R.V., Wijewardane, N., Zhang, X. and Samiappan, S. (2025). FieldSeg: a scalable agricultural field extraction framework based on the Segment Anything Model and 10-m Sentinel-2 imagery. *Computers and Electronics in Agriculture*, 232, 110086. doi:10.1016/j.compag.2025.110086. It is open access (CC BY), but I could not retrieve the abstract. Confirm John's summary before citing it for that point.

**Find:** "Fields of the World (Kerner et al., 2024) was tested as an alternative boundary source." and the bracket after it. Replace both with:
> Fields of the World (FTW, Kerner et al., 2024) was compared with the SAM boundaries at the 557 NVT trials sown in 2024. FTW contained the trial point at 90.7% of trials, against 62.5% for SAM. However, the FTW polygon was over 300 ha at 24.4% of trials. Where both sources contained the trial point, the median polygon was 109 ha for FTW and 55 ha for SAM. FTW was at least three times larger at 32% of these trials, because it often merged neighbouring fields. No field boundary reference exists for Australian cropping, so segmentation accuracy was not measured directly. The accuracy of SAM-based field extraction from Sentinel-2 varies between agricultural regions (Ferreira et al., 2025).

**Example figure.** The existing FTW panels (`derived/figures/ftw/ftw_*_SENSITIVE.png`) are centred on NVT trials and named by TrialCode, so they cannot go in the paper. A panel at a location that is not a trial site, for example a random well-cropped tile in each state, would work. I can make one if you want it.

**Also find:** "overlap by 350m" (use "350 m") and "merging the results.." (double full stop).

### 18. "demonstrated by Sharma et al. (2026)" (John: "suggested, or shown to be valuable?") (ANSWER)
Already changed to "demonstrated". Sharma et al. used these indices in their classifier and ranked them, so "used by Sharma et al. (2026)" is the most literal wording if a reviewer might read "demonstrated" as a stronger claim.

### 19. Labelling (EDIT)
Three comments sit here:
- **"found":** John asks "as a segmented polygon?"
- **After "instead.":** John suggests repeating the NVT rule that the surrounding field is sown to the same crop within two weeks, since that justifies using the nearby polygon.
- **"the three groups":** John didn't know what these were until the next paragraph.

The middle sentence also has merged edits ("so we used the looked for the field ... data those polygons instead"). The replacement keeps your wording where it was intact.

**Find:** "The trial sites were often found by SAMGeo"

Replace from that sentence up to "A match smaller than 10 ha" with:
> The trial site itself was often segmented by SAMGeo as its own polygon, but is a small area with bare soil between plots. We therefore looked for the field surrounding each trial site and applied the NVT label to that polygon instead. NVT protocol requires this surrounding field to be sown to the same crop within about two weeks of the trial (GRDC, XXXX).

**Find:** "We reduced the nine crops to the three groups which resolved"
> We reduced the nine crops to three groups (canola, cereals and legumes), which resolved

**Also find:** "tTrials" (typo).

### 20. "(X%)" (EDIT)
**Answer.** 543 of 2,194 is 24.7%. The spatial split was five-fold cross-validation grouped by site, scored on the same 543 trials (`GROUP3_MODEL_shipped_plus_sharma6.md`).

**Find:** "543 held-out trials (X%). The temporal split trained on trials sown 2022 or earlier and tested on 2023-2024."
> 543 held-out trials (25%). The temporal split trained on trials sown 2022 or earlier and tested on 2023-2024. The spatial split used five-fold cross-validation grouped by site, scored on the same 543 trials.

### 21. "51 features" (John: "why only a subset of the full feature set?") and "[Should double check and reference this]" (EDIT)
**Answer.**
- **The R² is right.** 0.526 is the released model's spatial-transfer R² (`YIELD_GROUP3_3INDEX.md`, the model in `models/cereal_yield.joblib`). The table that is wrong is Table 6 (item 44).
- **Why 51 features:** the same model on all nine indices (153 features) gives 0.564 spatial and 0.486 temporal, against 0.526 and 0.471. With year and state added, the three-index model is slightly ahead (0.577 against 0.566).
- **What "reference" should point to:** Table 6, once corrected.

**Find:** "This gave a spatial-transfer R² of 0.526. [Should double check and reference this]"
> This gave a spatial-transfer R² of 0.526 (Table 6). Using all nine indices raised this only to 0.564.

### 22. Calibration (John: "rationale ... if the model is only trained using fields with high yields relative to 'real life'. Is the model in the wild making predictions outside the domain of training/testing?") (EDIT)
**Answer, the rationale.** NVT trials are managed plots that out-yield the fields around them. In 2022 the median cereal trial yielded 5.15 t/ha, against an ABS average of 3.22 t/ha (`YIELD_CALIBRATION.md`).

**Answer, the domain question.** John is right to ask. A gradient-boosted tree cannot predict outside the range of its training yields (0.33-9.20 t/ha), and in practice it compresses toward the middle:
- Raw predictions on mapped cereal polygons have a 1st percentile of 1.1 to 2.1 t/ha across seasons.
- 0.5% of polygons or fewer fall below 1 t/ha in any season.
- The failure shows up in droughts. Calibrated mapped yield in New South Wales was 2.22 t/ha in 2018 against ABARES 0.85 t/ha, and 1.99 against 0.88 in 2019 (item 43).

**Find:** "NVT trial yields exceed commercial field yields, so the model output was calibrated"
> NVT trials are managed plots and yield more than commercial fields. In 2022 the median cereal trial yielded 5.15 t/ha, against an ABS average of 3.22 t/ha. The model output was therefore calibrated ...

And one caveat sentence for Technical Validation, Yield (item 43).

### 23. "due to compute constraints" (John: "how about: because the model performance does not justify the increased compute") (EDIT)
**Answer.** John's framing is more accurate. `SENTINEL1_VALUE.md` recommended against national Sentinel-1 because of what it would cost for the gain. That was about 8,000 SU to download at the 3 km tile count, against a 10 KSU project earmark.

**Find:** "but Sentinel-1 was not acquired nationally due to compute constraints."
> but these gains did not justify the compute needed to acquire Sentinel-1 nationally.

### 24. Abstention rules (EDIT)
**"X day window".** **Find:** "during the X day annual window(?)"

The prediction window is day 90 to day 350, the same as the feature bins (`predict_tile.py --doy 90 350`).
> between day 90 and day 350 of the year

**Merged edits.** **Find:** "This presence gate is therefore what separates cropped fields from pasture"
> This presence gate therefore separates cropped fields from pasture, forest and other land uses that also pass the size filter.

**NDVI amplitude placement.** **Find:** "Every polygon carries its NDVI amplitude" (John: "This seems the appropriate place to say this (I think delete from elsewhere)")

Keep it here, with one correction. Polygons under 5 ha, over 300 ha (93% of them) or with too few observations never reached the gate, so they carry no amplitude.
> Every polygon that reached the presence gate carries its NDVI amplitude, so a user can apply a different threshold.

Then delete the other copy in Validation protocol, "to help inform different thresholds that may be useful for different purposes" (item 26).

---

## Validation protocol

### 25. Define composition (EDIT)
**Find:** "Crop composition percentages and total area were compared against ABS sown area for 2024."
> The share of classified area in each crop group (the crop composition) and the total crop area were compared against ABS sown area for 2024.

### 26. "[I don’t really understand this, need to look in more detail]" (EDIT)
**Answer.** The paragraph describes three checks:
1. **Shares and area against ABS** in the 151 SA2s.
2. **Two decision rules.** Shares were computed either by assigning each polygon to its most likely class, or by crediting each class with area times probability. This tests whether the legume excess comes from the decision rule. The result was that the rules agree within 0.6% for every class, so it does not. The table with that result was removed from the Doc, so the check is now described but never reported.
3. **The NDVI amplitude sensitivity** in Table 5.

There are two options:
- **Option A (simpler):** drop check 2.
- **Option B:** keep check 2 and restore its one-sentence result.

**Option A.** Replace the paragraph from "A second check compared" to the end with:
> Classified area and share errors were also recalculated at five NDVI amplitude thresholds (Table 5). Confidence intervals on area are not reported. They would need a probability sample of crop labels (Olofsson et al., 2014), and none exists for Australia.

**Option B.** Keep the sentences from "A second check" to "multiplied by that class's probability." Then add to Technical Validation after Table 4:
> Assigning each polygon to its most likely class and weighting its area by class probability gave shares within 0.6% of each other for every class. Note this means the legume excess is not caused by the decision rule.

### 27. WorldCereal and NLUM protocol, and "[Seems like we might as well have just done all 1 million]" (EDIT)
**Answer.**
- **Which map.** Technical Validation (correctly) reports the 2021 map against WorldCereal 2021, drawn from 1,009,494 centroids. The NLUM comparison used the 2024 map. The protocol sentence mixes the two.
- **The census question.** A random sample of 250,000 gives 81.6% agreement ±0.15% (95% interval), so a census would change the reported numbers only in the first decimal place. I would leave it as a sample and say so plainly.

**Find:** "The 2024 map was also compared at the pixel level with WorldCereal 2021 v100 and the NLUM v7 probability surfaces."

Replace that sentence, the bracket and the next sentence with:
> The 2021 map was compared with WorldCereal 2021 v100 at a random sample of 250,000 of its 1,009,494 field centroids. Each centroid was checked against the `temporarycrops` and `wintercereals` layers. The 2024 map was compared with the NLUM v7 probability surfaces at 250,000 centroids in the same way.

**Also find:** "Finally, the map was scored at the 533 NVT trials from 2023 and 2024."
> Finally, the map was scored at the 533 NVT trials from 2023 and 2024 that fall on the tile grid.

That explains why the count is 533 and not 543.

## Multi-year processing

### 28. "[I think I want to redo this finding any polygon that matches between at least 2 years, and then an attribute with the number of years that matched]" (DECIDE)
**Answer.** The attribute already exists: `n_seasons_found`. Currently 20.0% of fields were found in 5 seasons, 18.3% in 6, 18.1% in 7, 19.2% in 8 and 24.4% in all 9.

Dropping the threshold to 2 seasons is one flag on `national_consensus.py` (`--min-years 2`). The current build took 31 minutes on 14 cores, 58 GB and 9.1 SU. A 2-season build would produce more fields, so budget about 10-15 SU with more memory headroom.

The trade-off is that fields found in only 2-4 of 9 seasons are more often boundary changes or segmentation noise, although a user can filter on `n_seasons_found`. If you rerun, it is worth deciding item 33 at the same time, so the layer is rebuilt once. Every consensus number in the paper would change (504,122 fields, the 39,252 / 176,141 / 43,422 averages, the median of seven seasons, the sequence percentages).

### 29. "how many polygons match between years? ... 9 crop labels ... rotations and diversification? I would expect that legume has recently increased along with canola, and that the dominant rotation is cereal, canola, legume, cereal" (Justin) (EDIT)
**Answer, matching.** 6.24 million polygons of 5-300 ha across the nine seasons formed 12.3 million matched pairs at IoU of at least 0.5. The median IoU between consecutive seasons was 0.93. 504,122 fields were found in at least five seasons, and 122,791 (24.4%) in all nine.

**Answer, rotations** (`GDOC_COMMENT_ANALYSES.md`):
- **Continuous cereal is the most common sequence.** Of 947,572 runs of three classified seasons, 24.0% are cereal-cereal-cereal, 11.7% cereal-canola-cereal and 9.2% cereal-legume-cereal.
- **Justin's four-season rotation is rare.** Cereal-canola-legume-cereal is 0.47% of 634,816 runs of four seasons, and cereal-canola-cereal-legume 2.0%.
- **Canola return interval.** Where a field grew canola twice, the gap was most often two seasons (31.7%), then three (25.1%). One season (canola after canola) was 16.8%.
- **Legume increase.** ABARES does show it: the legume share of the three groups rose from 9.3% in 2021 to 14.3% in 2025, while canola stayed at 14-17%. The map's legume share is noisier (13.8% in 2023, 22.2% in 2025).
- **Diversification.** Of all consensus fields, 23.1% grew one group, 38.5% two and 22.9% all three, and 15.5% were never classified.

Suggested addition to National multi-year maps, after "Canola was followed by cereal in 81.0% of cases":
> The most common three-season sequence on consensus fields was continuous cereal (24%), followed by cereal-canola-cereal (12%) and cereal-legume-cereal (9%).

---

# Data Records

### 30. "[It should be fairly cheap to reclassify the abstained ones if we want - the expensive thing was the SAMGeo segmentations]" (ANSWER plus EDIT)
**Answer.** It depends on why a polygon abstained:
- **`no_crop_signal`** (227,263 polygons, 7.3 M ha in 2024): this reclassification is free. These polygons already carry `p_canola`, `p_cereal` and `p_legume` and only `pred` is empty (checked on the 2024 final map). A user can take the most probable class.
- **`area_below_min`, `unsegmented_blob` and `too_few_observations`:** these never had features built, so Sentinel-2 would have to be read again. The predict stage alone was about 500 SU per season at 9 km (`FUSED_PREDICT_BENCHMARK.md`), so roughly 4.5 KSU for nine seasons. That is not cheap, but it is well under the SAM cost.

**Find:** "confidence: the classifier's probability for the predicted class, and p_canola, p_cereal and p_legume, the probability of each class."

Add:
> These probabilities are also recorded on polygons abstained as no_crop_signal.

### 31. Attribute list fixes (EDIT)
- **Find:** "on cereal and legume polygons only". Replace with "on cereal polygons only". No legume yield was produced.
- **Find:** "ndvi_amp: the NDVI amplitude used by the presence gate, on every polygon." Replace with "... on every polygon that reached the presence gate." (see item 24)

### 32. "Product 2:" (John: "some explanation of why you made product 2, what is it for? ... should this go in the 'Background and Summary' section, with the same for product 1?") (EDIT)
Add to Background & Summary after "Cereal polygons also carry a yield estimate.":
> The dataset has two products. The annual maps show where each crop group was grown in each season. The consensus layer follows a fixed set of field boundaries across all nine seasons, so crop sequences can be studied field by field.

Add to Product 2, after its first sentence:
> This layer is intended for analyses of crop sequences, where the annual maps' boundaries would differ between seasons.

### 33. "The outline is one season's real segmentation ..." (John: "This answered questions I had when reading 'Multi-year Processing'") and "[Should do some more experimentation on how to choose the ‘consensus’ polygon]" (DECIDE)
**Moving the sentence.** Move "The outline is one season's real segmentation rather than an average across seasons, since an averaged boundary matches no year's imagery." into Multi-year processing, straight after "The outline was taken from the season in which the field was largest."

**Choosing the outline.** The current rule takes the largest member, which favours seasons where neighbouring fields were merged. Options:
- **(a) Largest:** the current rule.
- **(b) Most central:** the member with the highest mean IoU to the field's other members. It is the most stable, least likely to be a merged shape and simple to explain.
- **(c) Most observations:** the season with the most clear observations.
- **(d) Most recent season.**

I would pick (b). It is a change inside `national_consensus.py`, rebuilt in the same job as item 28 (about 10-15 SU). A quick check before committing would be the share of fields holding two members from one season (currently 2.0%) under each rule.

### 34. Model artefacts (EDIT)
**Find:** "the cereal and legume yield models (cereal_yield.joblib and legume_yield.joblib)"
> the cereal yield model (cereal_yield.joblib)

`legume_yield.joblib` does not exist in `derived/models/`. The trial-site scoring used a second classifier trained on trials sown up to 2022, `group3_map_sharma6_le2022.joblib`. Release it too if you want the trial-site numbers reproducible.

---

# Technical Validation

### 35. "[idk if it’s actually worth mentioning these other experiments or not]" (DECIDE)
**Answer.** Reviewers usually ask why gradient boosting was chosen, so one or two sentences earn their place. The full paragraph with eight pairs of numbers does not. My suggestion is to replace the paragraph with a short version and put the full numbers in a supplementary table if Scientific Data allows one.
> Random forests, extra trees, logistic regression and fine-tuned Presto embeddings all scored below the gradient-boosted model on the same test set. Their macro F1 ranged from 0.745 to 0.857. Adding Sentinel-1 backscatter lowered macro F1 by 0.023 (temporal) and 0.018 (spatial).


### 36. "[idk how much I trust the training dataset, so not sure how much of this will be model error vs mislabelled training sites]" (EDIT)
**Answer.** Two audits give a size for label error:
- **Match review** (`REVIEW_CALIBRATION.md`): 60 trial-to-field matches were reviewed by hand. Where a polygon had been matched, 83-92% were usable depending on the matching route. Two reviewers agreed on usable or not at 96% of shared cases.
- **Flowering audit** (`CANOLA_FLOWERING_AUDIT.md`): of 605 reviewed canola fields, 2.0% flowered clearly within the trial but not across the field. On a looser test it was 4.6%. Those fields are probably not canola outside the trial.

So a few percent of labels are likely wrong. That is smaller than the 10% of trial fields the classifier gets wrong, and it can only account for part of the error.

Suggested addition after "The polygon containing a site was within a factor of two ...":
> Label error sets a floor on these scores. A flowering check found that 2.0-4.6% of reviewed canola trial fields were probably not canola outside the trial plots.

### 37. Table 3 mapped areas (EDIT)
The Doc's "Predicted area" column predates the switch to the final maps (commit `153c018`). The differences are under 0.1%. Replace with (2022, 2023, 2024; canola, cereal, legume):

| Year | Canola | Cereal | Legume |
|---|---|---|---|
| 2022 | 3,347,759 | 11,938,887 | 3,925,330 |
| 2023 | 2,885,634 | 11,857,190 | 2,361,062 |
| 2024 | 3,021,304 | 13,045,082 | 3,509,841 |

Also consider renaming the column "Mapped area (ha)", since the paper uses "mapped" elsewhere.

### 38. "[I think might be better to have 3 of these, one per crop group]" and the area sentences (EDIT)
**The figure.** A three-panel version is at `output/figures/Fig05_abs_validation_by_class.png` (and `.pdf`), with the same 151 SA2s in 2024. The r values are 0.76 canola, 0.79 cereal and 0.61 legume. The canola panel matches the current Fig. 5a (same medians and r).

The current panel (b), the area ratio, is lost in this version. Options:
- Make it a 2x2 figure with the ratio as (d). I can add that.
- Report the ratio in text only.

Suggested caption:
> **Figure 5.** Share of classified area in each crop group against ABS, 2024, in the 151 SA2s at least 50% covered by the map. (a) Canola, r = 0.76. (b) Cereal, r = 0.79. (c) Legume, r = 0.61.

Suggested sentence for the paragraph after Table 3:
> The cereal share tracks ABS with r = 0.79, and the legume share with r = 0.61.

**The area sentences.** **Find:** "The mapped area of all three classes combined, however, is larger than the sown area ABS records with a median ratio of 1.10." and "Cereal and legumes have a larger area in our dataset compared to the ABS, and slightly less canola."
> The median SA2 has 1.10 times the crop area ABS records, but weighted by area the ratio is 0.88. SA2s with little cropping are over-called and SA2s with the most cropping are under-called. Legume takes a larger share of classified area than in ABS, and canola a smaller share. In hectares, mapped cereal area is 74% of the ABS cereal area nationally.

### 39. Table 4 columns (EDIT)
"Diluted share" and "Absorbed (%)" are no longer explained anywhere in the Doc. They also rest on the median over-call of 1.10, which item 38 qualifies. I would drop both columns and keep "ABS share" and "Mapped share".

### 40. ABS crop grouping (DECIDE, affects Methods and Table 4)
**Answer.** `abs_fetch.py` builds ABS cereal from wheat and barley only. Oats were left out on purpose because forage oats are grazed, not harvested. ABS legume is lupin, chickpea, faba bean and lentil, without field peas. The classifier's cereal class includes oat trials and its legume class includes field pea trials.

Re-scoring 2024 with each grouping (`GDOC_COMMENT_ANALYSES.md`):

| ABS grouping | canola ABS share | canola error | legume ABS share | legume error |
|---|---|---|---|---|
| as published | 19.2% | 4.3% | 8.9% | 7.1% |
| oats in cereal | 17.8% | 3.8% | 8.5% | 6.7% |
| field peas in legume | 19.2% | 4.3% | 9.3% | 6.6% |
| both | 17.8% | 3.9% | 8.7% | 6.7% |

So the legume excess is not a grouping artefact. Including oats narrows the canola gap slightly.

Either way, the Methods should say which ABS crops were used. Suggested text for Data sources, if you keep the current grouping:
> ABS cereal area was wheat and barley, since sown oats are often grazed rather than harvested. ABS legume area was lupin, chickpea, faba bean and lentil.

Note that the ABS data used here have no faba bean or field pea area for 2022 and 2023. The ABS legume totals for those years in Table 3 are therefore lower than ABARES.

### 41. WorldCereal (Justin: "and 2022 they redid their method with improvements, but also the year changed ... could be good for use to look at both, at least it is high res.. so pixel level comparisons??") (ANSWER)
**Answer.** The WorldCereal product page still lists global maps for 2021 only (v1.0.0), and says more years will be added by the end of 2026. The WorldCereal system can be run by users for other seasons, but that is a separate processing project. Our comparison is already at pixel level: each field centroid is read against the 10 m WorldCereal pixel.

Optional sentence for Comparison with WorldCereal and NLUM:
> WorldCereal global products exist only for 2021, so the comparison uses the 2021 map.

### 42. "[idk if it’s really worth comparing against NLUM since it’s very low res at 250m, and we used it as a mask in the first place ...]" (DECIDE)
**Answer.** Here is what the NLUM paragraph shows:
- **Per-class ratios (8.5, 1.5 and 1.0):** weak evidence. NLUM is from 2020-21, 250 m, and built from the ABS census, and legume shows no signal at all.
- **Grazing result:** the one useful part. Abstained centroids have a median grazing probability of 60.7%, against 16.9% at classified centroids. That independently supports the presence gate.
- **Circularity:** the mask is not a real problem, because both classified and abstained polygons sit inside masked tiles.

My suggestion is to keep only the grazing result.
> Against the NLUM v7 grazing surface, the median grazing probability is 60.7% at abstained centroids and 16.9% at classified centroids. Note this means abstained polygons sit mostly on land NLUM rates as probable grazing.

### 43. Yield sums (Justin: "do your annual and state total yield sums agree with published data qualitatively?") (EDIT) (anchor uncertain)
**Answer.** Partly. Mapped cereal production is area times calibrated yield, summed over classified cereal polygons, compared with ABARES wheat, barley and oats.
- **Yield per hectare agrees reasonably.** Across nine national seasons, mapped yield tracks ABARES with r = 0.86 (2024: 2.43 against 2.64 t/ha). Across the 45 state-seasons with more than 200,000 ha of cereal, r = 0.72, with a median absolute error of 15% and a median bias of +2.6%.
- **Drought years are over-estimated.** New South Wales 2018 is 2.22 against 0.85 t/ha, New South Wales 2019 1.99 against 0.88, and Queensland 2019 1.59 against 0.92. This is the domain limit John raised in item 22.
- **Production totals are low** because area is low. In 2024 it is 31.8 Mt against 48.7 Mt from ABARES, with mapped cereal area at 71% of ABARES. Western Australia and South Australia have the largest area gaps.

Suggested addition after Table 6:
> Mapped cereal yield tracks the ABARES national yield with r = 0.86 across the nine seasons. Across 45 state-seasons the median absolute error is 15%. However, drought seasons are over-estimated, for example 2.2 t/ha against 0.85 t/ha in New South Wales in 2018. Note this means yields below 1 t/ha are rarely predicted, at 0.5% of cereal polygons or fewer in every season.

### 44. Yield paragraph and Table 6 (EDIT)
**Answer.** Table 6 in the Doc carries the numbers of the nine-index (153-feature) model. The released model and Fig. 6 use the three indices. The "XXX%" values are already known (18.1% and 3.1%, `YIELD_CALIBRATION.md`), and Methods already quotes them.

**Find:** "The cereal yield model reaches a spatial-transfer root-mean-square error of 1.16 t/ha". Replace the paragraph with:
> The cereal yield model reaches a spatial-transfer root-mean-square error of 1.21 t/ha, 30% of the 3.97 t/ha median trial yield (Table 6, Fig. 6). On the temporal split the satellite features reach an R² of 0.47. The ABS calibration factor was fitted for 2022. It reproduced the ABS implied yield within 18.1% in 2023 and 3.1% in 2024.

Caption:
> **Table 6.** Cereal yield model before calibration, on the 51 features of NDVI, NDYI and CFI, pooling wheat, barley and oat.

| Split | Features | n | R² | RMSE (t/ha) |
|---|---|---|---|---|
| Temporal (train 2022 or earlier, test 2023-24) | Year and state baseline | 279 | -0.643 | 2.111 |
| | Satellite features | 279 | 0.471 | 1.197 |
| | Satellite, year and state | 279 | 0.486 | 1.181 |
| Spatial (five-fold GroupKFold on site) | Year and state baseline | 1,119 | 0.294 | 1.473 |
| | Satellite features | 1,119 | 0.526 | 1.207 |
| | Satellite, year and state | 1,119 | 0.577 | 1.140 |

### 45. ABARES sentence in National multi-year maps (EDIT)
**Find:** "The ABS state totals are lower than ABARES in every season, at 0.62 to 0.85 of the ABARES area for the three groups combined."

Those ratios are mapped area over ABARES (`MULTIYEAR_NATIONAL_SUMMARY.md`), not ABS over ABARES. ABS and ABARES national totals differ by a median of only 6.8%.
> Nationally, mapped classified area is 0.62 to 0.85 of the ABARES sown area for the three groups combined (Fig. 7a). Most of the shortfall is cereal, at 0.56 to 0.78 of ABARES. Across the nine seasons, mapped national area tracks ABARES with r = 0.90 for cereal, 0.83 for canola and 0.62 for legume.

### 46. "[I didn’t realise how much we were underpredicting cereals compared to ABARES, I wonder if that’s more due to abstained polygons or unsegmented paddocks…]" (EDIT)
**Answer.** For 2024 the gap can be sized, but not fully explained, by abstained polygons.

Nationally, classified area is 19.6 M ha against 24.4 M ha from ABARES, a gap of 4.8 M ha. In the same map, abstained polygons cover:
- 4.6 M ha of `unsegmented_blob` (polygons over 300 ha)
- 7.3 M ha of `no_crop_signal`
- 0.7 M ha of `too_few_observations`
- 0.8 M ha of `area_below_min`

By state (`GDOC_COMMENT_ANALYSES.md`, 2024):

| state | classified | ABARES | gap | blobs | no_crop_signal |
|---|---|---|---|---|---|
| Western Australia | 5.59 | 8.52 | 2.92 | 1.21 | 1.66 |
| South Australia | 2.04 | 3.82 | 1.78 | 0.54 | 1.15 |
| Victoria | 3.38 | 3.64 | 0.26 | 0.43 | 1.08 |
| Queensland | 1.33 | 1.53 | 0.20 | 0.77 | 1.40 |
| New South Wales | 7.17 | 6.83 | -0.35 | 1.65 | 2.00 |

(M ha)

The shortfall sits in Western Australia and South Australia. There, blobs plus `no_crop_signal` (2.87 and 1.69 M ha) about equal the gap. Both states have large fields, which SAM tends to merge into blobs. 2024 was also a poor season in South Australia (ABARES cereal yield 1.42 t/ha), and stressed crops have lower NDVI amplitude.

How much of the blob area is crop cannot be read from the map, because 93% of blobs have no NDVI amplitude. Land inside the tiles with no polygon at all (129 M ha of tiles against 33 M ha of polygons) may also hold crop, but most of it is not cropland.

The one change that would test this directly is re-reading Sentinel-2 for the blobs to get their amplitude. That costs roughly one predict pass, about 500 SU for one season. I can scope it if you want.

Suggested text, straight after the sentence in item 45:
> The shortfall is largest in Western Australia and South Australia. In 2024, unsegmented polygons over 300 ha covered 4.6 M ha nationally and polygons below the presence gate 7.3 M ha. Together these exceed the 4.8 M ha gap to ABARES.

On the "make this clearer earlier" part: items 4 and 12 put the under-call in the Abstract and Background.

### 47. Sentinel-2B (EDIT)
**Find:** "due to the Sentinel-2B satellite not being operational yet"

Sentinel-2B launched in March 2017 and began delivering imagery partway through that season, so "not operational yet" overstates it. I have not checked the first date in DEA's `ga_s2bm_ard_3` collection, so check that before stating a month.
> because Sentinel-2B only began acquiring imagery partway through the 2017 season

---

# Data Availability, Code Availability, other

### 48. Code Availability (EDIT)
**Find:** "the two yield models (cereal_yield.joblib and legume_yield.joblib)"
> the cereal yield model (cereal_yield.joblib)

### 49. "AI Usage Statement? (Claude Code & Night Owl Research Agent (NORA))" (DECIDE)
Nature Portfolio journals do not accept an AI tool as an author. They ask for any use of large language models to be documented in the Methods, except for copy editing. Check the current Scientific Data guidance before submission. A draft:
> Claude Code (Anthropic) was used through the Night Owl Research Agent to write and run analysis code and to draft parts of the text. All code, results and text were checked by the authors.

Header note: the Earth Engine viewer script now covers 2017-2025 (commit `b5cc1ed`). The 2017-2023, 2025 and consensus assets are private until GRDC has reviewed the paper, so the public app still shows 2024 only.

### 50. References, "[I haven’t read these yet.]" (EDIT)
**Fill the XXX DOIs:**
- ABARES (2024): doi:10.25814/w175-xh85 (from the NLUM v7 metadata)
- Sulik and Long (2016): doi:10.1016/j.rse.2016.06.016
- Tian et al. (2022): doi:10.3390/rs14051113

**Add:**
- Ferreira, L.B., Martins, V.S., Aires, U.R.V., Wijewardane, N., Zhang, X. and Samiappan, S. (2025). FieldSeg: a scalable agricultural field extraction framework based on the Segment Anything Model and 10-m Sentinel-2 imagery. *Computers and Electronics in Agriculture*, 232, 110086. doi:10.1016/j.compag.2025.110086
- ABARES (2026). Australian crop report: June 2026, state crop data. Australian Bureau of Agricultural and Resource Economics and Sciences, Canberra.
- Knapp (2016), for SPREAD II, if you keep the NLUM method sentence (item 7). I have not looked up its details.

**Still XXX:**
- ABARES (2025), including a DOI or URL
- GRDC NVT protocols
- PaddockTS

**Worth reading first,** because a claim rests on them:
- Boogaard et al. (2023): WorldCereal's Australian gap (item 6)
- Olofsson et al. (2014): no confidence intervals (item 26)
- Ferreira et al. (2025): new, item 17

The Sharma and Al-Shammari numbers in item 8 were checked against the PDFs in July.

### 51. Figure 3, caption and image (EDIT)
**Find:** "Each cell shows the most common class among its classified polygons, and grey cells hold no classified field."

**Why.** The cereal colour is now a red-brown, since the old brown shared its hue with the canola yellow and the two blended into tan at 3 km. The cell rule also changed: canola and legumes are minorities almost everywhere, so under a strict majority they showed as faint speckle. A cell now takes canola or legume once that class reaches a quarter of its classified polygons, with canola taking precedence where both do. Replace the image with `output/figures/Fig03_national_map.png` and the caption with:
> **Figure 3.** The 2024 national map on a 3 km grid. Each cell shows the most common class among its classified polygons. Canola and legumes are minorities almost everywhere, so a cell takes either class once it reaches a quarter of the cell's classified polygons. Grey cells hold no classified field.

Figures 1, 5, 6 and 7 also carry the new cereal colour and need their images replaced. Their captions are unchanged.
