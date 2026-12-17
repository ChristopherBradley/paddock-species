"""Replies to Chris's v3 comments (2026-12-09), the reason comment for each tracked change, and new comments.

REPLIES keys are the docx comment ids of the thread roots in the v3 export (dump_threads.py). REASONS keys are the
reason labels in build_v4.EDITS. Detail lives in output/manuscript_scidata/V4_CHANGES.md.
"""

REPLIES = {
    0: 'v3 changed the title for the GRDC framing (Justin\'s comment): it led with field boundaries and dropped the '
       'crop names, since the agreement covers shelterbelt research and crop-type mapping is the part GRDC is most '
       'likely to query. In v4 I withdrew that and suggest a smaller change: ", 2017-2025" in place of "at 10 m '
       'resolution". Every tracked change in v4 now has a Claude comment beside it, saying why and which comment or '
       'rule it follows.',
    20: 'Done. Justin\'s three paragraphs are out of the main text and quoted here so the ideas stay in this '
        'thread.\n\nJustin\'s text:\n{JUSTIN}',
    46: 'Reworded with ABARES as the actor: "ABARES made these surfaces by distributing the 2020-21 ABS agricultural '
        'census across agricultural land in each SA2, using MODIS vegetation profiles and climate layers."',
    19: 'Now one sentence: "Canola composition agrees with ABS within a median of 4-7%, and the map '
        'calls 88-96% of the sown area ABS records."',
    25: 'Agreed. v4 rebuilds every Claude suggestion as a word-level diff against your text, so unchanged words are '
        'no longer struck out and retyped. I also withdrew v3 rewordings that only changed style. Here only the '
        'commercial uses (market forecasting, input supply, which GRDC clause 3.2(c) covers) and the agency names '
        'change.',
    35: 'Partly. Neither study released maps, so neither released change over time, and neither estimated planting or '
        'harvest dates or yield. But the clause implies our dataset gives planting and harvest dates, which it does '
        'not. I would reject Justin\'s insertion, or keep only "nor yield estimates" now that yield is back.',
    18: 'Moved back to its place in your version, after the per-polygon attributes.',
    17: 'Moved to the end of the abstract, with Tim\'s boundary idea.',
    13: '"We present" is gone: the abstract now opens "We mapped canola, cereal and legume fields...". I added the '
        'rule to the corrections log of the writing style guide.',
    27: 'I think so. As far as I know NSW, Queensland, SA, Tasmania and Victoria publish cadastral parcels openly, '
        'and WA\'s Landgate cadastre may need a free account. That is roughly 15 M parcels and 10-20 GB, best fetched '
        'in copyq. The analysis would measure how much of the 1.74 M km of paddock boundary lies within 10-20 m of a '
        'parcel boundary, and how much untreed parcel boundary falls on cropping land. One caveat: a farm usually '
        'spans several lots, so many lot lines are internal fences and some are not fenced at all. A few SU and '
        'about a day of work. Shall I start with NSW as a pilot?',
    63: 'Done: Methods now describe the 153-feature model (spatial R² 0.564), with no calibration number. The '
        'released maps still carry the 51-feature yield, so they need re-scoring before release (output/NEXT_STEPS.md '
        'section 2, about 5.5 KSU, before the scratch inputs expire in mid-February 2027).',
    32: 'Yield is back in v4: Methods, the yield_tha attribute, a short Technical Validation section and a new Fig. 6, '
        'with the coarseness stated (r² 0.51 against ABARES state yields, mean absolute error 1.51 t/ha). "Or '
        'training data" added for John.',
    62: 'Done: no factor, a brief Methods paragraph, and Technical Validation gives r² 0.51 and a mean absolute error '
        'of 1.51 t/ha over 45 state-seasons, with the line plots as the new Fig. 6. I could not find the HDR slide '
        'file, so Fig. 6 is redrawn from the same map and ABARES sums (output/figures/v4/Fig06_yield_states.png). The '
        'error is mostly the trial-scale offset: nationally the map follows ABARES across the nine seasons with '
        'r² 0.74, but it misses droughts (NSW 2018: 3.6 against 0.85 t/ha).',
    47: 'Removed: the AgriWebb methods, results, Fig. 9, data availability and acknowledgement sentences. The FTW '
        'comparison at the 557 trials stays. See my reply to John\'s segmentation comment for what that leaves.',
    86: 'Yes for crop type: Fig. 4 is predicted against actual on the 543 held-out trials, and "Map accuracy at trial '
        'sites" scores the final map at 533 trials (macro F1 0.898). For yield, the per-trial predicted-against-'
        'observed scatter exists (output/figures/yield_pred_vs_actual_9index_SENSITIVE.png), but it plots individual '
        'NVT yields, so I kept it out under the GRDC agreement. Its R² and RMSE are in the text.',
    24: 'One sentence again, with only the numbers filled in: 60.5 Mt (the ABARES 2024-25 winter crop, from its June '
        '2026 state data) plus "grains industry", "tonnes" and "and value".',
    4: 'OK. I withdrew the v3 deletion, so these notes stay until you remove them.',
    30: 'Not quite none. I queried the WorldCereal reference data repository today. It holds 16,315 Australian '
        'polygons, all from ABARES\'s Catchment Scale Land Use commodity mapping for 2018-2023, and none from GRDC. '
        'They were added in July 2025, after the 2021 maps were trained, so the 2021 product had almost no Australian '
        'training data. I kept your wording and only fixed the citation spelling.',
    51: 'Changed to "was closer to".',
    91: 'Added: Bradley, C. (2026). National Shelterbelt Structure and Extent in Australian Agricultural Landscapes '
        '2017-2025. TERN [data set]. doi:10.25901/9rcb-9m87.',
    90: 'Agreed, and it is mostly a parameter change. A pixel now becomes a fence when it is an edge in at least two '
        'seasons and in a quarter of the seasons that saw it. Dropping or lowering the quarter rule keeps more fences, '
        'so paddocks get smaller and each season\'s polygon covers whole paddocks. "Split" seasons (one paddock '
        'divided) then become rare, at the cost of more "merged" seasons and more small paddocks. A rebuild is about '
        '12 SU, then Fig. 8, the sequences and the shelter numbers are redone. I have not run it for v4. Say if you '
        'want it.',
    41: 'Done both ways: Background now names ABS and ABARES in one short sentence, and its comparison summary is cut '
        'to one sentence pointing to Technical Validation.',
    49: 'My view: John is right that a reviewer will ask, and with AgriWebb out the paper has no outline-level '
        'reference. What remains is the FTW comparison at 557 trials (FTW holds the trial point at 91% against '
        '63-73% for our maps, and its polygons are 1.5-2 times larger), the 3 km against 9 km test, and Ferreira et '
        'al. (2025), now cited in Methods. A reviewer-proof option is to digitise 200-300 cropping paddocks from '
        'high-resolution imagery at random points in the belt, and score SAM, the paddock layer and FTW against them. '
        'That is a day or two of digitising with no data-sharing issues. An ePaddocks sample from CSIRO would also '
        'serve.',
    31: 'Combined into one sentence.',
    71: 'Yes. This is the November redraw: a cell shows canola or legume once that class has a quarter of the cell\'s '
        'classified polygons, so both look more widespread than they are. With a strict majority the belt is almost '
        'all cereal. The caption now says it overstates them. A fairer option is three small maps of each group\'s '
        'share per cell. Say if you would like that instead.',
    26: 'Cut to three sentences: one on shelterbelt research with Cleugh et al. (2002), one on why crop type matters, '
        'and Tim\'s boundary idea.',
    54: 'Rewritten with a "because": "This neighbour carries the trial\'s crop, because NVT protocols ask for the '
        'paddock around a trial to be sown to the same crop within about five days." It sits right after the 10 ha '
        'replacement it justifies.',
    36: 'Done: "without crop types or yields", and "It is a proprietary product, sold by CSIRO for $4,500 for national '
        'coverage" ($1,500 per state). The price is from the CSIRO AgData Shop listing recorded in '
        'EPADDOCKS_ASSESSMENT.md, so worth checking before submission.',
}

REASONS = {
    'title': 'Why: the dataset now covers 2017-2025, and "10 m resolution" describes the imagery more than the '
             'polygons. Replaces the v3 title, which I withdrew (see my reply on your title comment).',
    'abstract': 'Why, in order: (1) "We present" removed (your comment). (2) The consensus layer is now the paddock '
                'layer, with its counts. (3) Agency names corrected. (4) ABS share and area in one sentence (your '
                'comment), with the area-weighted 88-96%, since the median ratio hides the under-call in heavily '
                'cropped SA2s. (5) Yield kept and called coarse (your comment). (6) "First publicly available" '
                'replaced by the shelterbelt purpose and Tim\'s boundary idea, at the end (Justin\'s and your '
                'comments). AgriWebb removed (your comment).',
    'grains': 'Why: (1) your comment: 60.5 Mt filled in (2024-25 winter crop, ABARES June 2026 state data, hence the '
              '2026 citation), plus "grains industry", "tonnes", "and value". (2) "&" to "and" (journal style). (3) '
              'Market forecasting and input supply removed: commercial use of NVT-derived data needs GRDC consent '
              '(agreement clause 3.2(c)). (4) ABS and ABARES cut to one short sentence, since Methods describes them '
              '(your comment on the ABS paragraph). This also fixes "Australia Bureau".',
    'shelter': 'Why: your comment. Cut from nine sentences to three, so the shelterbelt link is made once, with one '
               'citation.',
    'products': 'Why: (1) citation spelling, Boogaard. (2) Your comment: the two accuracy sentences in one, and "above '
                '90%" was wrong for Al-Shammari\'s unseen seasons (70-92%). (3) John\'s comment: "or training data". '
                '(4) Your comment: FTW and ePaddocks have no crop types or yields, and ePaddocks is proprietary at '
                '$4,500 national (CSIRO AgData Shop, recorded in EPADDOCKS_ASSESSMENT.md; check before submission).',
    'release': 'Why: John\'s comment on Product 2 asked what each product is for. Your yield sentence is kept now '
               'that yield is back.',
    'bg_summary': 'Why: your comment on the ABS paragraph in Methods. This summary repeated Methods and Technical '
                  'Validation, so it is cut to a pointer. The AgriWebb sentence goes too (your comment).',
    'region': 'Why: grammar ("cover 129 M ha region").',
    'datasources': 'Why: (1) your comment: no personified "surfaces spread", ABARES is the actor. (2) "independent" '
                   'dropped, since NLUM also chose the tiles. (3) The tree cover layers are used in Usage Notes, '
                   'cited to the TERN deposit.',
    'closer': 'Why: your comment, "closer to" instead of "better matched".',
    'ftw_methods': 'Why: answers your bracket "[Need more details and example comparisons with the fields of the '
                   'world dataset]" with how the season-matched comparison was done. AgriWebb removed (your '
                   'comment). Ferreira et al. (2025) is from John\'s comment.',
    'labelling': 'Why: (1) John\'s comment, "segmented ... as their own polygons" for "found". (2) John\'s and your '
                 'comments: the five-day rule with a "because", after the 10 ha replacement it justifies.',
    'groups': 'Why: John\'s comment. Names the three groups in place.',
    'classification': 'Why: John\'s comment, fills the (X%) placeholder. The spatial split was not described in '
                      'Methods.',
    'yield_methods': 'Why: your comments. Yield back, brief, with all nine indices (153 features) and no calibration '
                     'factor. Your "[Double check this]" was right: 153 features score 0.564 against 0.526. Note the '
                     'released maps still carry the 51-feature yield, so they need re-scoring before release '
                     '(NEXT_STEPS.md section 2). Sentinel-1 sentence dropped to keep it brief.',
    'abstention': 'Why: (1) grammar, the presence-gate sentence was missing "that". (2) Correctness: polygons removed '
                  'by the size filter never get an NDVI amplitude.',
    'comparison_heading': 'Why: your comment (and Justin\'s). ABS and ABARES are comparison series.',
    'protocol': 'Why: answers your bracket "I don\'t really understand this". The two-ways-of-computing-shares check '
                'is removed, with its two columns in Table 4. Defines crop composition and points to Table 5.',
    'worldcereal_methods': 'Why: correctness, WorldCereal was compared with the 2021 map (1,009,494 centroids). Your '
                           'bracket "might as well have just done all 1 million": 250,000 points give agreement '
                           'within about 0.2% (95% interval), so all 1 million would not change it. NLUM: '
                           'only the grazing check is kept (your bracket on the NLUM section).',
    'multiyear': 'Why: Justin\'s comment and your bracket. Product 2 is now the paddock layer, built from boundaries '
                 'that persist across seasons. The consensus layer stays only as a comparison.',
    'product1': 'Why: your comment. ABS is a comparison series.',
    'fig3': 'Why: your question "does this exaggerate legumes?". Yes, by design, and the caption now says so (see my '
            'reply on the figure).',
    'attrs': 'Why: correctness. no_crop_signal polygons also carry probabilities, and only polygons that reach the '
             'presence gate have ndvi_amp.',
    'yield_attr': 'Why: yield is back (your comment). yield_tha_calibrated was dropped from the GeoPackages on '
                  '2026-09-21, and no legume yield exists.',
    'product2': 'Why: Justin\'s comment. Product 2 is the multi-year paddock layer (output/PADDOCK_LAYER.md).',
    'artefacts': 'Why: correctness and the GRDC agreement. Models trained on NVT data are not released (your '
                 'decision, 2026-09-21).',
    'clf_acc': 'Why: Cal\'s and Justin\'s comments. Points to the nine-crop confusion matrices.',
    'experiments': 'Why: answers your bracket "[idk if it\'s actually worth mentioning these other experiments]". '
                   'Kept, but in two sentences.',
    'map_acc': 'Why: answers your bracket "[idk how much I trust the training dataset]" by stating label error. The '
               '"91% within a factor of two of the recorded area" sentence is removed: I could not trace it in the '
               'code, and NVT records no paddock area. Restore it if you know its source.',
    'fig5_caption': 'Why: matches the November Fig. 5 redraw (one panel per crop group).',
    'abs_text': 'Why: correctness. The median SA2 ratio (1.10) hides an area-weighted under-call (0.88).',
    'worldcereal_tv': 'Why: your writing-style rule (no "rather than"), and says why the comparison uses 2021.',
    'nlum_tv': 'Why: answers your bracket on NLUM (250 m, and used as the mask). Only the grazing check is kept.',
    'yield_tv': 'Why: your comment. r² and mean absolute error against ABARES state-years, with the line plots as '
                'Fig. 6. These numbers come from the released 51-feature maps and change after the 153-feature '
                're-score. Calibration sentences removed (your comment).',
    'table6': 'Why: Table 6 and the old Fig. 6 stay out (results as figures). The R² and RMSE are in the text, and '
              'the new Fig. 6 below carries the state comparison.',
    'fig6': 'Why: your comment asked for the HDR line plots. Drawn by output/figures/scripts/Fig06_yield_states.py.',
    'multiyear_tv': 'Why: correctness. The old sentence called the mapped ratio an ABS ratio (0.62-0.85 is mapped '
                    'area over ABARES). Adds the national r with ABARES for Justin\'s question.',
    'sequences': 'Why: Justin\'s rotation comment. Sequences now come from the paddock layer.',
    '2017': 'Why: correctness. Sentinel-2B began acquiring in mid-2017, partway through that season.',
    'cereal_short': 'Why: answers your bracket on the cereal under-call, with where the missing area sits.',
    'fig8': 'Why: Justin\'s request for a time series of one location.',
    'boundaries': 'Why: your TODO item 1 (more FTW comparisons), season-matched. The AgriWebb paragraph and figure '
                  'are withdrawn (your comment).',
    'usage': 'Why: your TODO item 0 and Tim\'s idea. Shows how the layers serve the shelterbelt analyses. v4 adds '
             'the TERN citation, a yield caution, and renumbers the figure (old Fig. 9 removed).',
    'data_avail': 'Why: Product 2 renamed, GRDC request route, and the AgriWebb sentence removed (your comment).',
    'code_avail': 'Why: models are not released (GRDC agreement). Yield calibration and the consensus layer are '
                  'replaced by yield estimation and the paddock layer.',
    'ack': 'Why: the GRDC acknowledgement wording is mandated (agreement clause 3.4(a)(1)). AgriWebb thanks removed '
           '(your comment).',
    'ai': 'Why: Scientific Data asks for an AI usage statement.',
    'refs_bracket': 'Why: your bracket "[I haven\'t read these yet.]" removed so no brackets are left.',
    'refs': 'Why: DOIs, and references for citations added in v3.',
    'tern': 'Why: your comment. The TERN deposit is published (doi:10.25901/9rcb-9m87, as cited in the ESSD draft).',
    'diakogiannis': 'Why: title, authors and DOI confirmed on Crossref.',
    'supp': 'Why: Cal\'s and Justin\'s comments. Nine-crop confusion matrices as row percentages.',
    'table4': 'Why: goes with the Comparison protocol change. The diluted share and absorbed columns belonged to the '
              'removed check. After accepting, delete the two empty columns.',
}

NEW_COMMENTS = [
    ('Mapping Canola, Cereal and Legume Fields across Australia',
     'Claude v4. Every suggestion is now a word-level change against your text, with a "Why:" comment beside it. '
     'Main changes: yield back (153 features, no factor, new Fig. 6), AgriWebb out, Justin\'s notes moved to a '
     'comment, notes block kept. Summary and next steps: output/manuscript_scidata/V4_CHANGES.md.'),
]
