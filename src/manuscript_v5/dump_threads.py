"""Print the comment threads of an unpacked Google docx export: head id, author, date, done flag, anchor text and
replies. Used to map Drive comment ids (doco.*) to the docx ids the build script replies to.

    python dump_threads.py <unpacked dir>
"""
import sys
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'
W15 = 'http://schemas.microsoft.com/office/word/2012/wordml'


def q(t, ns=W):
    return '{%s}%s' % (ns, t)


d = sys.argv[1]
croot = etree.parse(d + '/word/comments.xml').getroot()
ext = etree.parse(d + '/word/commentsExtended.xml').getroot()
done, parent = {}, {}
for e in ext:
    pid = e.get(q('paraId', W15))
    done[pid] = e.get(q('done', W15))
    parent[pid] = e.get(q('paraIdParent', W15))
info = {}
for cm in croot.findall(q('comment')):
    ps = cm.findall(q('p'))
    pid = ps[-1].get(q('paraId', W14)) if ps else None
    text = '\n'.join(''.join(t.text or '' for t in p.iter(q('t'))) for p in ps)
    info[cm.get(q('id'))] = dict(pid=pid, author=cm.get(q('author')), date=(cm.get(q('date')) or '')[:16], text=text)
pid2cid = {v['pid']: k for k, v in info.items()}
# anchor text
doc = etree.parse(d + '/word/document.xml').getroot()
open_ids, anchors = set(), {}
for el in doc.iter():
    tag = etree.QName(el).localname if isinstance(el.tag, str) else ''
    if tag == 'commentRangeStart':
        open_ids.add(el.get(q('id')))
        anchors.setdefault(el.get(q('id')), '')
    elif tag == 'commentRangeEnd':
        open_ids.discard(el.get(q('id')))
    elif tag in ('t', 'delText'):
        for i in open_ids:
            anchors[i] += el.text or ''
heads = [c for c, v in info.items() if not parent.get(v['pid'])]
for c in sorted(heads, key=int):
    v = info[c]
    print('[%s] %s %s done=%s' % (c, v['author'], v['date'], done.get(v['pid'])))
    print('  ANCHOR: %r' % anchors.get(c, '')[:200])
    print('  ' + v['text'][:400].replace('\n', ' / '))
    for r, rv in info.items():
        if parent.get(rv['pid']) == v['pid']:
            print('  -> [%s] %s %s: %s' % (r, rv['author'], rv['date'], rv['text'][:300].replace('\n', ' / ')))
