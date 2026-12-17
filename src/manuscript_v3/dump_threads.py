"""Print the comment threads of an unpacked Google Docs docx export: id, author, parent, anchor, text."""
import sys
from lxml import etree
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W15 = 'http://schemas.microsoft.com/office/word/2012/wordml'
W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'
q = lambda t: '{%s}%s' % (W, t)
d = sys.argv[1]
com = etree.parse(d + '/word/comments.xml').getroot()
ext = etree.parse(d + '/word/commentsExtended.xml').getroot()
doc = etree.parse(d + '/word/document.xml').getroot()
# paraId -> (parent paraId, done)
pmap = {}
for e in ext:
    pmap[e.get('{%s}paraId' % W15)] = (e.get('{%s}paraIdParent' % W15), e.get('{%s}done' % W15))
cid_by_para = {}
info = {}
for c in com.findall(q('comment')):
    cid = c.get(q('id'))
    ps = c.findall('.//' + q('p'))
    para = ps[-1].get('{%s}paraId' % W14) if ps else None
    cid_by_para[para] = cid
    txt = '\n'.join(''.join(t.text or '' for t in p.iter(q('t'))) for p in ps)
    info[cid] = dict(author=c.get(q('author')), date=c.get(q('date')), text=txt, para=para)
for cid, v in info.items():
    par, done = pmap.get(v['para'], (None, None))
    v['parent'] = cid_by_para.get(par)
    v['done'] = done
# anchors: text between commentRangeStart and End in document order
body = doc.find(q('body'))
active = {}
anch = {}
for el in body.iter():
    tag = etree.QName(el).localname if isinstance(el.tag, str) else ''
    if tag == 'commentRangeStart':
        active[el.get(q('id'))] = []
    elif tag == 'commentRangeEnd':
        i = el.get(q('id'))
        anch[i] = ''.join(active.pop(i, []))
    elif tag in ('t', 'delText'):
        for k in active:
            active[k].append(el.text or '')
# paragraph context for anchors
for cid, v in info.items():
    if v['parent']:
        continue
    print('=' * 100)
    print('[%s] %s %s done=%s' % (cid, v['author'], v['date'][:10], v['done']))
    print('  ANCHOR: %r' % anch.get(cid, '<none>')[:200])
    print('  ' + v['text'].replace('\n', '\n  '))
    for k, r in info.items():
        if r['parent'] == cid:
            print('  -> [%s] %s %s: %s' % (k, r['author'], r['date'][:10], r['text'].replace('\n', ' / ')))
