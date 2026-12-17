#!/usr/bin/env python3
"""Fig 3b -- The national map as a strict 3 km majority grid, zoomed to the cropping belt, with a
Yorke Peninsula inset drawn from the individual field polygons.

The main panel is Fig 3's grid (centroids of every polygon of national_<year>_crops_final.gpkg,
binned to 3 km cells) but each cell takes the plurality class among its classified polygons with
no minority override, so canola and legume only show where they are the most common class. The
view is cropped to the southern cropping belt. The inset reads the polygons inside the Yorke
Peninsula window straight from the GeoPackage, so it shows fields, not cells, and makes the legume
concentration there visible, which a strict majority at 3 km hides. Grey means the same thing in
both panels: a polygon (or a cell of polygons) that was not classified.

    python Fig03b_national_map_majority.py              # 2024, -> Fig03b_national_map_majority
    python Fig03b_national_map_majority.py --year 2025  # -> Fig03b_national_map_majority_2025
"""
import argparse
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
import geopandas as gpd
import pyogrio
from shapely.geometry import box

from _style import CLASS_COLORS, NOT_CLASSIFIED, CRS_ALBERS, SA2_SHP, save

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
EXPECTED_ROWS = {2024: 1_010_627, 2025: 996_839}
CELL_M = 3000
# Southern cropping belt, EPSG:3577: Shark Bay to Byron Bay, the NT/SA border to south of Tasmania.
# The bottom is 200 km further south than the land needs, to give the inset its height.
VIEW = (-1_950_000, -5_300_000, 2_150_000, -2_650_000)
# Inset window: the Yorke Peninsula from its base at Port Broughton to Cape Spencer, Gulf St Vincent
# on the east. The west edge sits 8 km inside Cape Spencer and the top at the base of the neck, which
# together leave only a 15 km sliver of the Eyre Peninsula coast in the top-left corner while keeping
# the foot whole. Kept tight so the inset is zoomed as far as the page allows and the shape is the one
# outlined on the main map. --win overrides it, e.g. 493000 -3880000 595000 -3650000 cuts 40% off the
# west and loses the foot.
INSET_WIN = (450_500, -3_880_000, 595_000, -3_675_000)
# Where the inset sits on the page, in map units: the Southern Ocean south of the Bight. The top-right
# corner is pinned so the upper connector from the window passes through the water between Thistle
# Island and Kangaroo Island; the bottom sits on the page edge. The width follows the window's aspect.
INSET_RIGHT, INSET_TOP, INSET_BOTTOM = 220_000, -3_820_000, -5_280_000

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--year", type=int, default=2024, choices=sorted(EXPECTED_ROWS))
ap.add_argument("--minority-share", type=float, default=None,
                help="optional Fig 3 override: canola/legume take a cell at this share (default: none, plurality)")
ap.add_argument("--win", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1"), default=None,
                help="inset window in EPSG:3577 metres, overriding INSET_WIN for variants")
ap.add_argument("--suffix", default="", help="appended to the output name, for variants")
args = ap.parse_args()
YEAR = args.year
NAME = "Fig03b_national_map_majority" + ("" if YEAR == 2024 else f"_{YEAR}") + args.suffix
CENTROIDS = f"{D}/national{YEAR}_9km/compare/national_{YEAR}_centroids.csv"
GPKG = f"{D}/national{YEAR}_9km/national_{YEAR}_crops_final.gpkg"
if args.win is not None:
    INSET_WIN = tuple(args.win)

df = pd.read_csv(CENTROIDS)
assert len(df) == EXPECTED_ROWS[YEAR], f"{len(df)} centroids, expected the final map's {EXPECTED_ROWS[YEAR]}"
n_gpkg = pyogrio.read_info(GPKG)["features"]
assert n_gpkg == len(df), f"{GPKG} has {n_gpkg} polygons but the centroids file has {len(df)}"
classes = list(CLASS_COLORS)

sa2 = gpd.read_file(SA2_SHP).to_crs(CRS_ALBERS)
sa2 = sa2[sa2.geometry.notna() & (sa2["STE_NAME21"] != "Other Territories")]
states_raw = sa2.dissolve("STE_NAME21").geometry
states = states_raw.simplify(1000)
xmin, ymin, xmax, ymax = states.total_bounds
nx, ny = int(np.ceil((xmax - xmin) / CELL_M)), int(np.ceil((ymax - ymin) / CELL_M))

# --- 3 km plurality grid, as Fig 3 but without the minority override -----------------------------
ix = ((df["cx"].to_numpy() - xmin) // CELL_M).astype(int)
iy = ((df["cy"].to_numpy() - ymin) // CELL_M).astype(int)
inside = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny)
flat = iy[inside] * nx + ix[inside]
pred = df["pred"].to_numpy()[inside]

counts = np.stack([np.bincount(flat[pred == c], minlength=nx * ny) for c in classes])
any_poly = np.bincount(flat, minlength=nx * ny) > 0
total = counts.sum(axis=0)
grid = counts.argmax(axis=0).astype(np.float32)
if args.minority_share is not None:
    for cls in ("Legume", "Canola"):
        k = classes.index(cls)
        grid[(total > 0) & (counts[k] >= args.minority_share * total)] = k
grid[total == 0] = len(classes)  # polygons present, none classified
grid[~any_poly] = np.nan

# --- inset polygons ------------------------------------------------------------------------------
wx0, wy0, wx1, wy1 = INSET_WIN
polys = gpd.read_file(GPKG, bbox=INSET_WIN)
polys = polys[polys.intersects(box(wx0, wy0, wx1, wy1))]
poly_colors = polys["pred"].map(CLASS_COLORS).fillna(NOT_CLASSIFIED)
coast_inset = states_raw.clip(box(wx0 - 20_000, wy0 - 20_000, wx1 + 20_000, wy1 + 20_000)).simplify(50)

# --- figure --------------------------------------------------------------------------------------
vx0, vy0, vx1, vy1 = VIEW
fig, ax = plt.subplots(figsize=(7.2, 7.2 * (vy1 - vy0) / (vx1 - vx0)))
fig.subplots_adjust(left=0, right=1, bottom=0, top=1)
cmap = matplotlib.colors.ListedColormap([*CLASS_COLORS.values(), NOT_CLASSIFIED])
ax.imshow(grid.reshape(ny, nx), origin="lower", extent=(xmin, xmin + nx * CELL_M, ymin, ymin + ny * CELL_M),
          cmap=cmap, vmin=-0.5, vmax=len(classes) + 0.5, interpolation="none", zorder=1)
states.boundary.plot(ax=ax, color="black", linewidth=0.4, zorder=2)
ax.set_xlim(vx0, vx1)
ax.set_ylim(vy0, vy1)
ax.set_aspect("equal")
ax.set_axis_off()
ax.text(0.01, 0.98, str(YEAR), transform=ax.transAxes, fontsize=11, fontweight="bold", ha="left", va="top")

# scale bar in the Tasman Sea, east of Tasmania
sb_x0, sb_y = 1_450_000, -5_050_000
ax.plot([sb_x0, sb_x0 + 500_000], [sb_y, sb_y], color="black", linewidth=2, zorder=3)
ax.text(sb_x0 + 250_000, sb_y + 30_000, "500 km", ha="center", va="bottom", fontsize=7.5)

handles = [mpatches.Patch(color=c, label=k) for k, c in CLASS_COLORS.items()]
handles.append(mpatches.Patch(color=NOT_CLASSIFIED, label="No classified field"))
leg = ax.legend(handles=handles, loc="lower left", frameon=False, bbox_to_anchor=(0.0, 0.02),
                handlelength=1.4, handletextpad=0.5, borderaxespad=0.3, labelspacing=0.35)

# inset: the window outlined on the main map, the polygons drawn in a box over the Southern Ocean
bx1, by0, by1 = INSET_RIGHT, INSET_BOTTOM, INSET_TOP
bx0 = bx1 - (by1 - by0) * (wx1 - wx0) / (wy1 - wy0)
axins = ax.inset_axes([bx0, by0, bx1 - bx0, by1 - by0], transform=ax.transData, zorder=5)
# a hairline edge in the fill colour fattens each field by ~0.1 mm, so the mosaic reads at this scale
polys.plot(ax=axins, color=poly_colors, edgecolor=poly_colors, linewidth=0.3, zorder=1)
coast_inset.boundary.plot(ax=axins, color="black", linewidth=0.5, zorder=2)
axins.set_xlim(wx0, wx1)
axins.set_ylim(wy0, wy1)
axins.set_aspect("equal")
axins.set_xticks([])
axins.set_yticks([])
axins.set_facecolor("white")
for s in axins.spines.values():
    s.set_linewidth(0.8)
isb_x0, isb_y = 500_000, -3_871_000  # Gulf St Vincent, south-east of the peninsula's foot
axins.plot([isb_x0, isb_x0 + 50_000], [isb_y, isb_y], color="black", linewidth=1.5, zorder=3)
axins.text(isb_x0 + 25_000, isb_y + 4_000, "50 km", ha="center", va="bottom", fontsize=6.5,
           bbox=dict(facecolor="white", edgecolor="none", pad=0.5))

ax.add_patch(mpatches.Rectangle((wx0, wy0), wx1 - wx0, wy1 - wy0, fill=False, edgecolor="black",
                                linewidth=0.8, zorder=4))
for (rx, ry), (ixp, iyp) in (((wx0, wy0), (bx1, by1)), ((wx1, wy0), (bx1, by0))):
    ax.plot([rx, ixp], [ry, iyp], color="black", linewidth=0.5, zorder=4)

fig.canvas.draw()
leg_right = ax.transData.inverted().transform(leg.get_window_extent())[1, 0]
land = states_raw.simplify(500).union_all() if hasattr(states_raw, "union_all") else states_raw.simplify(500).unary_union
mainland = [g for g in getattr(land, "geoms", [land]) if g.area >= 100e6]  # islets under 100 km2 do not print
buffer_km = min(g.distance(box(bx0, by0, bx1, by1)) for g in mainland) / 1000
from pyproj import Transformer
to_ll = Transformer.from_crs(CRS_ALBERS, "EPSG:4326", always_xy=True)
lons, lats = to_ll.transform([wx0, wx1, wx0, wx1], [wy0, wy0, wy1, wy1])
print(f"   inset box x {bx0 / 1e6:+.3f}..{bx1 / 1e6:+.3f} y {by0 / 1e6:.3f}..{by1 / 1e6:.3f}: zoom {(by1 - by0) / (wy1 - wy0):.1f}x, "
      f"{buffer_km:.0f} km to the nearest coast, {(bx0 - leg_right) / 1000:.0f} km clear of the legend; "
      f"window {min(lons):.2f}-{max(lons):.2f}E {-max(lats):.2f}-{-min(lats):.2f}S")
save(fig, NAME)

# --- numbers for the caption ---------------------------------------------------------------------
nat = df["pred"].value_counts()
win = polys["pred"].value_counts()
cells = {k: int((grid == i).sum()) for i, k in enumerate([*classes, "none"])}
print(f"-> {NAME}: {len(df):,} polygons, {int(nat.sum()):,} classified "
      f"({', '.join(f'{k} {nat.get(k, 0):,} = {100 * nat.get(k, 0) / nat.sum():.1f}%' for k in classes)})")
print(f"   3 km cells: {int((~np.isnan(grid)).sum()):,} with polygons {cells}; "
      f"{int((~inside).sum())} centroids outside the state extent")
print(f"   inset window: {len(polys):,} polygons, {int(win.sum()):,} classified "
      f"({', '.join(f'{k} {win.get(k, 0):,} = {100 * win.get(k, 0) / win.sum():.1f}%' for k in classes)})")
