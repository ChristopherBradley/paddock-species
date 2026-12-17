# NVT Cropping Polygons, v3 (2026-12-08)

Google Doc: [NVT Cropping Polygons v3 (tracked changes)](https://docs.google.com/document/d/1LAfvHy6KI9y9ibaiEKmfscE10RSO8QvH3ftB8FxM9PQ/edit)
(folder 1JDx2RlKYSAwWzJk0pbgLySUoXPS4_ncG). The v2 doc is unchanged.

Every edit is a suggestion by "Claude v3", and every open comment has a short reply by "Claude".
Three new comments: next steps (on the title), the "X day window" wording, and figure numbering.
Justin's and John's own pending suggestions are left for you to accept or reject.

Built by `src/manuscript_v3/build_v3.py` (edits) and `replies_v3.py` (replies) from the Drive docx export, using
the shelterbelts2 tracked-change helpers. Rebuild:

    DOCX_SKILL=<docx skill dir> /g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python \
        src/manuscript_v3/build_v3.py output/manuscript_scidata/v3_tracked/v2_unpacked <work dir> \
        output/manuscript_scidata/v3_tracked/NVT_v3_TRACKED.docx

Checks: the docx validates, and the Google Doc exported back gives the same text as the local build with all
suggestions accepted and with all rejected. Accepted text: `v3_tracked/v3_accepted.txt`.

## What changed

**Framing.** New title ("Field boundaries and crop groups across the Australian cropping belt, 2017-2025"). The
abstract and Background lead with the shelterbelt purpose (Cleugh et al. 2002). "First publicly available" is
gone. ABS and ABARES are comparison series throughout ("Comparison protocol").

**Yield removed.** Methods, the yield_tha attribute, the Technical Validation subsection, Table 6 and Figure 6.
Fig. 1a still has a cereal yield box (image to redraw).

**Product 2 is now the multi-year paddock layer** (`PADDOCK_LAYER.md`). 1,834,808 paddocks (48.1 M ha), 877,804
classified in two or more seasons. Each paddock carries crop, share and status for every season. Methods describe
the boundary-persistence build. Crop sequences go in Technical Validation (canola then cereal 79%, continuous
cereal the most common three-season run).

![](../figures/v3/paddock_layer_summary.png)

**New figures.**
- Fig. 8, one 4 km window over nine seasons with the paddock outlines (Justin's request).
- Fig. 9, boundaries against 141 AgriWebb cropping paddocks. The paddock layer matched 60%, the 2024 map 42%
  (`BOUNDARY_EVAL_V3.md`).
- Fig. 10, shelter and untreed boundaries (`BOUNDARY_SHELTER_PADDOCKS.md`).
- Fig. S1, nine-crop confusion matrices as row percentages (Cal and Justin).
- Fig. 3 and Fig. 5 swapped for the November redraws.

![](../figures/v3/FigV3_timeseries_example.png)
![](../figures/v3/boundary_eval_agriwebb.png)
![](../figures/v3/shelter_combined_paddocks.png)

**New "Field boundaries" subsection.** FTW compared one season at a time (2024 map with FTW 2024, 2025 with FTW
2025) at the 557 NVT 2024 trials. FTW contained the trial point at 91% of trials against 63-73% for our maps. Its
median polygon was 1.5 to 2 times the size of ours. The 2024 numbers match the earlier report, so the earlier comparison was
already season-matched (`FTW_COMPARISON_SEASON_2024.md`, `_2025.md`).

**New "Usage Notes" section.** How to control for crop and management with the paddock layer, shelter by crop group
(16.5% of cropping farmland sheltered in 2025), and the boundary-planting range: 1.13-1.42 M km of untreed
boundary. Belts of 5, 10, 20 and 30 m on it would cover 0.6-0.7, 1.1-1.4, 2.3-2.8 and 3.4-4.3 M ha. Length is a
range too, set by the tree distance (10 or 20 m) and whether gaps under 100 m count.

**Smaller fixes.** Table 3 gains a mapped-area column. Table 4 drops the diluted share and absorbed columns. NLUM
and WorldCereal methods are clarified. The labelling paragraph now gives the five-day rule (NVT protocols, section
8.8). Mandated GRDC acknowledgement wording, AI statement, reference DOIs, and new references are added.
The doc also cites ePaddocks (Diakogiannis et al. 2026; title to confirm) and FTW.

## Decisions for you

1. **Accept removing yield?** You suggested it and Justin agreed. If yes, skip the 5.5 KSU nine-index yield
   re-score in `NEXT_STEPS.md` section 2 and drop yield_tha from the release GeoPackages.
2. **Product 2 = paddock layer?** The consensus layer stays as a comparison (and `CONSENSUS_IOU_GRID.md`).
3. **Pulses or legumes?** ABS and ABARES say "pulses" (lupin included). The class labels still say Legume.
4. **Can AgriWebb be named?** The text names it and thanks it.

## Next steps

1. Accept or reject the suggestions, starting with Justin's two pending paragraphs and the three Claude comments.
2. Redraw Fig. 1a (no yield box) and Fig. 7b (from the paddock layer). Renumber figures.
3. FTW against the AgriWebb outlines once `ftw_fetch_v3` (job 186322256) finishes:
   `qsub src/paddocks/boundary_eval_v3.pbs`, then add FTW bars to Fig. 9.
4. ePaddocks: ask CSIRO for a free sample or research licence and score it with `boundary_eval_v3.py`
   (`EPADDOCKS_ASSESSMENT.md` recommends citing it and comparing a sample).
5. Split NoCrop into bare fallow and green pasture (Justin's comment).
6. 2026 season from mid-January 2027, then rebuild the paddock layer.
7. Fill the XXXX placeholders: TERN tree-layer DOI, PaddockTS, ABARES 2025/2026 URLs, Zenodo DOI.
8. Send the draft to GRDC (ten business days; agreement expires about April 2027).
9. Move the v3 outputs you want to keep from `/scratch/.../derived/v3` to `/g/data`.
