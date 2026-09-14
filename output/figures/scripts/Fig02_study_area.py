#!/usr/bin/env python3
"""Fig 2 -- Study area: the 9 km tile grid and the SA2s used for ABS validation.

Tiles are the 15,968 cells of national2024_9km/aois.csv, drawn as their 9 km grid cells (the
same grid is used for every season). Validation SA2s are the 2024 SA2s at least 50% covered by
the tiles, read from ABS_COMPARISON_NATIONAL_2024_9km.md (151 SA2s).
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

from _style import CRS_ALBERS, SA2_SHP, save
from _abs_report import read_abs_report

AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
HALF = 4500  # half the 9 km grid pitch
TILE_COLOR, SA2_COLOR = "#9aa5b1", "#d9622b"

aoi = pd.read_csv(AOIS, usecols=["stub", "lat", "lon"])
pts = gpd.GeoSeries(gpd.points_from_xy(aoi["lon"], aoi["lat"]), crs="EPSG:4326").to_crs(CRS_ALBERS)
tiles = gpd.GeoSeries([box(p.x - HALF, p.y - HALF, p.x + HALF, p.y + HALF) for p in pts], crs=CRS_ALBERS)

share, _ = read_abs_report(2024)
well = share[share["cover"] >= 50][["sa2", "state"]]
sa2 = gpd.read_file(SA2_SHP).to_crs(CRS_ALBERS)
sa2 = sa2[sa2.geometry.notna()]
val = sa2.merge(well, left_on=["SA2_NAME21", "STE_NAME21"], right_on=["sa2", "state"], how="inner")
assert len(val) == len(well), f"matched {len(val)} of {len(well)} SA2s"
states = sa2[sa2["STE_NAME21"] != "Other Territories"].dissolve("STE_NAME21").geometry.simplify(1000)

fig, ax = plt.subplots(figsize=(7.2, 6.4))
val.plot(ax=ax, facecolor=SA2_COLOR, edgecolor="none", alpha=0.35, zorder=1)
tiles.plot(ax=ax, color=TILE_COLOR, edgecolor="none", zorder=2)
val.boundary.plot(ax=ax, color="#b24a17", linewidth=0.35, zorder=3)
states.boundary.plot(ax=ax, color="black", linewidth=0.4, zorder=4)
b = states.total_bounds
ax.set_xlim(b[0] - 50_000, b[2] + 50_000)
ax.set_ylim(b[1] - 50_000, b[3] + 50_000)
ax.set_axis_off()

xmin, xmax = ax.get_xlim()
ymin, ymax = ax.get_ylim()
sb_x0, sb_y = xmin + 0.36 * (xmax - xmin), ymin + 0.12 * (ymax - ymin)
ax.plot([sb_x0, sb_x0 + 500_000], [sb_y, sb_y], color="black", linewidth=2)
ax.text(sb_x0 + 250_000, sb_y + 0.015 * (ymax - ymin), "500 km", ha="center", va="bottom", fontsize=7.5)

handles = [mpatches.Patch(color=TILE_COLOR, label=f"Mapped 9 km tiles ({len(tiles):,})"),
           mpatches.Patch(facecolor=(0.851, 0.384, 0.169, 0.35), edgecolor="#b24a17",
                          label=f"Validation SA2s ({len(val)})")]
ax.legend(handles=handles, loc="lower left", frameon=False, bbox_to_anchor=(0.0, 0.05))

save(fig, "Fig02_study_area")
print(f"-> Fig02_study_area: {len(tiles)} tiles, {len(val)} SA2s")
