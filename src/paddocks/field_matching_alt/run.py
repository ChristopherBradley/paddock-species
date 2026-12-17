#!/usr/bin/env python3
"""
Run the five field-matching methods on every review window and score them the same way.

consensus and field_layer are the existing national layers, read by bbox. track, coassoc and nms
are built here from the nine annual maps (core.py). Per window this writes
OUT/parts/<wid>.parquet (fields of every method with centroid in the window, with scores and a
crop label per season) and OUT/parts/<wid>_metrics.csv. `merge` then writes metrics.csv,
fields.csv and alt_methods.gpkg (one layer per method, the windows and the clipped SAM polygons).

    python run.py windows [--only w01]
    python run.py merge
"""
import argparse
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402

OUT = "/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods"


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def run_window(wid, box):
    t0 = time.time()
    w = core.Window(box)
    tl = time.time() - t0
    parts, rows = [], []
    for m in core.METHODS:
        t = time.time()
        extra = {}
        if m in ("consensus", "field_layer"):
            geoms = w.read_layer(m)
            attrs = [{} for _ in geoms]
        else:
            if m == "track":
                lab, info = core.method_track(w)
            elif m == "coassoc":
                lab, extra = core.method_coassoc(w)
                info = None
            else:
                lab, info = core.method_nms(w)
            gd = w.polygonise(lab)
            geoms = list(gd.values())
            attrs = [info[k - 1] if info else {} for k in gd]
        tb = time.time() - t
        df, row = core.evaluate(w, geoms, m, wid)
        if len(df):
            # build attributes for fields kept by evaluate (centroid in window)
            ad = pd.DataFrame(attrs)
            ad["_g"] = [g.wkb for g in geoms]
            df["_g"] = [g.wkb for g in df.geometry]
            df = df.merge(ad, on="_g", how="left").drop(columns="_g")
        row.update(build_s=round(tb, 1), **extra)
        rows.append(row)
        parts.append(df)
        log(f"  {wid} {m:12s} {row['n_fields']:4d} fields  cover {row['cover_pct']:.0f} %  "
            f"iou {row.get('outline_iou', np.nan):.2f}  split {row.get('split_pct', np.nan):.1f} %  "
            f"merged {row.get('merged_pct', np.nan):.1f} %  build {tb:.1f}s")
    os.makedirs(f"{OUT}/parts", exist_ok=True)
    import geopandas as gpd
    f = pd.concat([p for p in parts if len(p)], ignore_index=True)
    gpd.GeoDataFrame(f, geometry="geometry", crs=3577).to_parquet(f"{OUT}/parts/{wid}.parquet")
    pd.DataFrame(rows).assign(load_s=round(tl, 1)).to_csv(f"{OUT}/parts/{wid}_metrics.csv", index=False)
    # clipped SAM polygons for QGIS and the figures
    sam = []
    import shapely
    win = shapely.box(*box)
    for s, y in enumerate(core.YEARS):
        g = w.polys[s]
        if len(g):
            g = g[shapely.intersects(g.geometry.values, win)].copy()
            g["season"] = y
            g["wid"] = wid
            sam.append(g)
    gpd.GeoDataFrame(pd.concat(sam, ignore_index=True), geometry="geometry", crs=3577) \
        .to_parquet(f"{OUT}/parts/{wid}_sam.parquet")
    log(f"{wid} done in {time.time() - t0:.0f}s (load {tl:.0f}s)")


def cmd_windows(args):
    import geopandas as gpd
    win = gpd.read_file(f"{OUT}/windows.geojson")
    for _, r in win.iterrows():
        if args.only and r.wid not in args.only:
            continue
        if os.path.exists(f"{OUT}/parts/{r.wid}_metrics.csv") and not args.force:
            log(f"{r.wid} exists, skipping")
            continue
        log(f"{r.wid} ({r.window})")
        run_window(r.wid, tuple(r.geometry.bounds))


def cmd_merge(args):
    import geopandas as gpd
    import pyogrio
    win = gpd.read_file(f"{OUT}/windows.geojson")
    met = pd.concat([pd.read_csv(f"{OUT}/parts/{w}_metrics.csv") for w in win.wid], ignore_index=True)
    met = met.merge(win[["wid", "window", "state"]], on="wid")
    met.to_csv(f"{OUT}/metrics.csv", index=False)
    fl = pd.concat([gpd.read_parquet(f"{OUT}/parts/{w}.parquet") for w in win.wid], ignore_index=True)
    fl = gpd.GeoDataFrame(fl, geometry="geometry", crs=3577)
    fl.drop(columns="geometry").to_csv(f"{OUT}/fields.csv", index=False)
    out = f"{OUT}/alt_methods.gpkg"
    if os.path.exists(out):
        os.remove(out)
    pyogrio.write_dataframe(win, out, layer="windows", driver="GPKG")
    for m in core.METHODS:
        g = fl[fl.method == m].drop(columns="method").dropna(axis=1, how="all")
        g = g.assign(area_ha=g.area_ha.round(2), median_iou=g.median_iou.round(3))
        pyogrio.write_dataframe(g, out, layer=m, driver="GPKG", append=True)
    sam = pd.concat([gpd.read_parquet(f"{OUT}/parts/{w}_sam.parquet") for w in win.wid], ignore_index=True)
    sam = gpd.GeoDataFrame(sam, geometry="geometry", crs=3577)
    for y in core.YEARS:
        pyogrio.write_dataframe(sam[sam.season == y], out, layer=f"sam_{y}", driver="GPKG", append=True)
    log(f"wrote {out}, {OUT}/metrics.csv, {OUT}/fields.csv")
    print(met.groupby("method")[["n_fields", "median_area_ha", "cover_pct", "outline_iou", "seasons_matched",
                                 "split_pct", "merged_pct", "mixed_pct", "build_s"]].median().round(2).to_string())


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("windows"); a.add_argument("--only", nargs="*"); a.add_argument("--force", action="store_true")
    a.set_defaults(f=cmd_windows)
    b = sub.add_parser("merge"); b.set_defaults(f=cmd_merge)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
