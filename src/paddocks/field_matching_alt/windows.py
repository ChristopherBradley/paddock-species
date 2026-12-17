#!/usr/bin/env python3
"""
Pick the review windows: 4 km squares in cropping land, seeded random within state strata.

If the gallery agent has already written v6_review/gallery/windows.geojson, those windows are
copied instead, so both reviews look at the same places.

Candidates are the centres of the 2024 9 km AOIs (one window per AOI, centred on it, so a
window never straddles a SAM tile seam). Per state the AOIs are shuffled with a fixed seed and
taken in that order. A window is kept when the field layer has at least --min-fields fields
classified in two or more seasons with their centroid inside it, covering at least
--min-cover of the window.

    python windows.py [--seed 20261214]
"""
import argparse
import os

import numpy as np
import pandas as pd

OUT = "/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods"
GALLERY = "/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/gallery/windows.geojson"
AOIS = "/scratch/xe2/cb8590/paddock-species-data/derived/national2024_9km/aois.csv"
STATES = "/g/data/xe2/cb8590/Outlines/STE_2021_AUST_GDA2020.shp"
FIELDS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg"
QUOTA = {"New South Wales": 4, "Victoria": 3, "South Australia": 3, "Western Australia": 4,
         "Queensland": 2}
ABBR = {"New South Wales": "NSW", "Victoria": "VIC", "South Australia": "SA",
        "Western Australia": "WA", "Queensland": "QLD"}
SIZE = 4000.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--min-fields", type=int, default=20)
    ap.add_argument("--min-cover", type=float, default=0.3)
    args = ap.parse_args()
    import geopandas as gpd
    import pyogrio
    import shapely
    os.makedirs(OUT, exist_ok=True)
    out = f"{OUT}/windows.geojson"
    if os.path.exists(GALLERY):
        g = gpd.read_file(GALLERY).to_crs(3577)
        g.to_file(out, driver="GeoJSON")
        print(f"copied {len(g)} gallery windows -> {out}")
        return

    a = pd.read_csv(AOIS)
    pts = gpd.GeoDataFrame(a[["stub"]], geometry=gpd.points_from_xy(a.lon, a.lat), crs=4326).to_crs(3577)
    st = gpd.read_file(STATES)[["STE_NAME21", "geometry"]].to_crs(3577)
    st = st[st.STE_NAME21.isin(QUOTA)]
    st["geometry"] = st.geometry.simplify(500)
    pts = gpd.sjoin(pts, st, predicate="within", how="inner")
    rng = np.random.default_rng(args.seed)
    rows = []
    for state, k in QUOTA.items():
        cand = pts[pts.STE_NAME21 == state]
        order = rng.permutation(len(cand))
        got, tried = 0, 0
        for i in order:
            if got == k:
                break
            tried += 1
            p = cand.geometry.iloc[i]
            x0, y0 = np.floor(p.x) - SIZE / 2, np.floor(p.y) - SIZE / 2
            box = (x0, y0, x0 + SIZE, y0 + SIZE)
            f = pyogrio.read_dataframe(FIELDS, layer="paddocks", bbox=box,
                                       columns=["n_seasons_classified"])
            if len(f) == 0:
                continue
            c = shapely.centroid(f.geometry.values)
            inside = shapely.contains(shapely.box(*box), c) & (f.n_seasons_classified.values >= 2)
            cover = shapely.area(shapely.intersection(f.geometry.values[inside], shapely.box(*box))).sum() / SIZE ** 2
            if inside.sum() >= args.min_fields and cover >= args.min_cover:
                got += 1
                rows.append(dict(window=f"{ABBR[state]}{got}", state=ABBR[state],
                                 n_crop_fields=int(inside.sum()), crop_cover=round(cover, 2),
                                 geometry=shapely.box(*box)))
                print(f"{ABBR[state]}{got}: {inside.sum()} fields, cover {cover:.2f} (tried {tried})", flush=True)
    w = gpd.GeoDataFrame(rows, crs=3577)
    w.insert(0, "wid", [f"w{i + 1:02d}" for i in range(len(w))])
    w.to_file(out, driver="GeoJSON")
    print(f"{len(w)} windows -> {out}")


if __name__ == "__main__":
    main()
