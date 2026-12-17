#!/usr/bin/env python
"""Figures for output/DIGITISED_OUTLINES_PILOT.md.

    figures.py design  --dir DIR --out PNG     sample design map (frame, 300 main points, pilot)
    figures.py sheet   --dir DIR --ratings CSV --out PNG   contact sheet of pilot overlays + ratings
    figures.py scores  --scores CSV --out PNG  pilot IoU per product and outcome shares
    figures.py ci      --scores CSV --out PNG  expected 95 % interval half-width against n
    figures.py examples --dir DIR --scores CSV --pids A,B,C --out PNG  reference against each product
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

NLUM = "/g/data/xe2/cb8590/Outlines/NLUM_v7_250_ALUMV8_2020_21/NLUM_v7_250_ALUMV8_2020_21_alb.tif"
STE = "/g/data/xe2/cb8590/Outlines/STE_2021_AUST_GDA2020.shp"
PROD_LABEL = {"annual_all": "Annual segments", "annual_classified": "Annual crop map",
              "field_layer": "Multi-year field layer", "ftw": "Fields of the World"}
PROD_COL = {"annual_all": "#4C78A8", "annual_classified": "#72B7B2",
            "field_layer": "#F58518", "ftw": "#D63AC8"}
OUT_COL = {"matched": "#54A24B", "shifted": "#EECA3B", "split": "#4C78A8", "merged": "#E45756",
           "missed": "#9D9D9D"}
RATE_COL = {"good": "#54A24B", "fixable": "#B8860B", "bad": "#E45756", "out_of_domain": "#9D9D9D"}


def plt_setup():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    return plt


def design(a):
    import geopandas as gpd
    import rasterio
    plt = plt_setup()
    with rasterio.open(NLUM) as s:
        f = 8
        v = s.read(1, out_shape=(s.height // f, s.width // f))
        b = s.bounds
    crop = ((v >= 330) & (v <= 339)) | ((v >= 430) & (v <= 439))
    ste = gpd.read_file(STE).to_crs("EPSG:3577")
    ste = ste[ste.geometry.notna()]
    ste["geometry"] = ste.geometry.simplify(2000)
    p = pd.read_csv(os.path.join(a.dir, "sample", "sample_points.csv"))
    meta = json.load(open(os.path.join(a.dir, "sample", "sample_design.json")))
    fig, ax = plt.subplots(figsize=(9, 7.2))
    ax.imshow(np.where(crop, 1, np.nan), extent=(b.left, b.right, b.bottom, b.top),
              cmap="Greens", vmin=0, vmax=1.6, interpolation="nearest")
    ste.boundary.plot(ax=ax, color="0.55", lw=0.5)
    m = p[p.main & ~p.pilot]
    ax.scatter(m.x, m.y, s=7, c="#4C78A8", lw=0, label=f"main sample ({int(p.main.sum())})")
    pi = p[p.pilot]
    ax.scatter(pi.x, pi.y, s=34, facecolor="none", edgecolor="#E45756", lw=1.3,
               label=f"pilot ({len(pi)}, first in each list)")
    for st, (dx, dy) in {"WA": (-1.65e6, -3.25e6), "SA": (0.15e6, -3.75e6),
                         "QLD": (1.45e6, -2.75e6), "NSW": (1.75e6, -3.35e6),
                         "VIC": (1.05e6, -4.05e6), "TAS": (1.25e6, -4.6e6)}.items():
        ax.text(dx, dy, f"{st}  n={meta['allocation'][st]}", fontsize=9, color="0.2")
    ax.set_xlim(-1.9e6, 2.2e6); ax.set_ylim(-4.85e6, -1.9e6)
    ax.set_xticks([]); ax.set_yticks([]); ax.set_aspect("equal")
    for s in ax.spines.values():
        s.set_visible(False)
    ax.legend(loc="upper left", frameon=False)
    ax.set_title("Sample frame: NLUM 2020-21 cropping inside the 9 km map lattice (green)",
                 fontsize=10, loc="left")
    fig.tight_layout(); fig.savefig(a.out, dpi=150)


def sheet(a):
    from PIL import Image
    plt = plt_setup()
    rt = pd.read_csv(a.ratings)
    n = len(rt)
    cols = 6
    rows = int(np.ceil(n / cols))
    fig, axs = plt.subplots(rows, cols, figsize=(cols * 2.3, rows * 2.55))
    for ax in axs.flat:
        ax.axis("off")
    for ax, r in zip(axs.flat, rt.itertuples()):
        im = Image.open(os.path.join(a.dir, "png", f"{r.pid}.png")).convert("RGB")
        im.thumbnail((400, 400))
        ax.imshow(im)
        ax.set_title(f"{r.pid}: {r.rating.replace('_', ' ')}", fontsize=8,
                     color=RATE_COL.get(r.rating, "k"), weight="bold")
    fig.tight_layout(pad=0.4); fig.savefig(a.out, dpi=80)


def scores(a):
    plt = plt_setup()
    df = pd.read_csv(a.scores)
    prods = [p for p in PROD_LABEL if p in df["product"].unique()]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8), gridspec_kw=dict(width_ratios=[1.2, 1]))
    rng = np.random.default_rng(0)
    for i, p in enumerate(prods):
        d = df[df["product"] == p]
        ax1.scatter(d.iou, i + rng.uniform(-0.18, 0.18, len(d)), s=18, color=PROD_COL[p],
                    alpha=0.8, lw=0)
        ax1.plot([d.iou.median()] * 2, [i - 0.3, i + 0.3], color="k", lw=2)
    ax1.axvline(0.5, color="0.6", ls=":", lw=1)
    ax1.set_yticks(range(len(prods))); ax1.set_yticklabels([PROD_LABEL[p] for p in prods])
    ax1.set_xlabel("IoU with the reference outline (black bar = median)"); ax1.set_xlim(-0.02, 1)
    ax1.invert_yaxis()
    order = ["matched", "shifted", "split", "merged", "missed"]
    left = np.zeros(len(prods))
    for o in order:
        v = np.array([(df[df["product"] == p].outcome == o).mean() * 100 for p in prods])
        ax2.barh(range(len(prods)), v, left=left, color=OUT_COL[o], label=o, height=0.6)
        left += v
    ax2.set_yticks(range(len(prods))); ax2.set_yticklabels([]); ax2.invert_yaxis()
    ax2.set_xlabel("share of reference fields (%)"); ax2.set_xlim(0, 100)
    ax2.legend(ncol=5, fontsize=8, frameon=False, loc="lower center", bbox_to_anchor=(0.45, 1.0))
    n = df.pid.nunique()
    fig.suptitle(f"30-point pilot: {n} reference outlines (rated good, or fixed by a candidate "
                 f"swap), unweighted", fontsize=10,
                 x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(a.out, dpi=150)


def ci(a):
    """Half-width of the 95 % interval against n, by resampling the pilot's own per-point values.

    IoU over all fields is two clusters (0 for missed fields, about 0.9 for matched ones), so its
    median jumps between them when the matched share is near 50 %. The figure therefore shows the
    share matched and the median IoU of matched fields, the pair the report quotes. Half-widths are
    scaled by the square root of the design effect of the state allocation (Kish, 1.12)."""
    plt = plt_setup()
    df = pd.read_csv(a.scores)
    ns = np.array([30, 60, 100, 150, 200, 250, 300, 400, 500])
    deff = np.sqrt(a.deff)
    rng = np.random.default_rng(2)
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    for p in PROD_LABEL:
        d = df[df["product"] == p]
        if d.empty:
            continue
        iou = d.iou.values
        m = d.outcome.eq("matched").values
        hw_med, hw_p = [], []
        for n in ns:
            med, pm = [], []
            for _ in range(1000):
                k = rng.integers(0, len(d), n)
                pm.append(m[k].mean())
                mk = iou[k][m[k]]
                med.append(np.median(mk) if len(mk) else np.nan)
            hw_med.append((np.nanpercentile(med, 97.5) - np.nanpercentile(med, 2.5)) / 2 * deff)
            hw_p.append((np.percentile(pm, 97.5) - np.percentile(pm, 2.5)) / 2 * 100 * deff)
        ax1.plot(ns, hw_med, "-o", ms=3, color=PROD_COL[p], label=PROD_LABEL[p])
        ax2.plot(ns, hw_p, "-o", ms=3, color=PROD_COL[p])
    for ax in (ax1, ax2):
        ax.axvline(300, color="0.6", ls=":", lw=1)
        ax.set_xlabel("reference outlines (n)")
    ax1.set_ylabel("95 % half-width, median IoU\nof matched fields")
    ax2.set_ylabel("95 % half-width, share matched (%)")
    ax1.legend(fontsize=8, frameon=False)
    fig.suptitle(f"Precision against n, resampled from the {df.pid.nunique()} pilot outlines "
                 f"(design effect {a.deff:.2f} included)", fontsize=9, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(a.out, dpi=150)


def examples(a):
    import geopandas as gpd
    import rasterio
    from shapely.geometry import box
    plt = plt_setup()
    M = "/g/data/xe2/cb8590/paddock-species-national-9km"
    df = pd.read_csv(a.scores)
    pids = a.pids.split(",")
    ref = gpd.read_file(os.path.join(a.dir, "outlines_auto.gpkg"), layer="auto").set_index("pid")
    cand = gpd.read_file(os.path.join(a.dir, "outlines_auto.gpkg"), layer="candidates")
    ftw = gpd.read_file(os.path.join(a.dir, "ftw_pilot.gpkg"))
    ftw = ftw[ftw.label == "field"].to_crs("EPSG:3577")
    ftw["fyear"] = pd.to_datetime(ftw["time"], errors="coerce").dt.year
    prods = list(PROD_LABEL)
    fig, axs = plt.subplots(len(pids), len(prods), figsize=(3.1 * len(prods), 3.25 * len(pids)))
    for i, pid in enumerate(pids):
        with rasterio.open(os.path.join(a.dir, "chips", f"{pid}.tif")) as s_:
            img = np.moveaxis(s_.read(out_shape=(3, 600, 600)), 0, -1)
            b = s_.bounds
        chip = box(*b)
        d = df[df.pid == pid].set_index("product")
        Y, fy = int(d.map_year.iloc[0]), int(d.ftw_year.iloc[0])
        R = ref.loc[pid].geometry
        if a.ratings:
            rt = pd.read_csv(a.ratings).set_index("pid")
            if pd.notna(rt.loc[pid, "use_mask"]):
                R = cand[(cand.pid == pid) & (cand.mask_idx == int(rt.loc[pid, "use_mask"]))].geometry.iloc[0]
        for j, p in enumerate(prods):
            ax = axs[i, j]
            ax.imshow(img, extent=(b.left, b.right, b.bottom, b.top))
            if p == "ftw":
                g = ftw[(ftw.fyear == fy) & ftw.intersects(chip)]
            else:
                f = {"annual_all": f"{M}/national_{Y}_crops_final.gpkg",
                     "annual_classified": f"{M}/national_{Y}_crops_final_classified.gpkg",
                     "field_layer": f"{M}/national_paddocks_2017_2025.gpkg"}[p]
                g = gpd.read_file(f, bbox=tuple(b), layer="crops" if p == "annual_classified" else None)
            g = g.geometry.intersection(chip)
            g = g[~g.is_empty]
            if len(g):
                gpd.GeoSeries(g).boundary.plot(ax=ax, color=PROD_COL[p], lw=1.4)
            gpd.GeoSeries([R]).boundary.plot(ax=ax, color="yellow", lw=1.1, ls="--")
            ax.plot([(b.left + b.right) / 2], [(b.bottom + b.top) / 2], "r+", ms=9, mew=2)
            ax.set_xlim(b.left, b.right); ax.set_ylim(b.bottom, b.top); ax.axis("off")
            yr = fy if p == "ftw" else ("2017-25" if p == "field_layer" else Y)
            ax.set_title(f"{pid} {PROD_LABEL[p]} {yr}\nIoU {d.loc[p, 'iou']:.2f}, {d.loc[p, 'outcome']}",
                         fontsize=8.5)
    fig.suptitle("Reference outline (yellow dashes) against each product (solid). "
                 "Imagery: Esri, Vantor, Earthstar Geographics", fontsize=9, x=0.01, ha="left")
    fig.tight_layout(); fig.savefig(a.out, dpi=110)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["design", "sheet", "scores", "ci", "examples"])
    ap.add_argument("--pids")
    ap.add_argument("--deff", type=float, default=1.125)
    ap.add_argument("--dir")
    ap.add_argument("--ratings")
    ap.add_argument("--scores")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    {"design": design, "sheet": sheet, "scores": scores, "ci": ci, "examples": examples}[a.cmd](a)
