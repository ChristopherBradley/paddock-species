#!/usr/bin/env python3
"""
An image check that does not use the SAM polygons: do the outlines sit on edges visible in the
Sentinel-2 Aug-Oct 2024 median, and is each field uniform inside?

NDVI from the median (backdrop.py), lightly smoothed (Gaussian sigma 1 px), Sobel gradient.
  edge_contrast  per field, mean gradient on its outline cells (the field's own outer ring of
                 10 m cells) over the window's median gradient. Higher = the outline follows a
                 visible edge. A boundary drawn through a uniform crop scores near 1.
  ndvi_sd        per field, SD of NDVI over its interior (outline cells removed). Lower = one
                 uniform surface in 2024. Two crops under one outline raise it.
One season of imagery only, so a fence between two fields that grew the same crop in 2024 has no
contrast. Read it as a tie-breaker, not a reference.

    python imagecheck.py      (after run.py merge; ~1 min on the login node)
Writes OUT/image_metrics.csv and OUT/image_check.png.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import OUT, METHODS, SHORT  # noqa: E402


def main():
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import rasterio
    import rasterio.features
    from scipy import ndimage as ndi
    win = gpd.read_file(f"{OUT}/windows.geojson")
    rows = []
    for _, wr in win.iterrows():
        f = f"{OUT}/backdrop/{wr.wid}_s2_2024.tif"
        if not os.path.exists(f) or not os.path.exists(f"{OUT}/parts/{wr.wid}.parquet"):
            continue
        with rasterio.open(f) as r:
            red, nir = r.read(1).astype(float), r.read(4).astype(float)
            tr, shape = r.transform, (r.height, r.width)
        ok = (red > 0) & (nir > 0)
        ndvi = np.where(ok, (nir - red) / np.maximum(nir + red, 1), np.nan)
        fill = np.where(ok, ndvi, np.nanmedian(ndvi))
        sm = ndi.gaussian_filter(fill, 1.0)
        grad = np.hypot(ndi.sobel(sm, 0), ndi.sobel(sm, 1))
        gmed = np.median(grad[ok])
        fields = gpd.read_parquet(f"{OUT}/parts/{wr.wid}.parquet")
        cross = ndi.generate_binary_structure(2, 1)
        for m in METHODS:
            g = fields[fields.method == m]
            if not len(g):
                continue
            lab = rasterio.features.rasterize(zip(g.geometry.values, range(1, len(g) + 1)), out_shape=shape,
                                              transform=tr, fill=0, dtype="int32")
            ec, sd = [], []
            for k in range(1, len(g) + 1):
                mk = lab == k
                if mk.sum() < 30:
                    continue
                inner = ndi.binary_erosion(mk, cross)
                ring = mk & ~inner
                core = ndi.binary_erosion(inner, cross) & ok
                ec.append(grad[ring].mean() / gmed)
                if core.sum() >= 10:
                    sd.append(np.nanstd(ndvi[core]))
            rows.append(dict(wid=wr.wid, window=wr.window, method=m, edge_contrast=np.median(ec),
                             ndvi_sd=np.median(sd)))
        print(wr.wid, flush=True)
    d = pd.DataFrame(rows)
    d.to_csv(f"{OUT}/image_metrics.csv", index=False)
    fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.6))
    x = np.arange(len(METHODS))
    for ax, (col, ttl) in zip(axs, [("edge_contrast", "Outline sits on a visible edge\n(gradient on outline / window median)"),
                                    ("ndvi_sd", "Field uniform inside\n(SD of NDVI inside the field, lower = more uniform)")]):
        p = d.pivot(index="wid", columns="method", values=col)[METHODS]
        for _, row in p.iterrows():
            ax.plot(x, row.values, color="#cccccc", lw=0.6, zorder=1)
        for i, m in enumerate(METHODS):
            v = p[m].values
            ax.scatter(np.full(len(v), i), v, s=12, color="#8a8a8a", zorder=2, linewidths=0)
            med = np.nanmedian(v)
            ax.plot([i - 0.28, i + 0.28], [med, med], color="#257de0", lw=2.2, zorder=3)
            ax.text(i + 0.31, med, f"{med:.2f}" if col == "edge_contrast" else f"{med:.3f}", va="center", fontsize=7)
        ax.axvspan(1.5, 4.5, color="#f3f3f3", zorder=0)
        ax.set_xticks(x); ax.set_xticklabels([SHORT[m] for m in METHODS], rotation=35, ha="right", fontsize=8)
        ax.set_title(ttl, fontsize=9); ax.set_xlim(-0.5, 4.75)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.suptitle("Image check on the Sentinel-2 Aug-Oct 2024 median (one dot per window)", fontsize=10)
    fig.tight_layout()
    fig.savefig(f"{OUT}/image_check.png", dpi=130)
    print(d.groupby("method")[["edge_contrast", "ndvi_sd"]].median().round(3).to_string())


if __name__ == "__main__":
    main()
