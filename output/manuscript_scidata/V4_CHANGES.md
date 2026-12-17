# NVT Cropping Polygons, v4 (2026-12-09)

Google Doc: [NVT Cropping Polygons v4 (tracked changes)](https://docs.google.com/document/d/1X9S_dsETgfSrjIn7fik9fWK8XJa2MbAD-2QBIm_mB4k/edit)
(folder 1JDx2RlKYSAwWzJk0pbgLySUoXPS4_ncG). The v3 doc is unchanged.

## How v4 is built

- Every Claude suggestion (author "Claude v4") is a word-level change against your text. Words that stay the same
  are no longer struck out and retyped. v3 rewordings that only changed style are withdrawn.
- Every changed span has a Claude comment starting "Why:", naming the comment, rule or correction it follows
  (53 comments).
- 28 threads have a reply. Justin's three paragraphs are out of the main text and quoted in the reply on his
  thread. John's and Justin's own pending suggestions are left for you.
- Code: `src/manuscript_v4/build_v4.py` (edits), `rediff.py` (word-diff engine), `replies_v4.py` (replies and
  reasons), `dump_views.py` (accepted/rejected text). Rebuild:

      DOCX_SKILL=<docx skill dir> /g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python \
          src/manuscript_v4/build_v4.py output/manuscript_scidata/v4_tracked/v3_unpacked <work dir> \
          output/manuscript_scidata/v4_tracked/NVT_v4_TRACKED.docx

- Checks:
  - The docx validates. The one error left, a missing `gutter` attribute, is also in Google's own v3 export.
  - Exported back from Google, the doc gives the same text as the local build, with all suggestions accepted
    and with all rejected.
  - With everything rejected, v4 reads the same as v3, minus Justin's paragraphs.

## What changed

**Title.** I withdrew the v3 title. The v4 title is the original with ", 2017-2025" in place of "at 10 m
resolution".

**Yield is back.** It is kept brief:
- Methods describe all nine indices (153 features), with spatial R² 0.564, RMSE 1.16 t/ha and no calibration
  factor.
- The yield_tha attribute is raw, on the trial scale, on cereal polygons only.
- Technical Validation has a short section with the new Fig. 6. Table 6 stays out.
- The text says plainly that the estimate is poor but still shows coarse differences between seasons and regions.

![](../figures/v4/Fig06_yield_states.png)

Against ABARES, over 45 state-seasons with at least 200,000 ha of cereal:
- r² = 0.51 and the mean absolute error is 1.51 t/ha. The median bias is +1.52 t/ha, so most of the error is
  the trial-scale offset.
- Nationally, over the nine seasons, r² = 0.74. Map mean 3.88 t/ha, ABARES mean 2.41 t/ha.
- The map misses droughts. NSW 2018 is 3.6 t/ha on the map against 0.85 t/ha from ABARES.

These numbers come from the released maps, which still carry the 51-feature yield. They will move a little after
the 153-feature re-score.

**AgriWebb removed.** This covers the Methods, the boundary results, the old Fig. 9, data availability and the
acknowledgement. The FTW comparison at the 557 trials stays. The shelter figure is now Fig. 9.

**Notes block kept.** The v3 deletion is withdrawn.

**Background.** The changes follow your comments and the GRDC agreement:
- The production figure is filled in (60.5 Mt).
- Market forecasting and input supply are removed. Commercial use needs GRDC consent (clause 3.2(c)).
- ABS and ABARES are covered in one sentence.
- The shelterbelt paragraph is cut to three sentences.
- The products paragraph states each study's accuracy and adds "or training data". It now covers FTW and
  ePaddocks, with ePaddocks' price.
- The comparison summary is cut to a pointer.

**Methods.**
- NLUM is described with ABARES as the actor.
- The NVT neighbour rule now has a "because" (GRDC protocol section 8.8).
- The three groups are named.
- The (X%) placeholder is filled.
- The Comparison protocol is simplified. Table 4's two columns for the removed check are emptied: delete them
  after accepting.
- The WorldCereal comparison uses the 2021 map (1,009,494 centroids). Of the NLUM checks, only the grazing one is
  kept.

**Tables 3 and 4** are back to your numbers. The v3 updates changed them by less than 0.02%.

## Decisions for you

1. **Title.** Is the small change (", 2017-2025") enough, or do you want a GRDC-facing title?
2. **Yield re-score.** Re-scoring the released maps with the 153-feature model takes about 5.5 KSU
   (`output/NEXT_STEPS.md` section 2). The scratch inputs expire around mid-February 2027.
3. **Paddock splitting.** Dropping or lowering the "quarter of seasons" fence rule means a rebuild of about 12 SU,
   then redoing Fig. 8, the sequences and the shelter numbers. Not run.
4. **Cadastre pilot.** Compare paddock boundaries with NSW cadastral lot lines (a few SU, about a day of work).
5. **Fig. 3.** Keep the quarter-share map with its caution, or switch to three small share maps.
6. **Boundary reference.** Digitise 200-300 random cropping paddocks so that SAM, the paddock layer and FTW can be
   scored at the outline level. Asking CSIRO for an ePaddocks sample would also work.
7. **Justin's insertion** in the products paragraph ("nor change over time, planting and harvest dates nor yield
   estimates"). I suggest rejecting it, or keeping only "nor yield estimates".
8. **The 91% area sentence** in Map accuracy stays removed, since I could not trace its source. Restore it if you
   know where it came from.
9. **ePaddocks price** ($4,500 national). It comes from the CSIRO AgData Shop listing in
   `EPADDOCKS_ASSESSMENT.md`. Check it before submission.

## Next steps

- Accept or reject v4 in the doc, then delete Table 4's empty columns.
- Run the 153-feature yield re-score before mid-February 2027, then update the Fig. 6 numbers.
- GRDC sign-off before anything is published, including the Earth Engine viewer placeholder in Usage Notes.
