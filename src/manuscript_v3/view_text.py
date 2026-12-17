"""Print each paragraph of an unpacked docx with its index (current text, pending insertions shown as {+...+},
deletions as [-...-], comment anchors as <c:id>)."""
import sys
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
q = lambda t: '{%s}%s' % (W, t)
doc = etree.parse(sys.argv[1] + '/word/document.xml').getroot()
body = doc.find(q('body'))
i = 0
for blk in body:
    tag = etree.QName(blk).localname
    paras = [blk] if tag == 'p' else list(blk.iter(q('p'))) if tag == 'tbl' else []
    if tag == 'tbl':
        print('---- TABLE ----')
    for p in paras:
        out = []
        for el in p.iter():
            t = etree.QName(el).localname if isinstance(el.tag, str) else ''
            if t == 't':
                anc = [etree.QName(a).localname for a in el.iterancestors()]
                s = el.text or ''
                out.append('{+%s+}' % s if 'ins' in anc else s)
            elif t == 'delText':
                out.append('[-%s-]' % (el.text or ''))
            elif t == 'commentRangeStart':
                out.append('<c%s>' % el.get(q('id')))
            elif t == 'commentRangeEnd':
                out.append('</c%s>' % el.get(q('id')))
            elif t == 'drawing':
                out.append('<IMG>')
        print('%4d %s' % (i, ''.join(out)))
        i += 1
    if tag == 'tbl':
        print('---- /TABLE ----')
