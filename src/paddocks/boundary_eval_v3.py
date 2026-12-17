#!/usr/bin/env python3
"""
Field-boundary accuracy against farmer-drawn AgriWebb paddocks, one layer and one season at a time.

The NVT-site comparison (ftw_compare.py) can only ask whether a polygon contains the trial point, and NVT
records carry no paddock outline, so it cannot score a boundary. AgriWebb paddocks are drawn by the farmers
who manage them, so they are an independent reference outline. They are mostly grazing farms with small
paddocks, so the main scores use paddocks of 5-300 ha (the size range the maps keep), and a cropping subset
uses paddocks with an AgriWebb sowing record.

Layers scored, each against the same reference paddocks:
  SAM 2024, SAM 2025        annual maps, every polygon and the 5-300 ha polygons
  Consensus                 national_consensus_2017_2025.gpkg
  Paddock layer             national_paddocks_2017_2025.gpkg (if present)
  FTW 2024, FTW 2025        Fields of the World predictions, label == field, one vintage each (if fetched)

Per reference paddock: best IoU with any polygon of the layer, matched (IoU >= 0.5), share of its area
covered, number of polygons covering >= 10% of it (over-segmentation when >= 2), and the area ratio of the
polygon that covers most of it (merged when > 1.5). Per cell: boundary precision, recall and F-score at
20 m, with reference and layer boundaries sampled every 10 m and the layer's boundary kept only inside
the AgriWebb farm footprint.

    python3 boundary_eval_v3.py --out-md ../../output/BOUNDARY_EVAL_V3.md \
        --detail $V/ftw/boundary_eval_detail_SENSITIVE.parquet --fig-dir ../../output/figures/v3 --workers 8

The markdown report is aggregate-only. The detail parquet holds per-paddock rows and is SENSITIVE.
"""
import argparse
import multiprocessing as mp
import os
import time

import numpy as np
import pandas as pd

V = "/scratch/xe2/cb8590/paddock-species-data/derived/v3"
G = "/g/data/xe2/cb8590/paddock-species-national-9km"
REF = f"{V}/ftw/agriwebb_paddocks_in_tiles_SENSITIVE.parquet"
SOW = "/g/data/xe2/cb8590/agriwebb-data/raw/agriwebb/beta_sowing_harvest.gpkg"
FTW = f"{V}/ftw/ftw_agriwebb_SENSITIVE.gpkg"
LAYERS = {
    "SAM 2024": (f"{G}/national_2024_crops_final.gpkg", "crops", None),
    "SAM 2024, 5-300 ha": (f"{G}/national_2024_crops_final.gpkg", "crops", "size"),
    "SAM 2025": (f"{G}/national_2025_crops_final.gpkg", "crops", None),
    "SAM 2025, 5-300 ha": (f"{G}/national_2025_crops_final.gpkg", "crops", "size"),
    "Consensus": (f"{G}/national_consensus_2017_2025.gpkg", "consensus", None),
    "Paddock layer": (f"{G}/national_paddocks_2017_2025.gpkg", "paddocks", None),
    "FTW 2024": (FTW, None, 2024),
    "FTW 2025": (FTW, None, 2025),
}
TOL = 20.0
STEP = 10.0
ARGS = None


def log(m):
    print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)


def samples(geoms, with_id=False):
    """Boundary points every STEP m; with_id also returns the index of the polygon each came from."""
    import shapely
    pts, ids = [], []
    for k, g in enumerate(geoms):
        if g is None or g.is_empty:
            continue
        if g.geom_type == "GeometryCollection":  # make_valid can leave lines or points beside the polygon
            g = shapely.union_all([x for x in g.geoms if x.geom_type in ("Polygon", "MultiPolygon")])
            if g.is_empty:
                continue
        b = g.boundary
        parts = getattr(b, "geoms", [b])
        for ln in parts:
            n = max(int(ln.length // STEP), 1)
            d = np.arange(n) * STEP
            pts.append(shapely.get_coordinates(shapely.line_interpolate_point(ln, d)))
            ids.append(np.full(n, k))
    P = np.vstack(pts) if pts else np.zeros((0, 2))
    if with_id:
        return P, (np.concatenate(ids) if ids else np.zeros(0, int))
    return P


def read_layer(name, bbox):
    import geopandas as gpd
    import pyogrio
    path, layer, opt = LAYERS[name]
    if not os.path.exists(path):
        return None
    if name.startswith("FTW"):
        info = pyogrio.read_info(path)
        crs = info["crs"]
        from pyproj import Transformer
        t = Transformer.from_crs(3577, crs, always_xy=True)
        xs, ys = t.transform([bbox[0], bbox[2], bbox[0], bbox[2]], [bbox[1], bbox[1], bbox[3], bbox[3]])
        g = gpd.read_file(path, bbox=(min(xs), min(ys), max(xs), max(ys)))
        if len(g) == 0:
            return g.to_crs(3577) if g.crs else g
        if "label" in g.columns:
            g = g[g.label == "field"]
        if "time" in g.columns:
            g = g[pd.to_datetime(g["time"], errors="coerce").dt.year == opt]
        g = g.to_crs(3577)
    else:
        g = pyogrio.read_dataframe(path, layer=layer, bbox=bbox, columns=["area_ha"])
        if opt == "size":
            g = g[(g.area_ha >= 5) & (g.area_ha <= 300)]
    g = g[g.geometry.notna() & ~g.geometry.is_empty].copy()
    bad = ~g.geometry.is_valid
    if bad.any():
        g.loc[bad, "geometry"] = g.loc[bad, "geometry"].buffer(0)
    return g.reset_index(drop=True)


def score_cell(item):
    import shapely
    from scipy.spatial import cKDTree
    cell, ref = item
    out_p, out_c = [], []
    rg = ref.geometry.to_numpy()
    rarea = shapely.area(rg)
    foot = shapely.union_all(shapely.make_valid(rg))
    bbox = tuple(np.array(foot.bounds) + np.array([-500, -500, 500, 500]))
    rs, rid = samples(rg, with_id=True)
    rtree = cKDTree(rs) if len(rs) else None
    rbuf = shapely.buffer(rg, TOL)
    foot_buf = foot.buffer(TOL)
    for name in ARGS.layers:
        try:
            g = read_layer(name, bbox)
        except Exception as e:  # noqa: BLE001
            log(f"{cell} {name}: {type(e).__name__} {e}")
            continue
        if g is None:
            continue
        cg = g.geometry.to_numpy()
        tree = shapely.STRtree(cg)
        ca = shapely.area(cg)
        qi, qj = tree.query(rg, predicate="intersects")
        inter = shapely.area(shapely.intersection(rg[qi], cg[qj])) if len(qi) else np.zeros(0)
        best = np.zeros(len(rg)); cover = np.zeros(len(rg)); pieces = np.zeros(len(rg), int)
        ratio = np.full(len(rg), np.nan)
        if len(qi):
            iou = inter / (rarea[qi] + ca[qj] - inter)
            np.maximum.at(best, qi, iou)
            np.add.at(cover, qi, inter)
            np.add.at(pieces, qi, (inter / rarea[qi]) >= 0.1)
            o = np.lexsort((-inter, qi))
            first = np.ones(len(o), bool); first[1:] = qi[o][1:] != qi[o][:-1]
            k = o[first]
            ratio[qi[k]] = ca[qj[k]] / rarea[qi[k]]
        cover = np.minimum(cover / rarea, 1.0)
        # boundary F at TOL, layer boundary inside the farm footprint only
        inside = shapely.intersects(cg, foot)
        cs = samples(cg[inside])
        if len(cs):
            keep = shapely.contains_xy(foot_buf, cs[:, 0], cs[:, 1])
            cs = cs[keep]
        # per paddock: its boundary points near a layer boundary (recall), and the layer's boundary points
        # inside the paddock (buffered by TOL) near any reference boundary (precision)
        n_r = np.bincount(rid, minlength=len(rg)); hit_r = np.zeros(len(rg)); n_c = np.zeros(len(rg)); hit_c = np.zeros(len(rg))
        if len(cs) and len(rs):
            dr = cKDTree(cs).query(rs, distance_upper_bound=TOL)[0] <= TOL
            hit_r = np.bincount(rid, weights=dr, minlength=len(rg))
            near_ref = rtree.query(cs, distance_upper_bound=TOL)[0] <= TOL
            pt = shapely.points(cs)
            pi, ci = shapely.STRtree(rbuf).query(pt, predicate="within")
            np.add.at(n_c, ci, 1)
            np.add.at(hit_c, ci, near_ref[pi])
        out_p.append(pd.DataFrame({"cell": cell, "layer": name, "PADDOCK_ID": ref.PADDOCK_ID.to_numpy(),
                                   "ref_ha": rarea / 1e4, "best_iou": best, "cover": cover,
                                   "pieces": pieces, "ratio": ratio, "n_r": n_r, "hit_r": hit_r,
                                   "n_c": n_c, "hit_c": hit_c}))
        tp_c = int((rtree.query(cs, distance_upper_bound=TOL)[0] <= TOL).sum()) if len(cs) and rtree else 0
        tp_r = int((cKDTree(cs).query(rs, distance_upper_bound=TOL)[0] <= TOL).sum()) if len(cs) else 0
        out_c.append(dict(cell=cell, layer=name, n_layer=len(cs), n_ref=len(rs), tp_layer=tp_c, tp_ref=tp_r))
    return out_p, out_c


def worker(item):
    try:
        return score_cell(item)
    except Exception as e:  # noqa: BLE001
        log(f"cell {item[0]} failed: {type(e).__name__} {e}")
        return [], []


def summarise(p, c, subset):
    rows = []
    for name in [n for n in LAYERS if n in set(p.layer)]:
        x = p[(p.layer == name) & subset.reindex(p.index, fill_value=False)]
        P = x.hit_c.sum() / max(x.n_c.sum(), 1)
        R = x.hit_r.sum() / max(x.n_r.sum(), 1)
        rows.append(dict(layer=name, paddocks=len(x), median_iou=x.best_iou.median(),
                         matched=(x.best_iou >= 0.5).mean() * 100,
                         over_seg=(x.pieces >= 2).mean() * 100,
                         merged=((x.ratio > 1.5) & (x.cover >= 0.5)).mean() * 100,
                         cover=x.cover.median() * 100,
                         bP=P * 100, bR=R * 100, bF=(2 * P * R / (P + R) * 100) if P + R else 0))
    return pd.DataFrame(rows)


def md(df):
    cols = list(df.columns)
    def f(c, v):
        if isinstance(v, (int, np.integer)):
            return f"{v:,}"
        if isinstance(v, float):
            return f"{v:.2f}" if c == "median_iou" else f"{v:.1f}"
        return str(v)
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join(f(c, v) for c, v in zip(cols, r)) + " |" for r in df.itertuples(index=False)])


def figure(tab, fig_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9})
    t = tab[~tab.layer.str.contains("5-300")].reset_index(drop=True)
    col = {"SAM": "#8a8a8a", "Con": "#bdbdbd", "Pad": "#2f7d5b", "FTW": "#6a4ce2"}
    colours = [col[n[:3]] for n in t.layer]
    fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.6), sharey=True)
    for ax, (k, lab) in zip(axes, [("matched", "Paddocks matched, IoU 0.5 or more (%)"),
                                   ("median_iou", "Median best IoU"),
                                   ("bF", "Boundary F-score at 20 m (%)")]):
        yy = np.arange(len(t))[::-1]
        ax.barh(yy, t[k], color=colours, height=0.6)
        for yv, v in zip(yy, t[k]):
            ax.annotate(f"{v:.2f}" if k == "median_iou" else f"{v:.0f}", (v, yv), xytext=(3, 0),
                        textcoords="offset points", va="center", fontsize=7)
        ax.set_yticks(yy)
        ax.set_yticklabels(t.layer)
        ax.set_xlabel(lab)
        ax.set_xlim(0, (1.0 if k == "median_iou" else 100) * 1.12)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="x", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
    fig.tight_layout(w_pad=1.2)
    os.makedirs(fig_dir, exist_ok=True)
    fig.savefig(f"{fig_dir}/boundary_eval_agriwebb.png", dpi=250, bbox_inches="tight")
    plt.close(fig)


def main():
    global ARGS
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-md", required=True)
    ap.add_argument("--detail", required=True)
    ap.add_argument("--fig-dir", required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--layers", nargs="*", default=list(LAYERS))
    ARGS = ap.parse_args()
    import geopandas as gpd
    ref = gpd.read_parquet(REF).to_crs(3577)
    ref = ref[ref.geometry.notna() & ~ref.geometry.is_empty].copy()
    ref["geometry"] = ref.geometry.make_valid()
    # cropping subset: AgriWebb paddocks with a sowing record (spatial, since the IDs do not join)
    sow = gpd.read_file(SOW).to_crs(3577)
    sow = sow[sow.SOWING_CROP_TYPE.notna() | sow.HARVEST_CROP_TYPE.notna()]
    rp = ref.copy(); rp["geometry"] = ref.geometry.representative_point()
    j = gpd.sjoin(rp[["PADDOCK_ID", "geometry"]], sow[["geometry"]], predicate="within")
    crop_ids = set(j.PADDOCK_ID)
    cells = list(ref.groupby("cell"))
    if ARGS.limit:
        cells = cells[:ARGS.limit]
    log(f"{len(ref):,} reference paddocks in {len(cells)} cells, {len(crop_ids)} with a sowing record; "
        f"layers: {', '.join(n for n in ARGS.layers if os.path.exists(LAYERS[n][0]))}")
    P, C = [], []
    with mp.get_context("fork").Pool(ARGS.workers) as pool:
        for k, (p, c) in enumerate(pool.imap_unordered(worker, cells), 1):
            P += p; C += c
            if k % 25 == 0:
                log(f"  {k}/{len(cells)} cells")
    p = pd.concat(P, ignore_index=True)
    c = pd.DataFrame(C)
    p.to_parquet(ARGS.detail)
    c.to_parquet(ARGS.detail.replace(".parquet", "_cells.parquet"))
    size = (p.ref_ha >= 5) & (p.ref_ha <= 300)
    crop = p.PADDOCK_ID.isin(crop_ids)
    t_size = summarise(p, c, size)
    t_crop = summarise(p, c, size & crop)
    t_all = summarise(p, c, p.ref_ha > 0)
    figure(t_crop, ARGS.fig_dir)
    n_ref = p[p.layer == p.layer.iloc[0]]
    L = ["# Field boundaries against farmer-drawn AgriWebb paddocks (v3)\n",
         "Script `src/paddocks/boundary_eval_v3.py`. Reference: AgriWebb paddock outlines drawn by farmers, "
         f"{len(n_ref):,} paddocks in {n_ref.cell.nunique()} cells of 6 km inside the mapped tiles. "
         "Each layer is scored on the same paddocks, one season at a time, so FTW 2024 and FTW 2025 are never mixed. "
         "Aggregate-only; per-paddock rows are in the SENSITIVE detail file.\n",
         "Columns: median_iou is the median over reference paddocks of the best IoU with any polygon of the layer. "
         "matched is the share with best IoU of 0.5 or more. over_seg is the share covered by two or more polygons "
         "that each hold at least 10% of the paddock. merged is the share whose main polygon is over 1.5 times "
         "the paddock area. cover is the median share of the paddock covered by the layer. bP, bR and bF are "
         "boundary precision, recall and F-score at 20 m, pooled over the paddocks in the row: recall is the share "
         "of the paddocks' boundary within 20 m of a layer boundary, precision the share of the layer's boundary "
         "inside those paddocks (buffered 20 m) that lies within 20 m of a reference boundary.\n",
         f"## Cropping paddocks of 5-300 ha (AgriWebb sowing or harvest record, n = "
         f"{int((size & crop)[p.layer == p.layer.iloc[0]].sum()):,})\n",
         f"![](figures/v3/boundary_eval_agriwebb.png)\n", md(t_crop) + "\n",
         f"## Reference paddocks of 5-300 ha (n = {int(size[p.layer == p.layer.iloc[0]].sum()):,})\n", md(t_size) + "\n",
         "## All reference paddocks, any size\n", md(t_all) + "\n",
         "## Notes\n",
         "- AgriWebb farms are mostly grazing enterprises; the median AgriWebb paddock is about 9 ha, below the 5 ha "
         "minimum of the maps for a quarter of paddocks.",
         "- AgriWebb outlines are current (2025-26) farm maps, so the 2025 layers are the closest match in time.",
         "- Boundary samples every 10 m; a sample counts as a hit when the other set has a sample within 20 m."]
    open(ARGS.out_md, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
