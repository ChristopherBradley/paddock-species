#!/usr/bin/env python3
"""
Step 1 of the ALOS-2 L-band test (output/NISAR_CROPS_PLAN.md section 3.4, output/LBAND_ALOS2_PROXY.md).

`plan`  builds the request list on gadi: every (fixed 0.25 degree cell, acquisition date) pair where
        the cell holds a reviewed-good trial and a dual-pol scene covers that trial in its own season
        (day 90-350). Cells are a fixed grid (floor(lon/0.25), floor(lat/0.25)), padded by the same
        `--pad-deg` on every side, so a paddock near a cell edge is still inside the raster.
`fetch` pulls each request from Earth Engine with `computePixels`: the HH, HV and MSK mosaic of that
        date's dual-pol scenes, as a 25 m EPSG:3577 GeoTIFF snapped to a 25 m grid.

PRIVACY. What reaches Google is a fixed 0.25 degree cell and a date. No polygon, TrialCode, crop,
sowing date or yield. The user approved this design on 26 November 2026 (LBAND_ALOS2_PROXY.md
section 4). The request list is trial-derived, so it is named *_SENSITIVE.

RUN `fetch` ON copyq: gadi compute nodes have no outbound internet. Resumable, since a request whose
GeoTIFF exists is skipped. Every request writes a line to `<outdir>/status.csv` (ok, empty or fail),
because an exit code of 0 says nothing about how many requests failed.

DN to dB: gamma0 = 10 log10(DN^2) - 83.0, with DN 0 as nodata. MSK bits 0-2: 1 valid, 2 layover,
3 shadow, 4 ocean, 5 invalid. Conversion and masking happen in `lband_extract.py`, not here.
"""
import argparse
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd

COLL = "JAXA/ALOS/PALSAR-2/Level2_2/ScanSAR"
CELL = 0.25
RES = 25.0


def plan(args):
    import geopandas as gpd
    from shapely.geometry import shape

    s = pd.read_csv(args.scenes, parse_dates=["time"])
    s = s[s.Polarizations.astype(str).str.contains("HV")]
    s["geometry"] = [shape(json.loads(g)) for g in s.footprint]
    S = gpd.GeoDataFrame(s.drop(columns="footprint"), geometry="geometry", crs="EPSG:4326")
    S["date"] = S.time.dt.strftime("%Y-%m-%d")
    S["year"] = S.time.dt.year
    S["doy"] = S.time.dt.dayofyear
    S = S[(S.doy >= args.doy_start) & (S.doy <= args.doy_end)]

    P = pd.read_csv(args.coverage)
    P = P[P.n_dates >= args.min_dates]
    T = gpd.GeoDataFrame(P[["TrialCode", "Year", "lat", "lon"]],
                         geometry=gpd.points_from_xy(P.lon, P.lat), crs="EPSG:4326")
    j = gpd.sjoin(T, S[["date", "year", "geometry"]], predicate="within")
    j = j[j.year == j.Year]
    j["cx"] = np.floor(j.lon / CELL).astype(int)
    j["cy"] = np.floor(j.lat / CELL).astype(int)
    r = j[["cx", "cy", "date"]].drop_duplicates().sort_values(["date", "cx", "cy"])
    assert "SENSITIVE" in os.path.basename(args.requests)
    r.to_csv(args.requests, index=False)
    print(f"{P.TrialCode.nunique()} trials with >= {args.min_dates} dates -> {len(r)} cell-dates, "
          f"{r.date.nunique()} dates, {r[['cx', 'cy']].drop_duplicates().shape[0]} cells "
          f"-> {args.requests}")


def grid_for_cell(cx, cy, pad):
    """25 m EPSG:3577 grid covering the padded cell, snapped outward to multiples of 25 m."""
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3577", always_xy=True)
    lon0, lat0 = cx * CELL - pad, cy * CELL - pad
    lon1, lat1 = (cx + 1) * CELL + pad, (cy + 1) * CELL + pad
    lons = np.linspace(lon0, lon1, 21)
    lats = np.linspace(lat0, lat1, 21)
    edge_lon = np.r_[lons, np.full(21, lon1), lons[::-1], np.full(21, lon0)]
    edge_lat = np.r_[np.full(21, lat0), lats, np.full(21, lat1), lats[::-1]]
    x, y = tr.transform(edge_lon, edge_lat)
    x0, x1 = np.floor(min(x) / RES) * RES, np.ceil(max(x) / RES) * RES
    y0, y1 = np.floor(min(y) / RES) * RES, np.ceil(max(y) / RES) * RES
    return x0, y1, int(round((x1 - x0) / RES)), int(round((y1 - y0) / RES))


def fetch(args):
    import ee

    email = json.load(open(args.key))["client_email"]
    ee.Initialize(ee.ServiceAccountCredentials(email, args.key), project=args.project,
                  opt_url="https://earthengine-highvolume.googleapis.com")
    r = pd.read_csv(args.requests)
    i, n = (int(v) for v in args.shard.split("/"))
    r = r.iloc[i::n]
    os.makedirs(args.outdir, exist_ok=True)
    todo = [t for t in r.itertuples()
            if not os.path.exists(os.path.join(args.outdir, f"{t.date}_{t.cx}_{t.cy}.tif"))]
    if args.limit:
        todo = todo[:args.limit]
    print(f"{len(r)} requests in shard {i}/{n}, {len(todo)} to fetch", flush=True)
    status_path = os.path.join(args.outdir, "status.csv")
    lock = threading.Lock()
    if not os.path.exists(status_path):
        with open(status_path, "w") as fh:
            fh.write("date,cx,cy,status,mb,seconds,valid_frac,error\n")

    base = (ee.ImageCollection(COLL)
            .filter(ee.Filter.listContains("Polarizations", "HV")))

    def one(t):
        out = os.path.join(args.outdir, f"{t.date}_{t.cx}_{t.cy}.tif")
        x0, y1, w, h = grid_for_cell(t.cx, t.cy, args.pad_deg)
        pad = args.pad_deg
        cell = ee.Geometry.Rectangle([t.cx * CELL - pad, t.cy * CELL - pad,
                                      (t.cx + 1) * CELL + pad, (t.cy + 1) * CELL + pad])
        d0 = pd.Timestamp(t.date)
        col = (base.filterBounds(cell)
               .filterDate(d0.strftime("%Y-%m-%d"), (d0 + pd.Timedelta(days=1)).strftime("%Y-%m-%d"))
               .select(["HH", "HV", "MSK"]))
        img = col.mosaic().toUint16()
        req = {"expression": img, "fileFormat": "GEO_TIFF",
               "grid": {"crsCode": "EPSG:3577",
                        "affineTransform": {"scaleX": RES, "shearX": 0, "translateX": x0,
                                            "shearY": 0, "scaleY": -RES, "translateY": y1},
                        "dimensions": {"width": w, "height": h}}}
        t0 = time.time()
        err, status, mb, vf = "", "fail", 0.0, np.nan
        for attempt in range(4):
            try:
                b = ee.data.computePixels(req)
                tmp = out + ".part"
                with open(tmp, "wb") as fh:
                    fh.write(b)
                import rasterio
                with rasterio.open(tmp) as src:
                    msk = src.read(3)
                vf = float(((msk & 7) == 1).mean())
                os.replace(tmp, out)
                mb, status, err = len(b) / 1e6, ("ok" if vf > 0 else "empty"), ""
                break
            except Exception as e:                       # retried, then recorded, never hidden
                err = f"{type(e).__name__}: {str(e)[:200]}".replace(",", ";").replace("\n", " ")
                time.sleep(5 * 2 ** attempt)
        with lock:
            with open(status_path, "a") as fh:
                fh.write(f"{t.date},{t.cx},{t.cy},{status},{mb:.2f},{time.time() - t0:.1f},"
                         f"{vf:.4f},{err}\n")
        return status

    counts, t00 = {}, time.time()
    with ThreadPoolExecutor(args.workers) as ex:
        futs = [ex.submit(one, t) for t in todo]
        for k, f in enumerate(as_completed(futs), 1):
            st = f.result()
            counts[st] = counts.get(st, 0) + 1
            if k % 50 == 0 or k == len(futs):
                el = time.time() - t00
                print(f"[{k}/{len(futs)}] {counts} | {el / k:.2f} s/request wall, "
                      f"{el / 3600:.2f} h", flush=True)
            if k == 40 and counts.get("fail", 0) > 20:
                print("ABORT: more than half of the first 40 requests failed", flush=True)
                ex.shutdown(wait=False, cancel_futures=True)
                raise SystemExit(1)
    print(f"done: {counts} in {(time.time() - t00) / 3600:.2f} h -> {args.outdir}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("plan")
    p.add_argument("--scenes", required=True)
    p.add_argument("--coverage", required=True, help="lband_coverage_per_trial_SENSITIVE.csv")
    p.add_argument("--requests", required=True)
    p.add_argument("--min-dates", type=int, default=1)
    p.add_argument("--doy-start", type=int, default=90)
    p.add_argument("--doy-end", type=int, default=350)
    f = sub.add_parser("fetch")
    f.add_argument("--requests", required=True)
    f.add_argument("--outdir", required=True)
    f.add_argument("--pad-deg", type=float, default=0.02)
    f.add_argument("--workers", type=int, default=6)
    f.add_argument("--limit", type=int, default=0)
    f.add_argument("--shard", default="0/1")
    f.add_argument("--key", default="/home/147/cb8590/gee-uploader-key.json")
    f.add_argument("--project", default="ee-christopher-bradley")
    args = ap.parse_args()
    plan(args) if args.cmd == "plan" else fetch(args)


if __name__ == "__main__":
    main()
