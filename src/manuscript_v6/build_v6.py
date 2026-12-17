"""Build v6 of "NVT Cropping Polygons" from the Drive docx export of the v5 doc (1qZLfhx1..., 2026-12-14).

Chris commented on v5 on 2026-12-11 and 2026-12-14 (36 open threads, v6_tracked/v5_open_threads.txt). Same engine
as v5 (src/manuscript_v4/rediff.py): every paragraph that gets a v6 edit is rebuilt as a word-level diff between
Chris's text (all Claude suggestions rejected) and the v6 target, authored "Claude v6", with one "Why:" comment.
Paragraphs with pending v4/v5 suggestions and no v6 edit keep their marks. New in v6:
  - tables are replaced whole (one deleted table, an inserted empty paragraph, one inserted table)
  - figures: new method figure (Fig. 3), national map from the HDR deck (Fig. 4), field-layer example moved after
    Product 2 and redrawn (Fig. 5), everything renumbered in order of first mention
  - my old "Why:" threads whose changes are all settled (accepted or rejected, no reply) are dropped

    DOCX_SKILL=<docx skill dir> /g/data/xe2/cb8590/miniconda/envs/shelterbelts/bin/python \
        src/manuscript_v6/build_v6.py <v5 export unpacked> <work dir> <out.docx>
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
from replies_v6 import REPLIES, REASONS  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
FIG = os.path.join(REPO, 'output', 'figures')
FIG_NATIONAL = os.path.join(FIG, 'Fig03b_national_map_majority_2025.png')      # = the HDR deck's slide 10 map
FIG_METHOD = os.path.join(FIG, 'Fig_field_layer_method.png')                 # agent-built, see V6_CHANGES.md
FIG_EXAMPLE = os.path.join(FIG, 'Fig08_field_layer_example.png')             # redrawn Fig. 8 (now Fig. 5)
CAP_METHOD = os.environ.get('CAP_METHOD', '')
CAP_EXAMPLE = os.environ.get('CAP_EXAMPLE', '')
AGENT_REPLIES = {}
if os.path.exists(os.path.join(HERE, 'agent_replies_v6.py')):
    from agent_replies_v6 import AGENT_REPLIES, CAP_METHOD, CAP_EXAMPLE  # noqa: E402,F811

NEW = 'Claude v6'
tc.AUTHOR = NEW
tc14.NEW_AUTHOR = NEW
tc14.OLD_AUTHORS = ('Claude v4', 'Claude v5')
tc14.COMMENT_AUTHOR = 'Claude'
rediff.NEW_AUTHOR = NEW
rediff.CLAUDE = ('Claude v3', 'Claude v4', 'Claude v5', 'Claude v6', 'Claude')
rediff.DATE = '2026-12-14T00:00:00Z'
rediff._ids[0] = 95000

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
    i = norm(s).find(norm(old))
    if i < 0:
        raise ValueError('not found: %r' % old[:70])
    return s[:i] + new + s[i + len(old):]


def subs(s, *pairs):
    for old, new in pairs:
        s = sub(s, old, new)
    return s


# ------------------------------------------------------------------------------------------------ figure numbers
# Old -> new, in order of first mention: the method figure is new Fig. 3, the field-layer example (old 8) moves to
# Product 2 as Fig. 5. New-numbered references in the targets are written "Fig. §3" so they are not renumbered.
RENUM = {3: 4, 4: 6, 5: 7, 6: 8, 7: 9, 8: 5, 9: 10}
FIG_RE = re.compile(r'\b(Figs?\.|Figure)(\s)(?!§)(\d+)')


def renumber(s):
    s = FIG_RE.sub(lambda m: '%s%s%d' % (m.group(1), m.group(2), RENUM.get(int(m.group(3)), int(m.group(3)))), s)
    return s.replace('§', '')


# ------------------------------------------------------------------------------------------------ targets
def t_abstract(B, A):
    return subs(A,
                ('the legume yield estimate explains 46%.',
                 'the legume yield estimate explains 46%, compared to 29% and 13% using state-year averages.'),
                ('agrees with WorldCereal at 76% of sampled fields', 'agrees with WorldCereal at 76% of fields'))


def t_ftw_methods(B, A):
    return sub(A, 'Each season of our maps was compared with the FTW predictions of the same season, at the 557 NVT '
                  'trials sown in 2024. No outline of the trial field is recorded, so this comparison used whether '
                  'each source had a polygon containing the trial point, and its size. ',
               '[PLACEHOLDER: the annual maps, the field layer and FTW scored against field outlines digitised from '
               'high-resolution imagery at random points, in progress.] ')


def t_labelling(B, A):
    return subs(A,
                ('(GRDC, 2026, section 8.8). A match smaller',
                 '(GRDC, 2026, section 8.8). The matching rules and filters were chosen from a hand review of 100 '
                 'sample sites. A match smaller'),
                ('field time series. Filters were then chosen from a hand review of 100 sample sites. Trials were',
                 'field time series. Trials were'))


def t_comparisons(B, A):
    return sub(A, 'compared against ABS sown area in each SA2 for 2024', 'compared with ABS for 2024')


def t_wc_methods(B, A):
    return sub(A, 'a random sample of 250,000 of the 1,009,494 field centroids', 'all 1,009,494 field centroids')


FIELD_OLD = (
    "A multi-year field layer was then built from the boundaries that persist across seasons (Fig. 8). Each "
    "season's polygons were rasterised on a 10 m grid, whether classified or not. A pixel was counted as an edge in "
    "a season when it bordered a different polygon, with a one-pixel tolerance so that boundaries shifting by a "
    "pixel still line up. A pixel was taken as a field boundary when it was an edge in at least two seasons. It also "
    "had to be an edge in at least a quarter of the seasons in which it was segmented. Fields were grown from the "
    "remaining interior pixels by a watershed on the number of edge seasons. Seeds were groups of at least 50 such "
    "pixels that lay in a polygon interior in at least two seasons. Growth was limited to land that lay inside a "
    "polygon in at least two seasons, and fields under 1 ha were dropped.")
FIELD_NEW = (
    "A multi-year field layer was then built from the boundaries that persist across seasons (Fig. §3). Each "
    "season's polygons were rasterised on a 10 m grid, whether classified or not. A pixel was counted as an edge in "
    "a season when it lay on a polygon outline. Outlines were widened by one pixel so that boundaries shifting by "
    "a pixel still line up. A pixel was taken as a field boundary when it was an edge in at least two seasons. It also "
    "had to be an edge in at least a quarter of the seasons in which it lay on or inside a polygon. Seeds were groups of at "
    "least 50 connected pixels off these boundaries that lay inside a polygon in at least two seasons. Fields were "
    "expanded from the seeds by a watershed on the number of seasons each pixel was an edge. The watershed adds "
    "pixels to the seeds in order of that number, so neighbouring fields meet along the edges seen in the most "
    "seasons. Expansion was limited to land that lay inside a polygon in at least two seasons, and fields under 1 "
    "ha were dropped.")


def t_multiyear(B, A):
    return sub(A, FIELD_OLD, FIELD_NEW)


def t_product1(B, A):
    return subs(A, ('Fig. 3 shows the 2024 map at national extent', 'Fig. 3 shows the 2025 map at national extent'),
                ('smaller than a printed pixel at that scale.',
                 'smaller than a printed pixel at that scale, so an inset shows the fields of the Yorke Peninsula.'))


def t_fig3_caption(B, A):
    return ('Figure 3. The 2025 national map on a 3 km grid, cropped to the cropping belt. Each cell shows the most '
            'common class among its classified polygons. Grey cells hold no classified field. The inset shows the '
            'individual fields of the Yorke Peninsula, where legume is 43.5% of classified fields against 21.7% '
            'nationally.')


def t_product2(B, A):
    return subs(A, ('(Methods, Fig. 8)', '(Methods, Fig. §3)'),
                ("so they can differ from any single season's segmentation.",
                 "so they can differ from any single season's segmentation (Fig. §5)."))


def t_trial_sites(B, A):
    return sub(A, 'Label error sets a floor on these scores. A flowering check found that 2.0-4.6% of reviewed canola '
                  'trial fields were probably not canola outside the trial plots.',
               "These scores assume the field around each trial grew the trial's crop group. NVT protocols ask for "
               "this but allow exceptions agreed with the NVT Manager (GRDC, 2026, section 8.8).")


def t_wc_tv(B, A):
    return subs(A, ('agrees at 81.6% of 250,000 sampled centroids', 'agrees at 81.6% of the 1,009,494 field centroids'),
                ('86.2% of abstained', '86.1% of abstained'), ('75.5% of classified', '75.7% of classified'),
                ('Of the 71,527 centroids', 'Of the 288,854 centroids'), ('cereal, 62.5% are', 'cereal, 62.4% are'))


YIELD_TV = (
    'At unseen sites the cereal and legume models have root-mean-square errors of 1.16 and 0.84 t/ha, and in unseen '
    'seasons R² of 0.49 and 0.43. Mapped cereal yield is above ABARES in all 45 state-seasons with at least 200,000 ha '
    'of cereal, by a median of 1.5 t/ha (Fig. 6). This is likely because trial crops can get more weed, disease and '
    'pest control than the surrounding crop (GRDC, 2026, section 6.4). The map explains about half the variation in '
    'state yields (r² = 0.51) but misses droughts, such as New South Wales in 2018. The yield estimate is therefore '
    'poor, but it can still show coarse differences between seasons and regions.')


def t_yield_tv(B, A):
    if not A.startswith('The cereal yield model reaches a spatial-transfer root-mean-square error of 1.16 t/ha'):
        raise ValueError('yield paragraph changed: %r' % A[:80])
    return YIELD_TV


def t_boundary_tv(B, A):
    return ('[PLACEHOLDER: the annual maps, the field layer and FTW scored against the digitised field outlines '
            '(Methods), in progress.]')


def t_class_acc(B, A):
    return sub(A, 'Supplementary Fig. S1 gives', 'Fig. A1 (Appendix) gives')


def t_appendix_head(B, A):
    return sub(A, 'Supplementary Information', 'Appendix')


def t_appendix_cap(B, A):
    return sub(A, 'Supplementary Figure S1.', 'Figure A1.')


# (snippet, target f(B, A), reason keys). renumber() runs on every target; 'renumber' is added when it changed words.
EDITS = [
    ('We mapped canola, cereal and legume fields across Australia', t_abstract, ['baseline', 'wc_census']),
    ('was tested as an alternative boundary source', t_ftw_methods, ['ftw_nvt']),
    ('Each NVT trial point was matched to the SAM polygon', t_labelling, ['hand_review']),
    ('Crop composition (the share of classified area in each crop group)', t_comparisons, ['repeat']),
    ('map was also compared at the pixel level with WorldCereal', t_wc_methods, ['wc_census']),
    ('The pipeline above was applied to every season from 2017 to 2025', t_multiyear, ['field_method']),
    ('Nine GeoPackages, one per season, share a single schema', t_product1, ['fig3_hdr']),
    ('Figure 3. The 2024 national map on a 3 km grid', t_fig3_caption, ['fig3_hdr']),
    ('One GeoPackage holds 1,834,808 fields', t_product2, ['fig_move']),
    ('The released pipeline was scored at the 533 test trials', t_trial_sites, ['grdc']),
    ("We compared WorldCereal 2021 with our 2021 crop predictions layer", t_wc_tv, ['wc_census']),
    ('The cereal yield model reaches a spatial-transfer root-mean-square error', t_yield_tv, ['yield_short']),
    ('At the 557 NVT trials sown in 2024, FTW contained', t_boundary_tv, ['boundary_tv']),
    ('The classifier reaches a macro F1 of 0.890 under temporal transfer', t_class_acc, ['appendix']),
    ('=Supplementary Information', t_appendix_head, ['appendix']),
    ('Supplementary Figure S1. Nine-crop confusion matrices', t_appendix_cap, ['appendix']),
]

# ------------------------------------------------------------------------------------------------ locate first
# Everything is found before any edit, so later edits cannot shift what a snippet matches.
loc = {}
for snip, fn, keys in EDITS:
    try:
        loc[snip] = find(snip)
    except Exception as e:  # noqa: BLE001
        fail.append(('find ' + snip[:40], '%s: %s' % (type(e).__name__, e)))
try:
    P_MULTI = loc['The pipeline above was applied to every season from 2017 to 2025']
    P_PROD2 = loc['One GeoPackage holds 1,834,808 fields']
    P_FIG3_CAP = loc['Figure 3. The 2024 national map on a 3 km grid']
    P_FIG2_CAP = find('Figure 2. Study area.')
    P_FIG8_CAP = find('Figure 8. One 4 km window in the Riverina')
except Exception as e:  # noqa: BLE001
    fail.append(('locate figures', '%s: %s' % (type(e).__name__, e)))
    raise


def next_para(p):
    n = p.getnext()
    while n is not None and local(n) != 'p':
        n = n.getnext()
    return n


def prev_para(p):
    n = p.getprevious()
    while n is not None and local(n) != 'p':
        n = n.getprevious()
    return n


def has_drawing(p):
    return any(local(e) == 'drawing' for e in p.iter())


P_FIG3_IMG = next_para(P_FIG3_CAP)
P_FIG8_IMG = prev_para(P_FIG8_CAP)
assert has_drawing(P_FIG3_IMG), 'national map image is not after its caption'
assert has_drawing(P_FIG8_IMG), 'Riverina image is not before its caption'

# ------------------------------------------------------------------------------------------------ stale threads
# My "Why:" threads with no reply whose anchored paragraphs hold no pending Claude change (accepted or rejected).
# 90 and 91 are my v4/v5 "Why:" threads on the old Fig. 8 caption, which v6 withdraws (new caption after Product 2).
STALE = [38, 62, 63, 104, 105, 106, 90, 91]
try:
    d.drop_threads(STALE)
except Exception as e:  # noqa: BLE001
    fail.append(('drop stale', '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ rebuild
per_para = []   # (first, last, [reason keys])
withdrawn = []
done = set()


def apply(p, fn, keys, label):
    P = Para(p)
    T0 = fn(P.B, P.A) if fn else P.A
    T = renumber(T0)
    keys = list(keys)
    if T != T0.replace('§', ''):
        keys.append('renumber')
    T0 = T0.replace('§', '')
    if T == P.A and fn is None:
        return
    if T == P.A:
        fail.append(('no change', label[:50]))
        return
    res = rebuild(p, T)
    done.add(id(p))
    if res:
        per_para.append((res['first'], res['last'], keys))
    else:
        withdrawn.append(label[:50])


for snip, fn, keys in EDITS:
    if snip not in loc:
        continue
    try:
        apply(loc[snip], fn, keys, snip)
    except Exception as e:  # noqa: BLE001
        fail.append(('edit ' + snip[:40], '%s: %s' % (type(e).__name__, e)))

# every other paragraph with a figure reference: renumber only (the reference list has none)
n_renum = 0
for p in all_paras():
    if id(p) in done or in_table(p) or p is P_FIG8_CAP:
        continue
    P = Para(p)
    if FIG_RE.search(P.A) and renumber(P.A) != P.A:
        try:
            apply(p, None, [], P.A[:40])
            n_renum += 1
        except Exception as e:  # noqa: BLE001
            fail.append(('renumber ' + P.A[:40], '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ figures
fig_notes = []
# Fig. 4 (was 3): the national map from the HDR deck replaces the 2024 map
try:
    d.delete_par(P_FIG3_IMG)
    new_nat = d.new_image_par(P_FIG3_IMG, FIG_NATIONAL, like=P_FIG3_IMG)
    per_para.append((new_nat, new_nat, ['fig3_hdr']))
except Exception as e:  # noqa: BLE001
    fail.append(('fig national', '%s: %s' % (type(e).__name__, e)))

# Fig. 3: the method figure at the end of Methods, after the multi-year paragraph
try:
    if not os.path.exists(FIG_METHOD) or not CAP_METHOD:
        raise FileNotFoundError(FIG_METHOD + ' or its caption is missing')
    img = d.new_image_par(P_MULTI, FIG_METHOD, like=P_FIG2_CAP)
    cap = d.new_par(img, CAP_METHOD, like=P_FIG2_CAP)
    per_para.append((img, cap, ['flowchart']))
except Exception as e:  # noqa: BLE001
    fail.append(('fig method', '%s: %s' % (type(e).__name__, e)))

# Fig. 5 (was 8): the field-layer example, redrawn, moved after Product 2. The old image and caption are pending
# Claude v5 insertions, so they are withdrawn (removed); their comment threads move to the new image.
try:
    if not os.path.exists(FIG_EXAMPLE) or not CAP_EXAMPLE:
        raise FileNotFoundError(FIG_EXAMPLE + ' or its caption is missing')
    for p in (P_FIG8_IMG, P_FIG8_CAP):
        if Para(p).B.strip():
            raise ValueError('Fig. 8 paragraph holds accepted text, cannot withdraw')
    img = d.new_image_par(P_PROD2, FIG_EXAMPLE, like=P_FIG2_CAP)
    cap = d.new_par(img, CAP_EXAMPLE, like=P_FIG2_CAP)
    # Every thread that starts in the old image or caption (87/88 end four paragraphs later, 89 in the caption)
    # moves whole: its start to the new image, its end and reference to the end of the new caption.
    ppr = img.find(q('pPr'))
    at = ppr.getnext() if ppr is not None else None
    moved = sorted({e.get(q('id')) for p in (P_FIG8_IMG, P_FIG8_CAP) for e in p.iter(q('commentRangeStart'))},
                   key=int)
    for cid in moved:
        for e in [e for e in d.body.iter(q('commentRangeStart')) if e.get(q('id')) == cid]:
            e.getparent().remove(e)
            (at.addprevious(e) if at is not None else img.append(e))
        for e in [e for e in d.body.iter(q('commentRangeEnd')) if e.get(q('id')) == cid]:
            e.getparent().remove(e)
            cap.append(e)
        for e in [e.getparent() for e in d.body.iter(q('commentReference')) if e.get(q('id')) == cid]:
            e.getparent().remove(e)
            cap.append(e)
    print('threads moved to the new Fig. 5:', moved)
    for p in (P_FIG8_IMG, P_FIG8_CAP):
        p.getparent().remove(p)
    per_para.append((img, cap, ['fig_move', 'fig8_redraw', 'renumber']))
except Exception as e:  # noqa: BLE001
    fail.append(('fig example', '%s: %s' % (type(e).__name__, e)))

# ------------------------------------------------------------------------------------------------ whole tables
def empty_ins_par(like):
    p = etree.Element(q('p'))
    src = like.find(q('pPr')) if like is not None else None
    ppr = etree.Element(q('pPr'))
    if src is not None and src.find(q('pStyle')) is not None:
        ppr.append(etree.fromstring(etree.tostring(src.find(q('pStyle')))))
    p.append(ppr)
    d._mark_para(p, 'ins')
    return p


def replace_table(cap_snip):
    cap = find(cap_snip)
    tbl = cap.getnext()
    while tbl is not None and local(tbl) != 'tbl':
        tbl = tbl.getnext()
    if tbl is None:
        raise LookupError('no table after ' + cap_snip)
    new = d.table_copy(tbl, accept=True)
    d.table_delete(tbl)
    sep = empty_ins_par(cap)
    tbl.addnext(sep)
    d.table_insert(new, sep)
    after = new.getnext()
    if after is not None and local(after) == 'tbl':
        raise ValueError('two tables adjacent after ' + cap_snip)
    first = next(iter(new.iter(q('p'))))
    per_para.append((first, first, ['table_whole']))


for cap_snip in ('Table 4. Composition against ABS', 'Table 5. Sensitivity of the 2024 map'):
    try:
        replace_table(cap_snip)
    except Exception as e:  # noqa: BLE001
        fail.append(('table ' + cap_snip[:20], '%s: %s' % (type(e).__name__, e)))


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

# ------------------------------------------------------------------------------------------------ replies
ALL_REPLIES = dict(REPLIES)
ALL_REPLIES.update(AGENT_REPLIES)
for cid, text in ALL_REPLIES.items():
    try:
        d.reply(cid, text)
    except Exception as e:  # noqa: BLE001
        fail.append(('reply %s' % cid, '%s: %s' % (type(e).__name__, e)))



def fix_inverted():
    """The word-diff rebuild can put a comment's end before its start when its anchored words are deleted (thread 75
    and its reply on the yield paragraph). Such a range now runs from its start through the next inserted text."""
    fixed = []
    for st in list(d.body.iter(q('commentRangeStart'))):
        cid, p = st.get(q('id')), st.getparent()
        kids = list(p)
        ends = [e for e in kids if local(e) == 'commentRangeEnd' and e.get(q('id')) == cid]
        if not ends or kids.index(ends[0]) > kids.index(st):
            continue
        refs = [r for r in kids if local(r) == 'r' and any(c.get(q('id')) == cid for c in r.iter(q('commentReference')))]
        for e in ends + refs:
            p.remove(e)
        after = st
        texty = None
        for sib in st.itersiblings():
            has_text = any((t.text or '').strip() for t in sib.iter(q('t'), q('delText')))
            if has_text and texty is None:
                texty = sib
            if has_text and local(sib) == 'ins':
                after = sib
                break
        else:
            after = texty if texty is not None else st
        after.addnext(ends[0])
        for r in refs:
            ends[0].addnext(r)
        fixed.append(cid)
    return fixed


print('inverted comment ranges fixed:', fix_inverted())
d.save()


def comment_newlines(work):
    """comment.py writes each comment as one w:t, where a newline would import as a space. Split at each newline
    into w:br line breaks, so links and rsync lines in replies sit on their own lines."""
    path = os.path.join(work, 'word', 'comments.xml')
    s = open(path, encoding='utf-8').read()
    n = s.count('\n')

    def fix(m):
        return m.group(1) + m.group(2).replace('\n', '</w:t><w:br/><w:t xml:space="preserve">') + '</w:t>'
    s2 = re.sub(r'(<w:t xml:space="preserve">)([^<]*\n[^<]*)</w:t>', fix, s)
    open(path, 'w', encoding='utf-8').write(s2)
    return s2.count('<w:br/>') - s.count('<w:br/>')


print('comment line breaks:', comment_newlines(WORK))
pack(WORK, OUT)
print('reason comments:', n_reason, '| renumber-only paragraphs:', n_renum, '| replies:', len(ALL_REPLIES))
print('withdrawn (target equals Chris\'s text):', withdrawn)
print('FAILURES:', len(fail) + len(d.failures))
for f in fail + d.failures:
    print('   ', f)
