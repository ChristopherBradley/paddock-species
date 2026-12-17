#!/usr/bin/env python
"""Probability sample of points for the digitised-outline accuracy check (no NVT data anywhere).

SAMPLING FRAME. The 250 m cells of the national land use map (NLUM v7, ALUM v8, 2020-21) whose
tertiary class is cropping: 3.3.x dryland cropping or 4.3.x irrigated cropping. The frame is cut to
the 9 km tile lattice the maps were run on (the 2017-2025 grids are identical), so every point has a
map prediction. NLUM is independent of all three products being scored and of the NVT trials. The
share of NLUM cropping that falls outside the lattice is reported separately (coverage, not outline
accuracy).

DESIGN. Stratified by state (ABS STE 2021). Inside a stratum, cells are drawn by simple random
sampling without replacement and the point is placed uniformly inside its cell, so every square metre
of a stratum's frame has the same inclusion density n_h / A_h. The draw is an ordered list per
stratum (1.6 x n_h long). The checker works down the list. A point that lands on something that is
not a field (trees, a house, a road, water) is recorded as out of domain and the next point in the
list is used. Taking the first n_h in-domain points of a random order is itself a simple random sample
of in-domain points, so the design weights stay known: w_h = A_h / n_h for every in-domain point of
stratum h (A_h estimated from the in-domain rate).

A point sample picks fields in proportion to their area. Unweighted point means are therefore
area-weighted ("share of cropping area whose field is outlined well"). Per-field rates use the extra
weight 1 / field area (Horvitz-Thompson for size-biased draws). Both are reported.

    sample_points.py --out DIR [--n 300] [--seed 20261214] [--alloc sqrt] [--min-per-state 15]
                     [--pilot 30]

Writes DIR/frame_summary.csv (cells per state and class, inside and outside the lattice),
DIR/sample_points.csv and DIR/sample_points.gpkg (layer points).
Runs on a login node: one pass over a 28 MB raster in 512-row strips, peak RSS about 300 MB.
"""
import argparse
import json
import math
import os

import numpy as np
import pandas as pd

NLUM = "/g/data/xe2/cb8590/Outlines/NLUM_v7_250_ALUMV8_2020_21/NLUM_v7_250_ALUMV8_2020_21_alb.tif"
STE = "/g/data/xe2/cb8590/Outlines/STE_2021_AUST_GDA2020.shp"
GRID = "/scratch/xe2/cb8590/paddock-species-data/derived/national2025_9km/aois.csv"
STATE_ABBR = {1: "NSW", 2: "VIC", 3: "QLD", 4: "SA", 5: "WA", 6: "TAS", 7: "NT", 8: "ACT", 9: "OT"}
CELL = 250.0
LATTICE_HALF = 4500.0      # the 9 km lattice square; the 350 m raster buffer is not map coverage


def is_crop(v):
    return ((v >= 330) & (v <= 339)) | ((v >= 430) & (v <= 439))


def main():
    import geopandas as gpd
    import rasterio
    from pyproj import Transformer
    from rasterio.features import rasterize
    from rasterio.windows import Window
    from shapely.geometry import box

    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--alloc", choices=["sqrt", "prop"], default="sqrt")
    ap.add_argument("--min-per-state", type=int, default=15)
    ap.add_argument("--reserve", type=float, default=1.6)
    ap.add_argument("--pilot", type=int, default=30)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    g = pd.read_csv(GRID)
    to_alb = Transformer.from_crs("EPSG:4326", "EPSG:3577", always_xy=True)
    gx, gy = to_alb.transform(g.lon.values, g.lat.values)
    tiles = [box(x - LATTICE_HALF, y - LATTICE_HALF, x + LATTICE_HALF, y + LATTICE_HALF)
             for x, y in zip(gx, gy)]
    ste = gpd.read_file(STE).to_crs("EPSG:3577")
    ste = ste[ste.geometry.notna()]
    ste["code"] = pd.to_numeric(ste.STE_CODE21, errors="coerce")
    ste = ste[ste.code.notna()]
    ste["geometry"] = ste.geometry.simplify(50)
    shapes_ste = [(geom, int(c)) for geom, c in zip(ste.geometry, ste.code)]

    rows, cols, codes, states, ingrid = [], [], [], [], []
    with rasterio.open(NLUM) as src:
        H, W = src.height, src.width
        step = 512
        for r0 in range(0, H, step):
            h = min(step, H - r0)
            win = Window(0, r0, W, h)
            v = src.read(1, window=win)
            m = is_crop(v)
            if not m.any():
                continue
            tr = src.window_transform(win)
            st = rasterize(shapes_ste, out_shape=(h, W), transform=tr, fill=0, dtype="uint8")
            tg = rasterize([(t, 1) for t in tiles], out_shape=(h, W), transform=tr, fill=0,
                           dtype="uint8")
            rr, cc = np.nonzero(m)
            rows.append((rr + r0).astype(np.int32)); cols.append(cc.astype(np.int32))
            codes.append(v[rr, cc].astype(np.int16)); states.append(st[rr, cc])
            ingrid.append(tg[rr, cc].astype(bool))
        T = src.transform
    rows = np.concatenate(rows); cols = np.concatenate(cols); codes = np.concatenate(codes)
    states = np.concatenate(states); ingrid = np.concatenate(ingrid)
    print(f"{len(rows):,} NLUM cropping cells, {ingrid.mean():.2%} inside the map lattice")

    fs = pd.DataFrame({"state": [STATE_ABBR.get(int(s), "none") for s in states],
                       "nlum": codes, "ingrid": ingrid})
    summ = fs.groupby(["state", "nlum", "ingrid"]).size().rename("cells").reset_index()
    summ["area_kha"] = summ.cells * CELL * CELL / 1e4 / 1e3
    summ.to_csv(os.path.join(a.out, "frame_summary.csv"), index=False)

    # Strata: states with frame cells inside the lattice. ACT/NT/OT are folded out if tiny.
    sel = ingrid & np.isin(states, [1, 2, 3, 4, 5, 6])
    dropped = int((ingrid & ~np.isin(states, [1, 2, 3, 4, 5, 6])).sum())
    Nh = {STATE_ABBR[s]: int((sel & (states == s)).sum()) for s in [1, 2, 3, 4, 5, 6]}
    print("frame cells per state (in lattice):", Nh, f"; NT/ACT/other cells left out: {dropped}")
    keys = list(Nh)
    size = np.array([Nh[k] for k in keys], float)
    base = np.sqrt(size) if a.alloc == "sqrt" else size
    nh = np.maximum(a.min_per_state, np.round(a.n * base / base.sum())).astype(int)
    # trim/pad the largest strata so the total is exactly n
    while nh.sum() != a.n:
        i = int(np.argmax(nh)) if nh.sum() > a.n else int(np.argmax(size / nh))
        nh[i] += -1 if nh.sum() > a.n else 1
    alloc = dict(zip(keys, nh.tolist()))
    pil = np.maximum(2, np.round(a.pilot * nh / nh.sum())).astype(int)
    while pil.sum() != a.pilot:
        i = int(np.argmax(pil))
        pil[i] += -1 if pil.sum() > a.pilot else 1
    print("allocation:", alloc, "pilot:", dict(zip(keys, pil.tolist())))

    rng = np.random.default_rng(a.seed)
    to_ll = Transformer.from_crs("EPSG:3577", "EPSG:4326", always_xy=True)
    out = []
    for k, s in zip(keys, [1, 2, 3, 4, 5, 6]):
        idx = np.nonzero(sel & (states == s))[0]
        n_list = int(math.ceil(a.reserve * alloc[k]))
        pick = rng.choice(idx, size=n_list, replace=False)
        ux, uy = rng.uniform(0, CELL, n_list), rng.uniform(0, CELL, n_list)
        x = T.c + cols[pick] * CELL + ux
        y = T.f - rows[pick] * CELL - uy
        lon, lat = to_ll.transform(x, y)
        area_ha = Nh[k] * CELL * CELL / 1e4
        for j in range(n_list):
            out.append(dict(pid=f"{k}-{j + 1:03d}", state=k, seq=j + 1, x=x[j], y=y[j],
                            lon=lon[j], lat=lat[j], nlum=int(codes[pick[j]]),
                            main=j < alloc[k], pilot=j < pil[keys.index(k)],
                            frame_ha=area_ha, n_h=alloc[k],
                            incl_per_kha=alloc[k] / area_ha * 1e3))
    pts = pd.DataFrame(out)
    pts.to_csv(os.path.join(a.out, "sample_points.csv"), index=False)
    gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.x, pts.y), crs="EPSG:3577").to_file(
        os.path.join(a.out, "sample_points.gpkg"), layer="points", driver="GPKG")
    meta = dict(seed=a.seed, n=a.n, alloc_rule=a.alloc, min_per_state=a.min_per_state,
                reserve=a.reserve, allocation=alloc, pilot=dict(zip(keys, pil.tolist())),
                frame_cells=Nh, frame="NLUM v7 ALUM v8 2020-21 classes 3.3.x and 4.3.x, cut to the "
                "9 km map lattice", nlum=NLUM, ste=STE, grid=GRID,
                share_in_lattice=float(ingrid.mean()))
    with open(os.path.join(a.out, "sample_design.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print(f"wrote {len(pts)} listed points ({int(pts.main.sum())} main, {int(pts.pilot.sum())} pilot)")


if __name__ == "__main__":
    main()
