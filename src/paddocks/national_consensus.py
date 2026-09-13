#!/usr/bin/env python3
"""
National consensus field layer from the nine released 9 km maps (2017-2025), plus the
cross-year numbers the manuscript reports: consecutive-season IoU, seasons found, class changes
and crop sequences.

WHY THE RELEASED MAPS AND NOT THE RAW SEGMENTATIONS. `polygon_stability.py` matches the per-tile
SAM files, which predate the tile-boundary and overlap merges. A consensus built from those would
contain outlines that no released annual map contains. Matching the final GeoPackages keeps
Product 2 consistent with Product 1.

METHOD (as written in the manuscript's Multi-year processing section).
  * Each season's polygons are filtered to 5-300 ha, the classification range.
  * Every pair of seasons is matched with an STRtree; a pair of polygons is an edge when
    IoU >= --min-iou (0.5).
  * Edges are joined into connected components. A component found in >= --min-years distinct
    seasons is a consensus field.
  * The outline is the component's largest polygon. For every season the member with the highest
    IoU to the outline (then the largest) supplies `crop_<year>` and `conf_<year>`.
  * A crop is recorded only for a classified polygon (`pred` set, `abstain_reason` empty or
    `no_crop_shape`).

KNOWN LIMIT. IoU >= 0.5 can chain: a season where two equal neighbours were merged into one shape
has IoU of exactly 0.5 with each. The report counts components holding two members from one
season so the size of that effect is visible rather than assumed away.

    python3 national_consensus.py --out /g/data/.../national_consensus_2017_2025.gpkg \
        --report ../../output/CONSENSUS_NATIONAL.md --workers 13
"""
import argparse
import multiprocessing as mp
import os
import time

import numpy as np
import pandas as pd
import pyogrio
import shapely
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
YEARS = [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
CROPS = ["Canola", "Cereal", "Legume"]

GEOMS, AREAS, OFFS = None, None, None      # shared with forked workers


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def load(y, lo, hi, bbox=None):
    f = f"{D}/national{y}_9km/national_{y}_crops_final.gpkg"
    g = pyogrio.read_dataframe(f, layer="crops", bbox=bbox,
                               columns=["area_ha", "abstain_reason", "pred", "confidence"])
    g = g[(g.area_ha >= lo) & (g.area_ha <= hi)].reset_index(drop=True)
    geom = g.geometry.to_numpy()
    bad = ~shapely.is_valid(geom)
    if bad.any():
        geom[bad] = shapely.make_valid(geom[bad])
    ab = g["abstain_reason"].fillna("")
    cls = g["pred"].isin(CROPS) & ab.isin(["", "no_crop_shape"])
    crop = g["pred"].where(cls, None)
    conf = g["confidence"].where(cls, np.nan)
    return np.asarray(geom), shapely.area(geom), crop.to_numpy(object), conf.to_numpy(float)


def match_pair(args):
    a, b, thr = args
    ga, gb = GEOMS[a], GEOMS[b]
    tree = shapely.STRtree(gb)
    out = []
    step = 200_000
    for s in range(0, len(ga), step):
        ia, ib = tree.query(ga[s:s + step], predicate="intersects")
        ia = ia + s
        if len(ia) == 0:
            continue
        try:
            inter = shapely.area(shapely.intersection(ga[ia], gb[ib]))
        except shapely.errors.GEOSException:
            inter = np.array([_safe_inter(ga[i], gb[j]) for i, j in zip(ia, ib)])
        iou = inter / (AREAS[a][ia] + AREAS[b][ib] - inter)
        k = iou >= thr
        out.append((ia[k] + OFFS[a], ib[k] + OFFS[b], iou[k]))
    if not out:
        return np.array([], int), np.array([], int), np.array([])
    return tuple(np.concatenate(x) for x in zip(*out))


def _safe_inter(p, q):
    try:
        return shapely.area(shapely.intersection(p, q))
    except shapely.errors.GEOSException:
        return 0.0


def main():
    global GEOMS, AREAS, OFFS
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--min-iou", type=float, default=0.5)
    ap.add_argument("--min-years", type=int, default=5)
    ap.add_argument("--min-area-ha", type=float, default=5.0)
    ap.add_argument("--max-area-ha", type=float, default=300.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--bbox", help="xmin,ymin,xmax,ymax in EPSG:3577, for a smoke test")
    args = ap.parse_args()
    bbox = tuple(float(v) for v in args.bbox.split(",")) if args.bbox else None

    GEOMS, AREAS, CROP, CONF, OFFS = [], [], [], [], []
    off = 0
    for y in YEARS:
        g, ar, c, cf = load(y, args.min_area_ha, args.max_area_ha, bbox)
        GEOMS.append(g); AREAS.append(ar); CROP.append(c); CONF.append(cf); OFFS.append(off)
        off += len(g)
        log(f"{y}: {len(g):,} polygons in {args.min_area_ha:g}-{args.max_area_ha:g} ha")
    N = off
    year_of = np.concatenate([np.full(len(g), y) for g, y in zip(GEOMS, YEARS)])
    area = np.concatenate(AREAS) / 1e4
    crop = np.concatenate(CROP)
    conf = np.concatenate(CONF)

    pairs = [(a, b, args.min_iou) for a in range(len(YEARS)) for b in range(a + 1, len(YEARS))]
    U, V, W = [], [], []
    with mp.get_context("fork").Pool(args.workers) as pool:
        for n, (u, v, w) in enumerate(pool.imap_unordered(match_pair, pairs), 1):
            U.append(u); V.append(v); W.append(w)
            log(f"pair {n}/{len(pairs)}: {len(u):,} edges")
    U, V, W = np.concatenate(U), np.concatenate(V), np.concatenate(W)
    log(f"{len(U):,} edges at IoU >= {args.min_iou}")

    ncomp, lab = connected_components(coo_matrix((np.ones(len(U)), (U, V)), shape=(N, N)), directed=False)
    nodes = pd.DataFrame(dict(node=np.arange(N), comp=lab, year=year_of, area=area, crop=crop, conf=conf))
    nyear = nodes.groupby("comp")["year"].nunique()
    keep = nyear[nyear >= args.min_years].index
    K = nodes[nodes.comp.isin(keep)].copy()
    dup_year = (K.groupby(["comp", "year"]).size() > 1).groupby("comp").any()
    outline = K.loc[K.groupby("comp")["area"].idxmax(), ["comp", "node", "year"]]
    outline = outline.rename(columns={"node": "outline_node", "year": "outline_season"})
    K = K.merge(outline, on="comp")

    E = pd.DataFrame(dict(u=U, v=V, iou=W))
    E2 = pd.concat([E, E.rename(columns={"u": "v", "v": "u"})], ignore_index=True)
    to_out = E2.merge(outline[["outline_node"]], left_on="u", right_on="outline_node")
    to_out = to_out[["v", "iou"]].rename(columns={"v": "node", "iou": "iou_out"})
    to_out = to_out.groupby("node")["iou_out"].max()
    K["iou_out"] = K["node"].map(to_out).fillna(0.0)
    K.loc[K.node == K.outline_node, "iou_out"] = 1.0
    P = (K.sort_values(["comp", "year", "iou_out", "area"], ascending=[True, True, False, False])
          .drop_duplicates(["comp", "year"]))

    crops_w = P.pivot(index="comp", columns="year", values="crop")
    conf_w = P.pivot(index="comp", columns="year", values="conf")
    found = P.groupby("comp")["year"].nunique()
    n_cls = crops_w.notna().sum(axis=1)
    n_grp = crops_w.nunique(axis=1)

    # consecutive-season IoU between the chosen members, where they share a direct edge
    edge_iou = pd.Series(E.iou.values, index=pd.MultiIndex.from_arrays([np.minimum(E.u, E.v), np.maximum(E.u, E.v)]))
    node_w = P.pivot(index="comp", columns="year", values="node")
    cons_iou, trans = [], []
    for y0, y1 in zip(YEARS[:-1], YEARS[1:]):
        both = node_w[[y0, y1]].dropna().astype(np.int64)
        key = pd.MultiIndex.from_arrays([np.minimum(both[y0], both[y1]), np.maximum(both[y0], both[y1])])
        vals = edge_iou.reindex(key).to_numpy()
        cons_iou.append(vals[~np.isnan(vals)])
        cc = crops_w[[y0, y1]].dropna()
        trans.append(pd.DataFrame(dict(frm=cc[y0].values, to=cc[y1].values)))
    cons_iou = np.concatenate(cons_iou)
    T = pd.concat(trans, ignore_index=True)

    # ---- write the layer ----
    geom_all = np.concatenate(GEOMS)
    G = outline.set_index("comp").loc[crops_w.index]
    import geopandas as gpd
    out = gpd.GeoDataFrame(dict(field_id=np.arange(1, len(G) + 1),
                                area_ha=area[G.outline_node.values],
                                outline_season=G.outline_season.values,
                                n_seasons_found=found.loc[crops_w.index].values,
                                n_seasons_classified=n_cls.values,
                                n_crop_groups=n_grp.values),
                           geometry=geom_all[G.outline_node.values], crs="EPSG:3577")
    for y in YEARS:
        out[f"crop_{y}"] = crops_w[y].values if y in crops_w else None
        out[f"conf_{y}"] = np.round(conf_w[y].values.astype(float), 3) if y in conf_w else np.nan
    tmp = args.out + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    pyogrio.write_dataframe(out, tmp, layer="consensus", driver="GPKG")
    os.replace(tmp, args.out)
    log(f"wrote {len(out):,} consensus fields -> {args.out}")

    # ---- report ----
    per_year = {y: crops_w[y].value_counts().reindex(CROPS, fill_value=0) for y in YEARS if y in crops_w}
    avg = pd.DataFrame(per_year).mean(axis=1)
    n_t = len(T)
    changed = (T.frm != T.to).mean() * 100 if n_t else float("nan")
    fc = T[T.frm == "Canola"]
    L = ["# National consensus field layer, 2017-2025", "",
         "Written by `src/paddocks/national_consensus.py` from the nine released 9 km maps. Aggregate only.", "",
         f"- Polygons considered (5-300 ha, all seasons): {N:,}",
         f"- Edges at IoU >= {args.min_iou}: {len(U):,}",
         f"- **Consensus fields (found in >= {args.min_years} of 9 seasons): {len(out):,}**",
         f"- Total consensus area: {out.area_ha.sum() / 1e6:.2f} M ha",
         f"- Seasons found per field: median {found.median():.0f}, mean {found.mean():.2f}",
         f"- Seasons classified per field: median {n_cls.median():.0f}",
         f"- Fields holding two members from one season (IoU chaining): {int(dup_year.sum()):,} "
         f"({100 * dup_year.mean():.1f} %)",
         f"- Median IoU between a field's polygons in consecutive seasons: {np.median(cons_iou):.3f} "
         f"(n = {len(cons_iou):,} season pairs)", "",
         "## Classified consensus fields per season", "",
         "| season | canola | cereal | legume | classified | share of consensus fields classified (%) |",
         "|---|---:|---:|---:|---:|---:|"]
    for y, v in per_year.items():
        L.append(f"| {y} | {v['Canola']:,} | {v['Cereal']:,} | {v['Legume']:,} | {v.sum():,} | "
                 f"{100 * v.sum() / len(out):.1f} |")
    L.append(f"| mean | {avg['Canola']:,.0f} | {avg['Cereal']:,.0f} | {avg['Legume']:,.0f} | {avg.sum():,.0f} | |")
    L += ["", "## Crop sequences on fields classified in consecutive seasons", "",
          f"- Season pairs: {n_t:,}; class changed in {changed:.1f} %",
          f"- After canola: cereal {100 * (fc.to == 'Cereal').mean():.1f} %, canola "
          f"{100 * (fc.to == 'Canola').mean():.1f} %, legume {100 * (fc.to == 'Legume').mean():.1f} % "
          f"(n = {len(fc):,})", "",
          "| from \\ to | Canola | Cereal | Legume |", "|---|---:|---:|---:|"]
    M = pd.crosstab(T.frm, T.to, normalize="index").reindex(index=CROPS, columns=CROPS).fillna(0) * 100
    for c in CROPS:
        L.append(f"| {c} | " + " | ".join(f"{M.loc[c, d]:.1f}" for d in CROPS) + " |")
    L += ["", "Canola is normally a break crop between cereals, so repeated canola is more likely "
              "classification error than agronomy.", ""]
    open(args.report, "w").write("\n".join(L) + "\n")
    log(f"report -> {args.report}")


if __name__ == "__main__":
    main()
