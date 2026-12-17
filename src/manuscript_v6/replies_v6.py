"""Replies to Chris's v5 comments (2026-12-11 to 2026-12-14) and the reason text for each kind of v6 change.

REPLIES keys are docx comment ids of the thread heads in the v5 export (output/manuscript_scidata/v6_tracked/
v5_open_threads.txt, from open_threads.py). REASONS keys are the reason labels in build_v6.EDITS. Detail lives in
output/manuscript_scidata/V6_CHANGES.md. Replies that depend on background work (cadastres, digitised outlines,
field-layer gallery and alternative matching) are filled from AGENT_REPLIES in build_v6.py.
"""

AGREEMENT = 'Papers/RS25-06 C Bradley_ANU_NVT Resource Sharing Agreement - signed.pdf'

REASONS = {
    'baseline': 'your placeholder "compared to XXX and XXX using state-year averages", filled with the '
                'spatial-transfer R² of a year-and-state mean (cereal 0.294, legume 0.133).',
    'wc_census': 'your comment, all 1,009,494 centroids in place of the 250,000 sample (one job, about 0.3 SU). '
                 'Numbers from output/WORLDCEREAL_COMPARISON_2021_9km_census.md.',
    'ftw_nvt': 'your comments on this paragraph. The boundary checks use no NVT data, so the trial-point '
               'comparison is removed and a placeholder marks the digitised-outline check that replaces it.',
    'boundary_tv': 'your comment "Not a useful comparison". The trial-point results are removed and a placeholder '
                   'marks where the digitised-outline scores will go.',
    'hand_review': 'your comment, the hand review also set the 10 ha rule, so the sentence now comes before it.',
    'repeat': 'your question. Data sources already says the maps were compared with ABS by SA2, so this '
              'sentence keeps only what is new here.',
    'field_method': 'your comments on this paragraph. "Edge" and "segmented" now say what they mean (on a polygon '
                    'outline, on or inside a polygon), "expanded" replaces "grown", one sentence says what the '
                    'watershed does, and the new method figure (Fig. 3) is cited.',
    'fig3_hdr': 'your comment, the national map is now the version in your HDR presentation (2025, most common '
                'class per 3 km cell, Yorke Peninsula inset).',
    'renumber': 'figures renumbered in order of first mention, after adding the method figure (Fig. 3) and moving '
                'the field-layer example next to Product 2 (Fig. 5).',
    'fig_move': 'your question on why the figure was far from the text. It now sits after this paragraph.',
    'grdc': 'your comment. Clause 3.2(g) of the NVT agreement bars presenting NVT Data in a way that detracts from '
            'its reliability, so the label-error sentences are withdrawn. The new sentences state our assumption '
            'and cite protocol section 8.8. The area sentence stays deleted, since it judges polygons with NVT data.',
    'yield_short': 'your comments, about four sentences under 25 words ending on the one you liked, and the likely '
                   'reason the map sits above ABARES (NVT protocols section 6.4).',
    'appendix': 'your preference for appendices over supplementary material.',
    'table_whole': 'your comment, the table is replaced whole (one deleted table, one inserted table) so it can be '
                   'accepted in one go. The values are the ones suggested earlier.',
    'flowchart': 'your comment asking for a flowchart of the field-layer method.',
    'fig8_redraw': 'your comment on Fig. 8: every polygon state now has its own fill and the grey is darker than '
                   'the background.',
}

REPLIES = {
    # TODO list, 2026-10-19
    0: 'Status on 14 Dec. 0. The second shelterbelts paper is tracked in the projects tracker. 1. The trial-point '
       'FTW comparison is out (your comment) and a check against digitised outlines is being piloted. 2. '
       'Shelterbelts now frame the Usage Notes, and you kept yield on 9 Dec. 3. Rotations: the field layer gives '
       'crop sequences for 877,804 fields (Technical Validation). 4. Smaller comments: this round answers 36 threads. '
       '5. The draft has not gone to GRDC yet.',
    # "compared to XXX and XXX using state-year averages"
    11: 'Filled in: 29% and 13%, the spatial-transfer R² of a year-and-state mean (cereal 0.294, legume 0.133).',
    # CSIRO field boundaries paper
    16: 'Done. It is Diakogiannis et al. (2026), "Tackling fluffy clouds: robust agricultural field boundary '
        'delineation from Sentinel-1 and Sentinel-2 satellite image time series", RSE 347, 115695. It is cited with '
        'ePaddocks in Background, and its DOI resolves to your link.',
    # ABARES and ABS independence, give me the link
    17: 'Here is the page: https://www.agriculture.gov.au/abares/research-topics/agricultural-outlook/australian-crop-report '
        '(it answers automated reads with 403). Its methodology or "about the report" link should say how ABARES '
        'estimates state area, whether it revises its figures to ABS, and what the s and f flags mean. Paste the text '
        'in a reply and I will add it. Saved as a standing preference: when a page blocks me, I give you the link.',
    # explain ABS and ABARES in more detail
    20: 'ABS (2025) is the 2023-24 Broadacre Crops methodology: '
        'https://www.abs.gov.au/methodologies/australian-agriculture-broadacre-crops-methodology/2023-24. Read '
        '"Data sources > Satellite derived crop mapping", "Scope and coverage" and "Data limitations". Digital '
        'Agriculture Services classify crops from satellite imagery, and ABS sums the mapped area by mesh block up to '
        'SA2. Where the maps do not reach, area is levy production divided by yields from similar climates. '
        'Production comes from DAFF levy returns. ABS says the crop mapping "is assumed to be correct" and its errors '
        '"are not measured". So the ABS SA2 areas are a satellite model output with unmeasured error, like ours. '
        'ABARES blocks automated reads, so its method is still open (link in the ABARES thread).',
    # FTW at the 557 NVT trial sites
    25: 'Agreed. The trial-point comparison is out of Methods and Technical Validation, and the boundary checks now '
        'use no NVT data (digitised outlines and cadastre lot lines, see the threads below). A placeholder marks where '
        'the results go. One NVT link remains for a polygons-only release: the 0.35 presence gate was fitted on '
        'trial fields. A polygons-only release could ship every segmented polygon with ndvi_amp and no gate.',
    # hand review before the 10 ha rule
    30: 'Yes. It now comes before the 10 ha rule: "The matching rules and filters were chosen from a hand review of '
        '100 sample sites."',
    # are you no longer using tracked changes?
    33: 'They were tracked. In v5 this paragraph had three Claude v5 changes (legume yield added, "No calibration was '
        'applied." deleted). They no longer show because they were accepted in this doc, and Google keeps no record '
        'of who accepted. The comment you replied to is my v4 "Why:" note from 9 Dec, which stayed after its change '
        'was accepted. To avoid this, v6 drops my old "Why:" comments whose changes are settled or withdrawn (8 of '
        'them), and '
        'every v6 edit is a tracked change with its own "Why:" comment. Saved as a standing rule.',
    # other model improvements < 1 KSU before the re-score
    35: 'Four ideas. Each is a training-only test on the existing trial rows, about 1-5 SU, so all four are well '
        'under 1 KSU. (1) Season rainfall and temperature from SILO for yield. The model misses droughts such as '
        'NSW 2018. (2) Whole-season sums of each index (area under the NDVI and CFI curves), which trees approximate '
        'poorly from 13 bins. (3) Season-relative features: each index minus its tile median that season. The '
        'phenology pilot found pooled seasons lost up to 0.2 J of separation. (4) Last season\'s mapped class as a '
        'classifier feature, since canola rarely follows canola. Already tried without gain: tuning, random forests, '
        'extra trees, logistic regression, Presto and Sentinel-1. Say which to run and I will test them before the '
        're-score.',
    # repeating ourselves?
    39: 'Partly. Data sources already says the maps were compared with ABS by SA2 for 2022-2024, so this sentence '
        'now gives only what is new here: 2024 and the 151 well-covered SA2s. The 2022 and 2023 repeats are under '
        'Multi-year processing.',
    # WorldCereal all 1M
    41: 'Done: all 1,009,494 centroids, one normalbw job of 13 minutes (about 0.3 SU). Agreement is unchanged at '
        '81.6%. Abstained 86.1% no-crop (was 86.2%), classified 75.7% crop (was 75.5%), and 62.4% of the 288,854 '
        'cereal centroids are wintercereals (was 62.5%). The abstract keeps 76%. Report: '
        'output/WORLDCEREAL_COMPARISON_2021_9km_census.md.',
    # edge vs segmented
    47: 'They differ. "Segmented" meant the pixel lay on or inside a polygon that season. "Edge" means it lay '
        'on a polygon outline. A boundary must be an edge in at least a quarter of the seasons it lay on or inside '
        'a polygon, so a fence seen in 2 of 8 such seasons counts and one seen in 1 of 8 does not. Reworded to '
        'say "on or inside a polygon", and Fig. 3 labels the counts the same way.',
    # explain watershed
    48: 'Think of the edge-season count as terrain: persistent fence lines are ridges and field interiors are '
        'valleys. Each seed (a block of at least 50 interior pixels) is a pool in a valley. The watershed floods '
        'outward from all seeds at once, lowest ground first, and each pixel joins whichever pool reaches it first. '
        'Pools meet on the ridges, so every pixel between seeds gets a field and the boundaries fall on the edges seen '
        'in the most seasons. The new method figure (Fig. 3) shows each step.',
    # growth
    49: 'Watershed polygon growth. Changed to "expanded".',
    # Fig 3 from the HDR presentation
    50: 'Replaced with the HDR version (output/figures/Fig03b_national_map_majority_2025.png): 2025, most common class '
        'per 3 km cell with no minority override, and a Yorke Peninsula inset of individual fields. The caption and '
        'the Data Records sentence now say 2025. It is now Fig. 4, after the new method figure.',
    # why is the figure so far away
    52: 'It sat after the multi-year results. It now follows this paragraph as Fig. 5, and the figures are renumbered '
        'in order of first mention. The method diagram is the new Fig. 3 at the end of Methods.',
    # model release clause
    56: 'No clause names models, so this is a risk judgement. The clauses that bear on it ('
        + AGREEMENT + '): 3.2(e) no publishing or sharing of NVT Data or any part of the NVT Dataset without written '
        'consent. 3.2(h) no providing NVT Resources to a third party. 3.2(c) with the Commercial Use definition (b) '
        'and (d): no licensing others to use a product "derived from the NVT Resource" for commercial gain without '
        'consent. 3.3(k): GRDC approves every publication. The case for maps over models: (1) the maps are the fixed '
        'output GRDC reviews under 3.3(k). A model is a reusable tool anyone could run on new seasons and places, '
        'outside the approved Research. (2) A fitted tree model stores splits and leaf values learned from trial '
        'records, and the yield model\'s leaves are averages of trial yields, so many queries can recover '
        'approximate trial yields (close to 3.2(e)). The maps hold no trial location or yield. Both still need '
        'GRDC\'s consent for CC BY under 3.2(c), since the maps are also derived from NVT. Simplest is to ask GRDC '
        'about maps and models together in the approval email, and release the models if they agree.',
    # GRDC naming of crop groups
    57: 'Partly made up. The NVT data has crop names only (Crop.Name such as Barley, CropTypeName such as Feed or '
        'Malt), with no group column. The NVT protocols group crops as "Cereals", "Pulses" and "Canola", for example '
        'site names "Beckom Cereals" and "Beckom Pulses and Canola" (section 8.16). ABS and ABARES use cereals, '
        'oilseeds and pulses, with lupin as a pulse. "Legume" is ours. "Pulses" would match GRDC, ABS and ABARES. It '
        'means renaming the Legume class in the data and the text, so I have left it for your call.',
    # GRDC agreement and data quality
    61: 'Confirmed. Clause 3.2(f): do not "publish information that may be deemed contradictory to NVT and the '
        'results and information that the NVT program publishes". Clause 3.2(g): do not "present any NVT Data in a '
        'way that could be construed as misleading or biased or would otherwise detract from the value and '
        'reliability of the NVT Data". So both label-error sentences are withdrawn. On the protocols (v2.3): 8.8(1) '
        'says trials "should be sown to germinate within +/- five days of the same surrounding crop type", with '
        'exceptions for early and long season wheat and "unless agreed by the NVT Manager". 8.8(1)(a) waives it when '
        'the grower\'s crop is sown in unsuitable conditions. 6.4(4) only says it "is recommended" that the field is '
        'in the same rotation phase. 6.3(2)(f) asks for co-located pulse trials to sit in a lentil field "if '
        'possible". Rules that are absolute say "must". The new sentences state our assumption and cite 8.8 without '
        'judging NVT data.',
    # Cal and Fran, 18 Sep (answered in the thread beside it, 57)
    59: 'Both are answered in the thread beside this one. Cal: the nine-crop confusion matrices, in percentages, are '
        'Fig. A1 in the Appendix. Fran: GRDC, ABS and ABARES all say pulses, so renaming Legume to Pulses would match '
        'them. That rename is your call.',
    # tables: recreate whole
    64: 'Done: Table 4 is now one deleted table and one inserted table, so one accept does it. Table 5 had two '
        'changed header cells and is replaced the same way. Saved as a standing rule for tables.',
    66: 'Done, see the reply on the table header.',
    67: 'Done, see the reply on the table header.',
    68: 'Done, see the reply on the table header.',
    # higher yields due to trial management
    75: 'Added, with the protocol\'s reason: trials can get more weed, disease and pest control than the surrounding '
        'crop (GRDC, 2026, section 6.4). The offset is large and consistent: the map is above ABARES in all 45 '
        'state-seasons, by a median of 1.5 t/ha (0.3 to 2.7). A second likely cause, which the text leaves out: failed crops '
        'fall below the presence gate, so map yield averages the crops that survived. That would also explain the '
        'missed droughts such as NSW 2018.',
    # reduce to about 4 sentences
    76: 'Done: five sentences of 25 words or fewer, ending on this one. Dropped: the % of median yield, the national '
        'r² of 0.74 and the NSW 2018 numbers.',
    # nice graph
    78: 'Thanks.',
    # not a useful comparison
    92: 'Agreed and removed, with the Methods sentences (see the FTW thread in Methods). A placeholder marks where the '
        'digitised-outline scores will go.',
    # Earth Engine space
    100: 'Yes, in ee-christopher-bradley: 237 of 268 GB used, so about 31 GB free (christopher-bradley-phd has about '
         '12 GB). One season of crop polygons takes 0.93 GB in Earth Engine, so nine seasons plus the field layer '
         'need roughly 10-11 GB. The upload is one copyq job per season with upload_polygons_to_gee.py, about 1 SU in '
         'all. One decision first: a public app may count as a publication of the Research under clause 3.3(k), '
         'even without crop names. The polygons use no NVT data but the presence gate does, so I would upload every '
         'segmented polygon with ndvi_amp and no gate. Shall I start a private upload?',
    # license in repo
    103: 'Yes: ' + AGREEMENT + ' (on gadi). Its title is "NVT Resource Sharing Licence Agreement", which is what the '
         'suggested text says. Clauses 3.2(e) and 3.2(h) bar publishing NVT Data or passing NVT Resources to third '
         'parties without GRDC\'s written consent, so "the authors cannot share them" is right.',
    # appendices
    113: 'Changed to an appendix: the heading, Fig. A1 and the in-text mention. Saved as a preference.',
}
