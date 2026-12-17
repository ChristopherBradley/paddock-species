#!/usr/bin/env python
"""High-resolution image chips around the sample points (Esri World Imagery), with capture metadata.

One export request per chip (no tile harvesting): a square of --half-m around the point in Australian
Albers (EPSG:3577), requested from the World_Imagery MapServer export in Web Mercator (the server
refuses to reproject large exports to Albers) and warped locally onto a 0.5 m Albers grid. The
capture date, resolution and provider at the point come from the service's own metadata layers
(30 cm, 60 cm and 1.2 m resolution metadata, layers 9-11), so every chip carries its date.

Licence: Esri Master License Agreement, World Imagery "Uses Permitted" (tracing allowed; screenshots in
papers with the credit "Source: Esri, Vantor, Earthstar Geographics, and the GIS User Community").
See output/DIGITISED_OUTLINES_PILOT.md for the verdict and the pages still to be read by hand.

    fetch_chips.py --points sample_points.csv --out DIR [--which pilot|main|all] [--half-m 1000]
                   [--res 0.5] [--limit N]

Writes DIR/chips/<pid>.tif (JPEG-compressed RGB GeoTIFF, EPSG:3577) and DIR/chips.csv. Skips chips that
already exist. Needs the internet: login node for a handful, copyq for a batch.
"""
import argparse
import io
import json
import math
import os
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

EXPORT = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export"
META = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/{L}/query"
META_LAYERS = {9: "30cm", 10: "60cm", 11: "1.2m"}
UA = "Mozilla/5.0 (research; field outline check)"


def get(url, params, kind="json", tries=5, fail_fast_500=False):
    for k in range(tries):
        try:
            r = requests.get(url, params=params, timeout=120, headers={"User-Agent": UA})
            if r.status_code == 200:
                if kind == "json":
                    return r.json()
                if r.headers.get("Content-Type", "").startswith("image"):
                    return r.content
                raise RuntimeError(f"not an image: {r.headers.get('Content-Type')} {r.text[:200]}")
            raise RuntimeError(f"HTTP {r.status_code}")
        except Exception as e:
            if fail_fast_500 and "HTTP 500" in str(e) and k >= 1:
                raise
            if k == tries - 1:
                raise
            print(f"   retry {k + 1}: {e}", flush=True)
            time.sleep(5 * 2 ** k)


def metadata(x, y):
    out = {}
    for L, name in META_LAYERS.items():
        d = get(META.format(L=L), dict(geometry=f"{x},{y}", geometryType="esriGeometryPoint",
                                         inSR=3577, spatialRel="esriSpatialRelIntersects",
                                         outFields="SRC_DATE,SRC_RES,SRC_ACC,NICE_DESC",
                                         returnGeometry="false", f="json"))
        f = (d or {}).get("features") or []
        if f:
            a = f[0]["attributes"]
            out[name] = dict(date=str(a.get("SRC_DATE")), res=a.get("SRC_RES"),
                             acc=a.get("SRC_ACC"), src=a.get("NICE_DESC"))
    return out


def fetch_chip(x, y, half, res, merc_px, path):
    import rasterio
    from pyproj import Transformer
    from rasterio.io import MemoryFile
    from rasterio.transform import from_bounds, from_origin
    from rasterio.warp import Resampling, reproject

    t = Transformer.from_crs("EPSG:3577", "EPSG:3857", always_xy=True)
    m = 30.0                                   # margin so the warp has data at the corners
    cx = [x - half - m, x + half + m, x - half - m, x + half + m]
    cy = [y - half - m, y - half - m, y + half + m, y + half + m]
    mx, my = t.transform(cx, cy)
    x0, x1, y0, y1 = min(mx), max(mx), min(my), max(my)
    # The export only works at or above the native pixel size of the deepest cached zoom level at
    # that place (level 18 = 0.597 m, level 17 = 1.194 m in Mercator units; a finer request is HTTP
    # 500), so the request is sized in Mercator pixels, rounded down so pixels are never finer, and
    # split in 2 x 2 quadrants of at most 2048 px (larger single exports also fail at some places).
    w = 2 * int(min(2048, math.floor((x1 - x0) / merc_px / 2)))
    h = 2 * int(min(2048, math.floor((y1 - y0) / merc_px / 2)))
    px = py = max((x1 - x0) / w, (y1 - y0) / h)
    x1, y0 = x0 + w * px, y1 - h * py
    arr = np.zeros((3, h, w), np.uint8)
    for qi in (0, 1):
        for qj in (0, 1):
            c0, r0 = qj * w // 2, qi * h // 2
            bx0, bx1 = x0 + c0 * px, x0 + (c0 + w // 2) * px
            by1 = y1 - r0 * py
            by0 = y1 - (r0 + h // 2) * py
            img = get(EXPORT, dict(bbox=f"{bx0},{by0},{bx1},{by1}", bboxSR=3857, imageSR=3857,
                                   size=f"{w // 2},{h // 2}", format="jpg", f="image"),
                      kind="image", fail_fast_500=True)
            with MemoryFile(img) as mf, mf.open() as s:
                arr[:, r0:r0 + h // 2, c0:c0 + w // 2] = s.read()[:3]
    n = int(round(2 * half / res))
    dst = np.zeros((3, n, n), np.uint8)
    reproject(arr, dst, src_transform=from_bounds(x0, y0, x1, y1, arr.shape[2], arr.shape[1]),
              src_crs="EPSG:3857", dst_transform=from_origin(x - half, y + half, res, res),
              dst_crs="EPSG:3577", resampling=Resampling.bilinear)
    tmp = path + ".part"
    with rasterio.open(tmp, "w", driver="GTiff", width=n, height=n, count=3, dtype="uint8",
                       crs="EPSG:3577", transform=from_origin(x - half, y + half, res, res),
                       compress="jpeg", jpeg_quality=90, photometric="ycbcr", tiled=True) as d:
        d.write(dst)
    os.replace(tmp, path)
    return w, h


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--points", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--which", choices=["pilot", "main", "all"], default="pilot")
    ap.add_argument("--half-m", type=float, default=1000.0)
    ap.add_argument("--res", type=float, default=0.5)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--pause", type=float, default=2.0, help="seconds between chips")
    a = ap.parse_args()
    p = pd.read_csv(a.points)
    if a.which != "all":
        p = p[p[a.which]]
    if a.limit:
        p = p.head(a.limit)
    os.makedirs(os.path.join(a.out, "chips"), exist_ok=True)
    log = os.path.join(a.out, "chips.csv")
    done = set()
    if os.path.exists(log):
        L = pd.read_csv(log)
        done = set(L[L.status == "ok"].pid)
    n_ok = n_fail = 0
    for r in p.itertuples():
        path = os.path.join(a.out, "chips", f"{r.pid}.tif")
        if r.pid in done and os.path.exists(path):
            continue
        try:
            md = metadata(r.x, r.y)
            # Esri caches some places only to ~1 m (zoom 17); a finer export there is HTTP 500.
            for res, merc_px in ((a.res, 0.6), (1.0, 1.2)):
                try:
                    w, h = fetch_chip(r.x, r.y, a.half_m, res, merc_px, path)
                    break
                except RuntimeError as e:
                    if "HTTP 500" not in str(e) or res == 1.0:
                        raise
                    print(f"   {r.pid}: no zoom-18 cache here, falling back to 1.0 m", flush=True)
            best = md.get("60cm") or md.get("30cm") or md.get("1.2m") or {}
            row = dict(pid=r.pid, state=r.state, x=r.x, y=r.y, half_m=a.half_m, res_m=res,
                       request_px=f"{w}x{h}", capture_date=best.get("date"),
                       src_res_m=best.get("res"), provider=best.get("src"),
                       meta_json=json.dumps(md), fetched_utc=datetime.now(timezone.utc)
                       .strftime("%Y-%m-%dT%H:%M:%SZ"), status="ok")
            n_ok += 1
            print(f"Saved: {path} {best.get('date')} {best.get('res')} m {best.get('src')}",
                  flush=True)
        except Exception as e:
            row = dict(pid=r.pid, state=r.state, x=r.x, y=r.y, half_m=a.half_m, res_m=np.nan,
                       request_px="", capture_date="", src_res_m=np.nan, provider="",
                       meta_json="", fetched_utc="", status=f"FAILED {e}"[:200])
            n_fail += 1
            print(f"FAILED {r.pid}: {e}", flush=True)
        pd.DataFrame([row]).to_csv(log, mode="a", header=not os.path.exists(log), index=False)
        time.sleep(a.pause)
    print(f"done: {n_ok} fetched, {n_fail} failed, {len(done)} already there")
    if n_fail:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
