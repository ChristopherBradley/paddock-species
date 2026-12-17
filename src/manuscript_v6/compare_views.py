"""Word diff of two unpacked docx in one view (A = every Claude suggestion accepted, B = all rejected).
Prints only paragraphs whose view text differs, with [-old-]{+new+} marks.

    python compare_views.py <old unpacked> <new unpacked> [A|B]
"""
import difflib
import sys
sys.path.insert(0, __file__.rsplit('/', 2)[0] + '/manuscript_v4')
from lxml import etree
import rediff
from rediff import Para, q

rediff.CLAUDE = ('Claude v3', 'Claude v4', 'Claude v5', 'Claude v6', 'Claude')
view = sys.argv[3] if len(sys.argv) > 3 else 'A'


def texts(d):
    doc = etree.parse(d + '/word/document.xml').getroot()
    out = []
    for p in doc.iter(q('p')):
        P = Para(p)
        s = (P.A if view == 'A' else P.B).strip()
        if s:
            out.append(s)
    return out


a, b = texts(sys.argv[1]), texts(sys.argv[2])
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
TOK = rediff.TOK
for op, i1, i2, j1, j2 in sm.get_opcodes():
    if op == 'equal':
        continue
    old, new = ' ¶ '.join(a[i1:i2]), ' ¶ '.join(b[j1:j2])
    ta, tb = TOK.findall(old), TOK.findall(new)
    out = []
    for o, x1, x2, y1, y2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if o == 'equal':
            seg = ''.join(ta[x1:x2])
            out.append(seg if len(seg) < 80 else seg[:35] + ' ... ' + seg[-35:])
        else:
            if x2 > x1:
                out.append('[-' + ''.join(ta[x1:x2]) + '-]')
            if y2 > y1:
                out.append('{+' + ''.join(tb[y1:y2]) + '+}')
    print('@@ ' + ''.join(out) + '\n')
