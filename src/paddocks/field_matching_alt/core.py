#!/usr/bin/env python3
"""
Three alternative ways to turn nine seasons of independently segmented SAM polygons into one set
of field outlines, plus one evaluation that scores any field set (including the two existing
layers) against the nine seasons in the same way.

All work happens on a 10 m grid over a window plus a 1 km halo, in EPSG:3577. Each season is
rasterised to a label image L[s] (polygon index, 0 = no polygon). Polygons under 1 ha (100 px)
never seed or vote.

  track     season-to-season tracking, adapted from the ACT crown matching
            (shelterbelts2/analysis/crown_change.py: pairs by overlap, IoU >= 0.3, one-to-one).
            Consecutive seasons are matched one-to-one by the Hungarian method (Kuhn 1955) on IoU,
            and polygons left unmatched are offered to the season after next (one missing season
            is bridged). The links form tracks, one polygon per season. A member that swallowed two
            or more polygons of an adjacent season (a merge in the evolution-graph sense of
            Guttler et al. 2017) does not vote on the outline. The outline is the pixel majority of
            the voting members, and a pixel claimed by two tracks goes to the higher vote share.
            Tracks with >= 3 members are kept.
  coassoc   evidence accumulation (Fred and Jain 2005) on the common refinement of the nine seasons.
            Atoms are connected pixels with the same nine-season label vector. Two groups of atoms
            are joined when, pooled over seasons where both were segmented, their pixels sat in the
            same polygon at least half the time (average linkage, at least 2 seasons of evidence).
            Groups whose pixels were segmented in >= 3 seasons on average are kept.
  nms       cross-season non-maximum suppression, the way detectors fuse boxes from several models
            (Solovyev et al. 2021). Every polygon of every season is a candidate. Its score is the
            sum over the other seasons of its best IoU there, its support the number of seasons
            with IoU >= 0.5. Candidates with support >= 2 are taken best first, and one that
            overlaps already accepted fields by more than 20 % of its area is dropped. The outlines
            are real SAM outlines, each from the season that agreed best with the rest.

Evaluation of a field against season s (same definitions as paddock_layer.py): present when at
least half the field is inside polygons; best IoU with any polygon; split when >= 2 polygons each
cover >= 20 % of it; merged when its main polygon is >= 1.5 times its area; crop label when one
class covers >= half; mixed when two crop classes each cover >= 20 %.
"""
import heapq

import numpy as np
import pandas as pd

YEARS = list(range(2017, 2026))
MAPS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_{y}_crops_final.gpkg"
FIELDS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg"
CONS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_consensus_2017_2025.gpkg"
RES = 10.0
HALO = 1000.0
MIN_PX = 100
CLASS_NAMES = np.array(["None", "Canola", "Cereal", "Legume", "NoCrop", "Unclassified", "Mixed"], dtype=object)
METHODS = ["consensus", "field_layer", "track", "coassoc", "nms"]


# ------------------------------------------------------------------------------------ input
def class_code(pred, ab):
    ab = ab.fillna("")
    code = np.full(len(pred), 5, np.int8)
    cls = ab.isin(["", "no_crop_shape"]).to_numpy()
    code[cls & (pred == "Canola").to_numpy()] = 1
    code[cls & (pred == "Cereal").to_numpy()] = 2
    code[cls & (pred == "Legume").to_numpy()] = 3
    code[(ab == "no_crop_signal").to_numpy()] = 4
    return code


class Window:
    """Nine seasons of SAM polygons rasterised over a window plus halo."""

    def __init__(self, box):
        import pyogrio
        import rasterio.features
        import shapely
        from rasterio.transform import from_origin
        self.box = box                                   # (x0, y0, x1, y1), the 4 km window
        x0, y0, x1, y1 = box
        self.ebox = (x0 - HALO, y0 - HALO, x1 + HALO, y1 + HALO)
        ex0, ey0, ex1, ey1 = self.ebox
        self.n = int(round((ex1 - ex0) / RES))
        self.tr = from_origin(ex0, ey1, RES, RES)
        n = self.n
        h = int(round(HALO / RES))
        self.inner = np.zeros((n, n), bool)
        self.inner[h:n - h, h:n - h] = True
        self.polys, self.L, self.npx, self.cls = [], [], [], []
        for y in YEARS:
            g = pyogrio.read_dataframe(MAPS.format(y=y), layer="crops", bbox=self.ebox,
                                       columns=["area_ha", "pred", "abstain_reason", "confidence"])
            geom = g.geometry.to_numpy()
            if len(g):
                bad = ~shapely.is_valid(geom)
                if bad.any():
                    geom[bad] = shapely.make_valid(geom[bad])
                g["geometry"] = geom
                ok = ~shapely.is_empty(geom)
                ids = np.arange(1, len(g) + 1)
                L = rasterio.features.rasterize(zip(geom[ok], ids[ok]), out_shape=(n, n),
                                                transform=self.tr, fill=0, dtype="int32")
                code = np.concatenate([[0], class_code(g["pred"], g["abstain_reason"])])
            else:
                L = np.zeros((n, n), np.int32)
                code = np.zeros(1, np.int8)
            self.polys.append(g)
            self.L.append(L)
            self.npx.append(np.bincount(L.ravel(), minlength=len(g) + 1))
            self.cls.append(code)
        self.L = np.stack(self.L)
        self.S = len(YEARS)
        # flat pixel indices of every polygon, per season
        self.order, self.starts = [], []
        for s in range(self.S):
            f = self.L[s].ravel()
            self.order.append(np.argsort(f, kind="stable"))
            self.starts.append(np.concatenate([[0], np.cumsum(self.npx[s])]))

    def pix(self, s, i):
        return self.order[s][self.starts[s][i]:self.starts[s][i + 1]]

    def pair(self, s, t):
        """Overlap table between seasons s and t: ids in s, ids in t, shared pixels, IoU."""
        a, b = self.L[s].ravel(), self.L[t].ravel()
        m = (a > 0) & (b > 0)
        M = int(b.max()) + 1
        u, c = np.unique(a[m].astype(np.int64) * M + b[m], return_counts=True)
        ia, ib = u // M, u % M
        iou = c / (self.npx[s][ia] + self.npx[t][ib] - c)
        return ia, ib, c, iou

    def read_layer(self, which):
        import pyogrio
        if which == "field_layer":
            g = pyogrio.read_dataframe(FIELDS, layer="paddocks", bbox=self.ebox, columns=["paddock_id"])
        else:
            g = pyogrio.read_dataframe(CONS, layer="consensus", bbox=self.ebox, columns=["field_id"])
        return list(g.geometry.to_numpy())

    def polygonise(self, lab):
        """Label image -> {label: polygon}, largest piece per label, 5 m simplify (as paddock_layer)."""
        import rasterio.features
        import shapely
        geoms = {}
        for gj, v in rasterio.features.shapes(lab.astype(np.int32), mask=lab > 0, transform=self.tr,
                                              connectivity=4):
            p = shapely.geometry.shape(gj)
            v = int(v)
            if v not in geoms or p.area > geoms[v].area:
                geoms[v] = p
        out = {k: shapely.simplify(geoms[k], 5.0, preserve_topology=True) for k in sorted(geoms)}
        return {k: g for k, g in out.items() if g.area >= MIN_PX * RES * RES}


def largest_parts(lab):
    """Keep the largest 4-connected piece of every label; drop labels under MIN_PX."""
    from skimage.measure import label as cclabel
    comp = cclabel(lab, background=0, connectivity=1)
    if comp.max() == 0:
        return lab
    sz = np.bincount(comp.ravel())
    own = np.zeros(len(sz), np.int64)
    np.maximum.at(own, comp.ravel(), lab.ravel())
    # biggest component per owner label
    best = {}
    for c in np.argsort(-sz):
        if c == 0:
            continue
        o = own[c]
        if o and o not in best:
            best[o] = c
    keepc = np.zeros(len(sz), bool)
    for o, c in best.items():
        if sz[c] >= MIN_PX:
            keepc[c] = True
    return np.where(keepc[comp], lab, 0)


# ------------------------------------------------------------------------------------ track
def _assign(ia, ib, iou, thr):
    from scipy.optimize import linear_sum_assignment
    k = iou >= thr
    ia, ib, iou = ia[k], ib[k], iou[k]
    if len(ia) == 0:
        return np.zeros(0, int), np.zeros(0, int), np.zeros(0)
    ua, xa = np.unique(ia, return_inverse=True)
    ub, xb = np.unique(ib, return_inverse=True)
    M = np.zeros((len(ua), len(ub)))
    M[xa, xb] = iou
    r, c = linear_sum_assignment(M, maximize=True)
    ok = M[r, c] >= thr
    return ua[r[ok]], ub[c[ok]], M[r[ok], c[ok]]


def method_track(w, iou_min=0.3, min_members=3):
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    S = w.S
    off = np.concatenate([[0], np.cumsum([len(x) for x in w.npx])])
    big = [w.npx[s] >= MIN_PX for s in range(S)]
    fwd = [np.zeros(len(w.npx[s]), bool) for s in range(S)]
    bwd = [np.zeros(len(w.npx[s]), bool) for s in range(S)]
    src, dst, liou = [], [], []
    merged_node = np.zeros(off[-1], bool)
    for s in range(S - 1):
        ia, ib, c, iou = w.pair(s, s + 1)
        k = big[s][ia] & big[s + 1][ib]
        a, b, v = _assign(ia[k], ib[k], iou[k], iou_min)
        src += list(off[s] + a); dst += list(off[s + 1] + b); liou += list(v)
        fwd[s][a] = True; bwd[s + 1][b] = True
        # merges: a polygon holding >= 2 polygons of the adjacent season (each >= 50 % inside it
        # and >= 20 % of it)
        fa = c / w.npx[s][ia]; fb = c / w.npx[s + 1][ib]
        m1 = (fb >= 0.5) & (c >= 0.2 * w.npx[s][ia]) & big[s + 1][ib]
        cnt = np.bincount(ia[m1], minlength=len(w.npx[s]))
        merged_node[off[s] + np.nonzero(cnt >= 2)[0]] = True
        m2 = (fa >= 0.5) & (c >= 0.2 * w.npx[s + 1][ib]) & big[s][ia]
        cnt = np.bincount(ib[m2], minlength=len(w.npx[s + 1]))
        merged_node[off[s + 1] + np.nonzero(cnt >= 2)[0]] = True
    for s in range(S - 2):                                # bridge one missing season
        ia, ib, c, iou = w.pair(s, s + 2)
        k = big[s][ia] & big[s + 2][ib] & ~fwd[s][ia] & ~bwd[s + 2][ib]
        a, b, v = _assign(ia[k], ib[k], iou[k], iou_min)
        src += list(off[s] + a); dst += list(off[s + 2] + b); liou += list(v)
        fwd[s][a] = True; bwd[s + 2][b] = True
    N = off[-1]
    g = coo_matrix((np.ones(len(src)), (src, dst)), shape=(N, N))
    nc, comp = connected_components(g, directed=False)
    linked = np.zeros(N, bool); linked[src] = True; linked[dst] = True
    season_of = np.repeat(np.arange(S), np.diff(off))
    local = np.arange(N) - off[season_of]
    tracks = {}
    for node in np.nonzero(linked)[0]:
        tracks.setdefault(comp[node], []).append(node)
    n = w.n
    best = np.zeros(n * n, np.float32)
    owner = np.zeros(n * n, np.int32)
    info = []
    k = 0
    for members in tracks.values():
        if len(members) < min_members:
            continue
        voters = [m for m in members if not merged_node[m]]
        if len(voters) < min_members:
            voters = members
        pix = np.concatenate([w.pix(season_of[m], local[m]) for m in voters])
        up, votes = np.unique(pix, return_counts=True)
        share = (votes / len(voters)).astype(np.float32)
        sel = share >= 0.5
        up, share = up[sel], share[sel]
        better = share > best[up]
        k += 1
        best[up[better]] = share[better]
        owner[up[better]] = k
        info.append(dict(n_members=len(members), n_voters=len(voters),
                         n_merged_members=int(merged_node[members].sum()),
                         first_season=YEARS[season_of[min(members)]],
                         last_season=YEARS[season_of[max(members)]]))
    lab = largest_parts(owner.reshape(n, n))
    return lab, info


# ------------------------------------------------------------------------------------ coassoc
def method_coassoc(w, thr=0.5, min_evidence=2, min_seasons=3.0):
    from skimage.measure import label as cclabel
    S, n = w.S, w.n
    L = w.L.reshape(S, -1)
    P = (L > 0).sum(0)
    dom = P >= 2
    V = L[:, dom].T
    _, inv = np.unique(V, axis=0, return_inverse=True)
    code = np.zeros(n * n, np.int64)
    code[dom] = inv.ravel() + 1
    atoms = cclabel(code.reshape(n, n), background=0, connectivity=1)
    na = int(atoms.max())
    af = atoms.ravel()
    wgt = np.bincount(af, minlength=na + 1).astype(float)
    first = np.full(na + 1, -1)
    idx = np.nonzero(af)[0]
    first[af[idx[::-1]]] = idx[::-1]
    vec = L[:, first[1:]].T                                  # (na, S) label vector per atom
    # adjacency
    pairs = []
    for A, B in ((atoms[:, 1:], atoms[:, :-1]), (atoms[1:, :], atoms[:-1, :])):
        m = (A > 0) & (B > 0) & (A != B)
        a, b = A[m], B[m]
        pairs.append(np.stack([np.minimum(a, b), np.maximum(a, b)], 1))
    pairs = np.unique(np.concatenate(pairs), axis=0)
    # cluster state
    prof = [None] * (na + 1)
    nz = np.zeros((na + 1, S))
    for i in range(1, na + 1):
        v = vec[i - 1]
        prof[i] = {s * 10_000_000 + int(v[s]): wgt[i] for s in range(S) if v[s] > 0}
        nz[i] = wgt[i] * (v > 0)
    nbr = [set() for _ in range(na + 1)]
    for a, b in pairs:
        nbr[a].add(b); nbr[b].add(a)
    parent = np.arange(na + 1)
    ver = np.zeros(na + 1, np.int64)

    def sim(x, y):
        ev = int(((nz[x] > 0) & (nz[y] > 0)).sum())
        if ev < min_evidence:
            return 0.0
        px, py = prof[x], prof[y]
        if len(px) > len(py):
            px, py = py, px
        same = sum(v * py.get(k, 0.0) for k, v in px.items())
        return same / float(nz[x] @ nz[y])

    heap = []
    for a, b in pairs:
        c = sim(a, b)
        if c >= thr:
            heap.append((-c, a, b, 0, 0))
    heapq.heapify(heap)
    while heap:
        c, a, b, va, vb = heapq.heappop(heap)
        if parent[a] != a or parent[b] != b or ver[a] != va or ver[b] != vb:
            continue
        # merge b into a
        parent[b] = a
        for k2, v in prof[b].items():
            prof[a][k2] = prof[a].get(k2, 0.0) + v
        nz[a] += nz[b]
        wgt[a] += wgt[b]
        prof[b] = None
        nbr[a] |= nbr[b]
        nbr[a].discard(a); nbr[a].discard(b)
        for x in nbr[b]:
            if x != a:
                nbr[x].discard(b); nbr[x].add(a)
        nbr[b] = set()
        ver[a] += 1
        for x in nbr[a]:
            cc = sim(a, x)
            if cc >= thr:
                lo, hi = (a, x)
                heapq.heappush(heap, (-cc, lo, hi, ver[lo], ver[hi]))
    # resolve roots
    root = parent.copy()
    for i in range(na + 1):
        r = i
        while root[r] != r:
            r = root[r]
        root[i] = r
    keep = np.zeros(na + 1, bool)
    for r in np.unique(root[1:]):
        if wgt[r] >= MIN_PX and nz[r].sum() / wgt[r] >= min_seasons:
            keep[r] = True
    keep[0] = False
    rl = np.where(keep[root], root, 0)
    _, rl = np.unique(rl, return_inverse=True)
    lab = rl.ravel()[af].reshape(n, n)
    return largest_parts(lab), dict(n_atoms=na)


# ------------------------------------------------------------------------------------ nms
def method_nms(w, iou_match=0.5, min_support=2, max_overlap=0.2):
    S, n = w.S, w.n
    best = [np.zeros((len(w.npx[s]), S)) for s in range(S)]
    for s in range(S):
        for t in range(s + 1, S):
            ia, ib, c, iou = w.pair(s, t)
            np.maximum.at(best[s][:, t], ia, iou)
            np.maximum.at(best[t][:, s], ib, iou)
    rows = []
    for s in range(S):
        sc = best[s].sum(1)
        sup = (best[s] >= iou_match).sum(1)
        ok = (w.npx[s] >= MIN_PX) & (sup >= min_support)
        ok[0] = False
        for i in np.nonzero(ok)[0]:
            rows.append((sc[i], sup[i], s, i))
    rows.sort(key=lambda r: (-r[0], -r[1]))
    occ = np.zeros(n * n, bool)
    owner = np.zeros(n * n, np.int32)
    info = []
    k = 0
    for sc, sup, s, i in rows:
        px = w.pix(s, i)
        if occ[px].mean() > max_overlap:
            continue
        free = px[~occ[px]]
        k += 1
        owner[free] = k
        occ[px] = True
        info.append(dict(score=round(float(sc), 2), support=int(sup) + 1, from_season=YEARS[s]))
    return largest_parts(owner.reshape(n, n)), info


# ------------------------------------------------------------------------------------ evaluate
def field_pixels(w, geom):
    """Flat grid indices of the 10 m cells whose centre is inside geom."""
    import rasterio.features
    from rasterio.transform import from_origin
    ex0, ey0, ex1, ey1 = w.ebox
    gx0, gy0, gx1, gy1 = geom.bounds
    c0 = max(int(np.floor((gx0 - ex0) / RES)), 0); c1 = min(int(np.ceil((gx1 - ex0) / RES)), w.n)
    r0 = max(int(np.floor((ey1 - gy1) / RES)), 0); r1 = min(int(np.ceil((ey1 - gy0) / RES)), w.n)
    if c1 <= c0 or r1 <= r0:
        return np.zeros(0, np.int64)
    tr = from_origin(ex0 + c0 * RES, ey1 - r0 * RES, RES, RES)
    m = rasterio.features.rasterize([(geom, 1)], out_shape=(r1 - r0, c1 - c0), transform=tr,
                                    fill=0, dtype="uint8")
    rr, cc = np.nonzero(m)
    return (rr + r0).astype(np.int64) * w.n + (cc + c0)


def evaluate(w, geoms, method, wid):
    """Score a list of field polygons against the nine seasons. Returns (per-field df, window row)."""
    import shapely
    win = shapely.box(*w.box)
    S = w.S
    Lf = w.L.reshape(S, -1)
    cover = np.zeros(w.n * w.n, bool)
    recs = []
    for gi, g in enumerate(geoms):
        px = field_pixels(w, g)
        if len(px) == 0:
            continue
        cover[px] = True
        if not win.contains(g.centroid):
            continue
        fp = len(px)
        r = dict(method=method, wid=wid, area_ha=g.area / 1e4, geometry=g)
        npres = nmatch = nsplit = nmerge = ncls = nmix = 0
        ious = []
        for s in range(S):
            ids, c = np.unique(Lf[s][px], return_counts=True)
            frac = c / fp
            inside = ids > 0
            cov = frac[inside].sum()
            lab = "None"
            if cov >= 0.5:
                npres += 1
                pid, pc, pf = ids[inside], c[inside], frac[inside]
                iou = pc / (fp + w.npx[s][pid] - pc)
                ious.append(iou.max())
                nmatch += iou.max() >= 0.5
                nsplit += (pf >= 0.2).sum() >= 2
                top = pid[np.argmax(pc)]
                nmerge += w.npx[s][top] >= 1.5 * fp
                sh = np.bincount(w.cls[s][pid], weights=pf, minlength=6)
                b = int(np.argmax(sh[1:]) + 1)
                lab = CLASS_NAMES[b] if sh[b] >= 0.5 else "Mixed"
                ncls += b in (1, 2, 3) and sh[b] >= 0.5
                crop = np.sort(sh[1:4])
                nmix += crop[-2] >= 0.2
            r[f"crop_{YEARS[s]}"] = lab
        r.update(n_present=npres, n_matched=int(nmatch), median_iou=float(np.median(ious)) if ious else np.nan,
                 n_split=int(nsplit), n_merged=int(nmerge), n_classified=int(ncls), n_mixed=int(nmix))
        recs.append(r)
    df = pd.DataFrame(recs)
    inner = w.inner.ravel()
    row = dict(method=method, wid=wid, n_fields=len(df),
               cover_pct=100.0 * cover[inner].mean())
    if len(df):
        pres = df.n_present.sum()
        row.update(median_area_ha=df.area_ha.median(),
                   outline_iou=df.median_iou.median(),
                   seasons_matched=df.n_matched.mean(),
                   seasons_classified=df.n_classified.mean(),
                   split_pct=100.0 * df.n_split.sum() / max(pres, 1),
                   merged_pct=100.0 * df.n_merged.sum() / max(pres, 1),
                   mixed_pct=100.0 * df.n_mixed.sum() / max(pres, 1))
    return df, row
