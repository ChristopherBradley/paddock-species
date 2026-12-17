#!/usr/bin/env python3
"""Time series of one cropping area, 2017-2025, with the multi-year paddock layer (v3, Justin's Figure 1 comment).

A 4 km window in the centre of the Fig. 1 tile (nlum9_2024_r314_c396, Riverina NSW). Each panel is one
season's polygons coloured by class; black lines are the paddock-layer outlines, which are the same in every
panel. The last panel colours each paddock by how many crop groups it grew. The script refuses to draw if any
NVT trial lies within 5 km of the window, and prints only the count.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

G = "/g/data/xe2/cb8590/paddock-species-national-9km"
AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
NVT = "/scratch/xe2/cb8590/paddock-species-data/derived/nvt_trials_labeled.csv"
STUB = "nlum9_2024_r314_c396"
HALF = 2000
OUT = "/home/147/cb8590/Projects/paddock-species/output/figures/v3"
COL = {"Canola": "#e0a800", "Cereal": "#8f3b1a", "Legume": "#4472c4"}
ABST = "#d9d9d9"
YEARS = list(range(2017, 2026))
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9})

aoi = pd.read_csv(AOIS)
row = aoi[aoi["stub"] == STUB].iloc[0]
c = gpd.GeoSeries(gpd.points_from_xy([row["lon"]], [row["lat"]]), crs=4326).to_crs(3577).iloc[0]
t = pd.read_csv(NVT, usecols=["lat", "lon"]).dropna()
tp = gpd.GeoSeries(gpd.points_from_xy(t.lon, t.lat), crs=4326).to_crs(3577)
tp = tp[tp.distance(c) < 40000]
# first window, spiralling out from the tile centre in 2 km steps, with no trial within 5 km
offs = sorted([(dx, dy) for dx in range(-14000, 14001, 2000) for dy in range(-14000, 14001, 2000)],
              key=lambda o: (o[0] ** 2 + o[1] ** 2, o))
for dx, dy in offs:
    win = box(c.x + dx - HALF, c.y + dy - HALF, c.x + dx + HALF, c.y + dy + HALF)
    if not (tp.distance(win) < 5000).any():
        break
else:
    raise SystemExit("no trial-free window near this tile")
print(f"window offset from the Fig. 1 tile centre: {dx / 1000:+.0f} km, {dy / 1000:+.0f} km; no NVT trial within 5 km")

bbox = win.bounds
pad = gpd.read_file(f"{G}/national_paddocks_2017_2025.gpkg", bbox=bbox, engine="pyogrio")
pad = pad[pad.n_seasons_classified >= 2].clip(win)
fig, axes = plt.subplots(2, 5, figsize=(8.6, 4.3))
for ax, y in zip(axes.ravel(), YEARS):
    g = gpd.read_file(f"{G}/national_{y}_crops_final.gpkg", bbox=bbox, engine="pyogrio",
                      columns=["pred", "abstain_reason"]).clip(win)
    cls = g.abstain_reason.fillna("").isin(["", "no_crop_shape"]) & g.pred.isin(list(COL))
    g[~cls].plot(ax=ax, color=ABST, edgecolor="white", linewidth=0.2)
    for k, v in COL.items():
        s = g[cls & (g.pred == k)]
        if len(s):
            s.plot(ax=ax, color=v, edgecolor="white", linewidth=0.2)
    pad.boundary.plot(ax=ax, color="black", linewidth=0.45)
    ax.set_title(str(y), loc="left", pad=2)
ax = axes.ravel()[-1]
ng = pad.n_crop_groups.clip(0, 3)
seq = {0: "#f0f0f0", 1: "#c6dbef", 2: "#6baed6", 3: "#08519c"}
for k, v in seq.items():
    s = pad[ng == k]
    if len(s):
        s.plot(ax=ax, color=v, edgecolor="black", linewidth=0.45)
ax.set_title("Crop groups grown", loc="left", pad=2)
for a in axes.ravel():
    a.set_xlim(bbox[0], bbox[2]); a.set_ylim(bbox[1], bbox[3])
    a.set_xticks([]); a.set_yticks([])
    for s in a.spines.values():
        s.set_color("#999999"); s.set_linewidth(0.5)
a = axes.ravel()[0]
a.plot([bbox[0] + 200, bbox[0] + 1200], [bbox[1] + 250] * 2, color="black", lw=2)
a.text(bbox[0] + 700, bbox[1] + 350, "1 km", ha="center", va="bottom", fontsize=7)
h1 = [mpatches.Patch(color=v, label=k) for k, v in COL.items()] + [mpatches.Patch(color=ABST, label="Not classified")]
h1 += [plt.Line2D([], [], color="black", lw=0.8, label="Paddock layer outline")]
h2 = [mpatches.Patch(facecolor=seq[k], edgecolor="black", lw=0.4, label=f"{k} group{'s' if k != 1 else ''}") for k in (1, 2, 3)]
fig.legend(handles=h1 + h2, loc="lower center", ncol=8, frameon=False, fontsize=7, bbox_to_anchor=(0.5, -0.04),
           handlelength=1.2, columnspacing=1.0)
fig.tight_layout(h_pad=1.6, w_pad=0.4, rect=(0, 0.04, 1, 1))
os.makedirs(OUT, exist_ok=True)
fig.savefig(f"{OUT}/FigV3_timeseries_example.png", dpi=250, bbox_inches="tight")
print(f"{OUT}/FigV3_timeseries_example.png, {len(pad)} paddocks classified 2+ seasons in the window")
