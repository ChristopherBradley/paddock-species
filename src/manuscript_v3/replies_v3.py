"""Short replies to every open comment thread in the v2 doc, and new comments, for build_v3.py.

Keys are the docx comment ids of the thread roots (see dump_threads.py). Detail lives in the output/ reports named in
each reply.
"""

REPLIES = {
    0: 'v3 status. 0: the paddock layer and the boundary-shelter numbers are written so the shelterbelts papers can use '
       'them. 1: FTW now compared one season at a time and against farmer-drawn outlines (new "Field boundaries" '
       'section). 2: abstract and Background toned down, yield removed, shelterbelts in Background and a new Usage '
       'Notes section. 3: rotations from the new paddock layer. 4: all other comments answered below. 5: still to do, '
       'see the next-steps comment on the title.',
    8: 'Yield is removed from the text, the attribute list and Table 6/Figure 6 in this version. The paddock layer now '
       'does what Justin suggested: one set of paddock outlines carries a label for every season back to 2017. Splitting '
       'NoCrop into bare fallow and green pasture is listed as a next step.',
    40: 'The paddock layer replaces this. Its outlines come from boundaries seen in several seasons, so this sentence '
        'no longer applies. Fig. 8 shows the outlines over nine seasons.',
    36: 'Added a purpose sentence to Product 2, and the two products are now described at the end of Background. '
        'Product 2 is now the multi-year paddock layer, for analyses that follow a paddock through time.',
    32: 'Yield is removed in v3, so this sentence is gone. For the record: all nine indices (153 features) raised '
        'spatial R² only from 0.526 to 0.564.',
    33: 'Yield is removed in v3. You were right that trials out-yield the paddocks around them (median 5.15 t/ha against '
        'an ABS average of 3.22 t/ha in 2022), which is why the factor was needed.',
    1: 'Yield is removed in v3, so this goes. If it comes back in a later paper, "satellite-derived yield index" fits '
       'your point.',
    2: 'Done with the new paddock layer (Technical Validation, multi-year section). Canola is followed by cereal in 79% '
       'of cases. Continuous cereal is the most common three-season run (24%). Half of paddocks seen in five or more '
       'seasons grew two crop groups and 37% grew all three. Legume share rose from 5.5% of cropping paddocks in 2019 '
       'to 13.5% in 2025. Detail in output/PADDOCK_LAYER.md.',
    34: 'Kept here and removed from the attribute list wording.',
    11: 'Expanded in Methods: probability of each commodity in every 250 m cell, made by spreading the 2020-21 ABS '
        'census across agricultural land with MODIS vegetation profiles and climate layers.',
    4: 'Year-to-year change is in Fig. 7. Mapped national area tracks ABARES across the nine seasons with r = 0.90 for '
       'cereal, 0.83 for canola and 0.62 for legume (added to the text).',
    17: 'Yield is removed in v3, so this no longer applies.',
    18: 'Defined now as the share of classified area in each crop group. Canola is actually under-called (14% of '
        'classified area against 19% in ABS in 2024) and legume over-called. A flowering check found 2.0-4.6% of canola trial '
        'fields were probably not canola, so label error is small. See the reply on 3,925,186 for the legume excess.',
    10: 'Cited in Background as Diakogiannis et al. (2026), with Waldner and Diakogiannis (2020). Please check the title '
        'in the reference list. My view on whether to compare with ePaddocks is in output/EPADDOCKS_ASSESSMENT.md: cite '
        'it, and score a free sample against the same farmer outlines if CSIRO will share one. Rebuilding it is not '
        'worth it.',
    14: 'Elaborated: Sharma 93% in unseen seasons; Al-Shammari 87-99% at unseen sites and 70-92% in unseen seasons.',
    15: 'Reworded to "classified maps or training data". I also suggest rejecting the inserted "planting and harvest '
        'dates nor yield estimates", since yield is out of v3 and the dataset gives no dates either.',
    16: 'Reworded along your lines: "field boundaries ... with the crop group grown in each field from 2017 to 2025". '
        'Justin\'s "time lapse data" insertion now follows "Sentinel-2 imagery", so I suggest rejecting it.',
    23: 'Methods now call ABS and ABARES comparison series, and the subsection is "Comparison protocol". "Validated" is '
        'kept only for the farmer-drawn boundaries.',
    31: 'Filled in: 543 trials, 25% of the 2,194.',
    20: 'Clarified: the abstract and Background now give the 2024 crop area as a share of ABS sown area in the 151 '
        'well-covered SA2s (88% weighted by area).',
    26: 'Agreed. New Methods paragraph and "Field boundaries" results: FTW compared one season at a time, and all layers '
        'scored against 5,219 AgriWebb paddock outlines. Ferreira et al. (2025) is cited. Please check we can name '
        'AgriWebb.',
    27: 'Reworded: "segmented by SAMGeo as its own polygon".',
    29: 'Named in place: "three groups (canola, cereals and legumes)".',
    28: 'Added: the protocol asks for the surrounding paddock to be sown to the same crop within about five days '
        '(section 8.8). The two-week figure was from an older version.',
    41: 'Cal: added as Supplementary Fig. S1, row percentages. Fran: ABS and ABARES call the group "pulses" and include '
        'lupin, so "cereals, oilseeds and pulses" would match. I used it in Background. Renaming the class labels '
        'throughout is your call.',
    35: 'Replaced with the November redraw (darker canola yellow, dark red-brown cereal).',
    44: 'Done: ABS and ABARES are comparison series throughout, and the ABS calibration went with the yield section.',
    6: 'Toned down: "first" is gone and the abstract now leads with the shelterbelt purpose. Tim\'s idea is now a '
       'result: 1.1 to 1.4 million km of paddock boundary without tree cover (Usage Notes, Fig. 10).',
    38: 'Done as output/CONSENSUS_IOU_GRID.md (IoU 0.5-0.9 by 2-9 seasons, with gpkgs). At IoU 0.5, 1.02 M fields recur '
        'in at least two seasons. The paddock layer now does the job of Product 2 (1.83 M paddocks).',
    22: 'Added as Fig. 8, one 4 km window over nine seasons with the paddock-layer outlines.',
    43: 'Partly. In 2022 the canola shortfall against ABS (1.0 M ha) explains about half of the legume excess (2.1 M ha). '
        'The rest is likely pasture or cereal called as legume.',
    42: 'Added as Supplementary Fig. S1 (both splits, row percentages).',
}

NEW_COMMENTS = [
    ('Field boundaries and crop groups across the Australian cropping belt',
     'Claude v3. Every comment has a reply and every change is a suggestion by "Claude v3". Summary and next steps are '
     'in output/manuscript_scidata/V3_CHANGES.md. Main next steps: 1. decide on removing yield and on Product 2 = '
     'paddock layer; 2. redraw Fig. 1 (yield box) and Fig. 7b; 3. ask CSIRO for an ePaddocks sample; 4. check AgriWebb '
     'can be named; 5. add the 2026 season early 2027; 6. send to GRDC.'),
    ('A polygon was classified only if it passed four checks',
     'For John\'s inserted "X day annual window": the presence gate uses day 90 to day 350 of the year. Suggest '
     '"between day 90 and day 350 of the year".'),
    ('The nine national maps. (a)',
     'Figure numbers: Fig. 6 (yield) is removed; Figs 8-10 and S1 are new. Fig. 7b still uses the old consensus layer '
     'and should be redrawn from the paddock layer. Fig. 1a still has a cereal yield box to remove.'),
]
