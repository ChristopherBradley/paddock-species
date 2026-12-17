#!/usr/bin/env python3
"""
Paddock boundaries against the shelterbelt layers of the TERN deposit (shelterbelts2).

For every field of a multi-year layer (the consensus layer or the paddock layer) this measures:
  * shelt_<year>: the share of the field's farmland pixels that the TERN Sentinel-2 layer for
    that year marks as sheltered (shelter_categories codes 32-39 and 42-49, out of 30-49), so
    the crop grown in a season can be crossed with the shelter it had in that season;
  * the field boundary, sampled every 10 m along every ring. A sample is shared when another
    field lies within 30 m, and then counts half, so a fence between two fields is counted
    once. A sample is treed when a tree pixel (codes 11-19) of the 2025 layer lies within one
    pixel (r1) or two pixels (r2) of it;
  * untreed boundary length, also restricted to untreed runs of at least 100 m, and split into
    shared (internal) and outer boundary;
  * the share of the field's currently unsheltered farmland within 100 m and 200 m of an untreed
    boundary sample. This is an upper bound on what belts on those boundaries could shelter,
    since it ignores wind direction (the TERN Sentinel-2 layers shelter 20 pixels downwind).

Strip areas for a belt of width w follow as untreed length x w, which the summary step does for
several widths.

    python3 boundary_shelter.py run --layer consensus --cells cells.csv --out-dir DIR --chunk 0 --nchunks 4
    python3 boundary_shelter.py summary --layer consensus --in-dir DIR --report REPORT.md
"""
import argparse
import glob
import multiprocessing as mp
import os
import time
import traceback

import numpy as np
import pandas as pd

LAYERS = {
    "consensus": ("/g/data/xe2/cb8590/paddock-species-national-9km/national_consensus_2017_2025.gpkg",
                  "consensus", "field_id"),
    "paddocks": ("/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg",
                 "paddocks", "paddock_id"),
}
TERN = "/g/data/xe2/cb8590/tern_deposit/sentinel2/{y}/shelter_categories"
YEARS = list(range(2017, 2026))
TREE_YEAR = 2025
CELL = 10_000.0
HALO = 300.0
STEP = 10.0
ARGS = None
_REG = {}


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def regions(y):
    """(path, bounds) for every region file of one year, cached per process."""
    import rasterio
    if y not in _REG:
        out = []
        for f in sorted(glob.glob(f"{TERN.format(y=y)}/*.tif")):
            with rasterio.open(f) as r:
                out.append((f, r.bounds))
        _REG[y] = out
    return _REG[y]


def read_3857(y, xmin, ymin, xmax, ymax):
    """Mosaic of shelter_categories over a 3857 box on the deposit's 10 m grid (255 = nodata)."""
    import rasterio
    from rasterio.windows import Window
    x0 = np.floor(xmin / 10) * 10; y1 = np.ceil(ymax / 10) * 10
    nx = int(np.ceil((xmax - x0) / 10)); ny = int(np.ceil((y1 - ymin) / 10))
    out = np.full((ny, nx), 255, np.uint8)
    for f, b in regions(y):
        if b.left >= x0 + nx * 10 or b.right <= x0 or b.bottom >= y1 or b.top <= y1 - ny * 10:
            continue
        with rasterio.open(f) as r:
            col = int(round((x0 - r.transform.c) / 10)); row = int(round((r.transform.f - y1) / 10))
            a = r.read(1, window=Window(col, row, nx, ny), boundless=True, fill_value=255)
        m = (out == 255) & (a != 255)
        out[m] = a[m]
    return out, x0, y1


def ring_samples(geom):
    """Points every STEP m along every ring, with ring index and position along the ring."""
    import shapely
    rings = []
    for p in getattr(geom, "geoms", [geom]):
        rings.append(p.exterior)
        rings.extend(p.interiors)
    pts, rid = [], []
    for k, r in enumerate(rings):
        L = r.length
        if L < STEP:
            continue
        d = np.arange(STEP / 2, L, STEP)
        pts.append(shapely.line_interpolate_point(r, d))
        rid.append(np.full(len(d), k))
    if not pts:
        return np.array([], object), np.array([], int)
    return np.concatenate(pts), np.concatenate(rid)


def long_runs(flag, rid, min_n):
    """Boolean mask of samples in runs of True of at least min_n samples within each ring
    (rings are closed, so a run may wrap round)."""
    keep = np.zeros(len(flag), bool)
    for k in np.unique(rid):
        idx = np.nonzero(rid == k)[0]
        f = flag[idx]
        if f.all():
            keep[idx] = len(f) >= min_n
            continue
        s = np.argmin(f)                      # start on a False so no run wraps
        f2 = np.roll(f, -s)
        d = np.diff(np.r_[0, f2.astype(int), 0])
        st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        m2 = np.zeros(len(f2), bool)
        for a, b in zip(st, en):
            if b - a >= min_n:
                m2[a:b] = True
        keep[idx] = np.roll(m2, s)
    return keep


def process_cell(cx, cy):
    import pyogrio
    import pyproj
    import rasterio.features
    import shapely
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi

    path, layer, idcol = LAYERS[ARGS.layer]
    x0, y0, x1, y1 = cx * CELL, cy * CELL, (cx + 1) * CELL, (cy + 1) * CELL
    g = pyogrio.read_dataframe(path, layer=layer, bbox=(x0 - HALO, y0 - HALO, x1 + HALO, y1 + HALO),
                               columns=[idcol, "area_ha"])
    if len(g) == 0:
        return None
    geom = shapely.make_valid(g.geometry.to_numpy())
    rp = shapely.point_on_surface(geom)
    rx, ry = shapely.get_x(rp), shapely.get_y(rp)
    core = (rx >= x0) & (rx < x1) & (ry >= y0) & (ry < y1)
    if not core.any():
        return None
    tree_idx = shapely.STRtree(geom)
    to3857 = pyproj.Transformer.from_crs(3577, 3857, always_xy=True)

    # 3857 window covering the cell plus halo
    bx = np.r_[np.linspace(x0 - HALO, x1 + HALO, 21), np.full(21, x1 + HALO),
               np.linspace(x1 + HALO, x0 - HALO, 21), np.full(21, x0 - HALO)]
    by = np.r_[np.full(21, y0 - HALO), np.linspace(y0 - HALO, y1 + HALO, 21),
               np.full(21, y1 + HALO), np.linspace(y1 + HALO, y0 - HALO, 21)]
    mx, my = to3857.transform(bx, by)
    rasters = {y: read_3857(y, mx.min(), my.min(), mx.max(), my.max()) for y in YEARS}
    A, ox, oy = rasters[TREE_YEAR]
    ny, nx = A.shape
    tr = from_origin(ox, oy, 10, 10)
    tree = (A >= 11) & (A <= 19)
    tree_r1 = ndi.maximum_filter(tree, size=3)
    tree_r2 = ndi.maximum_filter(tree, size=5)

    # field label raster in 3857
    cidx = np.nonzero(core)[0]
    g3857 = shapely.transform(geom[cidx], lambda c: np.column_stack(to3857.transform(c[:, 0], c[:, 1])))
    lab = rasterio.features.rasterize(zip(g3857, np.arange(1, len(cidx) + 1)), out_shape=(ny, nx),
                                      transform=tr, fill=0, dtype="int32")
    K = len(cidx)
    flat = lab.ravel()
    m = flat > 0
    kk = flat[m] - 1
    res = {idcol: g[idcol].to_numpy()[cidx], "area_ha_check": g["area_ha"].to_numpy()[cidx]}
    for y in YEARS:
        a = rasters[y][0].ravel()[m]
        sh = ((a >= 32) & (a <= 39)) | ((a >= 42) & (a <= 49))
        farm = (a >= 30) & (a <= 49)
        nsh = np.bincount(kk, weights=sh, minlength=K)
        nfa = np.bincount(kk, weights=farm, minlength=K)
        res[f"shelt_{y}"] = np.round(np.where(nfa > 0, nsh / np.maximum(nfa, 1), np.nan), 3)
        if y == TREE_YEAR:
            res["farm_px"] = nfa.astype(np.int32)
            unsh_tree_year = farm & ~sh
    ntr = np.bincount(kk, weights=(((A.ravel()[m]) >= 11) & ((A.ravel()[m]) <= 19)), minlength=K)
    res["tree_frac_inside"] = np.round(ntr / np.maximum(np.bincount(kk, minlength=K), 1), 3)

    # boundary samples
    cols = {k: np.zeros(K) for k in ["perim_m", "len_m", "len_shared_m", "len_treed_r1_m", "len_treed_r2_m",
                                     "len_untreed_m", "len_untreed_run100_m", "len_untreed_shared_m"]}
    untreed_pts = np.zeros((ny, nx), bool)
    for j, i in enumerate(cidx):
        pts, rid = ring_samples(geom[i])
        if len(pts) == 0:
            continue
        q_pt, q_poly = tree_idx.query(pts, predicate="dwithin", distance=30.0)
        other = q_poly != i
        shared = np.zeros(len(pts), bool)
        shared[q_pt[other]] = True
        w = np.where(shared, 0.5, 1.0) * STEP
        px, py = to3857.transform(shapely.get_x(pts), shapely.get_y(pts))
        c = np.floor((px - ox) / 10).astype(int); r = np.floor((oy - py) / 10).astype(int)
        ok = (r >= 0) & (r < ny) & (c >= 0) & (c < nx)
        t1 = np.zeros(len(pts), bool); t2 = np.zeros(len(pts), bool)
        t1[ok] = tree_r1[r[ok], c[ok]]; t2[ok] = tree_r2[r[ok], c[ok]]
        un = ~t1
        run = long_runs(un, rid, 10)
        cols["perim_m"][j] = len(pts) * STEP
        cols["len_m"][j] = w.sum()
        cols["len_shared_m"][j] = w[shared].sum()
        cols["len_treed_r1_m"][j] = w[t1].sum()
        cols["len_treed_r2_m"][j] = w[t2].sum()
        cols["len_untreed_m"][j] = w[un].sum()
        cols["len_untreed_run100_m"][j] = w[run].sum()
        cols["len_untreed_shared_m"][j] = w[un & shared].sum()
        untreed_pts[r[ok & un], c[ok & un]] = True
    for k, v in cols.items():
        res[k] = np.round(v, 1)

    # unsheltered farmland near an untreed boundary (no wind direction, so an upper bound)
    if untreed_pts.any():
        dist = ndi.distance_transform_edt(~untreed_pts)
        dd = dist.ravel()[m]
        u = unsh_tree_year
        for d in (10, 20):
            near = np.bincount(kk, weights=u & (dd <= d), minlength=K)
            res[f"newshelt_{d * 10}m"] = np.round(near / np.maximum(res["farm_px"], 1), 3)
    else:
        res["newshelt_100m"] = np.zeros(K); res["newshelt_200m"] = np.zeros(K)
    df = pd.DataFrame(res)
    df["cell"] = f"{cx}_{cy}"
    return df


def worker(rows):
    res, fails = [], []
    for cx, cy in rows:
        try:
            r = process_cell(cx, cy)
            if r is not None:
                res.append(r)
        except Exception:
            fails.append((cx, cy, traceback.format_exc().splitlines()[-1]))
    return res, fails


def cmd_run(args):
    global ARGS
    ARGS = args
    c = pd.read_csv(args.cells)
    c = c.iloc[args.chunk::args.nchunks] if args.nchunks > 1 else c
    if args.limit:
        c = c.head(args.limit)
    os.makedirs(args.out_dir, exist_ok=True)
    out = f"{args.out_dir}/{args.layer}_{args.chunk:03d}.parquet"
    if os.path.exists(out) and not args.force:
        log(f"{out} exists, skipping")
        return
    rows = list(zip(c.cx, c.cy))
    batches = [rows[i:i + 10] for i in range(0, len(rows), 10)]
    log(f"chunk {args.chunk}: {len(rows):,} cells, layer {args.layer}")
    parts, fails, t0 = [], [], time.time()
    with mp.get_context("fork").Pool(args.workers, maxtasksperchild=20) as pool:
        for k, (r, f) in enumerate(pool.imap_unordered(worker, batches), 1):
            parts += r; fails += f
            if k % 20 == 0 or k == len(batches):
                log(f"  {k}/{len(batches)} batches, {sum(len(p) for p in parts):,} fields, "
                    f"{len(fails)} failed, {time.time() - t0:.0f}s")
    pd.DataFrame(fails, columns=["cx", "cy", "error"]).to_csv(
        f"{args.out_dir}/{args.layer}_status_{args.chunk:03d}.csv", index=False)
    df = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    df.to_parquet(out + ".part")
    os.replace(out + ".part", out)
    log(f"wrote {len(df):,} rows -> {out}; {len(fails)} failed cells")
    if len(fails) > 0.01 * max(len(rows), 1):
        raise SystemExit(f"{len(fails)} of {len(rows)} cells failed")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("run")
    b.add_argument("--layer", choices=list(LAYERS), required=True)
    b.add_argument("--cells", required=True); b.add_argument("--out-dir", required=True)
    b.add_argument("--chunk", type=int, default=0); b.add_argument("--nchunks", type=int, default=1)
    b.add_argument("--workers", type=int, default=4); b.add_argument("--limit", type=int)
    b.add_argument("--force", action="store_true")
    b.set_defaults(f=cmd_run)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
