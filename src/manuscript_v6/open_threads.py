"""Print the open comment threads of an unpacked Google docx export: threads whose last message is by AUTHOR.
Each thread: docx id of the head, the anchor text, and every message in order (author, date, text).

    python open_threads.py <unpacked dir> [author]
"""
import sys
from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
W14 = 'http://schemas.microsoft.com/office/word/2010/wordml'
W15 = 'http://schemas.microsoft.com/office/word/2012/wordml'


def q(t, ns=W):
    return '{%s}%s' % (ns, t)


d = sys.argv[1]
AUTHOR = sys.argv[2] if len(sys.argv) > 2 else 'Christopher Bradley'
croot = etree.parse(d + '/word/comments.xml').getroot()
ext = etree.parse(d + '/word/commentsExtended.xml').getroot()
done, parent = {}, {}
for e in ext:
    pid = e.get(q('paraId', W15))
    done[pid] = e.get(q('done', W15))
    parent[pid] = e.get(q('paraIdParent', W15))
info, order = {}, []
for cm in croot.findall(q('comment')):
    ps = cm.findall(q('p'))
    pid = ps[-1].get(q('paraId', W14)) if ps else None
    text = '\n'.join(''.join(t.text or '' for t in p.iter(q('t'))) for p in ps)
    cid = cm.get(q('id'))
    info[cid] = dict(pid=pid, author=cm.get(q('author')), date=(cm.get(q('date')) or '')[:16], text=text)
    order.append(cid)
pid2cid = {v['pid']: k for k, v in info.items()}
doc = etree.parse(d + '/word/document.xml').getroot()
open_ids, anchors, para_of = set(), {}, {}
pi = 0
for el in doc.iter():
    tag = etree.QName(el).localname if isinstance(el.tag, str) else ''
    if tag == 'p':
        pi += 1
    if tag == 'commentRangeStart':
        open_ids.add(el.get(q('id')))
        anchors.setdefault(el.get(q('id')), '')
        para_of.setdefault(el.get(q('id')), pi)
    elif tag == 'commentRangeEnd':
        open_ids.discard(el.get(q('id')))
    elif tag in ('t', 'delText'):
        for i in open_ids:
            anchors[i] += el.text or ''
heads = [c for c in order if not parent.get(info[c]['pid'])]
n = 0
for c in sorted(heads, key=lambda c: para_of.get(c, 10 ** 9)):
    v = info[c]
    msgs = [c] + [r for r in order if parent.get(info[r]['pid']) == v['pid']]
    last = info[msgs[-1]]
    if last['author'] != AUTHOR:
        continue
    n += 1
    print('=' * 100)
    print('[%s] para %s done=%s ANCHOR: %r' % (c, para_of.get(c), done.get(v['pid']), anchors.get(c, '')[:300]))
    for m in msgs:
        print('  [%s] %s %s: %s' % (m, info[m]['author'], info[m]['date'], info[m]['text']))
print('\nOPEN THREADS (last message by %s): %d of %d' % (AUTHOR, n, len(heads)))
