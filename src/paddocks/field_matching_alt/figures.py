#!/usr/bin/env python3
"""
Figures for the field-matching review.

  gallery/<wid>_methods.png   six panels over the Sentinel-2 backdrop (Aug-Oct 2024 median): the
                              2024 SAM polygons, then each method's fields (centroid in the window)
  gallery/<wid>_seasons.png   the nine seasons of SAM polygons, filled by crop class
  gallery/<wid>_stability.png each method's fields filled by the seasons that drew that outline
  summary_metrics.png         eight scores per method, one dot per window, grey lines join a window

    python figures.py [--only w01]
"""
import argparse
import os

import numpy as np
import pandas as pd

OUT = "/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods"
YEARS = list(range(2017, 2026))
METHODS = ["consensus", "field_layer", "track", "coassoc", "nms"]
LABEL = {"consensus": "Consensus (existing)", "field_layer": "Field layer (existing)",
         "track": "Track (new)", "coassoc": "Co-association (new)", "nms": "Cross-season NMS (new)"}
SHORT = {"consensus": "Consensus", "field_layer": "Field layer", "track": "Track",
         "coassoc": "Co-assoc.", "nms": "NMS"}
CROP = {"Canola": "#f2c134", "Cereal": "#8f3b1a", "Legume": "#4472c4"}
OTHER = "#bbbbbb"
EDGE = "#ffd400"


def backdrop(wid):
    import rasterio
    f = f"{OUT}/backdrop/{wid}_s2_2024.tif"
    if not os.path.exists(f):
        return None, None
    with rasterio.open(f) as r:
        a = r.read([1, 2, 3]).astype(float)
        b = r.bounds
    # one stretch for all three bands keeps the colours natural
    v = a[a > 0]
    lo, hi = (np.percentile(v, [1, 99]) if len(v) else (0, 1))
    out = np.clip((np.moveaxis(a, 0, -1) - lo) / max(hi - lo, 1), 0, 1)
    return out ** 0.8, (b.left, b.right, b.bottom, b.top)


def draw_bg(ax, img, ext, box):
    if img is not None:
        ax.imshow(img, extent=ext, interpolation="nearest")
    else:
        ax.set_facecolor("#e6e6e6")
    ax.set_xlim(box[0], box[2]); ax.set_ylim(box[1], box[3])
    ax.set_xticks([]); ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#888888"); s.set_linewidth(0.6)


def scalebar(ax, box):
    x0, y0 = box[0] + 150, box[1] + 150
    ax.plot([x0, x0 + 1000], [y0, y0], color="white", lw=2.5, solid_capstyle="butt")
    ax.text(x0 + 500, y0 + 90, "1 km", color="white", ha="center", va="bottom", fontsize=7)


def window_figs(wr, fields, sam):
    import matplotlib.pyplot as plt
    import geopandas as gpd
    wid, box = wr.wid, wr.geometry.bounds
    img, ext = backdrop(wid)
    met = pd.read_csv(f"{OUT}/parts/{wid}_metrics.csv").set_index("method")
    os.makedirs(f"{OUT}/gallery", exist_ok=True)

    fig, axs = plt.subplots(2, 3, figsize=(13.5, 9.6))
    ax = axs[0, 0]
    draw_bg(ax, img, ext, box)
    s24 = sam[(sam.season == 2024)]
    if len(s24):
        s24.boundary.plot(ax=ax, color="#00e5ff", lw=0.7)
    ax.set_title(f"{wr.window}: Sentinel-2 Aug-Oct 2024, SAM 2024 ({len(s24)} polygons)", fontsize=9)
    scalebar(ax, box)
    for ax, m in zip(axs.ravel()[1:], METHODS):
        draw_bg(ax, img, ext, box)
        f = fields[fields.method == m]
        if len(f):
            f.boundary.plot(ax=ax, color=EDGE, lw=0.9)
        r = met.loc[m]
        ttl = (f"{LABEL[m]}\n{int(r.n_fields)} fields, median {r.median_area_ha:.0f} ha, "
               f"{r.cover_pct:.0f} % covered, outline IoU {r.outline_iou:.2f}") if r.n_fields else \
              f"{LABEL[m]}\nno fields"
        ax.set_title(ttl, fontsize=9)
    fig.suptitle(f"{wr.window} ({wid}), 4 km window: fields from each method (yellow) over the "
                 f"Sentinel-2 median", fontsize=10.5, y=0.995)
    fig.tight_layout(h_pad=2.2)
    fig.savefig(f"{OUT}/gallery/{wid}_methods.png", dpi=110)
    plt.close(fig)

    # fields filled by the number of seasons whose SAM outline matches them (IoU >= 0.5)
    import matplotlib as mpl
    cmap = mpl.colormaps["Blues"]
    norm = mpl.colors.BoundaryNorm(np.arange(-0.5, 10, 1), cmap.N)
    grey = None if img is None else np.repeat(img.mean(-1, keepdims=True), 3, -1) * 0.8 + 0.1
    fig, axs = plt.subplots(1, 5, figsize=(17, 4.3))
    for ax, m in zip(axs, METHODS):
        draw_bg(ax, grey, ext, box)
        f = fields[fields.method == m]
        if len(f):
            f.plot(ax=ax, column="n_matched", cmap=cmap, norm=norm, edgecolor="#333333", linewidth=0.4)
        ax.set_title(f"{LABEL[m]}\nmean {f.n_matched.mean():.1f} of 9 seasons" if len(f) else LABEL[m],
                     fontsize=9)
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    cb = fig.colorbar(sm, ax=axs, fraction=0.012, pad=0.01, ticks=range(0, 10))
    cb.set_label("seasons with a SAM polygon at IoU >= 0.5", fontsize=8)
    fig.suptitle(f"{wr.window} ({wid}): how many of the nine seasons drew each field's outline", fontsize=10.5)
    fig.savefig(f"{OUT}/gallery/{wid}_stability.png", dpi=100, bbox_inches="tight")
    plt.close(fig)

    fig, axs = plt.subplots(3, 3, figsize=(11.5, 12))
    for ax, y in zip(axs.ravel(), YEARS):
        draw_bg(ax, img, ext, box)
        s = sam[sam.season == y]
        if len(s):
            ab = s.abstain_reason.fillna("")
            cls = s.pred.where(ab.isin(["", "no_crop_shape"]) & s.pred.isin(list(CROP)), None)
            col = [CROP.get(c, OTHER) for c in cls]
            s.plot(ax=ax, color=col, alpha=0.55, edgecolor="white", linewidth=0.5)
        ax.set_title(f"{y}: {len(s)} polygons", fontsize=9)
    from matplotlib.patches import Patch
    h = [Patch(color=c, label=k) for k, c in CROP.items()] + [Patch(color=OTHER, label="not classified")]
    fig.legend(handles=h, loc="lower center", ncol=4, frameon=False, fontsize=9)
    fig.suptitle(f"{wr.window} ({wid}): the nine seasons of SAM polygons that every method starts from",
                 fontsize=10.5, y=0.995)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(f"{OUT}/gallery/{wid}_seasons.png", dpi=100)
    plt.close(fig)
    del gpd


def stable_cover(win):
    """% of each window covered by fields whose outline SAM drew in >= 5 seasons (IoU >= 0.5)."""
    import geopandas as gpd
    import shapely
    rows = []
    for _, wr in win.iterrows():
        f = gpd.read_parquet(f"{OUT}/parts/{wr.wid}.parquet")
        box = wr.geometry
        for m in METHODS:
            g = f[(f.method == m) & (f.n_matched >= 5)]
            a = shapely.union_all(shapely.intersection(g.geometry.values, box)).area if len(g) else 0.0
            rows.append(dict(wid=wr.wid, method=m, stable_cover_pct=100.0 * a / box.area))
    return pd.DataFrame(rows)


def summary(win):
    import matplotlib.pyplot as plt
    met = pd.read_csv(f"{OUT}/metrics.csv")
    if "stable_cover_pct" not in met:
        met = met.merge(stable_cover(win), on=["wid", "method"])
        met.to_csv(f"{OUT}/metrics.csv", index=False)
    panels = [("n_fields", "Fields per window"), ("median_area_ha", "Median field area (ha)"),
              ("cover_pct", "Window covered by fields (%)"),
              ("stable_cover_pct", "Window covered by fields found\nin >= 5 seasons (%)"),
              ("outline_iou", "Outline agreement (median IoU\nwith the best SAM polygon)"),
              ("seasons_matched", "Seasons the outline is found\n(IoU >= 0.5, of 9)"),
              ("split_pct", "Field-seasons split across\n2+ SAM polygons (%)"),
              ("merged_pct", "Field-seasons inside a SAM\npolygon >= 1.5x larger (%)"),
              ("mixed_pct", "Field-seasons with two crop\nclasses >= 20 % each (%)")]
    fig, axs = plt.subplots(3, 3, figsize=(11.5, 10.5))
    x = np.arange(len(METHODS))
    for ax, (col, ttl) in zip(axs.ravel(), panels):
        p = met.pivot(index="wid", columns="method", values=col)[METHODS]
        for _, row in p.iterrows():
            ax.plot(x, row.values, color="#cccccc", lw=0.6, zorder=1)
        rng = np.random.default_rng(0)
        for i, m in enumerate(METHODS):
            v = p[m].values
            ax.scatter(i + rng.uniform(-0.08, 0.08, len(v)), v, s=12, color="#8a8a8a", zorder=2,
                       linewidths=0)
            med = np.nanmedian(v)
            ax.plot([i - 0.28, i + 0.28], [med, med], color="#257de0", lw=2.2, zorder=3,
                    solid_capstyle="round")
            ax.text(i + 0.31, med, f"{med:.2f}" if med < 10 else f"{med:.0f}", va="center",
                    fontsize=7, color="#191919")
        ax.axvspan(1.5, 4.5, color="#f3f3f3", zorder=0)
        ax.set_xticks(x)
        ax.set_xticklabels([SHORT[m] for m in METHODS], rotation=35, ha="right", fontsize=8)
        ax.set_title(ttl, fontsize=9)
        ax.set_xlim(-0.5, 4.75)
        ax.grid(axis="y", color="#eeeeee", lw=0.6)
        ax.set_axisbelow(True)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
    fig.suptitle(f"Five ways to build one field layer from nine seasons, {met.wid.nunique()} windows of 4 km\n"
                 f"(dots = windows, grey lines join a window, blue = median, shaded = new methods)", fontsize=10.5)
    fig.tight_layout()
    fig.savefig(f"{OUT}/summary_metrics.png", dpi=130)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--no-summary", action="store_true")
    args = ap.parse_args()
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    win = gpd.read_file(f"{OUT}/windows.geojson")
    for _, wr in win.iterrows():
        if args.only and wr.wid not in args.only:
            continue
        if not os.path.exists(f"{OUT}/parts/{wr.wid}.parquet"):
            continue
        fields = gpd.read_parquet(f"{OUT}/parts/{wr.wid}.parquet")
        sam = gpd.read_parquet(f"{OUT}/parts/{wr.wid}_sam.parquet")
        window_figs(wr, fields, sam)
        print(f"{wr.wid} figures", flush=True)
    if not args.no_summary and os.path.exists(f"{OUT}/metrics.csv"):
        summary(win)
        print("summary_metrics.png", flush=True)


if __name__ == "__main__":
    main()
