#!/usr/bin/env python3
"""
Sentinel-2 backdrop per review window: median of clear observations, 1 Aug - 31 Oct 2024, at 10 m
in EPSG:3577, over the window plus a 1 km halo. Bands red, green, blue, nir_1 (uint16 NBART).
Clear = oa_fmask 1. Runs in John's geospatenv (datacube 1.8).

    python backdrop.py [--only w01 w02]
Writes OUT/backdrop/<wid>_s2_2024.tif.
"""
import argparse
import os
import time

import numpy as np

OUT = "/scratch/xe2/cb8590/paddock-species-data/derived/v6_review/alt_methods"
HALO = 1000.0
BANDS = ["nbart_red", "nbart_green", "nbart_blue", "nbart_nir_1"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--time", nargs=2, default=["2024-08-01", "2024-10-31"])
    args = ap.parse_args()
    import datacube
    import geopandas as gpd
    import rasterio
    from rasterio.transform import from_origin
    dc = datacube.Datacube(app="field_matching_backdrop")
    win = gpd.read_file(f"{OUT}/windows.geojson")
    os.makedirs(f"{OUT}/backdrop", exist_ok=True)
    for _, r in win.iterrows():
        if args.only and r.wid not in args.only:
            continue
        out = f"{OUT}/backdrop/{r.wid}_s2_2024.tif"
        if os.path.exists(out):
            continue
        t = time.time()
        x0, y0, x1, y1 = r.geometry.bounds
        x0, y0, x1, y1 = x0 - HALO, y0 - HALO, x1 + HALO, y1 + HALO
        ds = dc.load(product=["ga_s2am_ard_3", "ga_s2bm_ard_3", "ga_s2cm_ard_3"],
                     measurements=BANDS + ["oa_fmask"], x=(x0, x1), y=(y0, y1), crs="EPSG:3577",
                     output_crs="EPSG:3577", resolution=(-10, 10), time=tuple(args.time),
                     group_by="solar_day", skip_broken_datasets=True, resampling="nearest")
        if len(ds.time) == 0:
            print(f"{r.wid}: no scenes", flush=True)
            continue
        clear = (ds.oa_fmask == 1)
        # keep scenes that are mostly clear over the window, then a per-pixel median
        frac = clear.mean(("x", "y")).values
        ok = frac >= 0.6
        if ok.sum() < 3:
            ok = frac >= np.sort(frac)[-min(3, len(frac))]
        arr = []
        for b in BANDS:
            v = ds[b].where(clear & (ds[b] > 0)).isel(time=np.nonzero(ok)[0])
            arr.append(np.nan_to_num(v.median("time").values, nan=0).astype("uint16"))
        arr = np.stack(arr)
        # exact window grid: dc.load snaps to the 10 m grid, so take its own coordinates
        xs, ys = ds.x.values, ds.y.values
        tr = from_origin(xs.min() - 5, ys.max() + 5, 10, 10)
        with rasterio.open(out, "w", driver="GTiff", height=arr.shape[1], width=arr.shape[2], count=4,
                           dtype="uint16", crs="EPSG:3577", transform=tr, compress="deflate") as f:
            f.write(arr)
            f.descriptions = tuple(BANDS)
        print(f"{r.wid}: {int(ok.sum())} of {len(ds.time)} scenes, {time.time() - t:.0f}s -> {out}", flush=True)


if __name__ == "__main__":
    main()
