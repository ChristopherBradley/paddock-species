#!/usr/bin/env python3
"""Nine seasons of one 9 km tile (nlum9_r314_c396, Riverina NSW), 2017-2025.

A 3 x 3 grid in the style of Fig. 1(b): every polygon of the tile from each season's final
national map, coloured by predicted class, with polygons that abstained in grey. The window
is the tile's own 9 km cell (grid pitch 9 km), centred on the tile centre from aois.csv, which
is identical in every season's AOI list. Polygons and classes differ between seasons because
each season is segmented and classified independently.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import geopandas as gpd

from _style import CLASS_COLORS, NOT_CLASSIFIED, save

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
SEASONS = list(range(2017, 2026))
GRID_RC = "r314_c396"
PITCH_HALF = 4500  # half the 9 km grid pitch, so the window is one tile's own cell

# tile centre: the same in every season's aois.csv, so take it from the 2024 list
aoi = pd.read_csv(f"{D}/national2024_9km/aois.csv")
row = aoi[aoi["stub"] == f"nlum9_2024_{GRID_RC}"].iloc[0]
c = gpd.GeoSeries(gpd.points_from_xy([row["lon"]], [row["lat"]]), crs="EPSG:4326").to_crs("EPSG:3577").iloc[0]
cx, cy = round(c.x), round(c.y)
bbox = (cx - PITCH_HALF, cy - PITCH_HALF, cx + PITCH_HALF, cy + PITCH_HALF)

fig, axes = plt.subplots(3, 3, figsize=(7.2, 7.5))
fig.subplots_adjust(left=0.01, right=0.99, top=0.96, bottom=0.07, hspace=0.12, wspace=0.03)

summary = {}
for ax, season in zip(axes.flat, SEASONS):
    final = f"{D}/national{season}_9km/national_{season}_crops_final.gpkg"
    sub = gpd.read_file(final, bbox=bbox, engine="pyogrio", columns=["pred", "abstain_reason"])
    sub = sub.clip(bbox)
    sub["cls"] = sub["pred"].where(sub["pred"].notna(), "none")
    for cls, color in [*CLASS_COLORS.items(), ("none", NOT_CLASSIFIED)]:
        part = sub[sub["cls"] == cls]
        if len(part):
            part.plot(ax=ax, color=color, edgecolor="white", linewidth=0.12)
    ax.set_xlim(bbox[0], bbox[2])
    ax.set_ylim(bbox[1], bbox[3])
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_color("#666666")
        s.set_linewidth(0.6)
    ax.set_title(str(season), fontsize=9, pad=3)
    summary[season] = (len(sub), sub["cls"].value_counts().to_dict())

# scale bar under the bottom-left panel, legend centred under the grid
ax_bl = axes[2, 0]
sb_x0, sb_y = bbox[0], bbox[1] - 650
ax_bl.plot([sb_x0, sb_x0 + 2000], [sb_y, sb_y], color="black", linewidth=2, clip_on=False)
ax_bl.text(sb_x0 + 1000, sb_y - 200, "2 km", ha="center", va="top", fontsize=7.5, clip_on=False)

handles = [mpatches.Patch(color=col, label=k) for k, col in CLASS_COLORS.items()]
handles.append(mpatches.Patch(color=NOT_CLASSIFIED, label="Not classified"))
fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.0), ncol=4, fontsize=7.5,
           frameon=False, handlelength=1.4, columnspacing=1.6)

save(fig, "multiyear_tile_grid")
print(f"-> multiyear_tile_grid: tile {GRID_RC}, lon {row['lon']:.3f} lat {row['lat']:.3f}")
for season, (n, counts) in summary.items():
    print(f"   {season}: {n} polygons {counts}")
