#!/usr/bin/env python3
"""
FTW vs SAM boundary panels at ORDINARY paddocks -- nothing from the NVT trial network.

`ftw_examples.py` renders the same comparison at NVT trial sites, so every one of its outputs
carries a TrialCode and trial coordinates and can never leave /scratch. That makes it useless
for a talk. This picks paddocks from the RELEASED 2024 map instead, in named cropping
districts, and rejects any candidate within --min-dist-km of an NVT trial. The trial file is
read only as an exclusion mask; no trial code, coordinate or attribute reaches an output.

So the products are committable: they show a public data product over public imagery at a
location chosen without reference to any trial.

    # 1. choose sites and fetch FTW for them (LOGIN node -- ftw_fetch needs internet)
    python3 ftw_public_examples.py sites --sam .../national_2024_crops_final.gpkg \
        --nvt .../nvt_trials_labeled.csv --out-sites .../ftw/public_sites.csv
    python3 ftw_fetch.py fetch --index .../ftw_file_index.csv \
        --sites .../ftw/public_sites.csv --buffer-m 1500 --out .../ftw/public_ftw.gpkg

    # 2. render
    python3 ftw_public_examples.py render --sites .../ftw/public_sites.csv \
        --ftw .../ftw/public_ftw.gpkg --sam .../national_2024_crops_final.gpkg \
        --out-dir output/figures/ftw_examples

Both panels apply the same retention filter, recomputed from geometry for both sources -- see
ftw_examples.tag_filter for why that matters.
"""
import argparse
import os
import sys

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ftw_examples import (ALBERS, MIN_HA, MAX_HA, MAX_COMPACT, clearest_rgb,  # noqa: E402
                          select_ftw, tag_filter)
from ftw_panels import ftw_for_year, filter_caption, year_grid  # noqa: E402

# Named cropping districts, chosen for recognisability on a slide and for spread across the
# grain belt. These are public place centroids, not trial locations -- the actual paddock
# drawn is picked from the released map near each centre.
REGIONS = [
    ("Riverina, NSW", -34.55, 146.40),
    ("Central West, NSW", -33.30, 147.60),
    ("Wimmera, VIC", -36.60, 142.30),
    ("Yorke Peninsula, SA", -34.10, 137.70),
    ("Esperance, WA", -33.55, 121.60),
    ("Darling Downs, QLD", -27.60, 151.20),
]


def cmd_sites(a):
    import geopandas as gpd
    from shapely.geometry import Point

    nvt = pd.read_csv(a.nvt)
    nvt_pts = gpd.GeoDataFrame(
        geometry=[Point(xy) for xy in zip(nvt.lon, nvt.lat)], crs="EPSG:4326").to_crs(ALBERS)
    # One buffered union of every trial, as the exclusion mask.
    mask = nvt_pts.geometry.buffer(a.min_dist_km * 1000).unary_union
    print(f"exclusion mask: {len(nvt_pts)} trials buffered {a.min_dist_km} km", flush=True)

    rng = np.random.default_rng(a.seed)
    rows = []
    for name, lat, lon in REGIONS:
        c = gpd.GeoSeries([Point(lon, lat)], crs="EPSG:4326").to_crs(ALBERS).iloc[0]
        half = a.search_km * 1000
        bbox = (c.x - half, c.y - half, c.x + half, c.y + half)
        g = gpd.read_file(a.sam, bbox=bbox).to_crs(ALBERS)
        if not len(g):
            print(f"  {name}: NO POLYGONS in search box -- skipped", flush=True)
            continue
        g = tag_filter(g, a.min_ha, a.max_ha, a.max_compactness)
        # A classified paddock that passes the filter, so the panel shows the product working.
        g = g[g.passes_filter & g.pred.notna()].copy()
        g = g[~g.geometry.centroid.within(mask)]
        if not len(g):
            print(f"  {name}: no candidate outside the {a.min_dist_km} km mask -- skipped", flush=True)
            continue
        # Prefer a paddock near the district centre, then break ties randomly for reproducible
        # variety rather than always taking the single nearest.
        g["d"] = g.geometry.centroid.distance(c)
        pool = g.nsmallest(min(50, len(g)), "d")
        r = pool.iloc[int(rng.integers(len(pool)))]
        cen = gpd.GeoSeries([r.geometry.centroid], crs=ALBERS).to_crs("EPSG:4326").iloc[0]
        d_km = float(nvt_pts.distance(r.geometry.centroid).min()) / 1000
        rows.append({"name": name, "lat": cen.y, "lon": cen.x, "pred": r.pred,
                     "area_ha": round(float(r.area_ha), 1),
                     "nvt_dist_km": round(d_km, 1)})
        print(f"  {name}: {r.pred}, {r.area_ha:.0f} ha, nearest trial {d_km:.1f} km", flush=True)

    out = pd.DataFrame(rows)
    assert len(out), "no sites chosen"
    assert (out.nvt_dist_km >= a.min_dist_km).all(), out[out.nvt_dist_km < a.min_dist_km]
    os.makedirs(os.path.dirname(os.path.abspath(a.out_sites)), exist_ok=True)
    out.to_csv(a.out_sites, index=False)
    print(f"\nwrote {len(out)} sites -> {a.out_sites}")
    print(f"closest any site comes to an NVT trial: {out.nvt_dist_km.min()} km")


def cmd_render(a):
    import geopandas as gpd
    from shapely.geometry import Point, box

    os.makedirs(a.out_dir, exist_ok=True)
    S = pd.read_csv(a.sites)
    ftw = select_ftw(gpd.read_file(a.ftw).to_crs(ALBERS), a.ftw_label)
    sam_maps = {int(k): v for k, v in (kv.split("=", 1) for kv in a.sam)}
    years = a.ftw_years or sorted(sam_maps)
    missing = [y for y in years if y not in sam_maps]
    assert not missing, f"no --sam map given for year(s) {missing}"

    dc = None
    if not a.no_imagery:
        os.environ.setdefault("DATACUBE_CONFIG_PATH",
                              "/g/data/v10/public/modules/dea/20231204/datacube.conf")
        import datacube
        dc = datacube.Datacube(app="ftw_public_examples")

    pts = gpd.GeoDataFrame(S, geometry=[Point(xy) for xy in zip(S.lon, S.lat)],
                           crs="EPSG:4326").to_crs(ALBERS)
    for k, r in pts.iterrows():
        x, y = r.geometry.x, r.geometry.y
        aoi = box(x - a.half_m, y - a.half_m, x + a.half_m, y + a.half_m)
        rows, notes = [], []
        for year in years:
            f = ftw_for_year(ftw, year)
            f = tag_filter(f[f.intersects(aoi)].copy(), a.min_ha, a.max_ha, a.max_compactness)
            s_ = gpd.read_file(sam_maps[year], bbox=aoi.bounds).to_crs(ALBERS)
            s_ = tag_filter(s_[s_.intersects(aoi)].copy(), a.min_ha, a.max_ha, a.max_compactness)
            fn = f", median {f[f.passes_filter].area_ha.median():.0f} ha" if f.passes_filter.any() else ""
            sn = f", median {s_[s_.passes_filter].area_ha.median():.0f} ha" if s_.passes_filter.any() else ""
            notes.append(f"{year}: FTW {int(f.passes_filter.sum())}/{len(f)} | "
                         f"SAM {int(s_.passes_filter.sum())}/{len(s_)}")
            rgb, ext, date = (None, None, None)
            if dc is not None:
                try:
                    rgb, ext, date = clearest_rgb(dc, x - a.half_m, x + a.half_m,
                                                  y - a.half_m, y + a.half_m,
                                                  f"{year}-{a.season_start}", f"{year}-{a.season_end}")
                except Exception as e:
                    print(f"  imagery failed at {r['name']} {year}: {type(e).__name__}", flush=True)
            rows.append({"year": year, "x": x, "y": y, "rgb": rgb, "ext": ext, "date": date,
                         "ftw": f, "sam": s_, "ftw_note": fn, "sam_note": sn})

        sup = (f"{r['name']} \u2014 "
               f"{filter_caption(a.min_ha, a.max_ha, a.max_compactness, a.filter_mode)}")
        slug = r["name"].lower().replace(", ", "_").replace(" ", "")
        year_grid(rows, sup, os.path.join(a.out_dir, f"ftw_vs_sam_{slug}.png"),
                  a.half_m, a.filter_mode, point=False, dpi=140)
        print(f"  {k + 1}/{len(pts)} {r['name']}: " + " || ".join(notes), flush=True)
    print(f"wrote {len(pts)} PNGs to {a.out_dir}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(required=True)

    a1 = sub.add_parser("sites")
    a1.add_argument("--sam", required=True)
    a1.add_argument("--nvt", required=True, help="trial file, used ONLY as an exclusion mask")
    a1.add_argument("--out-sites", required=True)
    a1.add_argument("--min-dist-km", type=float, default=5.0)
    a1.add_argument("--search-km", type=float, default=25.0)
    a1.add_argument("--seed", type=int, default=0)
    a1.set_defaults(f=cmd_sites)

    a2 = sub.add_parser("render")
    a2.add_argument("--sites", required=True)
    a2.add_argument("--ftw", required=True)
    a2.add_argument("--sam", required=True, nargs="+", metavar="YEAR=PATH")
    a2.add_argument("--out-dir", required=True)
    a2.add_argument("--half-m", type=float, default=1000.0)
    a2.add_argument("--season-start", default="08-01")
    a2.add_argument("--season-end", default="10-15")
    a2.add_argument("--no-imagery", action="store_true")
    a2.set_defaults(f=cmd_render)

    for p in (a1, a2):
        p.add_argument("--min-ha", type=float, default=MIN_HA)
        p.add_argument("--max-ha", type=float, default=MAX_HA)
        p.add_argument("--max-compactness", type=float, default=MAX_COMPACT)
    a2.add_argument("--filter-mode", choices=["off", "dim", "drop"], default="dim")
    a2.add_argument("--ftw-label", default="field")
    a2.add_argument("--ftw-years", type=int, nargs="+", default=None)

    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
