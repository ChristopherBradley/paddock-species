#!/usr/bin/env python3
"""Fig. 8: one 4 km Riverina window through nine seasons, with the multi-year field layer.

Same window and layout as FigV3_timeseries_example.py (a 4 km window near the centre of the Fig. 1 tile
nlum9_2024_r314_c396). Each season panel fills that season's polygons by map state (_fieldmaps.category):
classified crop group, no crop (below the presence gate), other abstained polygons (hatched), and white where
SAM drew no polygon. Black lines are the field-layer outlines (fields classified in at least two seasons),
the same in every panel. The last panel colours each field by how many crop groups it grew.

Changed from FigV3 (Chris, v5 comments): the old light grey (#d9d9d9) for every abstained polygon was hard to
tell from the white background, and the legend had no entry for white. White areas inside a black outline
are seasons in which no polygon covered that ground; they now have their own legend entry.

The script refuses to draw if any NVT trial lies within 5 km of the window, and prints only the count.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

from _style import save
import _fieldmaps as fm

AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
NVT = "/scratch/xe2/cb8590/paddock-species-data/derived/nvt_trials_labeled.csv"
STUB = "nlum9_2024_r314_c396"
HALF = 2000


def fig8_window():
    """First 4 km window spiralling out from the Fig. 1 tile centre with no NVT trial within 5 km."""
    aoi = pd.read_csv(AOIS)
    row = aoi[aoi["stub"] == STUB].iloc[0]
    c = gpd.GeoSeries(gpd.points_from_xy([row["lon"]], [row["lat"]]), crs=4326).to_crs(3577).iloc[0]
    t = pd.read_csv(NVT, usecols=["lat", "lon"]).dropna()
    tp = gpd.GeoSeries(gpd.points_from_xy(t.lon, t.lat), crs=4326).to_crs(3577)
    tp = tp[tp.distance(c) < 40000]
    offs = sorted([(dx, dy) for dx in range(-14000, 14001, 2000) for dy in range(-14000, 14001, 2000)],
                  key=lambda o: (o[0] ** 2 + o[1] ** 2, o))
    for dx, dy in offs:
        win = box(c.x + dx - HALF, c.y + dy - HALF, c.x + dx + HALF, c.y + dy + HALF)
        if not (tp.distance(win) < 5000).any():
            return win
    raise SystemExit("no trial-free window near this tile")


def main():
    win = fig8_window()
    bbox = win.bounds
    print("window clear of NVT trials by 5 km")
    pad = gpd.read_file(fm.FIELD_GPKG, bbox=bbox, engine="pyogrio")
    pad = pad[pad.n_seasons_classified >= 2].clip(win)

    fig, axes = plt.subplots(2, 5, figsize=(8.6, 4.25))
    for ax, y in zip(axes.ravel(), fm.YEARS):
        g = fm.read_season(y, bbox).clip(win)
        fm.draw_season(ax, g)
        pad.boundary.plot(ax=ax, color=fm.FIELD_LINE, linewidth=0.45)
        ax.set_title(str(y), loc="left", pad=2)
        # what the white inside an outline is: fields with less than half their area under any polygon
        cov = g.union_all()
        uncovered = pad.geometry.difference(cov).area.sum() / pad.area.sum()
        print(f"{y}: {(pad[f'crop_{y}'] == 'None').sum()} of {len(pad)} fields labelled None; "
              f"{100 * uncovered:.0f} % of field area under no polygon; states "
              f"{g['cat'].value_counts().to_dict()}; abstain reasons "
              f"{g['abstain_reason'].fillna('').value_counts().to_dict()}")
    ax = axes.ravel()[-1]
    ng = pad.n_crop_groups.clip(0, 3)
    seq = {0: "#f0f0f0", 1: "#c6dbef", 2: "#6baed6", 3: "#08519c"}
    for k, v in seq.items():
        s = pad[ng == k]
        if len(s):
            s.plot(ax=ax, color=v, edgecolor="black", linewidth=0.45)
    ax.set_title("Crop groups grown", loc="left", pad=2)
    for a in axes.ravel():
        fm.frame(a, bbox)
    fm.scalebar(axes.ravel()[0], bbox)

    h1 = fm.state_handles() + [plt.Line2D([], [], color="black", lw=0.8, label="Field layer outline")]
    h2 = [mpatches.Patch(facecolor=seq[k], edgecolor="black", lw=0.4, label=f"{k} group{'s' if k != 1 else ''}")
          for k in (1, 2, 3)]
    fig.tight_layout(h_pad=1.2, w_pad=0.4, rect=(0, 0.06, 1, 1))
    fig.legend(handles=h1 + h2, loc="upper center", ncol=5, frameon=False, fontsize=7,
               bbox_to_anchor=(0.5, 0.075), handlelength=1.4, columnspacing=1.2)
    save(fig, "Fig08_field_layer_example")
    print(f"Fig08_field_layer_example.png, {len(pad)} fields classified in 2+ seasons in the window")


if __name__ == "__main__":
    main()
