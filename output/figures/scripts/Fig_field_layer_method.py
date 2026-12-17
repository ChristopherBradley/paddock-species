#!/usr/bin/env python3
"""Method figure for the multi-year field layer, step by step on one real 2 km window.

The window is the south-east quarter of the Fig. 8 window (Riverina NSW), chosen because its fields are
merged with a neighbour in some seasons, split in others and missing in others. The raster steps repeat
src/paddocks/paddock_layer.py (process_cell) on the window plus the same 1.5 km halo, importing its edge
and class functions, so the numbers are the production ones:
  (a) polygons of three of the nine seasons      (b) outline pixels of those seasons
  (c) E = seasons the pixel lay on a polygon outline
  (d) E + I, with I = seasons it lay inside a polygon away from its outline
  (e) boundary pixels: E >= 2 and E >= (E + I) / 4
  (f) seeds: connected non-boundary pixels with I >= 2, at least 50 pixels
  (g) the seeds expanded by a watershed on E through pixels inside a polygon in >= 2 seasons
  (h) the released field layer's label per season for the same three seasons
It prints how well the reproduced fields match the released layer in the window.
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import FancyArrowPatch
from matplotlib.path import Path
import numpy as np
import geopandas as gpd
from shapely.geometry import box

from _style import save, CLASS_COLORS
import _fieldmaps as fm
from Fig08_field_layer_example import fig8_window

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../src/paddocks"))
from paddock_layer import edges, HALO, RES  # noqa: E402

SHOW = [2018, 2021, 2024]
SEP_MIN_YEARS, SEP_MIN_FRAC, MIN_SEED_PX, MIN_PX = 2, 0.25, 50, 100   # paddock_layer.py defaults
PASTEL = ["#8dd3c7", "#bebada", "#fb8072", "#80b1d3", "#fdb462", "#b3de69", "#fccde5", "#bc80bd",
          "#ccebc5", "#ffed6f", "#d9d9d9", "#a6cee3", "#b2df8a", "#fdbf6f", "#cab2d6"]


def compute(win):
    import rasterio.features
    import shapely
    from rasterio.transform import from_origin
    from scipy import ndimage as ndi
    from skimage.segmentation import watershed
    wx0, wy0, wx1, wy1 = win.bounds
    x0, y0, x1, y1 = wx0 - HALO, wy0 - HALO, wx1 + HALO, wy1 + HALO
    n = int(round((x1 - x0) / RES))
    tr = from_origin(x0, y1, RES, RES)
    E = np.zeros((n, n), np.uint8); I = np.zeros((n, n), np.uint8); P = np.zeros((n, n), np.uint8)
    cross = ndi.generate_binary_structure(2, 1)
    per = {}
    for y in fm.YEARS:
        g = fm.read_season(y, (x0, y0, x1, y1))
        geom = g.geometry.to_numpy()
        ok = ~shapely.is_empty(geom)
        L = rasterio.features.rasterize(zip(geom[ok], np.arange(1, len(g) + 1)[ok]), out_shape=(n, n),
                                        transform=tr, fill=0, dtype="int32") if len(g) else np.zeros((n, n), np.int32)
        e = ndi.binary_dilation(edges(L) & ((L > 0) | ndi.binary_dilation(L > 0, cross)), cross)
        inside = L > 0
        E += e; I += inside & ~e; P += inside
        per[y] = dict(L=L, e=e)
    Ei, Ii = E.astype(np.int16), I.astype(np.int16)
    S = Ei + Ii
    sep = (Ei >= SEP_MIN_YEARS) & (Ei >= SEP_MIN_FRAC * S)
    seeds, ns = ndi.label((Ii >= 2) & ~sep, structure=cross)
    sz = np.bincount(seeds.ravel(), minlength=ns + 1)
    small = sz < MIN_SEED_PX; small[0] = False
    seeds[small[seeds]] = 0
    lab = watershed(Ei, markers=seeds, mask=P >= 2, connectivity=1)
    cnt = np.bincount(lab.ravel(), minlength=lab.max() + 1)
    lab[(cnt < MIN_PX)[lab]] = 0
    h = int(round(HALO / RES)); k = int(round((wx1 - wx0) / RES))
    crop = (slice(h, h + k), slice(h, h + k))
    out = dict(E=Ei[crop], S=S[crop], sep=sep[crop], seeds=seeds[crop], lab=lab[crop], P=P[crop],
               tr=from_origin(wx0, wy1, RES, RES))
    for y in SHOW:
        out[f"e{y}"] = per[y]["e"][crop]; out[f"L{y}"] = per[y]["L"][crop]
    return out


def main():
    w8 = fig8_window().bounds
    # south-east 2 km quarter of the Fig. 8 window, snapped to the 10 m grid of paddock_layer.py
    wx0 = round((w8[0] + 2000) / RES) * RES; wy0 = round(w8[1] / RES) * RES
    win = box(wx0, wy0, wx0 + 2000, wy0 + 2000)
    bbox = win.bounds
    ext = (bbox[0], bbox[2], bbox[1], bbox[3])
    r = compute(win)
    pad = gpd.read_file(fm.FIELD_GPKG, bbox=bbox, engine="pyogrio").clip(win)

    # agreement of the reproduced fields with the released layer, pixel by pixel
    import rasterio.features
    ref = rasterio.features.rasterize(zip(pad.geometry, pad.paddock_id), out_shape=r["lab"].shape,
                                      transform=r["tr"], fill=0, dtype="int64")
    m = (r["lab"] > 0) | (ref > 0)
    pairs = np.unique(np.stack([r["lab"][m], ref[m]]), axis=1, return_counts=True)
    best = {}
    for (a, b), c in zip(pairs[0].T, pairs[1]):
        if a > 0 and b > 0 and c > best.get(a, (0, 0))[1]:
            best[a] = (b, c)
    agree = sum(c for _, c in best.values()) / m.sum()
    print(f"window {[round(v) for v in bbox]}: {len(np.unique(r['lab'])) - 1} reproduced fields, {len(pad)} released "
          f"fields; {100 * agree:.0f} % of field pixels fall in the matching released field")

    # ---- layout in inches: four rows, built from the bottom up
    W = 7.2
    m1, g1, gap1 = 1.02, 0.05, 0.5          # row 1 mini panels
    p, gap2, gap3 = 1.5, 0.75, 1.4          # rows 2-3 panels
    m4, g4 = 1.25, 0.05                     # row 4 mini panels
    y4 = 0.5
    y3 = y4 + m4 + 0.75
    y2 = y3 + p + 0.75
    y1 = y2 + p + 0.62
    H = y1 + m1 + 0.42
    fig = plt.figure(figsize=(W, H))
    TF = 7.5

    def ax_at(x, y, w, h):
        a = fig.add_axes([x / W, y / H, w / W, h / H])
        a.set_xticks([]); a.set_yticks([]); a.set_aspect("equal")
        for s in a.spines.values():
            s.set_color("#999999"); s.set_linewidth(0.5)
        return a

    def gtitle(x, y, s):
        fig.text(x / W, y / H, s, ha="center", va="bottom", fontsize=TF)

    def arrow(xa, ya, xb, yb):
        fig.add_artist(FancyArrowPatch((xa / W, ya / H), (xb / W, yb / H), transform=fig.transFigure,
                                       arrowstyle="-|>", mutation_scale=9, lw=1.0, color="#444444"))

    def elbow(xa, ya, xb, yb, ymid):
        pth = Path([(xa / W, ya / H), (xa / W, ymid / H), (xb / W, ymid / H), (xb / W, yb / H)])
        fig.add_artist(FancyArrowPatch(path=pth, transform=fig.transFigure, arrowstyle="-|>", mutation_scale=9,
                                       lw=1.0, color="#444444"))

    # row 1: (a) polygons, (b) outline pixels, three seasons each
    xa = (W - (6 * m1 + 4 * g1 + gap1)) / 2
    xs_a = [xa + i * (m1 + g1) for i in range(3)]
    xs_b = [xs_a[2] + m1 + gap1 + i * (m1 + g1) for i in range(3)]
    for x, y in zip(xs_a, SHOW):
        a = ax_at(x, y1, m1, m1)
        g = fm.read_season(y, bbox).clip(win)
        fm.draw_season(a, g)
        fm.frame(a, bbox)
        a.set_title(str(y), fontsize=7, pad=1.5)
    for x, y in zip(xs_b, SHOW):
        a = ax_at(x, y1, m1, m1)
        img = np.where(r[f"e{y}"], 2, np.where(r[f"L{y}"] > 0, 1, 0))
        a.imshow(img, extent=ext, cmap=ListedColormap(["white", "#dcdcdc", "black"]), vmin=0, vmax=2,
                 interpolation="nearest")
        a.set_title(str(y), fontsize=7, pad=1.5)
    gtitle(xs_a[1] + m1 / 2, y1 + m1 + 0.16, "(a) Polygons, 3 of 9 seasons")
    gtitle(xs_b[1] + m1 / 2, y1 + m1 + 0.16, "(b) Outline pixels (black)")
    arrow(xs_a[2] + m1 + 0.06, y1 + m1 / 2, xs_b[0] - 0.06, y1 + m1 / 2)
    fm.scalebar(fig.axes[0], bbox, km=0.5, y_off=150, fs=6)

    # row 2: (c) E, (d) E + I, (e) boundary pixels
    x2 = [(W - (3 * p + 2 * gap2)) / 2 + i * (p + gap2) for i in range(3)]
    cE = plt.get_cmap("magma_r", 10); cS = plt.get_cmap("Blues", 10)
    nrm = BoundaryNorm(np.arange(-0.5, 10), 10)
    a = ax_at(x2[0], y2, p, p)
    imE = a.imshow(r["E"], extent=ext, cmap=cE, norm=nrm, interpolation="nearest")
    a.set_title("(c) E: seasons on an outline", fontsize=TF, pad=3)
    a = ax_at(x2[1], y2, p, p)
    imS = a.imshow(r["S"], extent=ext, cmap=cS, norm=nrm, interpolation="nearest")    # S = E + I
    a.set_title("(d) E + I: seasons on or inside a polygon", fontsize=TF, pad=3)
    for x, im in ((x2[0], imE), (x2[1], imS)):
        cax = fig.add_axes([(x + 0.1) / W, (y2 - 0.17) / H, (p - 0.2) / W, 0.07 / H])
        cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[0, 3, 6, 9])
        cb.ax.tick_params(labelsize=6, length=2, pad=1); cb.outline.set_linewidth(0.4)
    a = ax_at(x2[2], y2, p, p)
    img = np.where(r["sep"], 2, np.where(r["S"] > 0, 1, 0))
    a.imshow(img, extent=ext, cmap=ListedColormap(["white", "#e4e4e4", "#b2182b"]), vmin=0, vmax=2,
             interpolation="nearest")
    a.set_title("(e) Boundary: E ≥ 2 and E ≥ (E + I)/4", fontsize=TF, pad=3)
    yc = y2 + p / 2
    fig.text((x2[0] + p + gap2 / 2) / W, yc / H, "+", ha="center", va="center", fontsize=13, color="#444444")
    arrow(x2[1] + p + 0.08, yc, x2[2] - 0.08, yc)
    elbow(xs_b[1] + m1 / 2, y1 - 0.04, x2[0] + p / 2, y2 + p + 0.22, y1 - 0.2)
    elbow(xs_b[1] + m1 / 2, y1 - 0.04, x2[1] + p / 2, y2 + p + 0.22, y1 - 0.2)

    # row 3: (f) seeds, (g) watershed expansion
    x3 = [(W - (2 * p + gap3)) / 2 + i * (p + gap3) for i in range(2)]
    ids = np.unique(r["lab"][r["lab"] > 0])
    col = {v: PASTEL[i % len(PASTEL)] for i, v in enumerate(ids)}
    cmap_lab = ListedColormap(["white", "#e4e4e4"] + [col[v] for v in ids])
    lut = np.zeros(max(r["lab"].max(), r["seeds"].max()) + 1, int)
    for i, v in enumerate(ids):
        lut[v] = i + 2
    a = ax_at(x3[0], y3, p, p)
    seed_img = np.where(r["seeds"] > 0, lut[r["seeds"]], np.where(r["sep"], 1, 0))
    seed_img[(r["seeds"] > 0) & (seed_img == 0)] = 1      # seeds of fields dropped as < 1 ha
    a.imshow(seed_img, extent=ext, cmap=cmap_lab, vmin=0, vmax=len(ids) + 1, interpolation="nearest")
    a.set_title("(f) Seeds (≥ 50 px, inside a polygon in ≥ 2 seasons)", fontsize=TF, pad=3)
    a = ax_at(x3[1], y3, p, p)
    lab_img = np.where(r["lab"] > 0, lut[r["lab"]], 0)
    a.imshow(lab_img, extent=ext, cmap=cmap_lab, vmin=0, vmax=len(ids) + 1, interpolation="nearest")
    import rasterio.features, shapely
    shp = [shapely.geometry.shape(gj) for gj, v in rasterio.features.shapes(r["lab"].astype(np.int32),
                                                                            mask=r["lab"] > 0, transform=r["tr"])]
    gpd.GeoSeries(shp).boundary.plot(ax=a, color="black", linewidth=0.5)
    fm.frame(a, bbox)
    a.set_title("(g) Seeds expanded by a watershed on E", fontsize=TF, pad=3)
    arrow(x3[0] + p + 0.08, y3 + p / 2, x3[1] - 0.08, y3 + p / 2)
    elbow(x2[2] + p / 2, y2 - 0.04, x3[0] + p / 2, y3 + p + 0.22, y2 - 0.38)

    # row 4: (h) labels per field and season
    x4 = (W - (3 * m4 + 2 * g4)) / 2
    xg = [x4 + i * (m4 + g4) for i in range(3)]
    for x, y in zip(xg, SHOW):
        a = ax_at(x, y4, m4, m4)
        lab_y = pad[f"crop_{y}"].replace({"Unclassified": "Abstained", "Mixed": "Abstained"})
        sub = pad.assign(cat=lab_y)
        fm.draw_season(a, sub[sub.cat != "None"], edge="black", lw=0.5)
        if (sub.cat == "None").any():
            sub[sub.cat == "None"].boundary.plot(ax=a, color="black", linewidth=0.5)
        fm.frame(a, bbox)
        a.set_title(str(y), fontsize=7, pad=1.5)
    gtitle(xg[1] + m4 / 2, y4 + m4 + 0.16, "(h) Label per field and season")
    elbow(x3[1] + p / 2, y3 - 0.04, xg[1] + m4 / 2, y4 + m4 + 0.38, y3 - 0.18)

    h = fm.state_handles() + [plt.Line2D([], [], color="black", lw=0.8, label="Field outline")]
    fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, 0.0),
               handlelength=1.4, columnspacing=1.0)
    save(fig, "Fig_field_layer_method")
    print("Fig_field_layer_method.png")


if __name__ == "__main__":
    main()
