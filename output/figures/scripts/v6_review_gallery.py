#!/usr/bin/env python3
"""v6 review gallery: one PNG per 4 km window plus one QGIS GeoPackage, to judge the field-layer method.

Windows come from src/paddocks/v6_review_windows.py (windows.geojson: stratified by state and field type,
random within strata). Per window the PNG has
  rows 1-2  the nine seasons filled by map state as in Fig. 8 (_fieldmaps), with field-layer outlines in black
            (dashed where a field was classified in fewer than two seasons) over consensus-layer outlines in
            magenta; the tenth panel colours fields by crop groups grown
  row 3     Fields of the World 2024 and 2025 (label == field), our SAM polygons of 2024 and 2025, each under the
            field-layer outlines, and the fields coloured by how many seasons they were split or merged
gallery.gpkg holds, clipped to the windows: windows, sam_2017 .. sam_2025, field_layer, consensus, ftw_2024,
ftw_2025, tiles_9km (the prediction tiles of the annual maps), each with a window_id column.
gallery_summary.csv has per-window counts, IoU agreement with FTW, overlap between field-layer polygons, and
the share of 9 km tile edges inside fields that a field boundary traces within 50 m (a seam artefact when high).

    python v6_review_gallery.py --dir /scratch/xe2/cb8590/paddock-species-data/derived/v6_review/gallery \
        --ftw /scratch/xe2/cb8590/paddock-species-data/derived/v6_review/ftw_windows.gpkg [--only W01] [--no-gpkg]
"""
import argparse
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely.geometry import box

import _fieldmaps as fm
from _style import CLASS_COLORS  # noqa: F401  (colours come through _fieldmaps)

SAM_COLS = ["area_ha", "confidence", "n_obs", "ndvi_amp", "compactness"]
FTW_FILL, SAM_FILL, SAM_LINE = "#fdd0a2", "#c6dbef", "#3182bd"
GROUPS = {0: "#f0f0f0", 1: "#c6dbef", 2: "#6baed6", 3: "#08519c"}
SM_BINS = [(0, 0, "#fff5eb"), (1, 2, "#fdae6b"), (3, 5, "#e6550d"), (6, 9, "#7f2704")]
AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
TILE_LINE = "#00a0b0"
_TILES = None


def tiles(bbox):
    """9 km prediction tiles (aois.csv, +/- half_m in EPSG:3577 as in paddock_layer.py cells) near bbox."""
    global _TILES
    if _TILES is None:
        a = pd.read_csv(AOIS)
        p = gpd.GeoSeries(gpd.points_from_xy(a.lon, a.lat), crs=4326).to_crs(3577)
        _TILES = gpd.GeoDataFrame({"stub": a.stub}, crs=3577, geometry=[
            box(x - h, y - h, x + h, y + h) for x, y, h in zip(p.x, p.y, a.half_m)])
    return _TILES[_TILES.intersects(box(*bbox))]


def read_ftw(path, bbox):
    if not path or not os.path.exists(path):
        return {}
    g = gpd.read_file(path, engine="pyogrio")
    g = g[g.label == "field"]
    g["year"] = pd.to_datetime(g["time"], errors="coerce").dt.year
    g = g.to_crs(3577)
    g = g[g.intersects(box(*bbox).buffer(1000))].copy()
    bad = ~g.is_valid
    g.loc[bad, "geometry"] = g.loc[bad, "geometry"].make_valid()
    return {y: g[g.year == y][["time", "label", "geometry"]].reset_index(drop=True) for y in (2024, 2025)}


def best_iou(a, b):
    """Best IoU of every polygon in a against the polygons of b."""
    if not len(a):
        return np.array([])
    if not len(b):
        return np.zeros(len(a))
    a = a.reset_index(drop=True); b = b.reset_index(drop=True)
    j = gpd.sjoin(a[["geometry"]], b[["geometry"]], predicate="intersects")
    out = np.zeros(len(a))
    if not len(j):
        return out
    ga = a.geometry.values[j.index.values]; gb = b.geometry.values[j.index_right.values]
    inter = ga.intersection(gb).area
    iou = inter / (ga.area + gb.area - inter)
    s = pd.Series(iou, index=j.index.values).groupby(level=0).max()
    out[s.index.values] = s.values
    return out


def draw_fields(ax, pad, cons):
    if cons is not None and len(cons):
        cons.boundary.plot(ax=ax, color=fm.CONSENSUS_LINE, linewidth=1.0)
    c2 = pad.n_seasons_classified >= 2
    if c2.any():
        pad[c2].boundary.plot(ax=ax, color=fm.FIELD_LINE, linewidth=0.45)
    if (~c2).any():
        pad[~c2].boundary.plot(ax=ax, color=fm.FIELD_LINE, linewidth=0.45, linestyle=(0, (2, 1.5)))


def window(w, ftw_path, out_dir):
    bbox = (w.xmin, w.ymin, w.xmax, w.ymax)
    win = box(*bbox)
    inner = win.buffer(-1)
    seasons = {y: fm.read_season(y, bbox, SAM_COLS) for y in fm.YEARS}
    pad_full = gpd.read_file(fm.FIELD_GPKG, bbox=bbox, engine="pyogrio")
    cons_full = gpd.read_file(fm.CONSENSUS_GPKG, bbox=bbox, engine="pyogrio")
    ftw = read_ftw(ftw_path, bbox)
    pad, cons = pad_full.clip(win, keep_geom_type=True), cons_full.clip(win, keep_geom_type=True)

    fig, axes = plt.subplots(3, 5, figsize=(8.6, 6.9))
    for ax, y in zip(axes.ravel(), fm.YEARS):
        fm.draw_season(ax, seasons[y].clip(win))
        draw_fields(ax, pad, cons)
        ax.set_title(str(y), loc="left", pad=2)
    ax = axes[1, 4]
    ng = pad.n_crop_groups.clip(0, 3)
    for k, v in GROUPS.items():
        if (ng == k).any():
            pad[ng == k].plot(ax=ax, color=v, edgecolor="black", linewidth=0.45)
    ax.set_title("Crop groups grown", loc="left", pad=2)
    for ax, (name, g, fill, line) in zip(axes[2, :4], [
            ("FTW 2024", ftw.get(2024), FTW_FILL, fm.FTW_LINE), ("FTW 2025", ftw.get(2025), FTW_FILL, fm.FTW_LINE),
            ("SAM 2024", seasons[2024], SAM_FILL, SAM_LINE), ("SAM 2025", seasons[2025], SAM_FILL, SAM_LINE)]):
        if g is None:
            ax.text(0.5, 0.5, "not fetched", transform=ax.transAxes, ha="center", va="center", fontsize=7)
        elif len(g):
            g.clip(win).plot(ax=ax, facecolor=fill, edgecolor=line, linewidth=0.5)
        draw_fields(ax, pad, None)
        ax.set_title(name, loc="left", pad=2)
    ax = axes[2, 4]
    sm = (pad.n_seasons_split + pad.n_seasons_merged).clip(0, 9)
    for lo, hi, col in SM_BINS:
        s = pad[(sm >= lo) & (sm <= hi)]
        if len(s):
            s.plot(ax=ax, color=col, edgecolor="black", linewidth=0.45)
    ax.set_title("Seasons split or merged", loc="left", pad=2)
    tl = tiles(bbox)
    tedge = tl.boundary.clip(win)
    if len(tedge):
        tedge.plot(ax=ax, color=TILE_LINE, linewidth=0.9, linestyle=(0, (1.5, 1)))
    for a in axes.ravel():
        fm.frame(a, bbox)
    fm.scalebar(axes[0, 0], bbox)

    h = fm.state_handles()
    h += [plt.Line2D([], [], color="black", lw=0.8, label="Field layer"),
          plt.Line2D([], [], color="black", lw=0.8, ls=(0, (2, 1.5)), label="Field layer, < 2 seasons classified"),
          plt.Line2D([], [], color=fm.CONSENSUS_LINE, lw=1.2, label="Consensus layer"),
          mpatches.Patch(facecolor=FTW_FILL, edgecolor=fm.FTW_LINE, lw=0.6, label="FTW field"),
          mpatches.Patch(facecolor=SAM_FILL, edgecolor=SAM_LINE, lw=0.6, label="SAM polygon"),
          plt.Line2D([], [], color=TILE_LINE, lw=0.9, ls=(0, (1.5, 1)), label="9 km tile edge")]
    h += [mpatches.Patch(facecolor=v, edgecolor="black", lw=0.4, label=f"{k} crop group{'s' if k != 1 else ''}")
          for k, v in GROUPS.items() if k]
    h += [mpatches.Patch(facecolor=c, edgecolor="black", lw=0.4,
                         label=(f"{lo}" if lo == hi else f"{lo}-{hi}") + " seasons split/merged")
          for lo, hi, c in SM_BINS]
    fig.tight_layout(h_pad=1.0, w_pad=0.4, rect=(0, 0.1, 1, 0.985))
    fig.legend(handles=h, loc="upper center", ncol=5, frameon=False, fontsize=6.5, bbox_to_anchor=(0.5, 0.105),
               handlelength=1.4, columnspacing=1.0)
    top = axes[0, 0].get_position()
    fig.text(top.x0, top.y1 + 0.035, f"{w.window_id}   {w.lat:.3f}, {w.lon:.3f}", ha="left", va="bottom", fontsize=8)
    png = f"{out_dir}/{w.window_id}.png"
    fig.savefig(png + ".part.png", dpi=200, bbox_inches="tight")
    plt.close(fig)
    os.replace(png + ".part.png", png)
    print(f"Saved: {png}", flush=True)

    # agreement with FTW, on objects lying wholly inside the window
    inside = lambda g: g[g.within(inner)] if len(g) else g  # noqa: E731
    p2 = inside(pad_full[pad_full.n_seasons_classified >= 2])
    rec = dict(window_id=w.window_id, fields=len(pad), crop_fields=int((pad.n_seasons_classified >= 2).sum()),
               consensus=len(cons))
    # field-layer polygons overlapping each other (cell seams)
    j = gpd.sjoin(pad_full[["geometry"]], pad_full[["geometry"]], predicate="intersects")
    j = j[j.index < j.index_right]
    rec["field_overlap_ha"] = round(float(pad_full.geometry.values[j.index.values].intersection(
        pad_full.geometry.values[j.index_right.values]).area.sum()) / 1e4, 2) if len(j) else 0.0
    # how much of the tile edges lying inside fields is traced by a field boundary (seam artefacts)
    te = tedge.union_all() if len(tedge) else None
    fu = pad.union_all() if len(pad) else None
    if te is not None and fu is not None and te.intersection(fu).length > 100:
        te_in = te.intersection(fu.buffer(-20))
        rec["tile_edge_in_fields_km"] = round(te_in.length / 1000, 2)
        fb = pad.boundary.union_all().buffer(50)   # seams sit 20-35 m inside the tile footprint edges
        rec["tile_edge_traced"] = round(te_in.intersection(fb).length / max(te_in.length, 1), 3)
    else:
        rec["tile_edge_in_fields_km"], rec["tile_edge_traced"] = 0.0, np.nan
    for y in (2024, 2025):
        f = ftw.get(y)
        rec[f"ftw_{y}"] = len(f.clip(win)) if f is not None else np.nan
        if f is None:
            continue
        sam = seasons[y]
        sam_c = inside(sam[sam["cat"].isin(["Canola", "Cereal", "Legume"])])
        for name, g in (("field", p2), ("consensus", inside(cons_full)), ("sam", sam_c)):
            iou = best_iou(g, f)
            rec[f"{name}_vs_ftw{y}_n"] = len(iou)
            rec[f"{name}_vs_ftw{y}_iou50"] = round(float((iou >= 0.5).mean()), 3) if len(iou) else np.nan
            rec[f"{name}_vs_ftw{y}_med_iou"] = round(float(np.median(iou)), 3) if len(iou) else np.nan
    layers = {f"sam_{y}": seasons[y].clip(win, keep_geom_type=True) for y in fm.YEARS}
    layers.update(field_layer=pad, consensus=cons,
                  tiles_9km=gpd.GeoDataFrame({"stub": tl.stub.values}, geometry=tl.geometry.values, crs=3577).clip(win))
    for y in (2024, 2025):
        if ftw.get(y) is not None:
            layers[f"ftw_{y}"] = ftw[y].clip(win, keep_geom_type=True)
    for k in layers:
        layers[k] = layers[k].assign(window_id=w.window_id)
    return rec, layers


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--ftw")
    ap.add_argument("--only")
    ap.add_argument("--no-gpkg", action="store_true")
    args = ap.parse_args()
    ws = gpd.read_file(f"{args.dir}/windows.geojson")
    if args.only:
        ws = ws[ws.window_id.str.startswith(args.only)]
    recs, acc = [], {}
    for w in ws.itertuples():
        rec, layers = window(w, args.ftw, args.dir)
        recs.append(rec)
        for k, v in layers.items():
            acc.setdefault(k, []).append(v)
    summ = pd.DataFrame(recs)
    if not args.only:
        summ.to_csv(f"{args.dir}/gallery_summary.csv", index=False)
    print(summ.to_string(index=False))
    if args.no_gpkg:
        return
    import pyogrio
    out = f"{args.dir}/gallery.gpkg"
    tmp = f"{args.dir}/gallery.part.gpkg"
    if os.path.exists(tmp):
        os.remove(tmp)
    pyogrio.write_dataframe(ws.to_crs(3577), tmp, layer="windows", driver="GPKG")
    for k in ["field_layer", "consensus", "ftw_2024", "ftw_2025", "tiles_9km"] + [f"sam_{y}" for y in fm.YEARS]:
        if k in acc:
            g = gpd.GeoDataFrame(pd.concat(acc[k], ignore_index=True), crs=3577)
            g = g[~g.geometry.is_empty & g.geometry.notna()]
            g = g.explode(index_parts=False) if k.startswith("ftw") else g
            g = g[g.geom_type.isin(["Polygon", "MultiPolygon"])]
            pyogrio.write_dataframe(g, tmp, layer=k, driver="GPKG", append=True, promote_to_multi=True)
    os.replace(tmp, out)
    print(f"Saved: {out}", flush=True)


if __name__ == "__main__":
    main()
