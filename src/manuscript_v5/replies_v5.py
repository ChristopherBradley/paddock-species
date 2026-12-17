"""Replies to Chris's v4 comments (2026-12-10) and the reason text for each kind of v5 change.

REPLIES keys are docx comment ids of the thread heads in the v4 export (output/manuscript_scidata/v5_tracked/
v4_threads_print.txt, from dump_threads.py). REASONS keys are the reason labels in build_v5.EDITS. Detail lives in
output/manuscript_scidata/V5_CHANGES.md.
"""

# John's "X day annual window" placeholder in the abstention rules, from predict_tile.py (filled after the code check)
WINDOW = 'between day 90 and day 350 of the year'

REASONS = {
    'field': 'your comment on the abstract, "field" throughout in place of "paddock".',
    'abs_canola': 'your question "Is this correct?". 4-7% is the median difference in canola share across SA2s, one '
                  'median per season for 2022-2024, and "differs" follows your comment on "error".',
    'yield_r2': 'your comment, report the R² values. These are the spatial-transfer R² of the cereal (0.564) and '
                'legume (0.458) models.',
    'legume': 'your comment, legume yield is back.',
    'legume_methods': 'your comment, legume yield is back with its caveat. Numbers from output/YIELD_GROUP3_9INDEX.md.',
    'legume_tv': 'legume yield is back (your comment in Methods). Numbers from output/YIELD_GROUP3_9INDEX.md.',
    'respectively': 'your question. The figures are already tied to each study, so "respectively" pairs nothing.',
    'nlum': 'your comment, NLUM is the mask, so it is no longer a comparison product.',
    'abs_abares': 'your question on whether ABS and ABARES are independent. From the ABS 2023-24 Broadacre Crops '
                  'methodology and the ABARES crop report.',
    'one_sentence': 'your comment, the two ABS sentences combined into one.',
    'worldcereal': 'your question on "v100", which is WorldCereal\'s label for version 1.0.0.',
    'independent': 'your comment. ABS is not independent of the tiles NLUM chose, and the 3 km test was scored '
                   'against ABS.',
    'protocol': 'your question. NVT Protocols v2.3 section 8.8: "sown to germinate within +/- five days of the same '
                'surrounding crop type".',
    'review': 'your comment, moved before the rules and rephrased.',
    'window': 'your "claude?" on John\'s placeholder. predict_tile.py reads day 90 to day 350 (--doy default) and '
              'needs 10 clear observations (--min-obs).',
    'ndvi_all': 'your comment, every polygon carries ndvi_amp so users can choose a threshold later.',
    'each': 'your question. ABS publishes one sown area per SA2.',
    'difference': 'your comment on "error". ABS and ABARES are not truth, so "difference".',
    'abs_ref': 'the ABS methodology cited in Data sources.',
}

REPLIES = {
    # abstract, "cereals and legumes"
    4: 'Done. Legume yield is back in Methods (spatial-transfer R² 0.458, against 0.133 for a year-and-state mean), '
       'the yield_tha attribute, Technical Validation and Usage Notes, with the species-pooling caveat. The released '
       'maps do not carry legume yield yet. It comes with the 153-feature re-score (output/LAYER_PROVENANCE.md).',
    # field vs paddock
    5: 'Done: "field" throughout, including "field layer" for Product 2. PaddockTS and ePaddocks keep their names. '
       'Each changed paragraph has a short comment pointing here.',
    # "Canola composition agrees with ABS within 4-7% between years"
    6: 'Not quite. 4-7% is the median difference in canola share across the SA2s, one median per season (7.0%, 7.1% '
       'and 4.3% for 2022-2024). Suggested: "Canola composition differs from ABS by a median of 4-7% in 2022-2024". '
       'The 88-96% is right: it is the area-weighted ratio for the same three seasons '
       '(output/GDOC_COMMENT_ANALYSES.md).',
    # report the r2 values
    10: 'Done: "The cereal yield estimate explains 56% of the variation in trial yields at unseen sites, and the '
        'legume yield estimate explains 46%." These are the spatial-transfer R² values (0.564 and 0.458).',
    # rearrangement of the grains paragraph
    15: 'Mostly yes, the new lead-in gives the reason for mapping crop types. One suggestion I have not made as a '
        'change: the shelterbelt sentence sits between the research need and "However, no public dataset exists", '
        'so the paragraph changes topic and comes back. It would read straighter as the last sentence. The only '
        'tracked change here is "Paddock" to "Field".',
    # "respectively"
    23: 'No. Each figure is already tied to its study in the sentence, so "respectively" pairs nothing. Removed.',
    # Justin: do annual and state yield sums agree with published data
    28: 'Checked on the released maps (51-feature cereal yield, output/GDOC_COMMENT_ANALYSES.md). Nationally, yes: '
        'mapped cereal production (area times yield) follows ABARES across the nine seasons with r = 0.91, and is '
        'within 7% of ABARES in six of them. Part of that is two biases cancelling. The map calls 53-74% of the '
        'ABARES cereal area, and its trial-scale yield is 1.3-2.1 times the ABARES yield. It overshoots in the dry '
        'seasons, 2019 (38 against 26 Mt) and 2023 (46 against 38 Mt). By state, WA and SA production is 0.4-0.6 of '
        'ABARES because most of the missing area is there. Legume production can be checked after the 153-feature '
        're-score.',
    # Technical Validation in the appendix?
    31: 'Scientific Data requires Technical Validation as a main section of a Data Descriptor, so it stays in the '
        'main text. If you want it shorter, Tables 3-5 could move to the Supplementary Information. This sentence now '
        'lists ABS, ABARES and WorldCereal, since NLUM is no longer a comparison.',
    # are ABS and ABARES independent?
    38: 'Mostly separate sources, and neither is a count. Since 2022-23, ABS estimates crop area from satellite crop '
        'maps made by Digital Agriculture Services, plus levy records where the maps do not reach (ABS Broadacre '
        'Crops methodology, 2023-24). So the ABS series is itself a satellite model output. ABARES state figures are '
        'its own estimates from seasonal conditions and confidential industry contacts. I could not open ABARES\'s '
        'methodology page (it blocks automated reads), so whether ABARES benchmarks its history to ABS is '
        'unconfirmed. Added two sentences here and the ABS methodology to the references.',
    # combine into one sentence
    39: 'Done, joined with "and".',
    # John's segmentation thread: automatic digitising
    42: 'Yes. Plan: (1) 300 random points inside classified 2024 polygons, spread over the states. (2) A 1.5 km chip '
        'of recent high-resolution imagery around each (Esri World Imagery, about 0.5 m). (3) SAM with a point '
        'prompt outlines the field holding the point, and I check each outline against its chip and flag the bad '
        'ones. (4) You check the rest in QGIS (a GeoPackage plus PNG overlays), fixing or deleting. (5) The SAM '
        'annual polygons, the field layer and FTW are then scored against the checked outlines (IoU and boundary '
        'distance). Caveats: the imagery date differs from the season, so some fences will have moved, and Esri\'s '
        'terms need checking before outlines traced from its imagery are published. Not started yet.',
    # independent
    47: 'Right. "independent" is gone here too: "closer to the ABS area totals" (the 3 km test was scored with '
        'abs_compare.py against ABS). No other "independent" is left in the doc. The same check changed "error" to '
        '"difference" wherever the map is compared with ABS or ABARES (your comment on Comparisons).',
    # ground truthed polygons, cadastres
    49: 'Agreed, the trial-point test says little about outlines. Cadastres help only partly: lot lines follow some '
        'field boundaries, but many fields are subdivisions inside a lot and many lots hold several fields. So '
        'cadastres can say what share of our boundaries sit on a lot line, without giving whole field outlines. '
        'NSW, Victoria, Queensland and SA publish parcels openly (WA needs a Landgate account). Digitised outlines '
        'give whole fields (plan in my reply to John\'s segmentation thread). I suggest the digitised sample first, '
        'then the NSW cadastre as a second check. This paragraph stays until one of them exists.',
    # "about"
    54: 'No. Section 8.8 says "Trials should be sown to germinate within +/- five days of the same surrounding crop '
        'type". Reworded to that, without "about".',
    # move the 100-sites sentence
    55: 'Moved before the rules and rephrased: "Filters were then chosen from a hand review of 100 sample sites." '
        'One thing to check: the review I can find in the repo (output/REVIEW_CALIBRATION.md) sampled 96 trials and '
        'has verdicts on 60. If "100" refers to a different review, ignore this.',
    # potential issue
    56: 'No. John\'s comments on this paragraph were on "the three groups", which he did not follow until the next '
        'paragraph, and they are now named in place. Nothing on "A potential issue". If you want it tighter, the '
        'sentence could start "NVT sites often hold trials of several crops side by side".',
    # code set up for 153 features
    59: 'The text change is done. The code change is in progress: fit_yield_model.py gets the 153-feature pathway '
        'for cereal and legume models, predict_tile.py scores each class with its own model, and every output will '
        'record which classifier and yield model produced it. output/LAYER_PROVENANCE.md will list each released '
        'layer, the model that made it, and whether it needs re-running. All nine released maps need the re-score: '
        'they carry the 51-feature cereal yield and no legume yield (output/NEXT_STEPS.md section 2, about 5.5 KSU, '
        'before the scratch inputs expire around 2027-02-20).',
    # legume yield with its caveat
    61: 'Done: legume yield is estimated the same way from 490 trials (spatial-transfer R² 0.458 against 0.133 for a '
        'year-and-state mean, RMSE 0.84 t/ha), with the species mix as the caveat: "Note this means legume yield is '
        'the yield of a typical legume crop, whichever species was grown."',
    # "claude?" on John's X day window
    63: 'Filled from the code: "between day 90 and day 350 of the year", the same window as the feature bins '
        '(predict_tile.py --doy 90 350, --min-obs 10). It replaces John\'s placeholder, so his suggestion now shows '
        'as mine.',
    # ndvi_amp on every polygon
    67: 'Done in the text: back to "Every polygon carries its NDVI amplitude", and the ndvi_amp attribute says the '
        'same. The code change (ndvi_amp also on polygons abstained for size or too few observations) is in '
        'progress in predict_tile.py. The released maps carry ndvi_amp only on polygons that reached the gate, so '
        'every polygon gets it with the 153-feature re-score.',
    # each ABS sown area
    70: 'Right, it read as if ABS had one sown area. Now "against ABS sown area in each SA2 for 2024".',
    # error
    71: 'Agreed. "Error" becomes "difference" wherever the map is compared with ABS or ABARES: here, Table 5, the ABS '
        'and multi-year results and the yield comparison. "Error" stays only where there is a measured truth: RMSE '
        'against trial yields, label error and classification error.',
    # v100
    73: 'v100 is WorldCereal\'s label for version 1.0.0, the first and only release of the 2021 products ("ESA '
        'WorldCereal 10 m 2021 v100", Zenodo record 7875105). Written as "version 1.0.0" in Data sources and '
        'dropped here.',
    # NLUM year
    74: 'No, NLUM v7 is for 2020-21, so a matching comparison would use the 2021 map. It is moot now, since the NLUM '
        'comparison is removed (your next comment). NLUM still selects the tiles.',
    # NLUM not interesting
    75: 'Agreed. Removed the grazing check here, the composition comparison in Data sources, the NLUM paragraph and '
        'heading in Technical Validation, and NLUM from the summary sentence in Background. WorldCereal stays, since '
        'it is a different check (crop presence at the pixel level). Say if you want it out too.',
}
