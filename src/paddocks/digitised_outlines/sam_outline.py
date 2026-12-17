#!/usr/bin/env python
"""Automatic field outline at each sample point: SAM (vit_h) with one positive point prompt per chip.

For each chip (DIR/chips/<pid>.tif, 0.5 m RGB, point at the centre) SAM returns three candidate masks
(multimask output). Each candidate is cut to the connected part that holds the point, holes under
--fill-ha are filled, and it is vectorised in EPSG:3577. The candidate with the highest predicted IoU
is the proposed outline. The other two are kept so a checker can switch with one attribute
(use_mask) instead of redrawing.

Writes DIR/outlines_auto.gpkg with layers
  auto          one row per point: the proposed outline (mask_idx, sam_score, area_ha, edge_frac)
  candidates    three rows per point: every SAM candidate
  chips         chip footprints (pid, capture date, provider)
and DIR/png/<pid>.png: the chip with the proposed outline (yellow), the other candidates (cyan,
numbered) and the point (red cross). The PNGs show no product polygons, so checking stays blind to
the products being scored.

    sam_outline.py --dir DIR [--limit N] [--checkpoint .../sam_vit_h_4b8939.pth]

Device comes from torch.cuda.is_available(): gpuvolta for a batch, normal for a few chips.
"""
import argparse
import os
import time

import numpy as np
import pandas as pd

CKPT = "/g/data/xe2/John/Data/PadSeg/sam_vit_h_4b8939.pth"


def component_at(mask, r, c):
    from scipy import ndimage
    lab, _ = ndimage.label(mask)
    k = lab[r, c]
    if k == 0:
        return None
    return lab == k


def fill_small_holes(m, max_px):
    from scipy import ndimage
    holes = ndimage.binary_fill_holes(m) & ~m
    lab, n = ndimage.label(holes)
    if n == 0:
        return m
    sizes = ndimage.sum(holes, lab, index=np.arange(1, n + 1))
    small = np.isin(lab, np.nonzero(sizes <= max_px)[0] + 1)
    return m | small


def to_polygon(m, transform, simplify_m):
    from rasterio.features import shapes
    from shapely.geometry import shape
    from shapely.ops import unary_union
    geoms = [shape(g) for g, v in shapes(m.astype(np.uint8), mask=m, transform=transform) if v]
    if not geoms:
        return None
    g = unary_union(geoms).buffer(0)
    return g.simplify(simplify_m, preserve_topology=True)


def edge_fraction(m):
    """Share of the chip border that the mask touches (0 = well inside the chip)."""
    border = np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]])
    return float(border.mean())


def draw_png(img, transform, auto, cands, pid, meta, path, size=1000):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    H, W = img.shape[:2]
    step = max(1, W // size)
    small = img[::step, ::step]
    x0, y1 = transform.c, transform.f
    ext = (x0, x0 + W * transform.a, y1 + H * transform.e, y1)
    fig = plt.figure(figsize=(10, 10), dpi=size / 10)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.imshow(small, extent=ext)

    def outline(g, **kw):
        polys = getattr(g, "geoms", [g])
        for p in polys:
            xs, ys = p.exterior.xy
            ax.plot(xs, ys, **kw)
            for ring in p.interiors:
                xs, ys = ring.xy
                ax.plot(xs, ys, **{**kw, "lw": kw.get("lw", 1) * 0.6})

    for i, g in cands:
        if g is None or i == auto[0]:
            continue
        outline(g, color="cyan", lw=1.2, ls="--")
        c = g.representative_point()
        ax.text(c.x, c.y, str(i), color="cyan", fontsize=14, ha="center", va="center",
                weight="bold")
    if auto[1] is not None:
        outline(auto[1], color="yellow", lw=2.4)
    cx, cy = ext[0] + (ext[1] - ext[0]) / 2, ext[2] + (ext[3] - ext[2]) / 2
    ax.plot([cx], [cy], marker="+", color="red", ms=22, mew=3)
    # 500 m scale bar
    ax.add_patch(Rectangle((ext[0] + 60, ext[2] + 60), 500, 25, color="white"))
    ax.text(ext[0] + 60, ext[2] + 100, "500 m", color="white", fontsize=14, weight="bold")
    ax.text(ext[0] + 40, ext[3] - 40, f"{pid}   {meta}", color="white", fontsize=15, va="top",
            weight="bold", bbox=dict(facecolor="black", alpha=0.55, lw=0))
    ax.text(ext[1] - 40, ext[2] + 40, "Esri, Vantor, Earthstar Geographics", color="white",
            fontsize=10, ha="right", alpha=0.8)
    ax.set_xlim(ext[0], ext[1]); ax.set_ylim(ext[2], ext[3]); ax.axis("off")
    fig.savefig(path + ".part.png"); plt.close(fig)
    os.replace(path + ".part.png", path)


def main():
    import geopandas as gpd
    import rasterio
    import torch
    from segment_anything import SamPredictor, sam_model_registry
    from shapely.geometry import box

    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--checkpoint", default=CKPT)
    ap.add_argument("--fill-ha", type=float, default=0.5)
    ap.add_argument("--simplify-m", type=float, default=1.0)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()

    chips = pd.read_csv(os.path.join(a.dir, "chips.csv"))
    chips = chips[chips.status == "ok"].drop_duplicates("pid", keep="last")
    if a.limit:
        chips = chips.head(a.limit)
    os.makedirs(os.path.join(a.dir, "png"), exist_ok=True)
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    if dev == "cpu":
        torch.set_num_threads(int(os.environ.get("PBS_NCPUS", "1")))
    t0 = time.time()
    sam = sam_model_registry["vit_h"](checkpoint=a.checkpoint).to(dev)
    pred = SamPredictor(sam)
    print(f"model on {dev} in {time.time() - t0:.0f}s", flush=True)

    autos, cand_rows, foot = [], [], []
    for r in chips.itertuples():
        t1 = time.time()
        path = os.path.join(a.dir, "chips", f"{r.pid}.tif")
        with rasterio.open(path) as s:
            img = np.moveaxis(s.read(), 0, -1)
            tr = s.transform
            bounds = s.bounds
        H, W = img.shape[:2]
        rc, cc = H // 2, W // 2
        pred.set_image(img)
        masks, scores, _ = pred.predict(point_coords=np.array([[cc, rc]]),
                                        point_labels=np.array([1]), multimask_output=True)
        px_ha = abs(tr.a * tr.e) / 1e4
        cands = []
        for i in range(masks.shape[0]):
            m = component_at(masks[i], rc, cc)
            if m is None:
                cands.append((i, None))
                cand_rows.append(dict(pid=r.pid, mask_idx=i, sam_score=float(scores[i]),
                                      area_ha=0.0, edge_frac=np.nan, geometry=None))
                continue
            m = fill_small_holes(m, a.fill_ha / px_ha)
            g = to_polygon(m, tr, a.simplify_m)
            cands.append((i, g))
            cand_rows.append(dict(pid=r.pid, mask_idx=i, sam_score=float(scores[i]),
                                  area_ha=float(m.sum() * px_ha), edge_frac=edge_fraction(m),
                                  geometry=g))
        valid = [(float(scores[i]), i) for i, g in cands if g is not None]
        best = max(valid)[1] if valid else -1
        bg = dict(cands).get(best) if best >= 0 else None
        brow = [c for c in cand_rows if c["pid"] == r.pid and c["mask_idx"] == best]
        autos.append(dict(pid=r.pid, state=r.state, mask_idx=best,
                          sam_score=brow[0]["sam_score"] if brow else np.nan,
                          area_ha=brow[0]["area_ha"] if brow else 0.0,
                          edge_frac=brow[0]["edge_frac"] if brow else np.nan,
                          capture_date=str(r.capture_date), provider=r.provider,
                          geometry=bg))
        foot.append(dict(pid=r.pid, state=r.state, capture_date=str(r.capture_date),
                         src_res_m=r.src_res_m, provider=r.provider, geometry=box(*bounds)))
        d = str(r.capture_date)
        meta = f"{d[:4]}-{d[4:6]}-{d[6:]}  {r.provider} {r.src_res_m} m"
        draw_png(img, tr, (best, bg), cands, r.pid, meta, os.path.join(a.dir, "png",
                                                                       f"{r.pid}.png"))
        print(f"Saved: {r.pid} mask {best} score {autos[-1]['sam_score']:.3f} "
              f"area {autos[-1]['area_ha']:.1f} ha edge {autos[-1]['edge_frac']:.3f} "
              f"({time.time() - t1:.1f}s)", flush=True)

    out = os.path.join(a.dir, "outlines_auto.gpkg")
    tmp = out + ".part.gpkg"
    if os.path.exists(tmp):
        os.remove(tmp)
    gpd.GeoDataFrame(autos, geometry="geometry", crs="EPSG:3577").to_file(tmp, layer="auto")
    gpd.GeoDataFrame(cand_rows, geometry="geometry", crs="EPSG:3577").to_file(
        tmp, layer="candidates")
    gpd.GeoDataFrame(foot, geometry="geometry", crs="EPSG:3577").to_file(tmp, layer="chips")
    os.replace(tmp, out)
    print(f"wrote {out}: {len(autos)} outlines in {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
