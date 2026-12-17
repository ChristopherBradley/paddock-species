#!/usr/bin/env python3
"""Pick the 4 km windows of the v6 review gallery: stratified by state and field type, random within strata.

Sampling frame: a 4 km lattice (EPSG:3577, aligned to multiples of 4 km). Every field of the multi-year field
layer is placed in the lattice cell holding the centre of its bounding box. The bounding boxes come from the
GeoPackage's R-tree index and the attributes from the per-chunk parquet files of paddock_layer.py (fid ==
paddock_id == row order of the sorted chunks; checked below), so no geometry is read.

Per window, over cropping fields (classified in >= 2 seasons):
  crop_ha     their area
  med_ha      their median area
  mess        area-weighted mean of (seasons split + seasons merged) / seasons present: how often the annual
              polygons disagreed with the field outline
Frame: windows with crop_ha >= 640 (40 % of the window) and >= 3 cropping fields, state from the SA2 2021
boundaries at the window centre, and no NVT trial within 5 km of the window (the Fig. 8 rule; only counts are
printed). Strata within each state: messy = mess in the state's top quartile; otherwise small-field = med_ha in
the state's bottom quartile, large-field = top quartile, typical = the rest. Windows are drawn at random within
strata with a fixed seed.

    python v6_review_windows.py --out-dir /scratch/xe2/cb8590/paddock-species-data/derived/v6_review/gallery
"""
import argparse
import glob
import os
import sqlite3

import numpy as np
import pandas as pd

FIELD_GPKG = "/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg"
CHUNKS = "/scratch/xe2/cb8590/paddock-species-data/derived/v3/paddocks/paddocks_*.parquet"
SA2 = "/scratch/xe2/cb8590/paddock-species-data/derived/abs/SA2_2021_AUST_GDA2020.shp"
NVT = "/scratch/xe2/cb8590/paddock-species-data/derived/nvt_trials_labeled.csv"
W = 4000.0
SEED = 20261214
# windows per state and stratum (24 in all)
ALLOC = {
    "New South Wales": {"typical": 3, "small-field": 1, "large-field": 1, "messy": 1},
    "Western Australia": {"typical": 3, "small-field": 1, "large-field": 1, "messy": 1},
    "South Australia": {"typical": 1, "small-field": 1, "large-field": 1, "messy": 1},
    "Victoria": {"typical": 1, "small-field": 1, "large-field": 1, "messy": 1},
    "Queensland": {"typical": 1, "large-field": 1, "messy": 1},
    "Tasmania": {"typical": 1},
}
ABBR = {"New South Wales": "NSW", "Western Australia": "WA", "South Australia": "SA", "Victoria": "VIC",
        "Queensland": "QLD", "Tasmania": "TAS"}


def frame():
    import pyarrow.parquet as pq
    cols = ["cell", "area_ha", "n_seasons_present", "n_seasons_classified", "n_seasons_split", "n_seasons_merged"]
    a = pd.concat([pq.read_table(f, columns=cols).to_pandas() for f in sorted(glob.glob(CHUNKS))],
                  ignore_index=True)
    a.insert(0, "paddock_id", np.arange(1, len(a) + 1))
    con = sqlite3.connect(f"file:{FIELD_GPKG}?mode=ro", uri=True)
    n = con.execute("select count(*) from paddocks").fetchone()[0]
    if n != len(a):
        raise SystemExit(f"chunk rows {len(a)} != GeoPackage rows {n}")
    chk = np.random.default_rng(0).choice(n, 20, replace=False) + 1
    ref = pd.read_sql(f"select paddock_id, cell, area_ha from paddocks where fid in ({','.join(map(str, chk))})", con)
    got = a.set_index("paddock_id").loc[ref.paddock_id]
    if not ((got.cell.values == ref.cell.values).all() and np.allclose(got.area_ha.values, ref.area_ha.values)):
        raise SystemExit("chunk order does not match the GeoPackage")
    bb = pd.read_sql("select id, minx, maxx, miny, maxy from rtree_paddocks_geom", con).set_index("id")
    a["x"] = ((bb.minx + bb.maxx) / 2).reindex(a.paddock_id).values
    a["y"] = ((bb.miny + bb.maxy) / 2).reindex(a.paddock_id).values
    a["wx"] = np.floor(a.x / W).astype(int); a["wy"] = np.floor(a.y / W).astype(int)
    c = a[a.n_seasons_classified >= 2].copy()
    c["mess_w"] = (c.n_seasons_split + c.n_seasons_merged) / c.n_seasons_present.clip(lower=1) * c.area_ha
    g = c.groupby(["wx", "wy"])
    f = pd.DataFrame({"crop_ha": g.area_ha.sum(), "n_crop_fields": g.size(), "med_ha": g.area_ha.median(),
                      "mess_w": g.mess_w.sum()}).reset_index()
    f["mess"] = f.mess_w / f.crop_ha
    f["n_fields_all"] = a.groupby(["wx", "wy"]).size().reindex(pd.MultiIndex.from_frame(f[["wx", "wy"]])).values
    print(f"{len(a):,} fields; {len(f):,} lattice windows with cropping fields", flush=True)
    return f[(f.crop_ha >= 640) & (f.n_crop_fields >= 3)].drop(columns="mess_w").reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    args = ap.parse_args()
    import geopandas as gpd
    from shapely.geometry import box
    cache = f"{os.path.dirname(os.path.abspath(args.out_dir))}/windows_frame.parquet"
    if os.path.exists(cache):
        f = pd.read_parquet(cache)
    else:
        f = frame()
        os.makedirs(args.out_dir, exist_ok=True)
        f.to_parquet(cache)
    f["xc"] = (f.wx + 0.5) * W; f["yc"] = (f.wy + 0.5) * W
    pts = gpd.GeoDataFrame(f, geometry=gpd.points_from_xy(f.xc, f.yc), crs=3577)
    sa2 = gpd.read_file(SA2, columns=["STE_NAME21"], engine="pyogrio").to_crs(3577)
    pts = gpd.sjoin(pts, sa2[["STE_NAME21", "geometry"]], how="left", predicate="within")
    pts = pts[~pts.index.duplicated()].rename(columns={"STE_NAME21": "state"})
    print(f"frame: {len(pts):,} windows with >= 640 ha of cropping fields\n"
          + pts.state.value_counts().to_string(), flush=True)
    boxes = gpd.GeoSeries([box(x - W / 2, y - W / 2, x + W / 2, y + W / 2) for x, y in zip(pts.xc, pts.yc)],
                          index=pts.index, crs=3577)
    t = pd.read_csv(NVT, usecols=["lat", "lon"]).dropna()
    tp = gpd.GeoDataFrame(geometry=gpd.points_from_xy(t.lon, t.lat), crs=4326).to_crs(3577)
    near = gpd.sjoin(gpd.GeoDataFrame(geometry=boxes.buffer(5000)), tp, predicate="intersects").index.unique()
    print(f"{len(near):,} frame windows dropped for an NVT trial within 5 km", flush=True)
    pts = pts.drop(index=near)

    rng = np.random.default_rng(SEED)
    picks = []
    for st, alloc in ALLOC.items():
        s = pts[pts.state == st].copy()
        if not len(s):
            print(f"{st}: no frame windows", flush=True)
            continue
        q = s.mess.quantile(0.75); lo, hi = s.med_ha.quantile([0.25, 0.75])
        s["stratum"] = np.where(s.mess >= q, "messy", np.where(s.med_ha <= lo, "small-field",
                                np.where(s.med_ha >= hi, "large-field", "typical")))
        print(f"{st}: {len(s):,} windows; strata {s.stratum.value_counts().to_dict()}; "
              f"med_ha quartiles {lo:.1f} / {hi:.1f} ha, mess Q75 {q:.2f}", flush=True)
        for k, n in alloc.items():
            cand = s[s.stratum == k]
            take = cand.iloc[rng.choice(len(cand), min(n, len(cand)), replace=False)] if len(cand) else cand
            picks.append(take)
    p = pd.concat(picks)
    p = p.sort_values(["state", "stratum", "yc"]).reset_index(drop=True)
    p["window_id"] = [f"W{i + 1:02d}_{ABBR[s]}_{k}" for i, (s, k) in enumerate(zip(p.state, p.stratum))]
    p["xmin"] = p.xc - W / 2; p["ymin"] = p.yc - W / 2; p["xmax"] = p.xc + W / 2; p["ymax"] = p.yc + W / 2
    ll = gpd.GeoSeries(gpd.points_from_xy(p.xc, p.yc), crs=3577).to_crs(4326)
    p["lon"] = ll.x.round(5).values; p["lat"] = ll.y.round(5).values
    keep = ["window_id", "state", "stratum", "crop_ha", "n_crop_fields", "n_fields_all", "med_ha", "mess",
            "lon", "lat", "xmin", "ymin", "xmax", "ymax"]
    out = gpd.GeoDataFrame(p[keep].round({"crop_ha": 0, "med_ha": 1, "mess": 3}),
                           geometry=[box(*r) for r in p[["xmin", "ymin", "xmax", "ymax"]].values], crs=3577)
    os.makedirs(args.out_dir, exist_ok=True)
    gj = f"{args.out_dir}/windows.geojson"
    out.to_crs(4326).to_file(gj + ".part", driver="GeoJSON")
    os.replace(gj + ".part", gj)
    p[["window_id", "lat", "lon"]].to_csv(f"{args.out_dir}/windows_sites.csv", index=False)
    print(out[keep[:8]].to_string(index=False))
    print(f"wrote {gj} ({len(out)} windows) and windows_sites.csv")


if __name__ == "__main__":
    main()
