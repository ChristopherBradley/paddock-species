"""Rebuild a paragraph's tracked changes as a minimal word-level diff.

Chris, 2026-12-09 (v3 doc): "just use tracked changes for the things that actually change, not the things that
don't change". v3 replaced whole sentences. Here every paragraph that holds Claude suggestions (or gets a v4 edit)
is rewritten as diff(original, target): original = the paragraph with every Claude suggestion rejected, target =
the text Claude now proposes. Unchanged words become plain runs, changed words become w:del / w:ins by NEW_AUTHOR.

Suggestions by other authors (Justin, John) are frozen: each contiguous one becomes a private-use placeholder
character that must survive into the target and is written back unchanged. Comment anchors, bookmarks and
comment references keep their place: anchors on original text by their position in the original, anchors inside
a Claude insertion by their position in the accepted text, mapped onto the target.
"""
import copy
import difflib
import re

from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML = 'http://www.w3.org/XML/1998/namespace'


def q(t):
    return '{%s}%s' % (W, t)


def local(el):
    return etree.QName(el).localname if isinstance(el.tag, str) else ''


CLAUDE = ('Claude v3', 'Claude v4', 'Claude')
NEW_AUTHOR = 'Claude v4'
DATE = '2026-12-09T00:00:00Z'
_ids = [70000]
ZW = ('commentRangeStart', 'commentRangeEnd', 'bookmarkStart', 'bookmarkEnd', 'proofErr', 'permStart', 'permEnd')
TOK = re.compile(r'\w+|\s+|[^\w\s]', re.U)


def nid():
    _ids[0] += 1
    return str(_ids[0])


def tc_el(kind):
    return etree.Element(q(kind), {q('id'): nid(), q('author'): NEW_AUTHOR, q('date'): DATE})


class Atom:
    __slots__ = ('kind', 'ch', 'rpr', 'el', 'ctx', 'order', 'bpos', 'apos')

    def __init__(self, kind, ch=None, rpr=None, el=None, ctx='plain', order=0):
        self.kind, self.ch, self.rpr, self.el, self.ctx, self.order = kind, ch, rpr, el, ctx, order
        self.bpos = self.apos = None


def para_mark(p):
    ppr = p.find(q('pPr'))
    rpr = ppr.find(q('rPr')) if ppr is not None else None
    if rpr is None:
        return None, None
    for k in ('ins', 'del'):
        e = rpr.find(q(k))
        if e is not None:
            return k, e
    return None, None


class Para:
    """Atoms of one paragraph and its original (B) and Claude-accepted (A) views."""

    def __init__(self, p):
        self.p = p
        self.atoms = []
        self.frozen = []          # original other-author wrapper elements, by placeholder index
        self.mark_kind, self.mark_el = para_mark(p)
        order = 0
        for ch in p:
            t = local(ch)
            if t == 'pPr':
                continue
            if t in ('ins', 'del'):
                author = ch.get(q('author'))
                if author in CLAUDE:
                    ctx = 'cins' if t == 'ins' else 'cdel'
                    for sub in ch:
                        order = self._add(sub, ctx, order)
                else:
                    self.frozen.append(copy.deepcopy(ch))
                    a = Atom('text', chr(0xE000 + len(self.frozen) - 1), None, None, 'frozen', order)
                    self.atoms.append(a)
                    order += 1
            else:
                order = self._add(ch, 'plain', order)
        self._positions()

    def _add(self, el, ctx, order):
        t = local(el)
        if t == 'r':
            rpr = el.find(q('rPr'))
            for sub in el:
                st = local(sub)
                if st == 'rPr':
                    continue
                if st in ('t', 'delText'):
                    for c in sub.text or '':
                        self.atoms.append(Atom('text', c, rpr, None, ctx, order))
                        order += 1
                elif st == 'tab':
                    self.atoms.append(Atom('text', '\t', rpr, None, ctx, order))
                    order += 1
                else:   # commentReference, drawing, br, footnoteReference ...
                    self.atoms.append(Atom('obj', None, rpr, sub, ctx, order))
                    order += 1
        elif t in ZW:
            self.atoms.append(Atom('zw', None, None, el, ctx, order))
            order += 1
        else:
            self.atoms.append(Atom('obj', None, None, el, ctx, order))
            order += 1
        return order

    def _positions(self):
        self.B, self.A = [], []
        self.Brpr, self.Arpr = [], []
        for a in self.atoms:
            inB = a.ctx in ('plain', 'cdel', 'frozen')
            inA = a.ctx in ('plain', 'cins', 'frozen')
            if a.kind == 'text':
                if inB:
                    a.bpos = len(self.B)
                    self.B.append(a.ch)
                    self.Brpr.append(a.rpr)
                if inA:
                    a.apos = len(self.A)
                    self.A.append(a.ch)
                    self.Arpr.append(a.rpr)
            else:
                if inB:
                    a.bpos = len(self.B)
                if inA:
                    a.apos = len(self.A)
        self.B = ''.join(self.B)
        self.A = ''.join(self.A)

    @property
    def has_claude(self):
        return any(a.ctx in ('cins', 'cdel') for a in self.atoms) or (
            self.mark_el is not None and self.mark_el.get(q('author')) in CLAUDE)


def toks(s):
    return TOK.findall(s)


def char_ops(a, b, smooth=True):
    """Word-level opcodes between strings a and b, as character ranges. With smooth, short equal stretches
    (whitespace, punctuation or one or two short words) between two changes are folded into the change, so a
    rewritten clause reads as one suggestion instead of confetti."""
    ta, tb = toks(a), toks(b)
    sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
    ops = []
    ca = [0]
    for t in ta:
        ca.append(ca[-1] + len(t))
    cb = [0]
    for t in tb:
        cb.append(cb[-1] + len(t))
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        ops.append([tag, ca[i1], ca[i2], cb[j1], cb[j2], ta[i1:i2]])
    if smooth:
        changed = True
        while changed:
            changed = False
            for k in range(1, len(ops) - 1):
                tag, i1, i2, j1, j2, tt = ops[k]
                if tag != 'equal' or ops[k - 1][0] == 'equal' or ops[k + 1][0] == 'equal':
                    continue
                if any(0xE000 <= ord(c) < 0xF8FF for t in tt for c in t):
                    continue
                words = [t for t in tt if re.match(r'\w', t)]
                if len(words) <= 2 and sum(len(w) for w in words) <= 12:
                    p, n = ops[k - 1], ops[k + 1]
                    ops[k - 1:k + 2] = [['replace', p[1], n[2], p[3], n[4], None]]
                    changed = True
                    break
    return [tuple(o[:5]) for o in ops]


def map_pos(ops, pos, side_end=False):
    """Map a position in the first string to the second through opcodes."""
    for tag, i1, i2, j1, j2 in ops:
        if i1 <= pos < i2 or (pos == i2 and i2 == i1 and tag != 'equal'):
            if tag == 'equal':
                return j1 + (pos - i1)
            return j2 if side_end else j1
    return ops[-1][4] if ops else 0


def mk_run(chars, rpr, deleted=False):
    r = etree.Element(q('r'))
    if rpr is not None:
        r.append(copy.deepcopy(rpr))
    t = etree.SubElement(r, q('delText' if deleted else 't'))
    t.text = chars
    t.set('{%s}space' % XML, 'preserve')
    return r


def rpr_key(rpr):
    return etree.tostring(rpr) if rpr is not None else b''


def rebuild(p, target, default_rpr=None):
    """Rewrite paragraph p so that its accepted text is target and its rejected text is the Claude-free original.
    Returns a dict with the changed span (first and last new top-level child that is a change) or None if nothing
    changed."""
    P = Para(p)
    B, A = P.B, P.A
    for k in range(len(P.frozen)):
        if chr(0xE000 + k) not in target:
            raise ValueError('target drops a suggestion by another author: %r' % P.frozen[k].get(q('author')))
    # rPr for target chars, inherited from the accepted text
    at_ops = char_ops(A, target, smooth=False)
    Trpr = [None] * len(target)
    for tag, i1, i2, j1, j2 in at_ops:
        if tag == 'equal':
            for k in range(j2 - j1):
                Trpr[j1 + k] = P.Arpr[i1 + k]
    fallback = default_rpr
    for r in P.Arpr + P.Brpr:
        if r is not None:
            fallback = r
            break
    last = fallback
    for k in range(len(Trpr)):
        if Trpr[k] is None:
            Trpr[k] = last
        else:
            last = Trpr[k]
    bt_ops = char_ops(B, target)
    # merged items: ('eq', bi, ti) ('del', bi) ('ins', ti)
    items = []
    for tag, i1, i2, j1, j2 in bt_ops:
        if tag == 'equal':
            for k in range(i2 - i1):
                items.append(('eq', i1 + k, j1 + k))
        else:
            for k in range(i1, i2):
                items.append(('del', k, None))
            for k in range(j1, j2):
                items.append(('ins', None, k))
    # slot lookup: index of first item holding B char bi / target char ti
    b_slot, t_slot = {}, {}
    for n, (kind, bi, ti) in enumerate(items):
        if bi is not None:
            b_slot.setdefault(bi, n)
        if ti is not None:
            t_slot.setdefault(ti, n)
    N = len(items)
    placed = []   # (slot, order, atom)
    for a in P.atoms:
        if a.kind == 'text':
            continue
        is_end = a.kind == 'zw' and local(a.el) in ('commentRangeEnd', 'bookmarkEnd')
        if a.ctx in ('plain', 'cdel', 'frozen') and a.bpos is not None:
            if a.bpos >= len(B):
                slot = N if (is_end or a.kind == 'obj' or a.ctx != 'cdel') else b_slot.get(a.bpos, N)
                slot = N
            else:
                slot = b_slot[a.bpos]
        else:
            tp = map_pos(at_ops, a.apos, side_end=is_end)
            slot = t_slot.get(tp, N) if tp < len(target) else N
        placed.append((slot, a.order, a))
    placed.sort(key=lambda x: (x[0], x[1]))
    # frozen placeholders are text chars in B and target: emit the original wrapper
    new_children = []
    changed_idx = []

    def emit(el, changed=False):
        new_children.append(el)
        if changed:
            changed_idx.append(len(new_children) - 1)

    zi = 0
    n = 0
    while n <= N:
        while zi < len(placed) and placed[zi][0] == n:
            a = placed[zi][2]
            if a.kind == 'zw':
                emit(copy.deepcopy(a.el))
            else:   # obj: a run-level child (commentReference, drawing) or a paragraph-level element
                if local(a.el) in ('commentReference', 'drawing', 'br', 'footnoteReference', 'lastRenderedPageBreak',
                                   'endnoteReference', 'object', 'pict', 'fldChar', 'instrText', 'delInstrText',
                                   'sym', 'cr'):
                    r = etree.Element(q('r'))
                    if a.rpr is not None:
                        r.append(copy.deepcopy(a.rpr))
                    r.append(copy.deepcopy(a.el))
                    fate = 'eq'
                    if local(a.el) != 'commentReference':
                        if a.ctx == 'cins':
                            fate = 'ins'
                        elif n < N:
                            fate = items[n][0] if items[n][0] != 'ins' else 'eq'
                        elif N:
                            fate = items[N - 1][0] if items[N - 1][0] != 'ins' else 'eq'
                    for it in r.iter(q('instrText'), q('delInstrText')):
                        it.tag = q('delInstrText' if fate == 'del' else 'instrText')
                    if fate in ('ins', 'del'):
                        w = tc_el(fate)
                        w.append(r)
                        emit(w, True)
                    else:
                        emit(r)
                else:
                    emit(copy.deepcopy(a.el))
            zi += 1
        if n == N:
            break
        # group a run of items of the same kind and rPr, stopping at placed atoms and frozen chars
        kind, bi, ti = items[n]
        ch = B[bi] if bi is not None else target[ti]
        if 0xE000 <= ord(ch) < 0xE000 + len(P.frozen):
            if kind != 'eq':
                raise ValueError('frozen suggestion moved by the diff')
            emit(copy.deepcopy(P.frozen[ord(ch) - 0xE000]))
            n += 1
            continue
        rpr = P.Brpr[bi] if kind in ('eq', 'del') else Trpr[ti]
        key = rpr_key(rpr)
        buf = [ch]
        m = n + 1
        while m < N and not (zi < len(placed) and placed[zi][0] == m):
            k2, b2, t2 = items[m]
            if k2 != kind:
                break
            c2 = B[b2] if b2 is not None else target[t2]
            if 0xE000 <= ord(c2) < 0xE000 + len(P.frozen):
                break
            r2 = P.Brpr[b2] if k2 in ('eq', 'del') else Trpr[t2]
            if rpr_key(r2) != key:
                break
            buf.append(c2)
            m += 1
        text = ''.join(buf)
        if kind == 'eq':
            emit(mk_run(text, rpr))
        else:
            w = tc_el('ins' if kind == 'ins' else 'del')
            w.append(mk_run(text, rpr, deleted=(kind == 'del')))
            emit(w, True)
        n = m
    # merge adjacent wrappers of the same kind (no zero-width item between them)
    merged = []
    merged_changed = []
    for k, el in enumerate(new_children):
        if (merged and local(el) in ('ins', 'del') and local(merged[-1]) == local(el)
                and el.get(q('author')) == NEW_AUTHOR and merged[-1].get(q('author')) == NEW_AUTHOR):
            for sub in list(el):
                merged[-1].append(sub)
            continue
        merged.append(el)
        if k in changed_idx:
            merged_changed.append(len(merged) - 1)
    # write back
    for ch in list(p):
        if local(ch) != 'pPr':
            p.remove(ch)
    for el in merged:
        p.append(el)
    # paragraph mark
    ppr = p.find(q('pPr'))
    if P.mark_el is not None and P.mark_el.get(q('author')) in CLAUDE:
        rpr_m = P.mark_el.getparent()
        rpr_m.remove(P.mark_el)
        P.mark_el = None
    whole_new = (B.strip() == '' and P.mark_kind == 'ins')
    whole_gone = (target == '' and B != '')
    if whole_new or whole_gone:
        if ppr is None:
            ppr = etree.Element(q('pPr'))
            p.insert(0, ppr)
        rpr_m = ppr.find(q('rPr'))
        if rpr_m is None:
            rpr_m = etree.SubElement(ppr, q('rPr'))
        rpr_m.insert(0, tc_el('ins' if whole_new else 'del'))
    if not merged_changed and not whole_new and not whole_gone:
        return None
    kids = [c for c in p if local(c) != 'pPr']
    first = kids[merged_changed[0]] if merged_changed else (kids[0] if kids else None)
    lastc = kids[merged_changed[-1]] if merged_changed else (kids[-1] if kids else None)
    return {'first': first, 'last': lastc, 'B': B, 'T': target}


def para_text_views(p):
    P = Para(p)
    return P.B, P.A, P
