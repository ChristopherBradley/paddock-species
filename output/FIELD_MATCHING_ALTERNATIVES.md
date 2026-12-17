# Field matching across seasons: three alternatives against the two existing layers

14 Dec 2026. Chris asked for example images of the field layer against the consensus layer, and for other methods from the literature and from the ACT crown matching. Every method here starts from the same nine seasons of SAM polygons (2017-2025). They were compared on 16 windows of 4 km, picked at random within states (NSW 4, VIC 3, SA 3, WA 4, QLD 2) among windows with at least 20 cropped fields.

All figures, the GeoPackage and the Sentinel-2 backdrops are in one folder:

    rsync -avu gadi:/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods .

## The five methods

- **Consensus (existing).** Polygons from different seasons are joined at IoU >= 0.5, and a field is a group found in >= 5 seasons, drawn as the group's largest polygon.
- **Field layer (existing).** A fence is a pixel that is a SAM edge in >= 2 seasons and >= a quarter of the seasons that saw it. Fields grow from seeds by watershed.
- **Track (new, from the ACT crown matching).** Consecutive seasons are matched one-to-one on IoU >= 0.3 (Hungarian assignment), one missing season is bridged, and a field is a track of >= 3 seasons drawn as the pixel majority of its members. A member that swallowed two neighbours that season does not vote on the outline.
- **Co-association (new).** The nine seasons are overlaid into small pieces, and neighbouring pieces are joined while their pixels shared a SAM polygon in at least half the seasons where both were segmented (average linkage).
- **Cross-season NMS (new).** Every SAM polygon from every season is a candidate, scored by how well the other seasons agree with it. The best-supported polygons are kept first, and any later candidate that overlaps them by more than 20 % is dropped. Every outline is a real SAM outline from one season.

Code: `src/paddocks/field_matching_alt/` (`core.py` has the three new methods and the shared scoring, `run.pbs` runs everything).

## Summary across the 16 windows

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/summary_metrics.png)

The three new methods sit between the two existing layers. Their outlines match what SAM draws each season best (median IoU 0.92-0.94, field layer 0.89, consensus 0.87), and they are rarely split or merged. They cover less of each window (42-52 %) than the field layer (63 %).

The coverage gap is land that SAM outlines in fewer than five seasons. Counting only fields found in >= 5 seasons, every method covers about the same share (26-32 %, middle-left panel). The field layer's extra area is fields SAM drew in 2-4 seasons, often as different shapes.

"Split" and "merged" trade against each other. Big outlines (consensus) get split by other seasons in 16 % of field-seasons and carry two crops in 2.8 %. Small outlines (field layer) sit inside a larger SAM polygon in 26 % of field-seasons.

## Examples

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/gallery/w09_methods.png)

SA2. The large block in the middle was segmented in only three seasons, each time differently (next figure). The field layer cuts it into three strips along lines that are faintly visible in the image. Co-association keeps one of those lines. Track and NMS find no outline that repeats in three seasons, so they leave the block empty.

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/gallery/w09_seasons.png)

The nine seasons of SAM polygons for SA2, filled by crop class. A seasons figure like this exists for every window.

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/gallery/w04_methods.png)

NSW4. In the cropped blocks on the right, all methods except consensus draw almost the same fields. The field layer adds short internal lines and outlines more of the wooded patches on the left. Consensus leaves out many of the cropped fields (16 against 37 for co-association).

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/gallery/w15_methods.png)

QLD1, the densest window (82 fields in the field layer). The three new methods agree closely with each other. The field layer splits several fields that SAM usually draws whole.

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/gallery/w06_methods.png)

VIC2, mostly grazing. The field layer outlines most of the small fields in the centre. SAM drew matching shapes for them in two seasons or fewer (see `w06_stability.png`), so the other methods keep only a few of them.

Each window also has a `_stability.png`, with every field filled by the number of seasons that drew its outline.

## Image check

![](/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/image_check.png)

This check uses only the Sentinel-2 Aug-Oct 2024 median. Co-association outlines sit on the strongest visible edges (2.39 times the window's median NDVI gradient, field layer 2.16, NMS 2.06). Track and NMS fields are the most uniform inside. It is one season of imagery, so a fence between two fields with the same 2024 crop shows no edge. The differences are small and I read them as a tie-breaker.

## Verdict

Co-association looks best of the three new methods. It keeps more land than track or NMS (52 % of the window), has the largest area of fields found in >= 5 seasons (32 %), splits few fields (5.5 % of field-seasons) and draws outlines on the most visible edges. It is close to a majority-vote version of the field layer, so it also tests Chris's open idea of relaxing the quarter-of-seasons fence rule.

Track gives the tidiest outlines but drops the most land. NMS is attractive because every outline is a real SAM shape with a source season, but it covers less and scores lowest on the image check (I have not looked into why).

Against the field layer, none of the new methods is clearly better. They trade coverage for consistency. The field layer finds internal lines that are faintly visible in the image (SA2) and small grazing fields (VIC2) that the others drop, and it also adds slivers, internal splits and wooded patches. The consensus layer covers the least land and keeps the most outlines that other seasons split, though the fields it keeps are found in the most seasons. If one change is worth testing at national scale, it is co-association. At the measured speed (6 s per 36 km² window) a national run would cost roughly 200 SU, an extrapolation that a speed-up of the merge loop would cut.

Limits. 16 windows is a small sample. There is no independent reference (AgriWebb is excluded under its agreement, and FTW was not fetched for these windows). The SAM-agreement scores favour track and NMS by construction, because both select outlines that SAM repeats. Thresholds were taken from the ACT crowns (IoU 0.3) or set once (majority, >= 3 seasons) and were not tuned.

## Literature

A short search found no published method that builds stable multi-year field outlines from independent annual segmentations. The ideas used here come from nearby fields.

- Waldner, F., Diakogiannis, F.I., et al. (2021). Detect, consolidate, delineate: scalable mapping of field boundaries using satellite images. Remote Sensing 13(11), 2197. https://doi.org/10.3390/rs13112197. Combines per-date boundary outputs before a watershed, the same idea as the field layer.
- Güttler, F., Ienco, D., Nin, J., Teisseire, M., Poncelet, P. (2017). A graph-based approach to detect spatiotemporal dynamics in satellite image time series. ISPRS Journal of Photogrammetry and Remote Sensing 130, 92-107. https://doi.org/10.1016/j.isprsjprs.2017.05.013. Links objects across dates into evolution graphs (track).
- Kuhn, H.W. (1955). The Hungarian method for the assignment problem. Naval Research Logistics Quarterly 2(1-2), 83-97. https://doi.org/10.1002/nav.3800020109. One-to-one matching (track).
- Fred, A.L.N., Jain, A.K. (2005). Combining multiple clusterings using evidence accumulation. IEEE Transactions on Pattern Analysis and Machine Intelligence 27(6), 835-850. https://doi.org/10.1109/TPAMI.2005.113. Co-association of partitions (co-association).
- Solovyev, R., Wang, W., Gabruseva, T. (2021). Weighted boxes fusion: ensembling boxes from different object detection models. Image and Vision Computing 107, 104117. https://doi.org/10.1016/j.imavis.2021.104117. Fusing detections from several models, with NMS as the baseline (cross-season NMS).

## Files and cost

In `/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods/`:

- `gallery/`: 48 PNGs, three per window (`_methods`, `_seasons`, `_stability`). Windows are `w01`-`w16` (NSW1-4, VIC1-3, SA1-3, WA1-4, QLD1-2).
- `alt_methods.gpkg`: layers `windows`, one per method (fields with their centroid in a window, a crop label per season and the scores) and `sam_2017` to `sam_2025` (clipped SAM polygons).
- `backdrop/`: Sentinel-2 median per window (red, green, blue, NIR), for QGIS.
- `metrics.csv`, `image_metrics.csv`, `fields.csv`, `windows.geojson`.

One PBS job (186854010, normalbw, 11 minutes) used 0.22 SU. One window and the image check ran on the login node.
