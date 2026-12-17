# NVT Cropping Polygons, v6 (2026-12-14)

Google Doc: https://docs.google.com/document/d/1SNQ6bsziCdzFL7G6VnBmydqI7eEh7xOk6txj3yrws6U/edit (same folder as v5). The v5 doc is unchanged.

## How v6 is built

- Source: the Drive docx export of v5 on 2026-12-14 (`v6_tracked/v5_export_2026-12-14.docx`). It holds your
  accepted v5 changes, your direct edits and your comments of 11 and 14 Dec. Threads you resolved are not in
  Google's export, so they do not come back.
- Every paragraph with a v6 edit is a word-level diff against your text, authored "Claude v6", with one "Why:"
  comment. Paragraphs with pending v4 or v5 suggestions and no v6 edit keep their marks. Checked: with every Claude
  suggestion rejected, v6 reads exactly like v5. With every suggestion accepted, it differs only by the edits below.
- New in v6, all now in the tracked-changes memory (your "google doc skill"):
  - Every edit is tracked, including figure moves and renumbering.
  - Tables are replaced whole (one deleted table, an empty inserted paragraph, one inserted table), so one accept
    does it.
  - My old "Why:" threads are dropped once their changes are settled or withdrawn (8 threads).
  - Replies keep their line breaks, so links and rsync lines sit on their own lines.
- All 36 open threads have one reply.
- Checked after upload: Drive's export of v6 reads word for word like the local build with every suggestion accepted
  and with every suggestion rejected. All 175 comments came through, with their line breaks.
- Code: `src/manuscript_v6/build_v6.py` (edits), `replies_v6.py` (replies and reasons), `agent_replies_v6.py`
  (captions and the replies that depend on the review work), `open_threads.py` (threads whose last word is yours),
  `compare_views.py` (accept/reject view diff). Rebuild:

      DOCX_SKILL=<docx skill dir> /g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python \
          src/manuscript_v6/build_v6.py output/manuscript_scidata/v6_tracked/v5_unpacked <work dir> \
          output/manuscript_scidata/v6_tracked/NVT_v6_TRACKED.docx

## What changed in the text

**No NVT data in the boundary checks.** The FTW trial-point comparison is out of Methods and Technical Validation.
Placeholders mark where the scores against digitised outlines will go.

**Field-layer method.** "Edge" is a pixel on a polygon outline. The quarter rule counts seasons the pixel lay on or
inside a polygon, the meaning of the old "segmented". "Expanded" replaces "grown". One sentence says what the
watershed does. A new method figure (Fig. 3, panels a-h) walks through the steps on a 2 km window.

**Figures.** The national map is the HDR version (2025, most common class per 3 km cell, Yorke Peninsula inset), now
Fig. 4. The Riverina example is redrawn and moved after Product 2 (Fig. 5). Every polygon state has its own fill,
and white means no polygon that season. Figures are renumbered in order of first mention (old 3-9 become 4, 6, 7,
8, 9, 5 and 10). Supplementary Fig. S1 becomes Fig. A1 in an Appendix.

**Tables 4 and 5** are replaced whole with the values suggested earlier.

**Trial sites.** The two label-error sentences are withdrawn under clauses 3.2(f) and 3.2(g) of the NVT agreement.
The new sentences state the assumption that the field around each trial grew the trial's crop group, and cite
protocol section 8.8.

**Yield.** Five sentences: errors at unseen sites and seasons, mapped cereal yield above ABARES in all 45
state-seasons by a median of 1.5 t/ha, the likely reason (trials can get more weed, disease and pest control,
protocol 6.4), r² = 0.51, and the closing sentence you liked.

**Smaller edits.**
- Abstract: "compared to 29% and 13% using state-year averages", and "76% of fields".
- WorldCereal: all 1,009,494 centroids (81.6%, 86.1%, 75.7%, 288,854 and 62.4%).
- The hand-review sentence comes before the 10 ha rule.
- "compared with ABS for 2024" (Data sources already gives the SA2 detail).

## Review work behind the replies

- **Field-layer gallery.** 24 windows of 4 km in six states, each with the nine seasons, the field layer and FTW
  2024, plus `gallery.gpkg` for QGIS (1.7 SU). Issues found:
  - Field boundaries follow the 9 km tile edges (a median 46% of boundary length within 50 m of an edge, against
    33% for the same lines shifted 300 m).
  - Fields over 300 ha are rarely classified, because of the 300 ha cap.
  - FTW 2024 matches a median 33% of field-layer fields per window, against 50% for the consensus layer.
- **Alternative matching methods** (`output/FIELD_MATCHING_ALTERNATIVES.md`, 0.2 SU). Track, co-association and
  cross-season NMS were run beside the field layer on 16 windows. None clearly beats it. They match SAM outlines a
  little better (IoU 0.92-0.94 against 0.89) and cover less land (42-52% against 63%). On land found in at least 5
  seasons all methods cover 26-32%. Co-association is the best of the three, about 200 SU nationally.
- **Digitised outlines** (`output/DIGITISED_OUTLINES_PILOT.md`, 5.8 SU). The design is 300 random points in NLUM
  cropping, stratified by state, with known weights. The 30-point pilot used Esri imagery at 0.3-0.5 m and SAM
  point prompts. Of 24 on-field points, 15 outlines were good, 7 fixable and 2 bad. Provisional share of reference
  fields matched (IoU 0.5 or more, area-weighted): field layer 84%, FTW 78%, annual segments 60%, annual crop map
  44%. Your QGIS check takes about 1.5 minutes a point (`output/DIGITISED_OUTLINES_QGIS_GUIDE.md`). The full 300 is
  about 30-50 SU.
- **Cadastres** (`output/CADASTRE_DOWNLOADS.md`). NSW, VIC, QLD, TAS and ACT are open (CC BY) and downloading to
  `/scratch/xe2/cb8590/cadastre`. WA needs your free SLIP account. SA is sold and NT is licence-only.
- **WorldCereal census:** one 13-minute job, about 0.3 SU.
- **Earth Engine:** ee-christopher-bradley has about 31 GB free, enough for nine seasons plus the field layer
  (about 10-11 GB).
- **NVT agreement and protocols:** both are quoted clause by clause in the replies on trial sites, the model
  release and GRDC naming.

## Decisions for you

1. **Earth Engine upload.** Start a private upload of every segmented polygon with ndvi_amp and no presence gate?
   A public app may count as a publication under clause 3.3(k).
2. **Model improvements before the re-score.** Pick from the four training-only tests (SILO weather for yield,
   whole-season index sums, season-relative features, last season's class), about 1-5 SU each.
3. **"Legume" or "Pulses".** GRDC, ABS and ABARES say pulses. Renaming touches the data and the text.
4. **Model release.** Ask GRDC about maps and models together in the approval email.
5. **WA cadastre.** Create the SLIP account and check the personal-use licence with Landgate.
6. **ABARES method.** Paste the text of its methodology page (it blocks automated reads).
7. **Field layer fixes.** The tile-edge seams and the 300 ha cap show in the gallery. Fix before release?

## Next steps

- Check the 30 pilot outlines in QGIS (about 45 minutes), then run the full 300 (about 30-50 SU) and fill the two
  placeholders with the scores.
- Esri's page on AI-derived data blocked automated reads. Open it and check whether it limits publishing
  model-drawn outlines:
  https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/learn-to-use-ai-to-extract-information-from-world-imagery
- Compare field boundaries with cadastre lot lines (plan in `output/CADASTRE_DOWNLOADS.md`).
- GRDC sign-off before anything is published.

## Files to look at

    rsync -avu gadi:/scratch/xe2/cb8590/paddock-species-data/derived/v6_review gadi:/scratch/xe2/cb8590/cadastre gadi:/home/147/cb8590/Projects/paddock-species/output/manuscript_scidata/v6_tracked/NVT_v6_TRACKED.docx .

`/scratch` files expire after 100 days without use.
