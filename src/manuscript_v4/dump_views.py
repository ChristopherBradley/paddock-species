"""Print every paragraph of an unpacked docx: index, B (Claude suggestions rejected) and A (accepted) text with
comment anchors as <N ... /N>. Frozen other-author suggestions show as {+...+}/{-...-} with the author initial."""
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from lxml import etree
from rediff import Para, q, local

doc = etree.parse(sys.argv[1] + '/word/document.xml').getroot()
body = doc.find(q('body'))
paras = list(body.iter(q('p')))


def show(P, view):
    out = []
    pos_attr = 'apos' if view == 'A' else 'bpos'
    s = P.A if view == 'A' else P.B
    marks = {}
    for a in P.atoms:
        if a.kind == 'zw' and local(a.el) in ('commentRangeStart', 'commentRangeEnd'):
            pos = getattr(a, pos_attr)
            if pos is None:
                continue
            tag = '<%s ' % a.el.get(q('id')) if local(a.el) == 'commentRangeStart' else ' /%s>' % a.el.get(q('id'))
            marks.setdefault(pos, []).append(tag)
        if a.kind == 'obj' and local(a.el) == 'drawing' and getattr(a, pos_attr) is not None:
            marks.setdefault(getattr(a, pos_attr), []).append('<IMG>')
    for i, c in enumerate(s + ' '):
        out.extend(marks.get(i, []))
        if i < len(s):
            if 0xE000 <= ord(c) < 0xE100:
                fz = P.frozen[ord(c) - 0xE000]
                t = ''.join(x.text or '' for x in fz.iter(q('t'), q('delText')))
                out.append('{%s%s:%s}' % ('+' if local(fz) == 'ins' else '-', fz.get(q('author'))[:2], t))
            else:
                out.append(c)
    return ''.join(out)


for i, p in enumerate(paras):
    P = Para(p)
    in_tbl = any(local(a) == 'tbl' for a in p.iterancestors())
    flag = ('T' if in_tbl else ' ') + ('C' if P.has_claude else ' ') + (P.mark_kind[0] if P.mark_kind else ' ')
    A = show(P, 'A')
    print('%4d %s A| %s' % (i, flag, A))
    if P.has_claude:
        print('%4d %s B| %s' % (i, flag, show(P, 'B')))
