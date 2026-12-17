# ePaddocks: reproduce, evaluate or cite? (2026-12-08)

A colleague suggested ePaddocks, CSIRO's national field-boundary product (method: Diakogiannis et al. 2026,
Remote Sensing of Environment 347, 115695, https://www.sciencedirect.com/science/article/pii/S0034425726004657,
following Waldner and Diakogiannis 2020, RSE 245, 111741).

## Recommendation

**Cite it, and compare against it, but don't reproduce it.**

1. **Cite it in the Background.** This is done as a tracked change in v3. It is the closest Australian product
   to our boundaries, so a reviewer will expect to see it.
2. **Compare against the free sample, or ask CSIRO for a research licence.** Score it with
   `src/paddocks/boundary_eval_v3.py` against the same AgriWebb paddocks as our layers and FTW. Adding it is one
   more entry in `LAYERS`. If it beats our paddock layer by a wide margin, that is worth knowing before
   submission. A purchased licence probably cannot be redistributed, so ePaddocks outlines cannot become a released
   product of this paper.
3. **Don't rebuild it.**
   - The method and code are public (github.com/feevos/tfcl), but the trained weights are not.
   - The training labels are not public either: about 60,000 hand-drawn fields on six tiles, plus 67 test tiles.
   - Training took 8 V100 GPUs for about 3 days. On gpuvolta that is about 576 GPU-hours, or about 21 KSU at 36 SU
     per GPU-hour. That is close to half the project's 50 KSU earmark, before any inference.
   - FTW (CC BY 4.0) could replace the labels. The result would then be another FTW-style boundary model, not
     ePaddocks.
   - A large-area undocumented step (`preds2shp_gold_standard.py`) removes artefacts. The v2 and v3 product
     versions also differ, so a rebuild could not be checked against the published map.

## Why it matters less for this paper than it first looks

- ePaddocks gives boundaries for one epoch, with no crop type. This paper's contribution is the crop group of
  every paddock in every season from 2017 to 2025, which ePaddocks does not have.
- CSIRO's documentation says the algorithm cannot separate fences between parts of one management area, or
  between land uses. Shelterbelt planting along internal fences is exactly the use case the v3 Usage Notes
  add.
- Our paddock layer already beats single-season SAM against farmer-drawn outlines: 60% of AgriWebb cropping
  paddocks matched at IoU ≥ 0.5, against 44% for the 2024 map (`BOUNDARY_EVAL_V3.md`). A like-for-like
  comparison would settle where ePaddocks sits.

## Cost and access

ePaddocks v2 is sold on the CSIRO AgData Shop for $4,500 national or $1,500 per state, and a free sample is
available. Check the licence terms on derived outputs before buying.
