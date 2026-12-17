"""Build v3 of "NVT Cropping Polygons" as tracked changes (author "Claude v3") plus comment replies on the Drive docx
export of the Google Doc (1o-vy_aahz7JyD5gxG8LfL1tEAJ4sFu0_6dj6tAuBLOU) as it stood on 2026-12-08.

Chris, 2026-12-08: address every open comment with tracked changes, show how the layers help the shelterbelt
analyses (management control, boundary planting with a range of belt widths and lengths), compare boundaries with
FTW one season at a time, and build a multi-year paddock layer.

    DOCX_SKILL=<docx skill dir> python build_v3.py <v2 unpacked> <work dir> <out.docx>

Numbers come from the reports in output/: PADDOCK_LAYER.md, BOUNDARY_EVAL_V3.md, FTW_COMPARISON_SEASON_2024/2025.md,
BOUNDARY_SHELTER_PADDOCKS.md, CONSENSUS_IOU_GRID.md and GDOC_COMMENT_RESPONSES.md (earlier round).
Uses the shelterbelts2 tracked-change helpers (v9 tc.py, v14 tc14.py).
"""
import os
import shutil
import sys

SB2 = '/home/147/cb8590/Projects/shelterbelts2/output/manuscript'
sys.path.insert(0, os.path.join(SB2, 'v14_tracked'))
sys.path.insert(0, os.path.join(SB2, 'v9_tracked'))
import tc  # noqa: E402
import tc14  # noqa: E402
from tc14 import Doc12, pack, q  # noqa: E402
from lxml import etree  # noqa: E402

NEW = 'Claude v3'
tc.AUTHOR = NEW
tc14.NEW_AUTHOR = NEW
tc14.OLD_AUTHORS = ('__no_earlier_claude_round__',)  # the doc holds no earlier Claude suggestions
tc14.COMMENT_AUTHOR = 'Claude'

SRC, WORK, OUT = sys.argv[1:4]
SKILL = os.environ['DOCX_SKILL']
FIG = '/home/147/cb8590/Projects/paddock-species/output/figures'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
shutil.copytree(SRC, WORK)
d = Doc12(WORK, comment_script=os.path.join(SKILL, 'scripts', 'comment.py'))
F = d.find
do = d.do

# Google's export repeats commentRangeStart for threads 8 and 9 (a stray start before the real zero-width range).
# Keep the last start of each id so ids are unique and replies anchor on the real range.
_seen = {}
for _e in d.root.iter(q('commentRangeStart')):
    _seen.setdefault(_e.get(q('id')), []).append(_e)
for _cid, _els in _seen.items():
    for _e in _els[:-1]:
        _e.getparent().remove(_e)



def spacer_after(tbl):
    """Inserted empty paragraph after a table: Drive's docx import fails on two adjacent w:tbl siblings."""
    p = etree.Element(q('p'))
    d._mark_para(p, 'ins')
    tbl.addnext(p)
    return p


def rb(label, snip, a, b, new):
    """replace_between inside the paragraph holding snip."""
    do(label, lambda: d.replace_between(F(snip), a, b, new))


def rp(label, snip, old, new):
    do(label, lambda: d.replace(F(snip), old, new))


def ins(label, snip, new, after=None, before=None):
    do(label, lambda: d.insert(F(snip), new, after=after, before=before))


def delp(label, snip):
    do(label, lambda: d.delete_any(F(snip)))


# ------------------------------------------------------------------ title and notes block
rb('title', 'Canola, Cereal and Legume Fields across Australia', 'Mapping', None,
   'Field boundaries and crop groups across the Australian cropping belt, 2017-2025')
for s in ['Repo is at:', 'Latest datasets are at:', "I'm planning to put the Earth Engine App",
          'christopher-bradley-phd.projects.earthengine.app', "I'm hoping GRDC will actually be fine"]:
    delp('notes ' + s[:20], s)

# ------------------------------------------------------------------ abstract
ABSTRACT = (
    'We present field boundaries and crop groups for the Australian cropping belt in every season from 2017 to 2025. '
    'The dataset was built as the crop layer for a national study of shelterbelts and crop productivity. '
    'Fields were segmented from Sentinel-2 imagery with the Segment Anything Model and classified as canola, cereal '
    'or legume. The classifier was a gradient-boosted model trained on 2,194 National Variety Trial (NVT) records '
    'provided by the Grains Research and Development Corporation (GRDC). Each polygon carries a predicted class and '
    'confidence score. We provide nine annual maps and a multi-year paddock layer of 1.83 million paddocks, built '
    'from the boundaries that persist across seasons. Each paddock carries its crop group in every season, so crop '
    'sequences can be followed paddock by paddock. Against farmer-drawn outlines of cropping paddocks, 60% were '
    'matched by the paddock layer at an intersection over union of 0.5 or more. The canola share of crop area was '
    'compared with Australian Bureau of Statistics (ABS) sown area in about 150 regions from 2022 to 2024. The median '
    'absolute error was 4 to 7 percentage points, and mapped crop area was 88-96% of the ABS sown area. Combined with a national tree '
    'cover layer, the paddock layer holds 1.1 to 1.4 million km of boundary without tree cover. These boundaries are '
    'candidate sites for new shelterbelts.')
rb('abstract', 'We present a national dataset of canola', 'We present a national dataset', None, ABSTRACT)

# ------------------------------------------------------------------ background
rb('bg grains', 'is a major export industry', 'Australia', '(ABARES, 2025).',
   'Australia’s grains industry is a major export industry, with a gross value of $26.7 billion in 2024-2025 '
   '(ABARES, 2025). Winter crop production was 60.5 million tonnes in that season, including cereals, oilseeds and '
   'pulses (ABARES, 2026).')
rp('bg wheat&', 'is a major export industry', 'Cereals (wheat & barley)', 'Cereals (wheat and barley)')
rb('bg uses', 'is a major export industry', 'Knowing where each crop is grown', 'publishes state and national totals.',
   'Knowing where each crop is grown in each season supports research on productivity and crop rotations, as well '
   'as biosecurity planning. The Australian Bureau of Statistics (ABS) publishes sown area and production statistics '
   'by region and state. The Australian Bureau of Agricultural and Resource Economics and Sciences (ABARES) publishes '
   'state and national totals.')
SHELTER_BG = (
    'This dataset was built for research on shelterbelts in cropping land. Shelterbelts are rows of trees and shrubs '
    'planted to shelter crops and livestock from wind. Field studies in the National Windbreaks Program found that '
    'shelter can raise crop yields near the trees (Cleugh et al., 2002). The size of the effect varied with climate, '
    'soil, wind direction and shelterbelt design. Estimating these effects from satellite imagery needs the crop grown '
    'in each paddock in each season. Crop type changes both the yield response to shelter and the spectral signal '
    'used to measure productivity. Management also differs between paddocks and seasons, for example through the '
    'rotation. A paddock-level crop history lets an analysis compare the same crop in the same season, or the same '
    'paddock across seasons. Paddock boundaries are also candidate sites for new shelterbelts, since they are already '
    'fenced and sit at the edge of cropping operations.')
do('bg shelter par', lambda: d.new_par(F('is a major export industry'), SHELTER_BG))
rp('bg boogaard', 'Several products map cropland', 'the training data has a large gap over Australia (Boogard et al., 2023)',
   'their reference data contain few samples from Australia (Boogaard et al., 2023)')
rp('bg nlum', 'Several products map cropland', 'provides 250 m probability surfaces per commodity for 2020-2021',
   'gives the probability of each agricultural commodity in every 250 m cell for 2020-21')
rp('bg 90%', 'Several products map cropland', 'Both report accuracies above 90% within their regions.',
   'Sharma et al. (2026) reached 93% overall accuracy when predicting unseen seasons. Al-Shammari et al. (2024) '
   'reached 87-99% at unseen sites, and 70-92% in unseen seasons.')
rp('bg release', 'Several products map cropland', 'neither paper points to a public release of its classified map',
   'neither study released its classified maps or training data')
ins('bg boundary products', 'Several products map cropland',
    'Two products map field boundaries without crop type. Fields of the World (FTW) predicts field boundaries '
    'worldwide from Sentinel-2 for 2024 and 2025 (Kerner et al., 2024). ePaddocks maps paddock boundaries across the '
    'Australian grain region with a deep learning model, and is sold under licence by CSIRO (Waldner and Diakogiannis, '
    '2020; Diakogiannis et al., 2026).')
rp('bg release dataset', 'We release a dataset that maps',
   'We release a dataset that maps every segmented field in the Australian cropping belt for 2017 to 2025 using '
   'Sentinel-2 imagery',
   'We release a dataset of field boundaries across the Australian cropping belt, with the crop group grown in each '
   'field from 2017 to 2025, mapped from Sentinel-2 imagery')
rp('bg products', 'Cereal polygons also carry a', 'Cereal polygons also carry a yield estimate.',
   'The dataset has two products. The annual maps show where each crop group was grown in each season. The paddock '
   'layer follows one set of paddock outlines through all nine seasons, so crop sequences and shelterbelt effects '
   'can be studied paddock by paddock.')
rp('bg compared', 'We validated the maps against ABS',
   'We validated the maps against ABS sown-area statistics and compared them with WorldCereal and NLUM.',
   'We compared the maps with ABS and ABARES sown-area statistics, WorldCereal and NLUM. We validated the field '
   'boundaries against farmer-drawn paddock outlines.')
rb('bg results', 'Technical Validation reports these comparisons', 'Canola', 'rather than canola.',
   'In 2024 the canola share of classified area tracked ABS with r = 0.76 across 151 regions. Mapped crop area in '
   'those regions was 88% of the ABS sown area. Lightly cropped regions were over-called and heavily cropped regions '
   'were under-called. Legume had the largest share error, at 16% of classified area against 9% in ABS.')

# ------------------------------------------------------------------ methods
rp('fig note', 'Figures currently all auto-generated',
   '[Figures currently all auto-generated by claude, I might make some cleaner versions with QGIS & draw.io]', '')
rp('fig1 caption', 'pipeline overview b) alongside', 'A) pipeline overview b) alongside an example map.',
   '(a) Pipeline overview. (b) Example of the classified map for one 9 km tile in 2024.')
rp('129 M ha', 'The tiles therefore cover 129 M ha', '129 M ha region,', '129 M ha,')
rb('data sources nvt', 'Ground truth for the classifier', 'Ground truth for the classifier', 'labelled sample of that crop.',
   'Training labels came from GRDC NVT data, provided on 1 May 2025 under an NVT Resource Sharing Licence Agreement. '
   'The data cover 4,479 trials of nine crops sown from 2017 to 2024 with valid coordinates. Each trial coordinate '
   'marks Plot 1-1, one corner of a small block of variety plots inside a commercial paddock (GRDC, 2026, section '
   '8.12). NVT trials should be sown to germinate within five days of the same surrounding crop type (GRDC, 2026, '
   'section 8.8). The protocols also recommend that the host paddock is in the same rotation phase as the trialled '
   'crop (GRDC, 2026, section 6.4). The paddock around a trial is therefore usually sown to the trial crop, and was '
   'used as a labelled sample of that crop. No trial locations, identifiers, dates or yields are included in the '
   'released data.')
rp('abares series', 'ABARES state-level sown area was used',
   'ABARES state-level sown area was used as an independent reference series for regional comparison.',
   'ABARES state-level sown area was used as a second comparison series. ABS cereal area was wheat and barley, since '
   'much of the sown oat area is grazed or cut for hay. ABS legume area was lupin, chickpea, faba bean and lentil.')
ins('nlum method', 'ABARES state-level sown area was used',
    ' These surfaces spread the 2020-21 ABS agricultural census across agricultural land in each SA2, using MODIS '
    'vegetation profiles and climate layers.', after='mentioned above.')
rp('nlum shares', 'ABARES state-level sown area was used',
   'They were also used as an independent comparison product for the ratio of the different crop groups.',
   'They were also used to compare the shares of the three crop groups.')
rp('worldcereal further', 'ABARES state-level sown area was used', 'was used as a fourth comparison product.',
   'was used as a further comparison product. Farmer-drawn paddock outlines from the AgriWebb farm management '
   'platform were used as a reference for field boundaries. The national tree cover and shelter layers of Bradley '
   'et al. (XXXX) were used to measure shelter and tree cover along paddock boundaries.')
rp('350 m', 'Neighbouring tiles overlap by', 'overlap by 350m', 'overlap by 350 m')
rp('area totals', 'A 3 km tile size was also tested', 'better matched the independent area totals',
   'better matched the ABS area totals')
rp('double stop', 'A 3 km tile size was also tested', 'merging the results..', 'merging the results.')
rb('ftw methods', 'Fields of the World (Kerner et al., 2024) was tested', 'Fields of the World', None,
   'Field boundaries were compared with two references. Fields of the World (FTW, Kerner et al., 2024) predicts '
   'field boundaries from Sentinel-2 for 2024 and 2025. Each season of our maps was compared with the FTW '
   'predictions of the same season, at the 557 NVT trials sown in 2024. No outline of the trial paddock is recorded, '
   'so this comparison used whether each source had a polygon containing the trial point, and its size. The second '
   'reference was 5,219 paddock outlines drawn by farmers in the AgriWebb farm management platform, in 251 cells of '
   '6 km. For each reference paddock the best intersection over union (IoU) with any mapped polygon was recorded. A '
   'paddock was counted as matched at an IoU of 0.5 or more. Boundary precision and recall were computed at a 20 m '
   'tolerance from points every 10 m along each boundary. Most AgriWebb farms are grazing enterprises, so scores are '
   'reported for paddocks of 5-300 ha and for the 141 of those with a sowing or harvest record. The accuracy of '
   'SAM-based field extraction from Sentinel-2 varies between agricultural regions (Ferreira et al., 2025).')
rb('labelling', 'The trial sites were often', 'The trial sites were often', 'data instead.',
   'The trial site itself was often segmented by SAMGeo as its own polygon, but it is small and has bare soil between '
   'plots. The NVT label was instead applied to the paddock surrounding each trial site. NVT protocols ask for this '
   'paddock to be sown to the same crop within about five days of the trial (GRDC, 2026, section 8.8).')
rp('three groups', 'We reduced the nine crops', 'the three groups which resolved',
   'three groups (canola, cereals and legumes), which resolved')
rp('X%', 'held-out trials', '(X%)', '(25% of the 2,194)')
ins('spatial split', 'held-out trials',
    ' The spatial split used five-fold cross-validation grouped by site, scored on the same 543 trials.',
    after='tested on 2023-2024.')
delp('yield heading', 'Yield estimation')
delp('yield methods', 'Cereal yield (wheat, barley and oat pooled)')
rp('presence gate', 'A polygon was classified only if it passed four checks',
   'This presence gate is therefore what separates cropped fields from pasture, forests and other landuse types may '
   'also present as segmented polygons that pass the size filter.',
   'This presence gate therefore separates cropped fields from pasture, forest and other land uses that also pass the '
   'size filter.')
rp('ndvi amp gate', 'A polygon was classified only if it passed four checks',
   'Every polygon carries its NDVI amplitude, so a user can apply a different threshold if needed.',
   'Every polygon that reached the presence gate carries its NDVI amplitude, so a user can apply a different '
   'threshold.')
rp('comparison protocol', 'Validation protocol', 'Validation protocol', 'Comparison protocol')
delp('protocol bracket', 'I don’t really understand this')
rp('composition def', 'Crop composition percentages and total area',
   'Crop composition percentages and total area were compared against ABS sown area for 2024.',
   'The share of classified area in each crop group (the crop composition) and the total crop area were compared '
   'against ABS sown area for 2024.')
rb('option A', 'A second check compared two ways', 'A second check compared', None,
   'Classified area and share errors were also recalculated at five NDVI amplitude thresholds (Table 5). Confidence '
   'intervals on area are not reported. They would need a probability sample of crop labels (Olofsson et al., 2014), '
   'and none exists for Australia.')
rb('worldcereal protocol', 'The 2024 map was also compared at the pixel level', 'The 2024 map was also compared',
   'wintercereals layers.',
   'The 2021 map was compared with WorldCereal 2021 v100 at a random sample of 250,000 of its 1,009,494 field '
   'centroids. Each centroid was checked against the temporarycrops and wintercereals layers. The 2024 map was '
   'compared with the NLUM v7 grazing surface at 250,000 centroids in the same way.')
rp('nlum check', 'Finally, the map was scored at the 533',
   'NLUM was used to check whether polygons of each class sit on land NLUM rates as probable for that commodity.',
   'This tested whether abstained polygons sit on land NLUM rates as probable grazing.')
rp('533 grid', 'Finally, the map was scored at the 533', 'from 2023 and 2024.',
   'from 2023 and 2024 that fall on the tile grid.')
MULTI = (
    'The pipeline above was applied to every season from 2017 to 2025 on the same 15,968-tile grid. A multi-year '
    'paddock layer was then built from the boundaries that persist across seasons (Fig. 8). Each season\'s polygons '
    'were rasterised on a 10 m grid, whether classified or not. A pixel was counted as an edge in a season when it '
    'bordered a different polygon, with a one-pixel tolerance so that boundaries shifting by a pixel still line up. '
    'A pixel was taken as a paddock boundary when it was an edge in at least two seasons. It also had to be an edge '
    'in at least a quarter of the seasons in which it was segmented. Paddocks were grown from the remaining interior '
    'pixels by a watershed on the number of edge seasons. Seeds were groups of at least 50 such pixels that lay in a '
    'polygon interior in at least two seasons. Growth was limited to land that lay inside a polygon in at least two '
    'seasons, and paddocks under 1 ha were dropped. The work ran on 10 km cells with a 1.5 km overlap, and '
    'each paddock was kept in the cell holding its centre. Each paddock then took a label for every season from the '
    'polygons covering it. The label is the crop group covering at least half of the paddock. NoCrop marks a paddock '
    'covered by a polygon below the presence gate, and Unclassified one covered by another abstained polygon. Mixed '
    'marks a paddock where no class covers half, and None one where less than half was segmented. For comparison, a '
    'consensus layer joined polygons from different seasons where their IoU was at least 0.5, and kept fields found '
    'in at least five seasons. The ABS comparison above was repeated for 2022 and 2023, the other seasons with SA2 '
    'sown-area statistics. Mapped state totals were compared with ABARES sown area for all nine seasons, excluding '
    'figures still flagged as forecasts. Crop sequences were counted on paddocks classified in consecutive seasons.')
rb('multi-year', 'The pipeline above was applied to every season', 'The pipeline above', None, MULTI)

# ------------------------------------------------------------------ data records
rp('sa2 comparison', 'Fig. 2 shows the tile grid', 'the SA2s used for validation', 'the SA2s used for the ABS comparison')
rb('fig3 caption', 'The 2024 national map on a 3 km grid', 'The 2024 national map', None,
   'The 2024 national map on a 3 km grid. Each cell shows the most common class among its classified polygons. '
   'Canola and legumes are minorities almost everywhere, so a cell takes either class once it reaches a quarter of '
   'the cell\'s classified polygons. Grey cells hold no classified field.')


def swap_image(caption_snip, png, before_caption):
    """Delete the image paragraph next to a caption and insert the new image in its place (tracked)."""
    cap = F(caption_snip)
    sib = cap.getprevious() if before_caption else cap.getnext()
    while sib is not None and not list(sib.iter('{%s}drawing' % tc.W)):
        sib = sib.getprevious() if before_caption else sib.getnext()
    if sib is None:
        raise LookupError('no image next to ' + caption_snip)
    new = d.new_image_par(sib, png)
    d.delete_par(sib)
    return new


do('fig3 image', swap_image, 'The 2024 national map on a 3 km grid', f'{FIG}/Fig03_national_map.png', False)
rp('pred bracket', 'pred: the predicted class',
   ' [It should be fairly cheap to reclassify the abstained ones if we want - the expensive thing was the SAMGeo '
   'segmentations]', '')
ins('probs no_crop', 'confidence: the classifier', ' These probabilities are also recorded on polygons abstained as '
    'no_crop_signal.')
rp('ndvi_amp attr', 'ndvi_amp: the NDVI amplitude', 'on every polygon.', 'on every polygon that reached the presence gate.')
delp('yield attr', 'yield_tha and yield_tha_calibrated')
rp('product 2 title', 'consensus field layer, 2017-2025', 'consensus field layer', 'multi-year paddock layer')
PRODUCT2 = (
    'One GeoPackage holds 1,834,808 paddocks covering 48.1 M ha, built from boundaries that persist across the nine '
    'seasons (Methods, Fig. 8). Of these, 877,804 paddocks (30.7 M ha) were classified as a crop group in at least two '
    'seasons. Each paddock carries crop_<year>, share_<year> and status_<year> for every season. crop is the label '
    'described in Methods, and share is the fraction of the paddock covered by that class. status records whether the '
    'paddock was one polygon that season (single), divided between two or more polygons that each cover at least 20% '
    'of it (split), part of a polygon at least 1.5 times its size (merged) or absent. Each paddock also records the number of seasons it was present and '
    'classified, the number of crop groups it grew, and the mean number of seasons in which its pixels were an edge. '
    'This layer is intended for analyses that follow a paddock through time, such as crop sequences and shelterbelt '
    'effects. Its outlines come from boundaries seen in several seasons, so they can differ from any single season\'s '
    'segmentation.')
rb('product 2', 'One GeoPackage holds one polygon per field', 'One GeoPackage', None, PRODUCT2)
rb('model artefacts', 'are released with the data (Code Availability)', 'The classifier', None,
   'The trained classifier is not released, since it was trained on NVT data owned by GRDC. The pipeline code is '
   'released (Code Availability), so researchers with access to NVT data can retrain it.')

# ------------------------------------------------------------------ technical validation
ins('S1 pointer', 'The map therefore does not resolve legumes to species',
    ' Supplementary Fig. S1 gives the nine-crop confusion matrices as percentages.')
delp('experiments bracket', 'worth mentioning these other experiments')
rb('experiments', 'The alternatives listed in Methods were scored', 'The alternatives', None,
   'Random forests, extra trees, logistic regression and fine-tuned Presto embeddings all scored below the '
   'gradient-boosted model on the same test set. Their macro F1 ranged from 0.745 to 0.857. Adding Sentinel-1 '
   'backscatter lowered macro F1 by 0.023 (temporal) and 0.018 (spatial).')
delp('trust bracket', 'how much I trust the training dataset')
rp('recorded area', 'The released pipeline was scored at the 533 test trials',
   "The polygon containing a site was within a factor of two of the trial field's recorded area at 91% of sites.",
   'Label error sets a floor on these scores. A flowering check found that 2.0-4.6% of reviewed canola trial fields '
   'were probably not canola outside the trial plots. No paddock outline is recorded for NVT trials, so boundary '
   'accuracy was assessed against farmer-drawn outlines (Field boundaries, below).')


def replace_table3():
    t = d.table('3,925,186')
    new = d.table_copy(t)
    vals = {('2022', 'Canola'): '3,347,759', ('2022', 'Cereal'): '11,938,887', ('2022', 'Legume'): '3,925,330',
            ('2023', 'Canola'): '2,885,634', ('2023', 'Cereal'): '11,857,190', ('2023', 'Legume'): '2,361,062',
            ('2024', 'Canola'): '3,021,304', ('2024', 'Cereal'): '13,045,082', ('2024', 'Legume'): '3,509,841'}
    rows = new.findall(q('tr'))
    Doc12.set_cell(rows[0].findall(q('tc'))[4], 'Mapped area (ha)')
    n = 0
    for tr in rows[1:]:
        tcs = tr.findall(q('tc'))
        key = (d.cell_text(tcs[0]).strip(), d.cell_text(tcs[1]).strip())
        Doc12.set_cell(tcs[4], vals[key])
        n += 1
    assert n == 9, n
    d.table_insert(new, t)
    spacer_after(t)
    d.table_delete(t)


do('table 3', replace_table3)
rp('table 3 caption', 'National sown area from the two official series',
   'National sown area from the two official series.',
   'National sown area from the two official series, and the mapped classified area.')
delp('fig5 bracket', 'might be better to have 3 of these')
do('fig5 image', swap_image, 'The 2024 map against ABS in 151 SA2 regions', f'{FIG}/Fig05_abs_validation_by_class.png',
   True)
rb('fig5 caption', 'The 2024 map against ABS in 151 SA2 regions', 'The 2024 map against ABS', None,
   'Share of classified area in each crop group against ABS, 2024, in the 151 SA2s at least 50% covered by the map. '
   '(a) Canola, r = 0.76. (b) Cereal, r = 0.79. (c) Legume, r = 0.61.')
rb('abs area', 'Across the 151 well-covered SA2s', 'The mapped area of all three classes', None,
   'The cereal share tracks ABS with r = 0.79, and the legume share with r = 0.61. The median SA2 has 1.10 times the '
   'crop area ABS records, but weighted by area the ratio is 0.88. SA2s with little cropping are over-called and '
   'SA2s with the most cropping are under-called. Legume takes a larger share of classified area than in ABS, and '
   'canola a smaller share (Table 4). In hectares, mapped cereal area is 74% of the ABS cereal area nationally.')


def replace_table4():
    t = d.table('Absorbed')
    new = d.table_copy(t)
    d.drop_column(new, 4)
    d.drop_column(new, 2)
    d.table_insert(new, t)
    spacer_after(t)
    d.table_delete(t)


do('table 4', replace_table4)
ins('worldcereal 2021', 'Against WorldCereal\'s temporarycrops layer',
    ' WorldCereal global products exist only for 2021, so the comparison uses the 2021 map.')
delp('nlum bracket', 'really worth comparing against NLUM')
rb('nlum result', 'Against NLUM, the median oilseed probability', 'Against NLUM', None,
   'Against the NLUM v7 grazing surface, the median grazing probability is 60.7% at abstained centroids and 16.9% at '
   'classified centroids. Abstained polygons therefore sit mostly on land NLUM rates as probable grazing.')
# yield technical validation: heading, paragraph, Table 6 and Figure 6
do('yield tv heading', lambda: d.delete_any([p for p in d.paras() if d.text(p).strip() == 'Yield'][0]))
delp('yield tv par', 'The cereal yield model reaches a spatial-transfer')
delp('table 6 caption', 'Cereal yield models before calibration')
do('table 6', lambda: d.table_delete(d.table('Satellite, year and state')))
do('fig6 image', lambda: d.delete_par([p for p in d.paras() if list(p.iter('{%s}drawing' % tc.W)) and
                                       'released cereal yield model' in d.text(p.getnext())][0]))
delp('fig6 caption', 'The released cereal yield model. (a)')
rp('abares ratio', 'Figure 7 summarises the nine seasons',
   'The ABS state totals are lower than ABARES in every season, at 0.62 to 0.85 of the ABARES area for the three '
   'groups combined.',
   'Nationally, mapped classified area is 0.62 to 0.85 of the ABARES sown area for the three groups combined '
   '(Fig. 7a). Most of the shortfall is cereal, at 0.56 to 0.78 of ABARES. Across the nine seasons, mapped national '
   'area tracks ABARES with r = 0.90 for cereal, 0.83 for canola and 0.62 for legume.')
SEQ = (
    'In the paddock layer, 877,804 paddocks were classified in at least two seasons (Fig. 8). Of consecutive '
    'classified seasons, canola was followed by cereal in 79.4% of cases and by canola in 11.1%. Canola is normally '
    'grown as a break crop between cereals, so a high rate of repeated canola would point to classification error. '
    'The most common three-season sequence was continuous cereal (24%), followed by cereal-canola-cereal (11%) and '
    'cereal-legume-cereal (9%). Of the 416,159 paddocks classified in five or more seasons, 50% grew two crop groups '
    'and 37% grew all three. One paddock in eight was split between polygons in at least one season. Nearly two '
    'thirds were part of a larger polygon in at least one season, mostly where SAM joined neighbouring paddocks. In '
    'the consensus layer, the median IoU between a field\'s polygons in consecutive seasons was 0.93.')
rb('sequences', 'The median IoU between a field', 'The median IoU', None, SEQ)
rp('sentinel-2b', 'The 2017 map has 1,257,653 polygons', 'due to the Sentinel-2B satellite not being operational yet',
   'because Sentinel-2B only began acquiring imagery partway through the 2017 season')
rb('cereal shortfall', 'how much we were underpredicting cereals', '[', None,
   'The map calls less cereal area than ABARES in every season (Fig. 7a). The shortfall is largest in Western '
   'Australia and South Australia. In 2024, unsegmented polygons over 300 ha covered 4.6 M ha nationally and polygons '
   'below the presence gate 7.3 M ha. Together these exceed the 4.8 M ha gap between mapped classified area and ABARES '
   'sown area for the three groups. It is not known how much of that abstained area was cropped.')


def tv_new_sections():
    fig7cap = F('The nine national maps. (a)')
    body = F('Figure 7 summarises the nine seasons')
    h2 = F('Map accuracy at trial sites')
    img8 = d.new_image_par(fig7cap, f'{FIG}/v3/FigV3_timeseries_example.png')
    cap8 = d.new_par(img8, [('Figure 8.', {'bold': True}),
                            ' One 4 km window in the Riverina, New South Wales, in each season from 2017 to 2025. Fills '
                            'show each season\'s polygons by class. Black lines are the paddock-layer outlines, the same in '
                            'every panel. The last panel shows how many crop groups each paddock grew. Paddocks '
                            'classified in fewer than two seasons are not outlined.'], like=fig7cap)
    h = d.new_par(cap8, 'Field boundaries', like=h2, keep_style=True)
    p1 = d.new_par(h, 'At the 557 NVT trials sown in 2024, FTW contained the trial point more often than the SAM maps in '
                   'both seasons. It did so at 90.7% of trials against 62.5% in 2024, and at 91.9% against 73.4% in '
                   '2025. Where both contained the point, the median FTW polygon was 109 ha in 2024 and 117 ha in 2025, '
                   'against 55 ha and 76 ha for SAM. FTW was at least three times larger at 32% and 26% of these trials. '
                   'The median IoU between the two polygons was 0.53 in 2024 '
                   'and 0.58 in 2025.', like=body)
    p2 = d.new_par(p1, 'Against 141 farmer-drawn cropping paddocks of 5-300 ha, the paddock layer matched 60% at an IoU '
                   'of 0.5 or more, with a median best IoU of 0.67 (Fig. 9). The 2024 map matched 42%, the 2025 map 36% '
                   'and the consensus layer 29%. The paddock layer also had the highest boundary F-score at 20 m, 65% '
                   'against 53% for the 2024 map. Over all 3,044 AgriWebb paddocks of 5-300 ha, most of them on grazing '
                   'farms, the paddock layer matched 27% and the 2024 map 17%. More than half of them had no 2024 polygon '
                   'at all, since the maps target cropping land.', like=body)
    img9 = d.new_image_par(p2, f'{FIG}/v3/boundary_eval_agriwebb.png')
    d.new_par(img9, [('Figure 9.', {'bold': True}),
                     ' Field boundaries against 141 farmer-drawn cropping paddocks of 5-300 ha. (a) Share matched at an '
                     'IoU of 0.5 or more. (b) Median best IoU. (c) Boundary F-score at a 20 m tolerance.'], like=fig7cap)


do('tv new sections', tv_new_sections)


def usage_notes():
    h1 = F('Data Availability')
    body = F('Figure 7 summarises the nine seasons')
    fig7cap = F('The nine national maps. (a)')
    h = d.new_par(h1, 'Usage Notes', like=h1, keep_style=True, before=True)
    texts = [
        'The annual maps and the paddock layer were built for analyses of shelterbelts and crop productivity. '
        'Productivity measured from imagery differs between crop groups and between seasons. An analysis of shelter '
        'effects can compare paddocks growing the same crop group in the same season. The paddock layer also allows '
        'comparisons within a paddock across seasons with the same crop, which remove fixed differences in soil and '
        'management. The previous season\'s crop can be added as a covariate for rotation effects, and seasons labelled '
        'NoCrop or Unclassified can be left out.',
        'We crossed the paddock layer with the annual shelter categories of the national tree cover layers (Bradley et '
        'al., XXXX). The 802,511 paddocks classified in at least two seasons, with under 20% tree cover inside, were '
        'used. In 2025, 16.5% of their farmland was sheltered. The sheltered share was similar across crop groups and '
        'seasons, at 13-18% (Fig. 10a).',
        'Paddock boundaries were sampled every 10 m. A sample was counted as treed when tree cover lay within 10 m or '
        '20 m of it in 2025, and boundaries shared by two paddocks were counted once. These paddocks have 1.74 million '
        'km of boundary, and 18% of it already has tree cover within 10 m. The untreed length is 1.13 to 1.42 million '
        'km, depending on the tree distance and on whether gaps shorter than 100 m are kept (Fig. 10b). Of the 1.42 '
        'million km, 0.44 million km is shared with a neighbouring mapped paddock, so it is an internal fence line. Belts 5, 10, 20 and 30 m wide on all of these boundaries would '
        'occupy 0.6-0.7, 1.1-1.4, 2.3-2.8 and 3.4-4.3 M ha (Fig. 10c). That is 1.9-14.4% of the paddock area. '
        'Unsheltered farmland within 200 m of an untreed boundary makes up 58.5% of the farmland in these paddocks. '
        'This is an upper bound on the area new belts could shelter, since it ignores wind direction.',
        'Users can filter the annual maps on confidence, ndvi_amp, raster_cut_m and class_conflict to trade coverage '
        'for accuracy. In the paddock layer, share and status flag seasons in which a paddock was split or merged. '
        'Legume fields are not resolved to species. The 2017 map has fewer clear observations per field than later '
        'seasons, so its field counts are less comparable (Technical Validation). [PLACEHOLDER: an interactive Earth '
        'Engine viewer of all nine seasons, to add once GRDC approves.]',
    ]
    last = h
    for t in texts:
        last = d.new_par(last, t, like=body)
    img = d.new_image_par(last, f'{FIG}/v3/shelter_combined_paddocks.png')
    d.new_par(img, [('Figure 10.', {'bold': True}),
                    ' Shelter and untreed boundaries of the 802,511 paddocks classified in at least two seasons. (a) Share '
                    'of farmland sheltered in each season, by crop group, from the national shelter layers. (b) Untreed '
                    'boundary length under three definitions. (c) Area of belts of four widths on those boundaries, for '
                    'the range in (b).'], like=fig7cap)


do('usage notes', usage_notes)

# ------------------------------------------------------------------ availability, acknowledgements, AI, references
rb('data availability', 'deposited at Zenodo under DOI XXX. The NVT training dataset', 'The annual national maps',
   'resource-sharing).',
   'The annual national maps and the paddock layer described in Data Records are deposited at Zenodo under DOI XXX, '
   'under a [CC BY 4.0, or the licence agreed with GRDC] licence. The NVT data used for training are owned by GRDC '
   'and were provided under an NVT Resource Sharing Licence Agreement, so the authors cannot share them. Researchers '
   'can request NVT data from GRDC at https://nvt.grdc.com.au/r-and-d-collaborative-partnership/resource-sharing. '
   'The AgriWebb paddock outlines used for boundary validation are not public.')
ins('ftw public', 'ABS and ABARES statistics, the NLUM probability surfaces and WorldCereal are public',
    ' Fields of the World predictions are public under CC BY 4.0.')
rb('code availability', 'The pipeline code (segmentation, labelling', 'The pipeline code', None,
   'The pipeline code (segmentation, labelling, classification, abstention, multi-year paddock layer and comparison '
   'scripts) contains no site-level records and is released at https://github.com/ChristopherBradley/paddock-species. '
   'The trained classifier is not released, since it was trained on NVT data owned by GRDC.')
rp('acknowledgement', 'We thank the Grains Research and Development Corporation and the National Variety Trials',
   'We thank the Grains Research and Development Corporation and the National Variety Trials network for providing '
   'the training data that made the crop classifications possible.',
   'This research was enabled by GRDC through the provision of data resources generated as part of the NVT program. '
   'We thank the NVT Trial Service Providers and trial co-operators. We thank AgriWebb for access to farm paddock '
   'outlines.')
rp('ai heading', 'AI Usage Statement?', 'AI Usage Statement? (Claude Code & Night Owl Research Agent (NORA))',
   'AI Usage Statement')
do('ai statement', lambda: d.new_par(F('AI Usage Statement'), 'Claude Code (Anthropic) was used through the Night Owl '
                                     'Research Agent to write and run analysis code and to draft parts of the text. All '
                                     'code, results and text were checked by the authors.',
                                     like=F('The authors declare no competing interests.')))
delp('refs bracket', 'I haven’t read these yet')
rp('ref nlum doi', 'agricultural commodity probability surfaces, version 7', 'Canberra. XXX', 'Canberra. doi:10.25814/w175-xh85')
rp('ref sulik doi', 'Spectral considerations for modeling yield of canola', '161-174. XXX', '161-174. doi:10.1016/j.rse.2016.06.016')
rp('ref tian doi', 'A novel spectral index for automatic canola mapping', '1113. XXX', '1113. doi:10.3390/rs14051113')
rb('ref grdc', 'National Variety Trials protocols. Grains Research', 'GRDC (XXXX)', None,
   'GRDC (2026). NVT Protocols, version 2.3. Grains Research and Development Corporation, Canberra. '
   'https://nvt.grdc.com.au/nvt-protocols (accessed 21 September 2026).')
NEW_REFS = [
    ('Agricultural commodities: September quarter 2025',
     'ABARES (2026). Australian crop report: June 2026, state crop data. Australian Bureau of Agricultural and Resource '
     'Economics and Sciences, Canberra. XXX'),
    ('Building a community-based open harmonised reference data repository',
     'Bradley, C. et al. (XXXX). [National tree cover and shelter layers, TERN data deposit. Title and DOI to add.]'),
    ('Building a community-based open harmonised reference data repository',
     'Cleugh, H.A., Prinsley, R., Bird, R.P., Brooks, S.J., Carberry, P.S., Crawford, M.C., Jackson, T.T., Meinke, H., '
     'Mylius, S.J., Nuberg, I.K., Sudmeyer, R.A. and Wright, A.J. (2002). The Australian National Windbreaks Program: '
     'overview and summary of results. Australian Journal of Experimental Agriculture, 42(6), 649-664. '
     'doi:10.1071/EA02003'),
    ('Building a community-based open harmonised reference data repository',
     'Diakogiannis, F.I. et al. (2026). [Title and authors to confirm.] Remote Sensing of Environment, 347, 115695. '
     'https://www.sciencedirect.com/science/article/pii/S0034425726004657'),
    ('Building a community-based open harmonised reference data repository',
     'Ferreira, L.B., Martins, V.S., Aires, U.R.V., Wijewardane, N., Zhang, X. and Samiappan, S. (2025). FieldSeg: a '
     'scalable agricultural field extraction framework based on the Segment Anything Model and 10-m Sentinel-2 '
     'imagery. Computers and Electronics in Agriculture, 232, 110086. doi:10.1016/j.compag.2025.110086'),
    ('a dynamic open-source system for global-scale',
     'Waldner, F. and Diakogiannis, F.I. (2020). Deep learning on edge: extracting field boundaries from satellite '
     'images with a convolutional neural network. Remote Sensing of Environment, 245, 111741. '
     'doi:10.1016/j.rse.2020.111741'),
]


def add_refs():
    last = {}
    for after, text in NEW_REFS:
        ref = last.get(after, F(after))
        last[after] = d.new_par(ref, text, like=F(after))


do('new refs', add_refs)


def supplement():
    ref = F('samgeo: a Python package for segmenting geospatial data')
    h1 = F('Data Availability')
    h = d.new_par(ref, 'Supplementary Information', like=h1, keep_style=True)
    img = d.new_image_par(h, f'{FIG}/v3/FigS1_confusion_species9_pct.png')
    d.new_par(img, [('Supplementary Figure S1.', {'bold': True}),
                    ' Nine-crop confusion matrices on the 543 fixed test trials, as row percentages. Numbers in brackets '
                    'are test trials per crop, and lines separate the three crop groups. (a) Temporal transfer, macro '
                    'F1 0.36. (b) Spatial transfer, macro F1 0.33.'], like=F('The nine national maps. (a)'))


do('supplement', supplement)

rp('9km x 9km', 'ABARES state-level sown area was used', 'the 15,968 tiles of 9km x 9km mentioned above',
   'the 15,968 tiles of 9 km described above')
rp('9km tile', 'A 3 km tile size was also tested', 'Hence the 9km tile size', 'Hence the 9 km tile size')
rp('wc ground truth', 'Against WorldCereal\'s temporarycrops layer',
   'WorldCereal is an independent product rather than ground truth, so this',
   'WorldCereal is itself a model output, so this')

# ------------------------------------------------------------------ comment replies
from replies_v3 import REPLIES, NEW_COMMENTS  # noqa: E402
for cid, text in REPLIES.items():
    do(f'reply {cid}', d.reply, cid, text)
for snip, text in NEW_COMMENTS:
    do('comment ' + snip[:20], lambda s=snip, t=text: d.comment(F(s), t))

d.save()
pack(WORK, OUT)
print('wrote', OUT)
if d.failures:
    print('\nFAILURES:')
    for lab, err in d.failures:
        print(f'  {lab}: {err}')
    sys.exit(1)
