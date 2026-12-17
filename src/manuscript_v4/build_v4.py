"""Build v4 of "NVT Cropping Polygons" from the Drive docx export of the v3 doc (1LAfvHy6..., 2026-12-09).

Chris's v3 comments (2026-12-09): track only what changes (no retyped sentences), a comment beside every tracked
change saying why, yield back but plainly coarse (153 features, no calibration factor, state-year R2/MAE and line
plots), AgriWebb out, notes block stays, Justin's notes moved into a comment, plus the per-sentence comments.

Every paragraph holding a Claude suggestion is rebuilt by rediff.rebuild as a word-level diff between Chris's text
(Claude suggestions rejected) and the v4 target. Targets are listed in EDITS, each with a reason (REASONS) that
becomes a Claude comment on the changed span. Replies to the open threads are in replies_v4.py.

    DOCX_SKILL=<docx skill dir> python build_v4.py <v3 unpacked> <work dir> <out.docx>
"""
import copy
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SB2 = '/home/147/cb8590/Projects/shelterbelts2/output/manuscript'
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(SB2, 'v14_tracked'))
sys.path.insert(0, os.path.join(SB2, 'v9_tracked'))
import tc  # noqa: E402
import tc14  # noqa: E402
from tc14 import Doc12, pack  # noqa: E402
from lxml import etree  # noqa: E402
import rediff  # noqa: E402
from rediff import Para, rebuild, q, local, CLAUDE  # noqa: E402
from replies_v4 import REPLIES, REASONS, NEW_COMMENTS  # noqa: E402

NEW = 'Claude v4'
tc.AUTHOR = NEW
tc14.NEW_AUTHOR = NEW
tc14.OLD_AUTHORS = ('Claude v3',)
tc14.COMMENT_AUTHOR = 'Claude'
rediff.NEW_AUTHOR = NEW

SRC, WORK, OUT = sys.argv[1:4]
SKILL = os.environ['DOCX_SKILL']
FIG = '/home/147/cb8590/Projects/paddock-species/output/figures'
if os.path.exists(WORK):
    shutil.rmtree(WORK)
shutil.copytree(SRC, WORK)
d = Doc12(WORK, comment_script=os.path.join(SKILL, 'scripts', 'comment.py'))
d._img = 800
body = d.body
fail = []

# Google's export repeats commentRangeStart for some threads: keep the last start of each id.
_seen = {}
for _e in d.root.iter(q('commentRangeStart')):
    _seen.setdefault(_e.get(q('id')), []).append(_e)
for _cid, _els in _seen.items():
    for _e in _els[:-1]:
        _e.getparent().remove(_e)

_TR = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', ' ': ' '})


def norm(s):
    return s.translate(_TR)


def all_paras():
    return list(body.iter(q('p')))


def in_table(p):
    return any(local(a) == 'tbl' for a in p.iterancestors())


def find(snip, tables=False):
    hits = []
    for p in all_paras():
        if in_table(p) and not tables:
            continue
        P = Para(p)
        if snip.startswith('='):
            if norm(snip[1:]) in (norm(P.B).strip(), norm(P.A).strip()):
                hits.append(p)
        elif norm(snip) in norm(P.B) or norm(snip) in norm(P.A):
            hits.append(p)
    if len(hits) != 1:
        raise LookupError('%d paragraphs match %r' % (len(hits), snip[:70]))
    return hits[0]


def sub(s, old, new, count=1):
    """Replace old by new in s, matching curly or straight quotes; old must be present."""
    n = norm(s)
    i = n.find(norm(old))
    if i < 0:
        raise ValueError('not found: %r' % old[:70])
    return s[:i] + new + s[i + len(old):]


# ------------------------------------------------------------------------------------------------ targets
ABSTRACT = (
    'We mapped canola, cereal and legume fields across Australia at 10 m, annual resolution. Fields were segmented '
    'from Sentinel-2 imagery using the Segment Anything Model, and classified into three groups. The classifier was '
    'a gradient-boosted model trained on 2,194 National Variety Trial records provided by the Grains Research and '
    'Development Corporation. Each polygon has a predicted class and confidence score, plus a yield estimate for '
    'cereals. The model was run for every year from 2017 to 2025 so we provide nine annual maps and a multi-year '
    'paddock layer showing a time-series of crop types for each paddock. This layer has 1,834,808 paddocks, of which '
    '877,804 were classified as a crop group in at least two seasons. The crop compositions and total areas were '
    'compared against the Australian Bureau of Statistics (ABS) sown-area statistics, and the Australian Bureau of '
    'Agricultural and Resource Economics and Sciences state-level sown area. Canola composition agrees with ABS '
    'within a median of 4-7%, and the map calls 88-96% of the sown area ABS records. The cereal '
    'yield estimate is on the trial scale and is coarse, explaining half the variation in state yields. Crop '
    'presence also agrees with WorldCereal at 76% of sampled fields for the year 2021. The dataset was built as the '
    'crop layer for a national study of shelterbelts and crop productivity. Its 1.1 to 1.4 million km of paddock '
    'boundary without tree cover are candidate sites for new shelterbelts. ')

SHELTER = (
    'Such maps would help research on shelterbelts in cropping land (Cleugh et al., 2002). Crop type and rotation '
    'affect both the yield response to shelter and the satellite signal used to measure it. Paddock boundaries are '
    'also candidate sites for new shelterbelts, since they are already fenced and sit at the edge of cropping '
    'operations.')

FTW_METHODS = (
    'Fields of the World (FTW, Kerner et al., 2024) was tested as an alternative boundary source. FTW predicts field '
    'boundaries from Sentinel-2 for 2024 and 2025. Each season of our maps was compared with the FTW predictions of '
    'the same season, at the 557 NVT trials sown in 2024. No outline of the trial paddock is recorded, so this '
    'comparison used whether each source had a polygon containing the trial point, and its size. The accuracy of '
    'SAM-based field extraction from Sentinel-2 varies between agricultural regions (Ferreira et al., 2025).')

YIELD_METHODS = (
    'Cereal yield (wheat, barley and oat pooled) was estimated by a HistGradientBoostingRegressor trained on 1,119 '
    'cereal trials. It uses the same 153 features as the classifier. This gave a spatial-transfer R² of 0.564 and a '
    'root-mean-square error of 1.16 t/ha. NVT trial yields exceed commercial field yields, so the estimates are on '
    'the trial scale and sit above commercial yields. No calibration was applied. Polygons merged across a tile boundary carry the yield of the '
    'larger polygon. Canola yield is not provided because an optical-only model was no better than a year-and-state '
    'mean (spatial-transfer R² 0.271 against 0.290). Legume yield was not provided due to the large variation in '
    'yields between different species (for example a median of 1.5 t/ha for chickpea against 3.1 t/ha for faba '
    'bean).')

YIELD_TV = (
    'The cereal yield model reaches a spatial-transfer root-mean-square error of 1.16 t/ha, 29% of the 3.97 t/ha '
    'median trial yield. Under temporal transfer the satellite features still reach an R² of 0.49. Against ABARES, '
    'mapped cereal yield explains about half the variation in state yields (Fig. 6). Over the 45 state-seasons with '
    'at least 200,000 ha of cereal, r² = 0.51 and the mean absolute error is 1.51 t/ha. The error is mostly an '
    'offset, since the map is on the trial scale and sits above ABARES in every state-season. Nationally the map '
    'follows the ABARES series across the nine seasons with r² = 0.74. It misses droughts, for example 3.6 t/ha '
    'against 0.85 t/ha in New South Wales in 2018. The yield estimate is therefore poor, but it can still show '
    'coarse differences between seasons and regions.')

TERN_REF = ('Bradley, C. (2026). National Shelterbelt Structure and Extent in Australian Agricultural Landscapes '
            '2017-2025. Terrestrial Ecosystem Research Network [data set]. doi:10.25901/9rcb-9m87')
DIAK_REF = ('Diakogiannis, F.I., Zhou, Z., Wang, J., Mata, G., Henry, D., Lawes, R., Parker, A., Caccetta, P., Furby, '
            'S., Ibata, R., Hlinka, O., Richetti, J., Batchelor, K., Herrmann, C., Toovey, A. and Taylor, J. (2026). '
            'Tackling fluffy clouds: robust agricultural field boundary delineation from Sentinel-1 and Sentinel-2 '
            'satellite image time series. Remote Sensing of Environment, 347, 115695. doi:10.1016/j.rse.2026.115695')


def t_grains(B, A):
    s = sub(B, 'grains is a major', 'grains industry is a major')
    s = sub(s, 'XX tones andvalue', '60.5 million tonnes and value')
    s = sub(s, 'pulses (ABARES, 2025).', 'pulses (ABARES, 2025, 2026).')
    s = sub(s, 'supports market forecasting, biosecurity planning, input supply, and research',
            'supports biosecurity planning and research')
    s = sub(s, 'The Australia Bureau of Statistics (ABS) publishes sown area and production statistics by region and '
               'state. Additionally, the Australia Bureau of Agricultural and Resource Economics and Sciences (ABARES) '
               'publishes state and national totals.',
            'The Australian Bureau of Statistics (ABS) and the Australian Bureau of Agricultural and Resource '
            'Economics and Sciences (ABARES) publish regional and state totals.')
    return s


def t_products(B, A):
    s = sub(B, '(Boogard et al., 2023)', '(Boogaard et al., 2023)')
    s = sub(s, 'Both report accuracies above 90% within their regions.',
            'Sharma et al. (2026) reached 93% accuracy in unseen seasons, and Al-Shammari et al. (2024) reached '
            '87-99% at unseen sites and 70-92% in unseen seasons.')
    s = sub(s, 'its classified map', 'its classified map or training data')
    return s.rstrip() + (
        ' Two products map field boundaries without crop types or yields. Fields of the World (FTW) predicts field '
        'boundaries worldwide from Sentinel-2 for 2024 and 2025 (Kerner et al., 2024). ePaddocks maps paddock '
        'boundaries across the Australian grain region with a deep learning model (Waldner and Diakogiannis, 2020, '
        'Diakogiannis et al., 2026). It is a proprietary product, sold by CSIRO for $4,500 for national coverage.')


def t_release(B, A):
    return B.rstrip() + (
        ' The dataset has two products. The annual maps show where each crop group was grown in each season. The '
        'paddock layer follows one set of paddock outlines through all nine seasons, so crop sequences can be '
        'studied paddock by paddock. ')


def t_bgsummary(B, A):
    i = norm(B).find('We validated the field boundaries')
    j = norm(B).find('Technical Validation reports these comparisons in full.')
    return B[:i] + B[j:]


def t_datasources(B, A):
    s = sub(B, 'mentioned above. They were also used as an independent comparison product',
            'mentioned above. ABARES made these surfaces by distributing the 2020-21 ABS agricultural census across '
            'agricultural land in each SA2, using MODIS vegetation profiles and climate layers. They were also used '
            'as a comparison product')
    return s.rstrip() + (' The national tree cover and shelter layers of Bradley (2026) were used to measure shelter '
                         'and tree cover along paddock boundaries.')


def t_labelling(B, A):
    s = sub(B, 'The trial sites were often found by SAMGeo,',
            'The trial sites were often segmented by SAMGeo as their own polygons,')
    return sub(s, 'within 150 m.', 'within 150 m. This neighbour carries the trial\'s crop, because NVT protocols ask for '
               'the paddock around a trial to be sown to the same crop within about five days (GRDC, 2026, '
               'section 8.8).')


def t_protocol(B, A):
    s = sub(B, 'Crop composition percentages', 'Crop composition (the share of classified area in each crop group)')
    n = norm(s)
    i, j = n.find('A second check'), n.find('A sensitivity table')
    s = s[:i] + s[j:]
    return sub(s, 'A sensitivity table reports', 'A sensitivity table (Table 5) reports')


def t_wc_methods(B, A):
    return ('The 2021 map was also compared at the pixel level with WorldCereal 2021 v100, and the 2024 map with the '
            'NLUM v7 probability surfaces. The comparison used a random sample of 250,000 of the 1,009,494 field '
            'centroids of the 2021 map, checking against the temporarycrops and wintercereals layers. NLUM was used '
            'to check whether abstained polygons sit on land NLUM rates as probable grazing. Finally, the map was '
            'scored at the 533 NVT trials from 2023 and 2024. ')


def t_yattr(B, A):
    s = sub(B, 'yield_tha and yield_tha_calibrated: raw (NVT-equivalent) and ABS-calibrated yield',
            'yield_tha: raw (NVT-equivalent) yield')
    return sub(s, 'on cereal and legume polygons only', 'on cereal polygons only')


def t_code(B, A):
    s = sub(A, 'classification, abstention, multi-year', 'classification, yield estimation, abstention, multi-year')
    return sub(s, 'The trained classifier is not released, since it was trained',
               'The trained classifier and yield model are not released, since they were trained')


def t_fig3(B, A):
    return sub(A, "a quarter of the cell's classified polygons.",
               "a quarter of the cell's classified polygons, which overstates their extent.")


def t_mapacc(B, A):
    return sub(A, ' No paddock outline is recorded for NVT trials, so boundary accuracy was assessed against '
                  'farmer-drawn outlines (Field boundaries, below).', '')


def t_usage_shelter(B, A):
    return sub(sub(A, 'Bradley et al., XXXX', 'Bradley, 2026'), 'Fig. 10a', 'Fig. 9a')


def t_usage_len(B, A):
    return sub(sub(A, 'Fig. 10b', 'Fig. 9b'), 'Fig. 10c', 'Fig. 9c')


def t_usage_filter(B, A):
    return sub(A, 'Legume fields are not resolved to species.',
               'Legume fields are not resolved to species. Cereal yield is a coarse estimate on the trial scale '
               '(Technical Validation).')


def t_fig10(B, A):
    return sub(A, 'Figure 10.', 'Figure 9.')


def t_data(B, A):
    return sub(A, ' The AgriWebb paddock outlines used for boundary validation are not public.', '')


def t_ack(B, A):
    return sub(A, ' We thank AgriWebb for access to farm paddock outlines.', '')


# (snippet, target, reason key). target: 'A' keep v3, 'B' withdraw v3 (Chris's text), str, or f(B, A).
EDITS = [
    ('Canola, Cereal and Legume Fields across Australia', lambda B, A: sub(B, ' at 10 m resolution', ', 2017-2025'),
     'title'),
    ('Repo is at:', 'B', None),
    ('Latest datasets are at:', 'B', None),
    ("I'm planning to put the Earth Engine App", 'B', None),
    ('/view/paddock-species', 'B', None),
    ('hoping GRDC will actually be fine', 'B', None),
    ('We present a national dataset of canola', ABSTRACT, 'abstract'),
    ('is a major export industry', t_grains, 'grains'),
    ('This dataset was built for research on shelterbelts', SHELTER, 'shelter'),
    ('Several products map cropland', t_products, 'products'),
    ('We release a dataset of field boundaries', t_release, 'release'),
    ('We compared the maps with ABS and ABARES sown-area statistics', t_bgsummary, 'bg_summary'),
    ('The tiles therefore cover 129 M ha', 'A', 'region'),
    ('ABARES state-level sown area was used as a second comparison series', t_datasources, 'datasources'),
    ('A 3 km tile size was also tested', lambda B, A: sub(B, 'better matched', 'was closer to'), 'closer'),
    ('Fields of the World (Kerner et al., 2024) was tested', FTW_METHODS, 'ftw_methods'),
    ('Each NVT trial point was matched to the SAM polygon', t_labelling, 'labelling'),
    ('A potential issue was that NVT sites often hold trials',
     lambda B, A: sub(B, 'the three groups which resolved', 'the three groups (canola, cereals and legumes), which '
                                                              'resolved'), 'groups'),
    ('Crop groups were predicted by a HistGradientBoostingClassifier', 'A', 'classification'),
    ('Yield estimation', 'B', None),
    ('Cereal yield (wheat, barley and oat pooled) was estimated', YIELD_METHODS, 'yield_methods'),
    ('A polygon was classified only if it passed four checks',
     lambda B, A: sub(sub(B, 'other landuse types may also present', 'other landuse types that may also present'),
                      'Every polygon carries its NDVI amplitude',
                      'Every polygon that reached the presence gate carries its NDVI amplitude'), 'abstention'),
    ('Validation protocol', 'A', 'comparison_heading'),
    ("I don't really understand this, need to look in more detail", 'A', 'protocol'),
    ('Crop composition percentages and total area', t_protocol, 'protocol'),
    ('The comparison used a random sample of 250,000 of the 1,010,627', t_wc_methods, 'worldcereal_methods'),
    ('applied to every season from 2017 to 2025 on the same 15,968-tile grid', 'A', 'multiyear'),
    ('Fig. 2 shows the tile grid and the SA2s', 'A', 'product1'),
    ('The 2024 national map on a 3 km grid', t_fig3, 'fig3'),
    ('confidence: the classifier', 'A', 'attrs'),
    ('ndvi_amp: the NDVI amplitude', 'A', 'attrs'),
    ('yield_tha and yield_tha_calibrated', t_yattr, 'yield_attr'),
    ('One GeoPackage holds one polygon per field',
     lambda B, A: sub(A, 'crop groups it grew, and the mean', 'crop groups it grew and the mean'), 'product2'),
    ('The classifier (group3_map_sharma6.joblib) and the cereal and legume yield models',
     'The trained classifier and yield model are not released, since they were trained on NVT data owned by GRDC. '
     'The pipeline code is released (Code Availability), so researchers with access to NVT data can retrain them.',
     'artefacts'),
    ('The map therefore does not resolve legumes to species', 'A', 'clf_acc'),
    ("worth mentioning these other experiments", 'A', 'experiments'),
    ('The alternatives listed in Methods were scored', 'A', 'experiments'),
    ('how much I trust the training dataset', 'A', 'map_acc'),
    ('The released pipeline was scored at the 533 test trials', t_mapacc, 'map_acc'),
    ('Table 3. National sown area from the two official series', 'B', None),
    ('The 2024 map against ABS in 151 SA2 regions', 'A', 'fig5_caption'),
    ('Across the 151 well-covered SA2s, the mapped canola share', 'A', 'abs_text'),
    ('We compared WorldCereal 2021 with our 2021 crop predictions layer', 'A', 'worldcereal_tv'),
    ("really worth comparing against NLUM", 'A', 'nlum_tv'),
    ('Against NLUM, the median oilseed probability', 'A', 'nlum_tv'),
    ('The cereal yield model reaches a spatial-transfer root-mean-square error', YIELD_TV, 'yield_tv'),
    ('Table 6. Cereal yield models before calibration', 'A', 'table6'),
    ('Figure 6. The released cereal yield model', 'A', 'table6'),
    ('Figure 7 summarises the nine seasons', 'A', 'multiyear_tv'),
    ('The median IoU between a field', 'A', 'sequences'),
    ('The 2017 map has 1,257,653 polygons', 'A', '2017'),
    ("didn't realise how much we were underpredicting cereals", 'A', 'cereal_short'),
    ('Figure 8. One 4 km window in the Riverina', 'A', 'fig8'),
    ('At the 557 NVT trials sown in 2024, FTW contained', 'A', 'boundaries'),
    ('The annual maps and the paddock layer were built for analyses', 'A', 'usage'),
    ('We crossed the paddock layer with the annual shelter categories', t_usage_shelter, 'usage'),
    ('Paddock boundaries were sampled every 10 m', t_usage_len, 'usage'),
    ('Users can filter the annual maps on confidence', t_usage_filter, 'usage'),
    ('Figure 10. Shelter and untreed boundaries', t_fig10, 'usage'),
    ('The annual national maps and the consensus field layer described in Data Records', t_data, 'data_avail'),
    ('The pipeline code (segmentation, labelling, classification', t_code, 'code_avail'),
    ('We thank the Grains Research and Development Corporation and the National Variety Trials', t_ack, 'ack'),
    ('AI Usage Statement', 'A', 'ai'),
    ('Claude Code (Anthropic) was used through the Night Owl Research Agent', 'A', 'ai'),
    ('=Yield', 'B', None),
    ('=Field boundaries', 'A', 'boundaries'),
    ('=Usage Notes', 'A', 'usage'),
    ("I haven't read these yet", 'A', 'refs_bracket'),
    ('Land use of Australia 2010-11 to 2020-21', 'A', 'refs'),
    ('Australian crop report: June 2026', 'A', 'refs'),
    ('National tree cover and shelter layers, TERN data deposit', TERN_REF, 'tern'),
    ('The Australian National Windbreaks Program', 'A', 'refs'),
    ('[Title and authors to confirm.]', DIAK_REF, 'diakogiannis'),
    ('FieldSeg: a scalable agricultural field extraction', 'A', 'refs'),
    ('National Variety Trials protocols', 'A', 'refs'),
    ('Spectral considerations for modeling yield of canola', 'A', 'refs'),
    ('A novel spectral index for automatic canola mapping', 'A', 'refs'),
    ('Deep learning on edge: extracting field boundaries', 'A', 'refs'),
    ('Supplementary Information', 'A', 'supp'),
    ('Supplementary Figure S1. Nine-crop confusion matrices', 'A', 'supp'),
]
# Paragraphs whose pending v3 insertion is withdrawn outright (no tracked change left).
WITHDRAW = ['Against 141 farmer-drawn cropping paddocks of 5-300 ha, the paddock layer matched 60%',
            'Figure 9. Field boundaries against 141 farmer-drawn cropping paddocks']

# ------------------------------------------------------------------------------------------------ locate
located = []
for snip, target, reason in EDITS:
    try:
        located.append((find(snip, tables=False), target, reason, snip))
    except LookupError as e:
        fail.append(('find ' + snip[:40], str(e)))
withdraw_ps = []
for snip in WITHDRAW:
    try:
        withdraw_ps.append(find(snip))
    except LookupError as e:
        fail.append(('find ' + snip[:40], str(e)))
# the Fig. 9 image paragraph sits between the AgriWebb paragraph and the Fig. 9 caption
if len(withdraw_ps) == 2:
    img = withdraw_ps[1].getprevious()
    if img is not None and img.find('.//' + q('drawing')) is not None:
        withdraw_ps.insert(1, img)
    else:
        fail.append(('fig9 image', 'not found before the Fig. 9 caption'))

# Justin's pending paragraphs (thread 20): to be removed and quoted in a reply
justin_ps = []
for p in all_paras():
    if in_table(p):
        continue
    for ins in p.findall(q('ins')):
        if ins.get(q('author')) == 'Justin Borevitz' and 'talking with Alek' in ''.join(
                t.text or '' for t in ins.iter(q('t'))):
            justin_ps.append(p)
if justin_ps:
    p0 = justin_ps[0]
    seq = [p0]
    nx = p0.getnext()
    while nx is not None and local(nx) == 'p' and len(seq) < 3:
        seq.append(nx)
        nx = nx.getnext()
    justin_ps = seq
JUSTIN_TEXT = '\n\n'.join(
    ''.join(t.text or '' for ins in p.findall(q('ins')) if ins.get(q('author')) == 'Justin Borevitz'
            for t in ins.iter(q('t'))).strip() for p in justin_ps)
JUSTIN_TEXT = '\n\n'.join(x for x in JUSTIN_TEXT.split('\n\n') if x)

# ------------------------------------------------------------------------------------------------ rebuild
spans = {}      # reason -> list of (first, last)
done = set()
for p, target, reason, snip in located:
    try:
        P = Para(p)
        T = P.A if target == 'A' else P.B if target == 'B' else target(P.B, P.A) if callable(target) else target
        res = rebuild(p, T)
        done.add(id(p))
        if res and reason:
            spans.setdefault(reason, []).append((res['first'], res['last']))
        elif res and not reason:
            fail.append(('unexpected change', snip[:50]))
    except Exception as e:  # noqa: BLE001
        fail.append(('rebuild ' + snip[:40], '%s: %s' % (type(e).__name__, e)))


def rescue_markers(p, dest, at_start=True):
    """Move comment markers and references out of a paragraph that is about to go."""
    for el in list(p.iter(q('commentRangeStart'), q('commentRangeEnd'))):
        el.getparent().remove(el)
        if local(el) == 'commentRangeStart':
            ppr = dest.find(q('pPr'))
            (ppr.addnext(el) if ppr is not None else dest.insert(0, el))
        else:
            dest.append(el)
    for ref in list(p.iter(q('commentReference'))):
        r = ref.getparent()
        r.getparent().remove(r)
        nr = etree.SubElement(dest, q('r'))
        nr.append(ref)


# withdraw AgriWebb paragraph, Fig. 9 and its caption
for p in withdraw_ps:
    prev = p.getprevious()
    rescue_markers(p, prev)
    p.getparent().remove(p)
    done.add(id(p))

# Justin's paragraphs: remove his insertions; markers go onto the Background heading
heading = None
try:
    heading = find('Background & Summary')
except LookupError as e:
    fail.append(('heading', str(e)))
for p in justin_ps:
    if heading is not None:
        rescue_markers(p, heading)
    mk, mel = rediff.para_mark(p)
    if mk == 'ins' and mel.get(q('author')) == 'Justin Borevitz':
        p.getparent().remove(p)
    else:
        for ins in p.findall(q('ins')):
            if ins.get(q('author')) == 'Justin Borevitz':
                p.remove(ins)

# ------------------------------------------------------------------------------------------------ tables
tbls = [c for c in body if local(c) == 'tbl']


def row_mark(tr):
    trpr = tr.find(q('trPr'))
    if trpr is None:
        return None, None
    for k in ('ins', 'del'):
        e = trpr.find(q(k))
        if e is not None:
            return k, e
    return None, None


def table_text(t):
    return ''.join(x.text or '' for x in t.iter(q('t'), q('delText')))


def restore_table(t, cell_targets=None):
    """Withdraw a pending Claude deletion of table t; cell_targets maps (row, col) to new text."""
    out = []
    for ri, tr in enumerate(t.findall(q('tr'))):
        k, e = row_mark(tr)
        if e is not None and e.get(q('author')) in CLAUDE:
            e.getparent().remove(e)
        for ci, tcel in enumerate(tr.findall(q('tc'))):
            for p in tcel.findall(q('p')):
                P = Para(p)
                T = P.B
                if cell_targets and (ri, ci) in cell_targets:
                    T = cell_targets[(ri, ci)](P.B)
                res = rebuild(p, T)
                # a cell paragraph keeps its mark even when emptied
                mk, mel = rediff.para_mark(p)
                if mel is not None and mk == 'del' and T == '':
                    mel.getparent().remove(mel)
                if res:
                    out.append((res['first'], res['last']))
    return out


def drop_inserted(t):
    nxt_prev = t.getprevious()
    if nxt_prev is not None and local(nxt_prev) == 'p' and rediff.para_mark(nxt_prev)[0] == 'ins' and \
            Para(nxt_prev).A.strip() == '':
        nxt_prev.getparent().remove(nxt_prev)
    for el in list(t.iter(q('commentRangeStart'), q('commentRangeEnd'), q('commentReference'))):
        fail.append(('marker in dropped table', el.get(q('id'))))
    t.getparent().remove(t)


tdel3 = [t for t in tbls if 'Predicted area (ha)' in table_text(t)]
tins3 = [t for t in tbls if 'Mapped area (ha)' in table_text(t)]
tdel4 = [t for t in tbls if 'Diluted share' in table_text(t)]
tins4 = [t for t in tbls if 'ABS share' in table_text(t) and 'Diluted share' not in table_text(t)]
if len(tdel3) == len(tins3) == len(tdel4) == len(tins4) == 1:
    restore_table(tdel3[0])
    drop_inserted(tins3[0])
    t4 = {}
    for ri in range(4):
        for ci in (2, 4):
            t4[(ri, ci)] = lambda s: ''
    spans.setdefault('table4', []).extend(restore_table(tdel4[0], t4))
    drop_inserted(tins4[0])
else:
    fail.append(('tables', 'unexpected table set %d %d %d %d' % (len(tdel3), len(tins3), len(tdel4), len(tins4))))

# ------------------------------------------------------------------------------------------------ new Fig. 6
try:
    cap_old = find('Figure 6. The released cereal yield model')
    img = d.new_image_par(cap_old, f'{FIG}/v4/Fig06_yield_states.png')
    cap = d.new_par(img, 'Figure 6. Mapped cereal yield against ABARES and ABS, nationally and by state, 2017-2025. '
                         'Map yield is on the NVT trial scale, with no calibration. ABS statistics cover 2022-2024 '
                         'only.', like=cap_old)
    spans.setdefault('fig6', []).append((img, cap))
except Exception as e:  # noqa: BLE001
    fail.append(('fig6', '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ leftovers
left = []
for p in all_paras():
    if id(p) in done or in_table(p):
        continue
    P = Para(p)
    if P.has_claude and not any(e.get(q('author')) == NEW for e in p.iter(q('ins'), q('del'))):
        prev = p.getprevious()
        left.append('B=%r A=%r prev=%r' % (P.B[:50], P.A[:50], Para(prev).A[:40] if prev is not None and local(prev) == 'p' else None))
# re-author whatever Claude v3 marks remain (Table 6 rows, whole-paragraph marks kept as they were)
n_re = 0
for el in d.root.iter(q('ins'), q('del')):
    if el.get(q('author')) == 'Claude v3':
        el.set(q('author'), NEW)
        el.set(q('date'), rediff.DATE)
        n_re += 1

# ------------------------------------------------------------------------------------------------ reason comments
def anchor_span(first, last, text):
    cid = d._new_comment(text)
    s = etree.Element(q('commentRangeStart'), {q('id'): cid})
    e = etree.Element(q('commentRangeEnd'), {q('id'): cid})
    if local(first) == 'p':
        ppr = first.find(q('pPr'))
        (ppr.addnext(s) if ppr is not None else first.insert(0, s))
    else:
        first.addprevious(s)
    if local(last) == 'p':
        last.append(e)
        last.append(d._ref_run(cid))
    else:
        last.addnext(e)
        e.addnext(d._ref_run(cid))
    return cid


n_reason = 0
for reason, lst in spans.items():
    text = REASONS.get(reason)
    if not text:
        fail.append(('no reason text', reason))
        continue
    first, last = lst[0][0], lst[-1][1]
    try:
        anchor_span(first, last, text)
        n_reason += 1
    except Exception as e:  # noqa: BLE001
        fail.append(('reason ' + reason, '%s: %s' % (type(e).__name__, e)))
# Table 6 stays deleted: one comment on its caption
for snip, key in [('Table 6. Cereal yield models before calibration', 'table6')]:
    if key not in spans:
        try:
            d.comment(find(snip), REASONS[key])
        except Exception as e:  # noqa: BLE001
            fail.append(('comment ' + key, str(e)))

# ------------------------------------------------------------------------------------------------ replies
REPLIES[20] = REPLIES[20].replace('{JUSTIN}', JUSTIN_TEXT)
for cid, text in REPLIES.items():
    try:
        d.reply(cid, text)
    except Exception as e:  # noqa: BLE001
        fail.append(('reply %s' % cid, '%s: %s' % (type(e).__name__, e)))
for snip, text in NEW_COMMENTS:
    try:
        d.comment(find(snip), text)
    except Exception as e:  # noqa: BLE001
        fail.append(('new comment ' + snip[:30], str(e)))

d.save()
pack(WORK, OUT)
print('reason comments:', n_reason, '| re-authored marks:', n_re, '| replies:', len(REPLIES))
print('Justin text chars:', len(JUSTIN_TEXT))
print('LEFTOVER Claude paragraphs not in EDITS:', len(left))
for x in left:
    print('   ', x)
print('FAILURES:', len(fail) + len(d.failures))
for f in fail + d.failures:
    print('   ', f)
