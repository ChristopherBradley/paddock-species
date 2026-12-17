#!/usr/bin/env python3
"""Fig 3 -- The final 2024 national map on a 3 km majority-class grid.

Centroids of all 1,010,627 polygons of national_2024_crops_final.gpkg were extracted once to
national2024_9km/compare/national_2024_centroids.csv (pred, abstain_reason, cx, cy). Each 3 km
cell takes the most common class among its classified polygons, except that canola and legume
take the cell once they reach MINORITY_SHARE of its classified polygons: they are minorities almost
everywhere, so a strict majority hides them at this scale. A cell whose polygons all abstained is
grey. Counting abstained polygons in the majority would grey out most of the belt, since the many
small `area_below_min` polygons outnumber fields by count.
"""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import geopandas as gpd

from _style import CLASS_COLORS, NOT_CLASSIFIED, CRS_ALBERS, SA2_SHP, save

CENTROIDS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/compare/national_2024_centroids.csv"
CELL_M = 3000
EXPECTED_ROWS = 1_010_627
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--minority-share", type=float, default=0.25, help="share at which canola/legume take a cell")
ap.add_argument("--suffix", default="", help="appended to the output name, for variants")
args = ap.parse_args()
MINORITY_SHARE = args.minority_share
NAME = f"Fig03_national_map{args.suffix}"

df = pd.read_csv(CENTROIDS)
assert len(df) == EXPECTED_ROWS, f"{len(df)} centroids, expected the final map's {EXPECTED_ROWS}"
classes = list(CLASS_COLORS)

states = gpd.read_file(SA2_SHP).to_crs(CRS_ALBERS)
states = states[states.geometry.notna() & (states["STE_NAME21"] != "Other Territories")]
states = states.dissolve("STE_NAME21").geometry.simplify(1000)
xmin, ymin, xmax, ymax = states.total_bounds
nx, ny = int(np.ceil((xmax - xmin) / CELL_M)), int(np.ceil((ymax - ymin) / CELL_M))

ix = ((df["cx"].to_numpy() - xmin) // CELL_M).astype(int)
iy = ((df["cy"].to_numpy() - ymin) // CELL_M).astype(int)
inside = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
flat = iy[inside] * nx + ix[inside]
pred = df["pred"].to_numpy()[inside]

counts = np.stack([np.bincount(flat[pred == c], minlength=nx * ny) for c in classes])
any_poly = np.bincount(flat, minlength=nx * ny) > 0
total = counts.sum(axis=0)
grid = counts.argmax(axis=0).astype(np.float32)
for cls in ("Legume", "Canola"):  # canola takes precedence where both reach the share
    k = classes.index(cls)
    grid[(total > 0) & (counts[k] >= MINORITY_SHARE * total)] = k
grid[total == 0] = len(classes)  # polygons present, none classified
grid[~any_poly] = np.nan

fig, ax = plt.subplots(figsize=(7.2, 6.4))
cmap = matplotlib.colors.ListedColormap([*CLASS_COLORS.values(), NOT_CLASSIFIED])
ax.imshow(grid.reshape(ny, nx), origin="lower", extent=(xmin, xmin + nx * CELL_M, ymin, ymin + ny * CELL_M),
          cmap=cmap, vmin=-0.5, vmax=len(classes) + 0.5, interpolation="none", zorder=1)
states.boundary.plot(ax=ax, color="black", linewidth=0.4, zorder=2)
ax.set_xlim(xmin - 50_000, xmax + 50_000)
ax.set_ylim(ymin - 50_000, ymax + 50_000)
ax.set_axis_off()

x0, x1 = ax.get_xlim()
y0, y1 = ax.get_ylim()
sb_x0, sb_y = x0 + 0.36 * (x1 - x0), y0 + 0.12 * (y1 - y0)
ax.plot([sb_x0, sb_x0 + 500_000], [sb_y, sb_y], color="black", linewidth=2)
ax.text(sb_x0 + 250_000, sb_y + 0.015 * (y1 - y0), "500 km", ha="center", va="bottom", fontsize=7.5)

handles = [mpatches.Patch(color=c, label=k) for k, c in CLASS_COLORS.items()]
handles.append(mpatches.Patch(color=NOT_CLASSIFIED, label="No classified field"))
ax.legend(handles=handles, loc="lower left", frameon=False, bbox_to_anchor=(0.0, 0.05))

save(fig, NAME)
cells = {k: int((grid == i).sum()) for i, k in enumerate([*classes, "none"])}
print(f"-> {NAME} (share {MINORITY_SHARE}): {len(df):,} polygons, {int((~np.isnan(grid)).sum()):,} cells {cells}, "
      f"{int((~inside).sum())} centroids outside the state extent")
