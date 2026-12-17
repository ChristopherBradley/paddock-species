"""Build v5 of "NVT Cropping Polygons" from the Drive docx export of the v4 doc (1X9S_dsE..., 2026-12-11).

Chris reviewed v4 through Methods on 2026-12-10: he accepted the v4 suggestions there, edited some sentences
directly and left new comments (field for paddock throughout, legume yield back, NLUM out as a comparison,
"error" is the wrong word against ABS, ABS vs ABARES independence, the protocol's five days, and others).

Same engine as v4 (src/manuscript_v4/rediff.py): every paragraph that gets a v5 edit is rebuilt as a word-level
diff between Chris's text (all Claude suggestions rejected) and the v5 target, authored "Claude v5". Paragraphs
with pending v4 suggestions and no v5 edit keep their "Claude v4" marks. Every rebuilt paragraph gets one
"Why:" comment listing its reasons. Replies are in replies_v5.py.

    DOCX_SKILL=<docx skill dir> python build_v5.py <v4 export unpacked> <work dir> <out.docx>
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(os.path.dirname(HERE), 'manuscript_v4')
SB2 = '/home/147/cb8590/Projects/shelterbelts2/output/manuscript'
sys.path.insert(0, HERE)
sys.path.insert(0, V4)
sys.path.insert(0, os.path.join(SB2, 'v14_tracked'))
sys.path.insert(0, os.path.join(SB2, 'v9_tracked'))
import tc  # noqa: E402
import tc14  # noqa: E402
from tc14 import Doc12, pack  # noqa: E402
from lxml import etree  # noqa: E402
import rediff  # noqa: E402
from rediff import Para, rebuild, q, local  # noqa: E402
from replies_v5 import REPLIES, REASONS, WINDOW  # noqa: E402

NEW = 'Claude v5'
tc.AUTHOR = NEW
tc14.NEW_AUTHOR = NEW
tc14.OLD_AUTHORS = ('Claude v4',)
tc14.COMMENT_AUTHOR = 'Claude'
rediff.NEW_AUTHOR = NEW
rediff.CLAUDE = ('Claude v3', 'Claude v4', 'Claude v5', 'Claude')
rediff.DATE = '2026-12-11T00:00:00Z'
rediff._ids[0] = 90000

SRC, WORK, OUT = sys.argv[1:4]
SKILL = os.environ['DOCX_SKILL']
if os.path.exists(WORK):
    shutil.rmtree(WORK)
shutil.copytree(SRC, WORK)
d = Doc12(WORK, comment_script=os.path.join(SKILL, 'scripts', 'comment.py'))
body = d.body
fail = []

# Google's export repeats commentRangeStart for some threads: keep the last start of each id.
_seen = {}
for _e in d.root.iter(q('commentRangeStart')):
    _seen.setdefault(_e.get(q('id')), []).append(_e)
for _cid, _els in _seen.items():
    for _e in _els[:-1]:
        _e.getparent().remove(_e)

# John's pending "X day annual window" placeholder: Chris asked Claude to settle it ("claude?"), so it becomes
# part of the Claude-editable text and is replaced by a v5 suggestion.
for _ins in d.root.iter(q('ins')):
    if _ins.get(q('author')) == 'John Burley' and 'annual window' in ''.join(
            t.text or '' for t in _ins.iter(q('t'))):
        _ins.set(q('author'), 'Claude v4')

_TR = str.maketrans({'’': "'", '‘': "'", '“': '"', '”': '"', ' ': ' '})


def norm(s):
    return s.translate(_TR)


def all_paras():
    return list(body.iter(q('p')))


def in_table(p):
    return any(local(a) == 'tbl' for a in p.iterancestors())


def find(snip, tables=False):
    hits = []
    for p in all_paras():
        if in_table(p) != tables:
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


def sub(s, old, new):
    """Replace old by new in s, matching curly or straight quotes; old must be present."""
    i = norm(s).find(norm(old))
    if i < 0:
        raise ValueError('not found: %r' % old[:70])
    return s[:i] + new + s[i + len(old):]


def subs(s, *pairs):
    for old, new in pairs:
        s = sub(s, old, new)
    return s


FIELD_RE = re.compile(r'\b([Pp])addock(s?)\b(?!-species)')


def fieldify(s):
    """Chris, 2026-12-10: "field" throughout. PaddockTS, ePaddocks and paddock-species paths keep their names."""
    return FIELD_RE.sub(lambda m: ('F' if m.group(1) == 'P' else 'f') + 'ield' + m.group(2), s)


# ------------------------------------------------------------------------------------------------ targets
ABS_ABARES = (
    ' Neither series is a direct count of sown area. Since 2022-23, ABS has estimated crop area from satellite '
    'crop maps made by Digital Agriculture Services, and from levy records where the maps do not reach (ABS, '
    '2025). ABARES state figures are its own estimates, made from seasonal conditions and confidential '
    'consultation with industry contacts (ABARES, 2026).')

LEGUME_METHODS = (
    'Legume yield (chickpea, faba bean, field pea, lentil and lupin pooled) was estimated the same way from 490 '
    'legume trials. This gave a spatial-transfer R² of 0.458, against 0.133 for a year-and-state mean, and a '
    'root-mean-square error of 0.84 t/ha. Its caveat is the large variation in yields between different species '
    '(for example a median of 1.5 t/ha for chickpea against 3.1 t/ha for faba bean). Note this means legume yield '
    'is the yield of a typical legume crop, whichever species was grown.')

ABS_REF = ('ABS (2025). Australian Agriculture: Broadacre Crops methodology, 2023-24. Australian Bureau of '
           'Statistics, Canberra. https://www.abs.gov.au/methodologies/australian-agriculture-broadacre-crops-'
           'methodology/2023-24 (accessed 11 December 2026).')


def t_abstract(B, A):
    return subs(A,
                ('Canola composition agrees with ABS within 4-7% between years',
                 'Canola composition differs from ABS by a median of 4-7% in 2022-2024'),
                ('The cereal yield estimate is on the trial scale and is coarse, explaining half the variation in '
                 'state yields.',
                 'The cereal yield estimate explains 56% of the variation in trial yields at unseen sites, and the '
                 'legume yield estimate explains 46%.'))


def t_products(B, A):
    return sub(A, ' in unseen seasons respectively.', ' in unseen seasons.')


def t_release(B, A):
    return sub(A, 'Cereal polygons also carry a yield estimate.',
               'Cereal and legume polygons also carry a yield estimate.')


def t_bgsummary(B, A):
    return sub(A, 'sown-area statistics, WorldCereal and NLUM.', 'sown-area statistics and WorldCereal.')


def t_datasources(B, A):
    s = subs(A,
             ('ABARES state-level sown area was used as a second comparison series.',
              'ABARES state-level sown area was used as a second comparison series.' + ABS_ABARES),
             ('since much of the sown oat area is grazed or cut for hay. ABS legume area',
              'since much of the sown oat area is grazed or cut for hay, and ABS legume area'),
             (' They were also used as a comparison product for the ratio of the different crop groups within the '
              'NLUM tiles.', ''),
             ('WorldCereal 2021 v100 (Van Tricht et al., 2023) was used as a fourth comparison product.',
              'WorldCereal 2021, version 1.0.0 (Van Tricht et al., 2023), was used as a third comparison product.'))
    return s


def t_tilesize(B, A):
    return sub(A, 'was closer to the independent area totals', 'was closer to the ABS area totals')


def t_labelling(B, A):
    s = subs(A,
             ('NVT protocols ask for the paddock around a trial to be sown to the same crop within about five days',
              'NVT protocols ask for trials to be sown to germinate within five days of the same surrounding crop '
              'type'),
             ('field time series. Trials were then dropped if',
              'field time series. Filters were then chosen from a hand review of 100 sample sites. Trials were '
              'dropped if'),
             (' These rules were set from a hand review of 100 sample sites.', ''))
    return s


def t_yield(B, A):
    return sub(A, 'Legume yield was not provided due to the large variation in yields between different species '
                  '(for example a median of 1.5 t/ha for chickpea against 3.1 t/ha for faba bean).', LEGUME_METHODS)


def t_abstention(B, A):
    return subs(A,
                ('during the X day annual window(?) ', WINDOW + ' '),
                ('Every polygon that reached the presence gate carries its NDVI amplitude',
                 'Every polygon carries its NDVI amplitude'))


def t_protocol(B, A):
    return subs(A,
                ('compared against each ABS sown area for 2024', 'compared against ABS sown area in each SA2 for 2024'),
                ('classified area and composition error at five', 'classified area and composition difference from '
                                                                  'ABS at five'))


def t_wc_methods(B, A):
    return subs(A,
                ('with WorldCereal 2021 v100, and the 2024 map with the NLUM v7 probability surfaces.',
                 'with WorldCereal 2021.'),
                (' NLUM was used to check whether abstained polygons sit on land NLUM rates as probable grazing.', ''))


def t_ndvi_attr(B, A):
    return sub(A, 'on every polygon that reached the presence gate.', 'on every polygon.')


def t_yattr(B, A):
    return sub(A, 'on cereal polygons only', 'on cereal and legume polygons only')


def t_artefacts(B, A):
    return sub(A, 'classifier and yield model are not released', 'classifier and yield models are not released')


def t_abs_tv(B, A):
    return sub(A, 'median absolute error in canola share', 'median absolute difference in canola share')


def t_threshold(B, A):
    return subs(A, ('the canola share error by', 'the canola share difference by'),
                ('the legume share error by', 'the legume share difference by'))


def t_table5_cap(B, A):
    return sub(A, 'Share errors are medians', 'Share differences are medians')


def t_wc_heading(B, A):
    return sub(A, 'Comparison with WorldCereal and NLUM', 'Comparison with WorldCereal')


def t_yield_tv(B, A):
    return subs(A,
                ('an R² of 0.49. Against ABARES',
                 'an R² of 0.49. The legume model has a spatial-transfer root-mean-square error of 0.84 t/ha, 43% '
                 'of the 1.93 t/ha median legume trial yield. Under temporal transfer its R² is 0.43. Against ABARES'),
                ('the mean absolute error is 1.51 t/ha. The error is mostly an offset',
                 'the mean absolute difference is 1.51 t/ha. The difference is mostly an offset'))


def t_multiyear_tv(B, A):
    return subs(A, ('The median absolute error in canola share was', 'The median absolute difference in canola '
                                                                       'share was'),
                ('the median absolute error of mapped canola area', 'the median absolute difference of mapped canola '
                                                                     'area'))


def t_usage_filter(B, A):
    return sub(A, 'Cereal yield is a coarse estimate on the trial scale (Technical Validation).',
               'Cereal and legume yields are coarse estimates on the trial scale, and legume yield pools five species '
               '(Technical Validation).')


def t_code(B, A):
    return sub(A, 'The trained classifier and yield model are not released',
               'The trained classifier and yield models are not released')


# (snippet, target f(B, A), reason keys). fieldify runs on every target; 'field' is added when it changed words.
EDITS = [
    ('We mapped canola, cereal and legume fields across Australia', t_abstract, ['abs_canola', 'yield_r2']),
    ('Several products map cropland at national or global scale', t_products, ['respectively']),
    ('We generated a dataset of field boundaries', t_release, ['legume']),
    ('We compared the maps with ABS and ABARES sown-area statistics', t_bgsummary, ['nlum']),
    ('ABARES state-level sown area was used as a second comparison series', t_datasources,
     ['abs_abares', 'one_sentence', 'nlum', 'worldcereal']),
    ('A 3 km tile size was also tested', t_tilesize, ['independent']),
    ('Each NVT trial point was matched to the SAM polygon', t_labelling, ['protocol', 'review']),
    ('Cereal yield (wheat, barley and oat pooled) was estimated', t_yield, ['legume_methods']),
    ('A polygon was classified only if it passed four checks', t_abstention, ['window', 'ndvi_all']),
    ('Crop composition (the share of classified area in each crop group)', t_protocol, ['each', 'difference']),
    ('The 2021 map was also compared at the pixel level with WorldCereal', t_wc_methods, ['worldcereal', 'nlum']),
    ('ndvi_amp: the NDVI amplitude', t_ndvi_attr, ['ndvi_all']),
    ('yield_tha: raw (NVT-equivalent) yield', t_yattr, ['legume']),
    ('so researchers with access to NVT data can retrain them', t_artefacts, ['legume']),
    ('Across the 151 well-covered SA2s, the mapped canola share', t_abs_tv, ['difference']),
    ('Table 5 re-scores the same polygons at five presence-gate thresholds', t_threshold, ['difference']),
    ('Table 5. Sensitivity of the 2024 map to the NDVI amplitude threshold', t_table5_cap, ['difference']),
    ('=Comparison with WorldCereal and NLUM', t_wc_heading, ['nlum']),
    ('Against the NLUM v7 grazing surface', lambda B, A: '', ['nlum']),
    ('The cereal yield model reaches a spatial-transfer root-mean-square error', t_yield_tv,
     ['legume_tv', 'difference']),
    ('Figure 7 summarises the nine seasons', t_multiyear_tv, ['difference']),
    ('Users can filter the annual maps on confidence', t_usage_filter, ['legume']),
    ('The pipeline code (segmentation, labelling, classification', t_code, ['legume']),
]
# table cells (Table 5 column headers)
CELL_EDITS = [
    ('=Canola share error (%)', lambda B, A: sub(A, 'share error', 'share difference'), ['difference']),
    ('=Legume share error (%)', lambda B, A: sub(A, 'share error', 'share difference'), ['difference']),
]

# ------------------------------------------------------------------------------------------------ rebuild
per_para = []   # (first, last, [reason keys])
withdrawn = []
done = set()


def apply(p, fn, keys, snip):
    P = Para(p)
    T0 = fn(P.B, P.A) if fn else P.A
    T = fieldify(T0)
    keys = list(keys)
    if T != T0 or (fn is None and T != P.A):
        keys.append('field')
    if T == P.A and not keys:
        return
    if T == P.A:
        fail.append(('no change', snip[:50]))
        return
    res = rebuild(p, T)
    done.add(id(p))
    if res:
        per_para.append((res['first'], res['last'], keys))
    else:
        withdrawn.append(snip[:50])   # target equals Chris's text: the pending v4 change is withdrawn, nothing tracked


for snip, fn, keys in EDITS:
    try:
        apply(find(snip), fn, keys, snip)
    except Exception as e:  # noqa: BLE001
        fail.append(('edit ' + snip[:40], '%s: %s' % (type(e).__name__, e)))
for snip, fn, keys in CELL_EDITS:
    try:
        apply(find(snip, tables=True), fn, keys, snip)
    except Exception as e:  # noqa: BLE001
        fail.append(('cell ' + snip[:40], '%s: %s' % (type(e).__name__, e)))

# every other paragraph with "paddock": field throughout
n_field = 0
for p in all_paras():
    if id(p) in done or in_table(p):
        continue
    P = Para(p)
    if FIELD_RE.search(P.A):
        try:
            apply(p, None, [], P.A[:40])
            n_field += 1
        except Exception as e:  # noqa: BLE001
            fail.append(('field ' + P.A[:40], '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ ABS reference
try:
    ref = find('Australian crop report: June 2026, state crop data')
    p_abs = d.new_par(ref, ABS_REF, like=ref)
    per_para.append((p_abs, p_abs, ['abs_ref']))
except Exception as e:  # noqa: BLE001
    fail.append(('abs ref', '%s: %s' % (type(e).__name__, e)))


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


def reason_text(keys):
    seen = []
    for k in keys:
        if k not in seen:
            seen.append(k)
    missing = [k for k in seen if k not in REASONS]
    if missing:
        raise KeyError('no reason text for %s' % missing)
    if len(seen) == 1:
        return 'Why: ' + REASONS[seen[0]]
    return 'Why: ' + ' '.join('(%d) %s' % (i + 1, REASONS[k]) for i, k in enumerate(seen))


n_reason = 0
for first, last, keys in per_para:
    try:
        anchor_span(first, last, reason_text(keys))
        n_reason += 1
    except Exception as e:  # noqa: BLE001
        fail.append(('reason %s' % keys, '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ Justin's comment
# Chris on thread 12 (2026-12-10): "In the next version, don't reply or have a preamble, just make a comment that
# is exactly Justin's text." Take the text from Claude's v4 reply (13), drop thread 12, and comment on the
# Background & Summary heading.
JUSTIN = None
try:
    croot = etree.parse(os.path.join(WORK, 'word', 'comments.xml')).getroot()
    for cm in croot.findall(q('comment')):
        if cm.get(q('id')) == '13':
            paras = [''.join(t.text or '' for t in p.iter(q('t'))) for p in cm.findall(q('p'))]
            text = '\n'.join(paras)
            i = text.find("Justin's text:")
            JUSTIN = text[i + len("Justin's text:"):].strip()
    if not JUSTIN or not JUSTIN.startswith('I was talking with Alek'):
        raise ValueError('Justin text not found in comment 13')
    # the v4 round trip lost the break between Justin's two paragraphs (v3 export: "...submit early next year." /
    # "We probably want to lead with..."), so restore it
    k = JUSTIN.find('We probably want to lead with')
    if k < 0:
        raise ValueError('second paragraph of Justin text not found')
    JUSTIN = JUSTIN[:k].strip() + '\n\n' + JUSTIN[k:].strip()
    dropped = d.drop_threads([12])
    d.comment(find('=Background & Summary'), 'Justin: ' + JUSTIN)
except Exception as e:  # noqa: BLE001
    fail.append(('justin', '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ replies
for cid, text in REPLIES.items():
    try:
        d.reply(cid, text)
    except Exception as e:  # noqa: BLE001
        fail.append(('reply %s' % cid, '%s: %s' % (type(e).__name__, e)))

d.save()
pack(WORK, OUT)
print('reason comments:', n_reason, '| field-only paragraphs:', n_field, '| replies:', len(REPLIES))
print('Justin text chars:', len(JUSTIN or ''), '| paragraphs:', (JUSTIN or '').count('\n\n') + 1)
print('withdrawn v4 changes (back to Chris\'s text):', withdrawn)
print('FAILURES:', len(fail) + len(d.failures))
for f in fail + d.failures:
    print('   ', f)
