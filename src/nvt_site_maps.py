#!/usr/bin/env python3
"""
Map figures that explain NVT site continuity.

A "site" is a named NVT SiteDescription. For each number of years a site was
used (8/8 down to 2/8) the figures show an example site whose years are all
covered by one trial block within 5 km, and one whose years are spread
further apart (labelled with a rounded-up extent). Inverleigh, the only site
with a block within 1 km used in all 8 years, gets its own panel. Each panel
states how many named sites follow that pattern. Points are coloured by year
and the crop(s) sown each year in the mapped block are listed inside the map.

Three layouts are written:
    continuity_wide_SENSITIVE.png  Inverleigh (large, left) + columns 8/8..2/8,
                                   rows "within 5 km" / "spread"
    continuity_wide5_SENSITIVE.png the same with columns 8/8..5/8 only
    continuity_3x3_SENSITIVE.png   row 1: 8/8 (1 km, 5 km, spread);
                                   row 2: within 5 km for 7/8, 6/8, 5/8;
                                   row 3: spread for 7/8, 6/8, 5/8

Pattern definition, per named site on its own trials: complete-linkage
clusters at a 1 km cut, then a 5 km cut. The site follows the 1 km pattern
if one 1 km cluster holds at least one trial from every year the site was
used; else the 5 km pattern likewise; else "spread". The example shown for
each pattern is the site with the fewest trials outside that block, then the
most trials. Outliers (a SiteDescription attached to a trial tens of km from
the others, e.g. an Inverleigh/Streatham label swap) are listed in README.md.

All outputs carry site names and coordinates and are NDA-sensitive:
    output/figures/nvt_continuity_SENSITIVE/   (gitignored via *SENSITIVE*)

Run with the species env (needs contextily and network access for Esri tiles):
    python src/nvt_site_maps.py
"""
import os
import sys

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import contextily as cx
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nvt_site_continuity import load, xy_metres, abbrev_map, crop_seq, longest_run  # noqa: E402

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTDIR = os.path.join(REPO, "output", "figures", "nvt_continuity_SENSITIVE")
TILE_CACHE = os.environ.get("NVT_TILE_CACHE", "/scratch/xe2/cb8590/tmp/nvt_tile_cache")
CUTS = [("1 km", 1000.0), ("5 km", 5000.0)]
PATTERNS = ["1 km", "5 km", "spread"]
YEARS = list(range(2017, 2025))
YEAR_COLORS = {2017: "#e41a1c", 2018: "#ff7f00", 2019: "#ffe135", 2020: "#4daf4a",
               2021: "#00d5ff", 2022: "#377eb8", 2023: "#984ea3", 2024: "#f781bf"}
STATE_LABEL = {"VIC": "Vic", "QLD": "Qld", "TAS": "Tas"}
R_MERC = 6378137.0
LEGEND_FS = 7.2


def to_merc(lon, lat):
    x = R_MERC * np.radians(lon)
    y = R_MERC * np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))
    return x, y


def classify(sub):
    """(pattern, mask of trials in the covering block) for one named site."""
    years = set(sub["Year"])
    n = len(sub)
    if n == 1:
        return "1 km", np.ones(1, bool)
    xy = xy_metres(sub["lat"].values, sub["lon"].values)
    dmax = pdist(xy).max()
    for name, cut in CUTS:
        if dmax <= cut:
            return name, np.ones(n, bool)
        lab = fcluster(linkage(xy, "complete"), t=cut, criterion="distance")
        best = None
        for c in np.unique(lab):
            m = lab == c
            if set(sub["Year"].values[m]) == years and (best is None or m.sum() > best.sum()):
                best = m
        if best is not None:
            return name, best
    return "spread", np.ones(n, bool)


def spread_coincident(x, y, r):
    """Push trials that share one recorded coordinate onto a small ring."""
    px, py = x.copy(), y.copy()
    for idx in pd.DataFrame({"x": x, "y": y}).groupby(["x", "y"]).indices.values():
        if len(idx) > 1:
            ang = np.linspace(0, 2 * np.pi, len(idx), endpoint=False)
            px[idx] = x[idx] + r * np.cos(ang)
            py[idx] = y[idx] + r * np.sin(ang)
    return px, py


def nice_km(ext_m):
    """Smallest round number of km that covers an extent (for 'within X km')."""
    for v in (10, 20, 50, 100, 200, 500):
        if ext_m / 1000 <= v:
            return v
    return int(np.ceil(ext_m / 1000 / 100) * 100)


def scalebar(ax, half, k, right=False):
    ground_w = 2 * half / k
    L = max(v for v in (100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000)
            if v <= ground_w * 0.3)
    y0 = ax.get_ylim()[0] + 0.05 * 2 * half
    x0 = ax.get_xlim()[1] - 0.05 * 2 * half - L * k if right else \
        ax.get_xlim()[0] + 0.05 * 2 * half
    ax.plot([x0, x0 + L * k], [y0, y0], color="white", lw=3, zorder=6,
            solid_capstyle="butt")
    ax.text(x0 + L * k / 2, y0 + 0.015 * 2 * half,
            f"{L / 1000:g} km" if L >= 1000 else f"{L} m",
            color="white", ha="center", va="bottom", fontsize=7.5, zorder=6)


def draw_points(ax, sub, mask, ms):
    """Basemap + trial points; returns (point coords in axes fraction, half, k)."""
    x, y = to_merc(sub["lon"].values, sub["lat"].values)
    xs, ys = x[mask], y[mask]
    cxm, cym = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    lat0 = sub["lat"].values[mask].mean()
    k = 1 / np.cos(np.radians(lat0))              # Mercator metres per ground metre
    ext = max(xs.max() - xs.min(), ys.max() - ys.min())
    half = max(ext * 0.65, 700 * k)               # at least ~1.4 km of ground across
    ax.set_xlim(cxm - half, cxm + half)
    ax.set_ylim(cym - half, cym + half)
    zoom = int(np.clip(np.floor(np.log2(2 * np.pi * R_MERC * 4 / (2 * half))), 8, 17))
    cx.add_basemap(ax, source=cx.providers.Esri.WorldImagery, crs="EPSG:3857",
                   zoom=zoom, attribution=False)
    px, py = spread_coincident(x, y, r=0.018 * 2 * half)
    yrs = sub["Year"].values
    for yr in YEARS:
        m = (yrs == yr) & mask
        if m.any():
            ax.scatter(px[m], py[m], s=ms, c=YEAR_COLORS[yr], edgecolors="white",
                       linewidths=0.7, zorder=4)
    ax.set_xticks([])
    ax.set_yticks([])
    fx = (px[mask] - (cxm - half)) / (2 * half)
    fy = (py[mask] - (cym - half)) / (2 * half)
    return fx, fy, half, k


def crop_box(ax, fig, seq, fx, fy, fs=LEGEND_FS):
    """Crop-per-year legend inside the map, in the corner with the fewest points."""
    lines = [f"{yr} {s}" for yr, s in zip(YEARS, seq)]
    bb = ax.get_position()
    fw, fh = fig.get_size_inches()
    pw, ph = bb.width * fw, bb.height * fh
    lh = fs * 1.3 / 72 / ph
    cw = fs * 0.62 / 72 / pw
    w = cw * max(len(l) for l in lines) + 0.075
    h = lh * len(lines) + 0.02
    corners = {"tl": (0.015, 0.985), "tr": (0.985 - w, 0.985),
               "bl": (0.015, 0.015 + h), "br": (0.985 - w, 0.015 + h)}
    best, nbest = "tl", None
    for c, (x0, y1) in corners.items():
        n = int(((fx >= x0) & (fx <= x0 + w) & (fy <= y1) & (fy >= y1 - h)).sum())
        if nbest is None or n < nbest:
            best, nbest = c, n
    x0, y1 = corners[best]
    ax.add_patch(Rectangle((x0, y1 - h), w, h, transform=ax.transAxes, facecolor="white",
                           alpha=0.85, edgecolor="none", zorder=5))
    for i, (yr, l) in enumerate(zip(YEARS, lines)):
        yy = y1 - 0.01 - (i + 0.5) * lh
        ax.scatter([x0 + 0.028], [yy], s=18, c=YEAR_COLORS[yr], edgecolors="k",
                   linewidths=0.4, transform=ax.transAxes, zorder=6, clip_on=False)
        ax.text(x0 + 0.05, yy, l, transform=ax.transAxes, va="center",
                fontsize=fs, family="monospace", zorder=6)
    return best


class Panels:
    """Chooses and draws the example panel for (years used, pattern)."""

    def __init__(self, t, sites, masks, counts, ab):
        self.t, self.sites, self.masks, self.counts, self.ab = t, sites, masks, counts, ab
        self.used = []

    def draw(self, fig, ax, N, pat, ms=34, title_fs=9, legend_fs=LEGEND_FS, wrap=False):
        grp = self.sites[self.sites["nyears"] == N]
        c = int(self.counts.loc[N, pat]) if N in self.counts.index else 0
        howmany = "There is 1 site like this." if c == 1 else f"There are {c} sites like this."
        cand = grp[grp["pattern"] == pat].sort_values(["outliers", "n", "run"],
                                                      ascending=[True, False, False])
        if cand.empty:
            ax.set_xticks([]); ax.set_yticks([]); ax.set_facecolor("0.94")
            within = f"all trials within {pat}" if pat != "spread" else \
                "trials spread more than 5 km apart"
            ax.set_title(f"{N}/8 years, {within}\n{howmany}", fontsize=title_fs)
            self.used.append((N, pat, None))
            return
        r = cand.iloc[0]
        sub = self.t[self.t["site"] == r["site"]].reset_index(drop=True)
        m = self.masks[r["site"]]
        within = pat if pat != "spread" else f"{nice_km(r['block_ext_m'])} km"
        st = STATE_LABEL.get(r["state"], r["state"])
        sep = "\n" if wrap else ", "
        ax.set_title(f"{r['site']} ({st}): {N}/8 years{sep}all trials within {within}\n"
                     f"{howmany}", fontsize=title_fs)
        fx, fy, half, k = draw_points(ax, sub, m, ms)
        corner = crop_box(ax, fig, crop_seq(sub[m], YEARS, self.ab), fx, fy, legend_fs)
        scalebar(ax, half, k, right=(corner == "bl"))
        self.used.append((N, pat, r))


def figure_wide(P, ab, min_years=2, suffix="wide"):
    """Inverleigh large on the left; columns 8/8..min_years/8; rows within-5km / spread."""
    levels = list(range(8, min_years - 1, -1))
    ncol = 2 + len(levels)
    fig = plt.figure(figsize=(3.3 * ncol + 0.3, 8.4))
    gs = fig.add_gridspec(2, ncol, hspace=0.28, wspace=0.04,
                          left=0.005, right=0.995, top=0.865, bottom=0.01)
    ax = fig.add_subplot(gs[0:2, 0:2])
    P.draw(fig, ax, 8, "1 km", ms=60, title_fs=10.5, legend_fs=8.5)
    for j, N in enumerate(levels):
        P.draw(fig, fig.add_subplot(gs[0, 2 + j]), N, "5 km", wrap=True)
        P.draw(fig, fig.add_subplot(gs[1, 2 + j]), N, "spread", wrap=True)
    fig.suptitle("Example trial sites", fontsize=16, y=0.985)
    fig.text(0.5, 0.945, ", ".join(f"{v}={k}" for k, v in ab.items()), ha="center",
             va="center", fontsize=9)
    out = os.path.join(OUTDIR, f"continuity_{suffix}_SENSITIVE.png")
    fig.savefig(out, dpi=110)
    plt.close(fig)
    print("wrote", out)


def figure_3x3(P, ab):
    """Row 1: 8/8 (1 km, 5 km, spread); row 2: within 5 km for 7/8, 6/8, 5/8;
    row 3: spread for 7/8, 6/8, 5/8."""
    fig = plt.figure(figsize=(12.5, 13.6))
    gs = fig.add_gridspec(3, 3, hspace=0.16, wspace=0.03,
                          left=0.01, right=0.99, top=0.925, bottom=0.01)
    for j, pat in enumerate(PATTERNS):
        P.draw(fig, fig.add_subplot(gs[0, j]), 8, pat)
    for j, N in enumerate((7, 6, 5)):
        P.draw(fig, fig.add_subplot(gs[1, j]), N, "5 km")
        P.draw(fig, fig.add_subplot(gs[2, j]), N, "spread")
    fig.suptitle("Example trial sites", fontsize=16, y=0.985)
    fig.text(0.5, 0.962, ", ".join(f"{v}={k}" for k, v in ab.items()), ha="center",
             va="center", fontsize=9)
    out = os.path.join(OUTDIR, "continuity_3x3_SENSITIVE.png")
    fig.savefig(out, dpi=110)
    plt.close(fig)
    print("wrote", out)


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    os.makedirs(TILE_CACHE, exist_ok=True)
    cx.set_cache_dir(TILE_CACHE)
    t = load()
    ab = abbrev_map(t["crop"].unique())

    rows, masks = [], {}
    for s, sub in t.groupby("site"):
        pat, m = classify(sub)
        masks[s] = m
        xy = xy_metres(sub["lat"].values, sub["lon"].values)
        rows.append(dict(
            site=s, state="/".join(sorted(sub["state"].astype(str).unique())),
            nyears=sub["Year"].nunique(),
            years=" ".join(str(y) for y in sorted(sub["Year"].unique())),
            run=longest_run(sub["Year"])[0], n=len(sub),
            ext_m=pdist(xy).max() if len(sub) > 1 else 0.0,
            block_ext_m=pdist(xy[m]).max() if m.sum() > 1 else 0.0,
            outliers=int((~m).sum()), pattern=pat,
            lat=sub["lat"].values[m].mean(), lon=sub["lon"].values[m].mean()))
    sites = pd.DataFrame(rows).sort_values(["nyears", "pattern", "n"],
                                           ascending=[False, True, False])
    sites.to_csv(os.path.join(OUTDIR, "site_patterns.csv"), index=False)
    counts = sites.groupby(["nyears", "pattern"]).size().unstack(fill_value=0)
    counts = counts.reindex(columns=PATTERNS, fill_value=0).sort_index(ascending=False)
    counts["sites"] = counts.sum(axis=1)
    print(counts.to_string())

    P = Panels(t, sites, masks, counts, ab)
    figure_wide(P, ab)
    figure_wide(P, ab, min_years=5, suffix="wide5")
    figure_3x3(P, ab)

    readme = ["# NVT site continuity maps (SENSITIVE)\n",
              "`continuity_wide_SENSITIVE.png`: Inverleigh (the only 1 km block used all 8 "
              "years) large on the left, then columns 8/8..2/8 years with rows 'all trials "
              "within 5 km' / 'spread'. `continuity_wide5_SENSITIVE.png`: the same with "
              "columns 8/8..5/8 only. `continuity_3x3_SENSITIVE.png`: a 3x3 grid down to 5/8 "
              "years. Counts of named sites per pattern:\n",
              "| years used | " + " | ".join(counts.columns) + " |",
              "|---|" + "---|" * len(counts.columns)]
    for n, r in counts.iterrows():
        readme.append(f"| {n} | " + " | ".join(str(int(v)) for v in r) + " |")
    readme.append("\n## Example sites drawn\n")
    seen = set()
    for N, pat, r in P.used:
        if (N, pat) in seen:
            continue
        seen.add((N, pat))
        if r is None:
            readme.append(f"- {N}/8, {pat}: none")
        else:
            readme.append(f"- {N}/8, {pat}: {r['site']} ({r['state']}), {r['n']} trials, "
                          f"block extent {r['block_ext_m'] / 1000:.1f} km, "
                          f"{r['outliers']} trial(s) of this site outside the block")
    one = sites[sites["nyears"] == 1].sort_values(["years", "state", "site"])
    readme.append(f"\n## Sites used in only 1 of the 8 years: {len(one)}\n")
    readme.append("| site | state | year | trials |")
    readme.append("|---|---|---|---|")
    for _, r in one.iterrows():
        readme.append(f"| {r['site']} | {r['state']} | {r['years']} | {r['n']} |")
    readme.append("\n## Inverleigh per-year Sentinel-2 panels\n")
    readme.append("`inverleigh_s2_by_year_SENSITIVE.png` (from `src/nvt_inverleigh_s2.py`, "
                  "DEA S2 ARD, clearest spring scene per year) shows the one block within "
                  "1 km used in all 8 years. It is a permanent small-plot research block: a "
                  "grid of ~100 m plots is visible every year, including 2025 (no 2025 "
                  "trials in the dataset). 2017-2020 points sit on one shared coordinate per "
                  "year (recording convention); from 2021 each trial has its own point within "
                  "the grid. Scene dates are listed in `inverleigh_s2_scenes.txt`.\n")
    with open(os.path.join(OUTDIR, "README.md"), "w") as f:
        f.write("\n".join(readme))


if __name__ == "__main__":
    main()
