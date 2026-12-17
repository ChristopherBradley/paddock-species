"""Captions for the two field-layer figures of v6 and the replies that depend on the v6 review work (imported by
build_v6.py).

CAP_METHOD goes under output/figures/Fig_field_layer_method.png (new Fig. 3, panels a-h), CAP_EXAMPLE under
output/figures/Fig08_field_layer_example.png (old Fig. 8, now Fig. 5). New paragraphs are not renumbered by
build_v6.py, so both carry their final numbers. E and I use the Methods wording: E = seasons a pixel lay on a
polygon outline, I = seasons it lay inside a polygon away from its outline. Captions drafted by the figure agent,
tightened to sentences under 25 words.

AGENT_REPLIES are keyed by thread-head docx id of the v5 export (see v6_tracked/v5_open_threads.txt).
"""

GALLERY = '/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/gallery'
ALT = '/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods'
DIGI = '/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/digitised_outlines'
CADASTRE = '/scratch/xe2/cb8590/cadastre'

CAP_METHOD = (
    "Figure 3. How the multi-year field layer is built, on a 2 km window in the Riverina, New South Wales (the "
    "south-east quarter of the window in Fig. 5). (a) The polygons of three of the nine seasons, filled as in Fig. 5. "
    "(b) Their outlines on the 10 m grid, widened by one pixel. (c) E, the number of seasons a pixel lay on a polygon "
    "outline. (d) E + I, where I is the number of seasons it lay inside a polygon away from its outline. (e) Boundary "
    "pixels, where E ≥ 2 and E ≥ (E + I)/4. (f) Seeds: groups of at least 50 connected pixels off the boundaries that "
    "lay inside a polygon in at least two seasons. (g) The seeds expanded by a watershed on E, over land inside a "
    "polygon in at least two seasons. Pixels join a seed in order of their E, so neighbouring fields meet along the "
    "outlines seen in the most seasons. Fields under 1 ha are dropped. (h) The label of each field in the same three "
    "seasons. White fields had a polygon over less than half their area that season.")

CAP_EXAMPLE = (
    "Figure 5. One 4 km window in the Riverina, New South Wales, through the nine seasons. Each season's polygons are "
    "filled by class. Grey marks polygons below the presence gate (no crop: fallow, pasture or a failed crop). "
    "Hatching marks other abstained polygons (under 5 ha, too few clear observations, or over 300 ha). White marks "
    "land with no polygon that season. Black lines outline the field-layer fields classified in at least two seasons, "
    "the same in every panel. White inside an outline is a field that no polygon covered that season. The last panel "
    "shows how many crop groups each field grew from 2017 to 2025.")

AGENT_REPLIES = {
    # digitised outlines (John's segmentation thread)
    21: ('Piloted on 30 points. The design for 300 is random points in NLUM cropping, stratified by state, with a '
         'fixed seed and known weights. Imagery is Esri World Imagery at 0.3-0.5 m, 19 of 30 chips from 2025-26. SAM '
         'drew an outline at each point and I rated them: 6 points were off-field, and of the other 24, 15 were '
         'good, 7 fixable and 2 bad.\n\n'
         'Provisional share of reference fields matched (IoU 0.5 or more, area-weighted): field layer 84%, FTW 78%, '
         'annual segments 60%, annual crop map 44%. Matched fields have a median IoU of 0.92 for every product. '
         'These are my ratings only, on mostly easy fields.\n\n'
         'Your part: about 1.5 minutes a point in QGIS, so about 45 minutes for the pilot '
         '(output/DIGITISED_OUTLINES_QGIS_GUIDE.md). The full 300 is about 30-50 SU and about 9 hours of checking.\n\n'
         'Esri allows tracing with credit. Whether SAM outlines count as tracing is open, so publish the scores and '
         'keep the outlines private for now. Esri\'s page on AI-derived data blocks automated reads. Does it limit '
         'publishing outlines drawn by a model? '
         'https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/learn-to-use-ai-to-extract-information-from-world-imagery\n\n'
         'Report: output/DIGITISED_OUTLINES_PILOT.md\n\n'
         'rsync -avu gadi:' + DIGI + ' .'),
    # cadastres (shelterbelt sentence in Background & Summary)
    13: ('Started. No other session had begun it: there was no cadastre download in any repo, on /scratch or on '
         '/g/data. Open states are downloading in copyq to ' + CADASTRE + ' as GeoParquet (CC BY). ACT, '
         'Tasmania and Queensland are done. NSW and Victoria take 2-3 h more.\n\n'
         'WA needs a free SLIP account. Register ("Register now"): '
         'https://data-downloads.slip.wa.gov.au/Account/Login\n'
         'Then download "Cadastre (No Attributes) (LGATE-001)" as GeoPackage: '
         'https://data-downloads.slip.wa.gov.au/LGATE-001/Geopackage\n'
         'Copy it to ' + CADASTRE + '/wa/. It comes under a personal-use licence, so check with Landgate that a '
         'paper can use it.\n\n'
         'SA sells its cadastre (from $250): '
         'https://www.landservices.com.au/products-and-services/south-australian-cadastral-data/\n'
         'NT supplies it only under licence: https://ntlis.nt.gov.au\n\n'
         'Sources, licences and the comparison plan: output/CADASTRE_DOWNLOADS.md. The data is on /scratch, so '
         'it expires after 100 days without use.\n\n'
         'rsync -avu gadi:' + CADASTRE + ' .'),
    # trial-point evaluation (FTW methods paragraph)
    27: ('The paragraph is now a placeholder until the digitised outlines are scored, and the trial-point test is '
         'gone. Cadastres are downloading: ACT, Tasmania and Queensland are done, NSW and Victoria finish in 2-3 h. '
         'Details are in my reply on the shelterbelt sentence in Background & Summary.\n\n'
         'Landgate sign-up for WA: https://data-downloads.slip.wa.gov.au/Account/Login\n'
         'Then: https://data-downloads.slip.wa.gov.au/LGATE-001/Geopackage\n\n'
         'rsync -avu gadi:' + CADASTRE + ' .'),
    # matching method: examples, literature methods, flowchart
    45: ('Flowchart: the new Fig. 3 walks through the method on one window, panels a-h.\n\n'
         'Alternative methods: three were built and run on 16 windows of 4 km in five states, beside the field layer '
         'and the consensus layer.\n'
         '- Track: one-to-one IoU matching between seasons, as in the ACT crown matching.\n'
         '- Co-association: pieces joined when they shared a polygon in at least half the seasons.\n'
         '- Cross-season NMS: keeps the best-supported SAM outlines.\n\n'
         'None clearly beats the field layer. The new methods match each season\'s SAM outlines a little better '
         '(median IoU 0.92-0.94 against 0.89). They cover less land: 42-52% of each window against 63%. On land '
         'found in at least 5 seasons all methods cover 26-32%, so the field layer\'s extra land is land SAM drew in '
         'only 2-4 seasons. Co-association is the best of the three (about 200 SU nationally, estimated). None has '
         'an independent reference yet: the digitised outlines will give one.\n\n'
         'Report: output/FIELD_MATCHING_ALTERNATIVES.md. 48 gallery PNGs over Sentinel-2 and alt_methods.gpkg for '
         'QGIS:\n\n'
         'rsync -avu gadi:' + ALT + ' .'),
    # Fig 8 colours, unfilled polygons, more examples, FTW
    89: ('Redrawn (now Fig. 5). No crop is mid grey, other abstained polygons are hatched, and white is "No polygon" '
         'in the legend.\n\n'
         'The uncoloured areas had no polygon at all that season. Every polygon in the window had a fill. The black '
         'lines are field-layer outlines, drawn in every panel, so the white background showed through. In 2018, '
         '12 of the 38 fields had less than half their area under a polygon.\n\n'
         'More examples: 24 windows of 4 km in six states, each with the nine seasons, the field layer and FTW 2024, '
         'plus gallery.gpkg for QGIS. What looked wrong:\n'
         '- Field boundaries follow the 9 km tile edges, where the annual polygons are cut (a median 46% of '
         'boundary length lies within 50 m of a tile edge, against 33% for the same lines shifted 300 m).\n'
         '- Fields over 300 ha are rarely classified, because the 300 ha cap abstains them.\n'
         '- FTW 2024 matches a median 33% of field-layer fields per window (IoU 0.5 or more), against 50% for the '
         'consensus layer.\n\n'
         'rsync -avu gadi:' + GALLERY + ' .'),
}
