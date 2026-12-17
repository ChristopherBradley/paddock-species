# Digitised field outlines: design and 30-point pilot

14 Dec 2026. **All scores here are provisional, from a 30-point pilot.** The 17 reference outlines were rated by Claude only. Chris has not checked them yet.

No NVT trial data and no AgriWebb outlines are used anywhere in this check.

## 1. Sampling design

![Sample design](figures/digitised_outlines/fig1_sample_design.png)

The frame is every 250 m cell of NLUM 2020-21 (ALUM v8) classed as cropping (3.3.x dryland and 4.3.x irrigated). It is cut to the 9 km tile lattice the maps were run on, which is the same for 2017-2025. That leaves 35.8 Mha, or 95.8 % of NLUM cropping. The 4.2 % outside the lattice is mostly QLD sugar cane and half of Tasmania's cropping. It is reported as coverage and is not part of the outline scores.

- Strata are states (ABS STE 2021). Allocation is proportional to the square root of frame area, with at least 15 per state: NSW 71, WA 71, SA 51, VIC 49, QLD 43 and TAS 15.
- Inside a stratum, cells are a simple random sample and the point is uniform inside its cell. Every square metre of a stratum therefore has the known inclusion density n_h / A_h. The seed is 20261214 and is stored in `sample/sample_design.json`.
- Each state has a random ordered list 1.6 times its allocation (482 points). A point that lands off a field is recorded as out of domain and the next one in the list replaces it. The first n_h in-domain points of a random order are a simple random sample of the in-domain area, so the weights stay known.
- A point picks fields in proportion to their area. Plain point means are area-weighted ("share of cropping area whose field is outlined well"). Per-field rates use the extra weight 1 / field area. Both are reported.
- The state allocation has a design effect of 1.12 (Kish), so 300 points act like 267. The share of fields matched then has a 95 % interval of about ±5-6 % nationally and ±11-15 % per state (Tasmania is indicative only). Figure 4 shows the same from the pilot's own values.

## 2. Imagery and licence

Every chip comes from **Esri World Imagery**, the only national source at 1 m or finer that is also recent. All 30 pilot chips are Vantor imagery at 0.31-0.5 m. 19 of the 30 were captured in 2025-26 and the oldest is Dec 2020. Each chip is 2 km square (some fields are wider than 1.5 km). Chips are 0.5 m, or 1 m at two points where Esri only caches to zoom 17. The capture date, resolution and provider for each chip come from the service's own metadata layers and are stored in `chips.csv`.

Licence verdict:

- **Esri**: the World Imagery "Uses Permitted" terms allow tracing features and sharing the vector data on an open data site. Screenshots may appear in a paper with the credit "Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community". Two points are still open. (1) Whether SAM-drawn outlines count as tracing: an unverified search excerpt of an Esri blog says AI-derived data is for non-commercial use within ArcGIS. (2) The FAQ bans systematic tile harvesting. This check sends 4 export requests per chip, about 1,500 for the full sample. **Recommendation:** publish the scores and a few figure chips with the credit. Keep the outlines private until Esri's terms are confirmed, or ask Esri.
- **NSW** Spatial Services imagery is CC BY at 50 cm, with a capture-date layer (`NSW_Imagery_Dates`). Most rural captures are 2011-2023, too old for the 2024-25 maps. **Tasmania**'s 2020-2024 compilations are CC BY 3.0 AU. These two would allow published outlines in their states.
- **Queensland** is CC BY-NC, and most of the grain belt is a 2.4 m Planet fill. **Victoria** is a licensed product with fees. **SA** has no public state imagery (its viewer uses Esri). **WA** Landgate is non-commercial and at least 400 days old. **Planet** SkySat is only in a paid tier. None of these suits published outlines.

Pages that blocked automated reads. Please open these by hand:

- https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/imagery/learn-to-use-ai-to-extract-information-from-world-imagery (the AI-derived data point)
- https://www.esri.com/content/dam/esrisites/en-us/media/legal/product-specific-terms-of-use/e300.pdf (Esri product terms)
- https://support.esri.com/Technical-Article/000012040
- https://www.land.vic.gov.au/maps-and-spatial/data-services/vicmap-basemaps/licensing-and-copyright
- https://listdata.thelist.tas.gov.au/public/LISTWebServicesTermsConditions.pdf
- https://assets.planet.com/docs/E&R_Basic_ToS_Revised_May_2023.pdf

## 3. Automatic outlines and Claude's check

![Pilot overlays](figures/digitised_outlines/fig2_pilot_overlays.png)

For each chip, SAM (vit_h) was prompted with one point. It returned three candidate masks, and the one with the highest predicted IoU is drawn in yellow. Claude then rated each overlay against the chip.

- 6 of 30 points (20 %) are out of domain: a track, dams, saline drainage, timbered grazing land and shrubland. QLD had 3 of 4 points out, so NLUM's QLD cropping includes much grazing and gilgai country. The QLD list needs to be longer (section 5).
- Of the 24 in-domain points, 15 outlines are good (63 %) and 7 are fixable (29 %). Two of the fixable ones only need a candidate swap. 2 are bad (8 %).
- The failures are merged fields in an irrigation district (VIC-003) and on contour-cropped hills (SA-001). Others are a point on a sowing edge (VIC-004) and an internal track (SA-002).

## 4. Provisional pilot scores

![Pilot scores](figures/digitised_outlines/fig3_pilot_scores.png)

These are the 17 reference outlines: the 15 rated good plus the 2 fixed by a candidate swap. Each product was scored for the winter season the image shows: the capture year, or the year before for January-April captures. That gave 2025 for 11 outlines, 2024 for 3 and 2023 for 3. Shares matched (IoU ≥ 0.5) are area-weighted, with 95 % stratified bootstrap intervals:

- **Multi-year field layer: 84 % [66, 95]** (field-weighted 90 %). The 3 others are split.
- **Fields of the World: 78 % [61, 93]** (field-weighted 71 %). It merges 3 fields with their neighbours.
- **Annual segments: 60 % [47, 73]** (field-weighted 67 %). 6 fields have no segment at all in that season, although the same field is segmented in other years (WA-001 in figure 5).
- **Annual crop map: 44 % [25, 63]**. Its misses also include fields that were not classed as a crop that season.

Where a field is matched, the median IoU is 0.92 for all four products.

![Examples](figures/digitised_outlines/fig5_examples.png)

Matched products sit inside the reference outline. The median inset is 14 m for the field layer, 15 m for the annual layers and 18 m for FTW, and less than 2 m of any product lies outside the outline. A georeferencing shift would push the product outside on one side, so the inset comes from the 10 m products losing their mixed edge pixels. It is worth reporting next to IoU.

Caveats:

- These references are the fields SAM already got right, so they favour easy fields. The full run scores every in-domain point after Chris's check, including fixed and redrawn outlines.
- QLD and Tasmania have one reference each, so the bootstrap intervals are too narrow.

![Precision against n](figures/digitised_outlines/fig4_precision_vs_n.png)

At 300 points the share matched is known to about ±5-6 %, and the median IoU of matched fields to about ±0.01. Over all fields, IoU falls into two clusters (0 or about 0.9), so its median jumps between them when the share matched is near 50 %. Report the share matched together with the IoU of matched fields.

## 5. Plan and cost for the full 300

1. Chris checks the pilot package in QGIS (about 45 minutes) with `QGIS_CHECKING_GUIDE.md` and fills in `minutes`. Then rescore with `qsub -v REVIEWED=1 score_products.pbs`.
2. Lengthen the QLD and Tasmania lists. Use a second seeded draw that excludes cells already listed and is appended in random order. QLD needs about 3 times its allocation if the pilot's out-of-domain rate holds.
3. `qsub -v WHICH=main fetch_pilot.pbs` downloads the chips (about 30 s each) and FTW in copyq. Then `qsub sam_outline.pbs` runs on gpuvolta (or on normal with 8 CPUs, about 15 s per chip).
4. Claude rates every overlay. The pilot took about 40 M tokens for the whole design, build and rating session (about 7 % of a 5-hour window, about 1 % of the week). Rating 375 overlays in a fresh session is estimated at 25-40 M tokens.
5. Chris checks in QGIS. At about 1.5 minutes per listed point this is about 9 hours for about 375 points. A cheaper variant is for Chris to check only Claude's non-good ratings plus a random quarter of the good ones, and report the agreement. That saves about 2 hours.
6. Score with `REVIEWED=1`, then add the coverage share (4.2 % of NLUM cropping outside the lattice) and per-state results.

Compute: the pilot used 5.8 SU (downloads 3.3, SAM 2.3, scoring 0.1). The full sample should need about 30-50 SU: about 20 SU of copyq for chips and FTW, about 10 SU on gpuvolta (or 25 SU on normal) for SAM, and under 1 SU for scoring.

## Files

- Code: `src/paddocks/digitised_outlines/` (`sample_points.py`, `fetch_chips.py`, `fetch_pilot.pbs`, `sam_outline.py`, `sam_outline.pbs`, `score_products.py`, `score_products.pbs`, `make_package.py`, `figures.py`).
- Package and data: `/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/digitised_outlines/`. It holds `digitised_outlines_pilot.gpkg` (layers reference, auto, candidates, points, chips, with QGIS styles), `png/`, `chips/`, `QGIS_CHECKING_GUIDE.md`, `ratings_claude_pilot.csv`, `scores_pilot_claude.csv` and `.json`, `sample/` (frame summary, the 482-point list and the design) and `jobids.txt`.

```
rsync -avu gadi:/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/digitised_outlines .
```
