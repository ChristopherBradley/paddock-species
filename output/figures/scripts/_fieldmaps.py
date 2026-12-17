"""Shared drawing for the field-layer map figures (Fig. 8, the method figure and the v6 review gallery).

Every season polygon falls in one of five states, and the background is a sixth:
  Canola / Cereal / Legume  classified (abstain_reason "" or "no_crop_shape"), colours from _style.CLASS_COLORS
  NoCrop                    abstain_reason "no_crop_signal": below the presence gate (fallow, pasture, failed crop)
  Abstained                 any other abstain reason: area_below_min (< 5 ha), too_few_observations,
                            unsegmented_blob (> 300 ha), or a polygon with no prediction
  no polygon                white background: SAM drew no polygon there that season
"""
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from _style import CLASS_COLORS

G = "/g/data/xe2/cb8590/paddock-species-national-9km"
SEASON_GPKG = G + "/national_{y}_crops_final.gpkg"
FIELD_GPKG = G + "/national_paddocks_2017_2025.gpkg"
CONSENSUS_GPKG = G + "/national_consensus_2017_2025.gpkg"
YEARS = list(range(2017, 2026))

NO_CROP = "#8c8c8c"            # mid grey, clearly darker than the white "no polygon" background
ABST_FACE = "#e3e3e3"          # light grey with dark hatching
ABST_HATCH = "#6f6f6f"
FIELD_LINE = "black"
CONSENSUS_LINE = "#d0208f"     # magenta: not used by any fill
FTW_LINE = "#e6550d"
CATS = ["Canola", "Cereal", "Legume", "NoCrop", "Abstained"]
LABELS = {"Canola": "Canola", "Cereal": "Cereal", "Legume": "Legume",
          "NoCrop": "No crop (below presence gate)",
          "Abstained": "Abstained (< 5 ha, few obs., > 300 ha)",
          "none": "No polygon"}


def category(g):
    """Map state of each season polygon (see module docstring)."""
    ab = g["abstain_reason"].fillna("")
    cls = ab.isin(["", "no_crop_shape"]) & g["pred"].isin(list(CLASS_COLORS))
    cat = np.where(cls, g["pred"].fillna(""), np.where(ab == "no_crop_signal", "NoCrop", "Abstained"))
    return pd.Series(cat, index=g.index)


def read_season(y, bbox, extra=()):
    import geopandas as gpd
    g = gpd.read_file(SEASON_GPKG.format(y=y), bbox=bbox, engine="pyogrio",
                      columns=["pred", "abstain_reason", *extra])
    g["cat"] = category(g)
    return g


def draw_season(ax, g, edge="white", lw=0.2):
    """Fill one season's polygons by map state; white background shows where there is no polygon."""
    for k in CATS:
        s = g[g["cat"] == k]
        if not len(s):
            continue
        if k == "Abstained":
            s.plot(ax=ax, facecolor=ABST_FACE, edgecolor=ABST_HATCH, hatch="//////", linewidth=0)
            s.boundary.plot(ax=ax, color=edge, linewidth=lw)
        else:
            s.plot(ax=ax, color=CLASS_COLORS.get(k, NO_CROP), edgecolor=edge, linewidth=lw)


def state_handles(include_none=True):
    h = [mpatches.Patch(color=CLASS_COLORS[k], label=k) for k in ("Canola", "Cereal", "Legume")]
    h.append(mpatches.Patch(color=NO_CROP, label=LABELS["NoCrop"]))
    h.append(mpatches.Patch(facecolor=ABST_FACE, edgecolor=ABST_HATCH, hatch="//////", lw=0,
                            label=LABELS["Abstained"]))
    if include_none:
        h.append(mpatches.Patch(facecolor="white", edgecolor="#999999", lw=0.6, label=LABELS["none"]))
    return h


def frame(ax, bbox):
    ax.set_xlim(bbox[0], bbox[2]); ax.set_ylim(bbox[1], bbox[3])
    ax.set_xticks([]); ax.set_yticks([])
    ax.set_aspect("equal")
    for s in ax.spines.values():
        s.set_color("#999999"); s.set_linewidth(0.5)


def scalebar(ax, bbox, km=1, y_off=250, fs=7):
    x0 = bbox[0] + 200
    ax.plot([x0, x0 + km * 1000], [bbox[1] + y_off] * 2, color="black", lw=2, solid_capstyle="butt")
    ax.text(x0 + km * 500, bbox[1] + y_off + 100, f"{km:g} km", ha="center", va="bottom", fontsize=fs)
