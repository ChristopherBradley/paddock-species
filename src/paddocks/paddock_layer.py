#!/usr/bin/env python3
"""
Multi-year paddock layer from the nine annual maps, by boundary persistence.

WHY. The consensus layer (`national_consensus.py`) joins polygons from different seasons when
their IoU is at least 0.5. That keeps only fields whose whole outline repeats, so a paddock that
was split in some seasons or merged with a neighbour in others either drops out or chains into
its neighbour. This script follows the same idea as the multi-year canopy outlines in
shelterbelts3 (a footprint built from all years, then hysteresis): a fence is wherever the
segmentation draws an edge in enough seasons, and a paddock is the land those fences enclose.

METHOD, per 10 km cell of a regular EPSG:3577 lattice (1.5 km halo, 10 m pixels):
  1. Each season's polygons (all of them, classified or not) are rasterised. A pixel is an edge
     in that season when it differs from a 4-neighbour, dilated by one pixel so that boundaries
     wobbling by a pixel between seasons still line up. Per pixel this gives E (seasons as an
     edge), I (seasons in a polygon interior) and P (seasons inside any polygon).
  2. A pixel separates paddocks when E >= --sep-min-years and E >= --sep-min-frac * (E + I):
     an edge seen in at least two seasons and in at least a quarter of the seasons that saw it.
     A one-season split or a fence that only shows in one season does not separate.
  3. Seeds are the connected non-separating pixels with I >= 2. A watershed on E grows them
     through every pixel that was inside a polygon in at least two seasons, so each paddock
     extends to the line of most persistent edges.
  4. For every paddock and season the crop is read from that season's polygons covering it:
     Canola, Cereal or Legume when one class covers at least half of the paddock, NoCrop when a
     polygon below the presence gate does (no_crop_signal: fallow, pasture or a failed crop),
     Unclassified for other abstained polygons, Mixed when no class reaches half, None when less
     than half the paddock was segmented. The status says whether the paddock was one polygon
     that season, split between polygons (>= 2 polygons each >= 20 %) or merged into a polygon
     at least 1.5 times its size.

Only paddocks whose pixel centroid lies in the cell core are kept, so cells do not duplicate.

    python3 paddock_layer.py cells --out cells.csv
    python3 paddock_layer.py run --cells cells.csv --out-dir DIR --chunk 0 --nchunks 1 --workers 4 [--limit 3]
    python3 paddock_layer.py merge --in-dir DIR --out national_paddocks_2017_2025.gpkg
"""
import argparse
import glob
import multiprocessing as mp
import os
import time
import traceback

import numpy as np
import pandas as pd

MAPS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_{y}_crops_final.gpkg"
AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
YEARS = list(range(2017, 2026))
CELL = 10_000.0
HALO = 1_500.0
RES = 10.0
CLASS_NAMES = ["None", "Canola", "Cereal", "Legume", "NoCrop", "Unclassified"]
ARGS = None


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------------------- cells
def cmd_cells(args):
    import pyproj
    a = pd.read_csv(AOIS)
    t = pyproj.Transformer.from_crs(4326, 3577, always_xy=True)
    x, y = t.transform(a.lon.values, a.lat.values)
    h = a.half_m.values
    cells = set()
    for xi, yi, hi in zip(x, y, h):
        for cx in range(int(np.floor((xi - hi) / CELL)), int(np.floor((xi + hi) / CELL)) + 1):
            for cy in range(int(np.floor((yi - hi) / CELL)), int(np.floor((yi + hi) / CELL)) + 1):
                cells.add((cx, cy))
    c = pd.DataFrame(sorted(cells), columns=["cx", "cy"])
    # spatial order (row-major in blocks) so neighbouring cells share file pages
    c["blk"] = (c.cy // 10) * 100000 + (c.cx // 10)
    c = c.sort_values(["blk", "cy", "cx"]).drop(columns="blk").reset_index(drop=True)
    c.to_csv(args.out, index=False)
    log(f"{len(c):,} cells of {CELL / 1000:g} km -> {args.out}")


# ---------------------------------------------------------------------------- per cell
def class_code(pred, ab):
    ab = ab.fillna("")
    code = np.full(len(pred), 5, np.int8)                    # Unclassified
    cls = ab.isin(["", "no_crop_shape"]).to_numpy()
    code[cls & (pred == "Canola").to_numpy()] = 1
    code[cls & (pred == "Cereal").to_numpy()] = 2
    code[cls & (pred == "Legume").to_numpy()] = 3
    code[(ab == "no_crop_signal").to_numpy()] = 4
    return code


def edges(L):
    e = np.zeros(L.shape, bool)
    d = L[:, 1:] != L[:, :-1]
    e[:, 1:] |= d; e[:, :-1] |= d
    d = L[1:, :] != L[:-1, :]
    e[1:, :] |= d; e[:-1, :] |= d
    return e


def process_cell(cx, cy):
    import pyogrio
    import rasterio.features
    import shapely
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    from skimage.segmentation import watershed

    a = ARGS
    x0, y0 = cx * CELL - HALO, cy * CELL - HALO
    x1, y1 = (cx + 1) * CELL + HALO, (cy + 1) * CELL + HALO
    n = int(round((x1 - x0) / RES))
    tr = from_origin(x0, y1, RES, RES)
    E = np.zeros((n, n), np.uint8)
    I = np.zeros((n, n), np.uint8)
    P = np.zeros((n, n), np.uint8)
    labs, attrs = [], []
    cross = ndi.generate_binary_structure(2, 1)
    for y in YEARS:
        g = pyogrio.read_dataframe(MAPS.format(y=y), layer="crops", bbox=(x0, y0, x1, y1),
                                   columns=["area_ha", "pred", "abstain_reason"])
        L = np.zeros((n, n), np.int32)
        if len(g):
            geom = g.geometry.to_numpy()
            ok = ~shapely.is_empty(geom)
            ids = np.arange(1, len(g) + 1)
            L = rasterio.features.rasterize(zip(geom[ok], ids[ok]), out_shape=(n, n), transform=tr,
                                            fill=0, dtype="int32")
            code = np.concatenate([[0], class_code(g["pred"], g["abstain_reason"])])
            area = np.concatenate([[0.0], g["area_ha"].to_numpy(float)])
        else:
            code, area = np.zeros(1, np.int8), np.zeros(1)
        e = ndi.binary_dilation(edges(L) & ((L > 0) | ndi.binary_dilation(L > 0, cross)), cross)
        inside = L > 0
        E += e
        I += inside & ~e
        P += inside
        labs.append(L)
        attrs.append((code, area))
    if P.max() == 0:
        return None

    Ei, Ii = E.astype(np.int16), I.astype(np.int16)
    sep = (Ei >= a.sep_min_years) & (Ei >= a.sep_min_frac * (Ei + Ii))
    seed_mask = (Ii >= 2) & ~sep
    seeds, ns = ndi.label(seed_mask, structure=cross)
    if ns == 0:
        return None
    sz = np.bincount(seeds.ravel(), minlength=ns + 1)
    small = sz < a.min_seed_px
    small[0] = False
    seeds[small[seeds]] = 0
    grow = P >= 2
    lab = watershed(Ei, markers=seeds, mask=grow, connectivity=1)

    # keep labels whose pixel centroid is in the core
    nl = lab.max()
    if nl == 0:
        return None
    flat = lab.ravel()
    cnt = np.bincount(flat, minlength=nl + 1)
    rr, cc = np.indices(lab.shape)
    mr = np.bincount(flat, weights=rr.ravel(), minlength=nl + 1) / np.maximum(cnt, 1)
    mc = np.bincount(flat, weights=cc.ravel(), minlength=nl + 1) / np.maximum(cnt, 1)
    h = int(round(HALO / RES)); core = n - 2 * h
    keep = (cnt >= a.min_px) & (mr >= h) & (mr < h + core) & (mc >= h) & (mc < h + core)
    keep[0] = False
    kid = np.nonzero(keep)[0]
    if len(kid) == 0:
        return None
    remap = np.zeros(nl + 1, np.int64); remap[kid] = np.arange(1, len(kid) + 1)
    K = len(kid)
    klab = remap[lab]
    kflat = klab.ravel()
    area_px = np.bincount(kflat, minlength=K + 1)[1:]

    out = dict(area_ha=area_px * RES * RES / 1e4)
    out["edge_years_mean"] = (np.bincount(kflat, weights=Ei.ravel(), minlength=K + 1)[1:] / area_px).round(2)
    pres_years = np.zeros(K, np.int16)
    ncls = np.zeros(K, np.int16)
    nsplit = np.zeros(K, np.int16)
    nmerge = np.zeros(K, np.int16)
    crops_seen = np.zeros((K, 4), bool)
    m = kflat > 0
    kk = kflat[m] - 1
    for yi, y in enumerate(YEARS):
        L = labs[yi].ravel()[m]
        code, parea = attrs[yi]
        # class shares
        cls = code[L]
        sh = np.zeros((K, 6))
        np.add.at(sh, (kk, cls), 1.0)
        sh /= area_px[:, None]
        cover = 1.0 - sh[:, 0]
        # polygons per paddock: shares of the two biggest pieces
        key = kk.astype(np.int64) * (L.max() + 1) + L
        uk, uc = np.unique(key[L > 0], return_counts=True)
        pk, pl = uk // (L.max() + 1), uk % (L.max() + 1)
        frac = uc / area_px[pk]
        order = np.lexsort((-frac, pk))
        pk, pl, frac = pk[order], pl[order], frac[order]
        first = np.ones(len(pk), bool)
        first[1:] = pk[1:] != pk[:-1]
        top_l = np.zeros(K, np.int64); top_f = np.zeros(K)
        top_l[pk[first]] = pl[first]; top_f[pk[first]] = frac[first]
        n20 = np.bincount(pk[frac >= 0.2], minlength=K)
        # crop label
        best = sh[:, 1:].argmax(axis=1) + 1
        bshare = sh[np.arange(K), best]
        crop = np.where(cover < 0.5, 0, np.where(bshare >= 0.5, best, -1))
        names = np.array(CLASS_NAMES + ["Mixed"], dtype=object)
        out[f"crop_{y}"] = names[np.where(crop == -1, 6, crop)]
        out[f"share_{y}"] = np.round(np.where(crop > 0, bshare, np.nan), 2)
        merged = (crop != 0) & (parea[top_l] > a.merge_ratio * out["area_ha"])
        split = (crop != 0) & (n20 >= 2)
        st = np.where(crop == 0, "absent", np.where(merged, "merged", np.where(split, "split", "single")))
        out[f"status_{y}"] = st.astype(object)
        pres_years += (crop != 0)
        isc = np.isin(crop, [1, 2, 3])
        ncls += isc
        nsplit += split
        nmerge += merged
        for j in (1, 2, 3):
            crops_seen[:, j] |= crop == j
    out["n_seasons_present"] = pres_years
    out["n_seasons_classified"] = ncls
    out["n_crop_groups"] = crops_seen.sum(axis=1).astype(np.int16)
    out["n_seasons_split"] = nsplit
    out["n_seasons_merged"] = nmerge

    shapes = rasterio.features.shapes(klab.astype(np.int32), mask=klab > 0, transform=tr, connectivity=4)
    geoms = {}
    for gj, v in shapes:
        v = int(v)
        p = shapely.geometry.shape(gj)
        geoms[v] = p if v not in geoms else geoms[v].union(p)
    geom = np.array([geoms[i] for i in range(1, K + 1)], dtype=object)
    if a.simplify > 0:
        geom = shapely.simplify(geom, a.simplify, preserve_topology=True)
    df = pd.DataFrame(out)
    df.insert(0, "cell", f"{cx}_{cy}")
    df["geometry"] = shapely.to_wkb(geom)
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
    out = f"{args.out_dir}/paddocks_{args.chunk:03d}.parquet"
    done = f"{args.out_dir}/status_{args.chunk:03d}.csv"
    if os.path.exists(out) and not args.force:
        log(f"{out} exists, skipping (use --force)")
        return
    rows = list(zip(c.cx, c.cy))
    batches = [rows[i:i + 10] for i in range(0, len(rows), 10)]
    log(f"chunk {args.chunk}: {len(rows):,} cells, {args.workers} workers")
    parts, fails, t0 = [], [], time.time()
    with mp.get_context("fork").Pool(args.workers, maxtasksperchild=20) as pool:
        for k, (r, f) in enumerate(pool.imap_unordered(worker, batches), 1):
            parts += r; fails += f
            if k % 20 == 0 or k == len(batches):
                log(f"  {k}/{len(batches)} batches, {sum(len(p) for p in parts):,} paddocks, "
                    f"{len(fails)} failed cells, {time.time() - t0:.0f}s")
    pd.DataFrame(fails, columns=["cx", "cy", "error"]).to_csv(done, index=False)
    if not parts:
        log("no paddocks")
        return
    df = pd.concat(parts, ignore_index=True)
    import geopandas as gpd
    import shapely
    gdf = gpd.GeoDataFrame(df.drop(columns="geometry"), geometry=shapely.from_wkb(df.geometry.values),
                           crs="EPSG:3577")
    gdf.to_parquet(out + ".part")
    os.replace(out + ".part", out)
    log(f"wrote {len(gdf):,} paddocks -> {out}; {len(fails)} failed cells (see {done})")
    if len(fails) > 0.01 * len(rows):
        raise SystemExit(f"{len(fails)} of {len(rows)} cells failed")


def cmd_merge(args):
    import geopandas as gpd
    import pyogrio
    fs = sorted(glob.glob(f"{args.in_dir}/paddocks_*.parquet"))
    st = sorted(glob.glob(f"{args.in_dir}/status_*.csv"))
    fails = pd.concat([pd.read_csv(s) for s in st], ignore_index=True)
    if args.retried:
        # cells that failed in a first pass and were rerun into a later chunk file
        r = pd.read_csv(args.retried)
        last = pd.read_csv(st[-1])
        rk = set(zip(r.cx, r.cy)) - set(zip(last.cx, last.cy))
        fails = fails[[k not in rk for k in zip(fails.cx, fails.cy)]].drop_duplicates(["cx", "cy"])
    log(f"{len(fs)} chunk files, {len(fails)} failed cells")
    g = pd.concat([gpd.read_parquet(f) for f in fs], ignore_index=True)
    g = gpd.GeoDataFrame(g, geometry="geometry", crs="EPSG:3577")
    g.insert(0, "paddock_id", np.arange(1, len(g) + 1))
    tmp = args.out + ".part"
    if os.path.exists(tmp):
        os.remove(tmp)
    pyogrio.write_dataframe(g, tmp, layer="paddocks", driver="GPKG")
    os.replace(tmp, args.out)
    log(f"wrote {len(g):,} paddocks, {g.area_ha.sum() / 1e6:.2f} M ha -> {args.out}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("cells"); a.add_argument("--out", required=True); a.set_defaults(f=cmd_cells)
    b = sub.add_parser("run")
    b.add_argument("--cells", required=True); b.add_argument("--out-dir", required=True)
    b.add_argument("--chunk", type=int, default=0); b.add_argument("--nchunks", type=int, default=1)
    b.add_argument("--workers", type=int, default=4); b.add_argument("--limit", type=int)
    b.add_argument("--force", action="store_true")
    b.add_argument("--sep-min-years", type=int, default=2)
    b.add_argument("--sep-min-frac", type=float, default=0.25)
    b.add_argument("--min-seed-px", type=int, default=50)
    b.add_argument("--min-px", type=int, default=100, help="smallest paddock kept (100 px = 1 ha)")
    b.add_argument("--merge-ratio", type=float, default=1.5)
    b.add_argument("--simplify", type=float, default=5.0)
    b.set_defaults(f=cmd_run)
    c = sub.add_parser("merge"); c.add_argument("--in-dir", required=True); c.add_argument("--out", required=True)
    c.add_argument("--retried", help="CSV of cells rerun into the last chunk file")
    c.set_defaults(f=cmd_merge)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
