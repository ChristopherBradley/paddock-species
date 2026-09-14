#!/usr/bin/env python3
"""Fig 1 -- Pipeline overview and one tile of the final 2024 map.

Top: pipeline schematic, in the order of the manuscript's Methods sections.
Bottom: every polygon of one 9 km tile (nlum9_2024_r314_c396, Riverina NSW) from the final
2024 national map, coloured by predicted class, with polygons that abstained in grey.

The panel is exactly one tile of the 9 km processing grid (grid pitch 9 km, each tile read
with a 350 m margin). Any window wider than 9 km necessarily contains tile edges, and a few
straight cuts along them are still visible after the tile-overlap merge. The manuscript
reports how often that happens (raster_cut_m), so this panel shows one tile's interior.
"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import pandas as pd
import geopandas as gpd

from _style import CLASS_COLORS, NOT_CLASSIFIED, OUTDIR, save

D = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km"
FINAL = f"{D}/national_2024_crops_final.gpkg"
AOIS = f"{D}/aois.csv"
STUB = "nlum9_2024_r314_c396"
PITCH_HALF = 4500  # half the 9 km grid pitch, so the window is one tile's own cell

fig = plt.figure(figsize=(7.2, 7.6))
gs = fig.add_gridspec(2, 1, height_ratios=[1.0, 4.2], hspace=0.08)

# --- (a) pipeline schematic ---
ax0 = fig.add_subplot(gs[0])
stages = ["Sentinel-2\ntime series", "SAM\nsegmentation\n(9 km tiles)", "Tile-overlap\nmerge",
          "Field-median\nfeatures\n(9 indices)", "Abstention\nrules", "Crop-group\nclassifier",
          "Cereal and\nlegume yield"]
n = len(stages)
gap = 0.035
box_w = (1 - gap * (n - 1)) / n
box_h, y0 = 0.72, 0.08
for i, label in enumerate(stages):
    x = i * (box_w + gap)
    ax0.add_patch(FancyBboxPatch((x, y0), box_w, box_h, boxstyle="round,pad=0,rounding_size=0.015",
                                 linewidth=0.9, edgecolor="#333333", facecolor="#eef2f7"))
    ax0.text(x + box_w / 2, y0 + box_h / 2, label, ha="center", va="center", fontsize=6.2)
    if i < n - 1:
        ax0.add_patch(FancyArrowPatch((x + box_w + 0.004, y0 + box_h / 2),
                                      (x + box_w + gap - 0.004, y0 + box_h / 2),
                                      arrowstyle="-|>", mutation_scale=7, color="#333333",
                                      linewidth=0.9))
ax0.set_xlim(-0.005, 1.005)
ax0.set_ylim(0, 1)
ax0.set_axis_off()
ax0.set_title("(a)", fontsize=9, loc="left", fontweight="bold")

# --- (b) one tile of the final 2024 map ---
aoi = pd.read_csv(AOIS)
row = aoi[aoi["stub"] == STUB].iloc[0]
c = gpd.GeoSeries(gpd.points_from_xy([row["lon"]], [row["lat"]]), crs="EPSG:4326").to_crs("EPSG:3577").iloc[0]
cx, cy = round(c.x), round(c.y)
bbox = (cx - PITCH_HALF, cy - PITCH_HALF, cx + PITCH_HALF, cy + PITCH_HALF)
sub = gpd.read_file(FINAL, bbox=bbox, engine="pyogrio", columns=["pred", "abstain_reason"])
sub = sub.clip(bbox)
sub["cls"] = sub["pred"].where(sub["pred"].notna(), "none")

ax1 = fig.add_subplot(gs[1])
for cls, color in [*CLASS_COLORS.items(), ("none", NOT_CLASSIFIED)]:
    part = sub[sub["cls"] == cls]
    if len(part):
        part.plot(ax=ax1, color=color, edgecolor="white", linewidth=0.2)
ax1.set_xlim(bbox[0], bbox[2])
ax1.set_ylim(bbox[1], bbox[3])
ax1.set_aspect("equal")
ax1.set_xticks([])
ax1.set_yticks([])
for s in ax1.spines.values():
    s.set_color("#666666")
    s.set_linewidth(0.6)
ax1.set_title("(b)", fontsize=9, loc="left", fontweight="bold")

# scale bar beside the map, under the legend
sb_x0, sb_y = bbox[2] + 300, bbox[3] - 2700
ax1.plot([sb_x0, sb_x0 + 2000], [sb_y, sb_y], color="black", linewidth=2, clip_on=False)
ax1.text(sb_x0 + 1000, sb_y + 150, "2 km", ha="center", va="bottom", fontsize=7.5, clip_on=False)

handles = [mpatches.Patch(color=col, label=k) for k, col in CLASS_COLORS.items()]
handles.append(mpatches.Patch(color=NOT_CLASSIFIED, label="Not classified"))
ax1.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=7.5, frameon=False)

save(fig, "Fig01_pipeline_example")
counts = sub["cls"].value_counts().to_dict()
print(f"-> Fig01_pipeline_example: tile {STUB}, {len(sub)} polygons {counts}, "
      f"lon {row['lon']:.3f} lat {row['lat']:.3f}")
