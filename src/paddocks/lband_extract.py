#!/usr/bin/env python3
"""
Steps 2 and 3 of the ALOS-2 L-band test (output/NISAR_CROPS_PLAN.md section 3.4).

Step 2, paddock medians. Mirrors `s1_extract.py` so L-band describes the same ground as the
Sentinel-2 and Sentinel-1 features:
  * the same chosen polygon per trial, from the review package by `poly_id`
  * eroded by one 25 m pixel (`--erode-m 25`), so a pixel straddling the boundary is dropped.
    Sentinel-1 used 10 m at 10 m pixels. If erosion empties a small polygon the unbuffered
    polygon is used and `eroded` is recorded as 0.
  * the median in dB over valid pixels, for HH, HV and HV-HH
Valid means MSK bits 0-2 equal 1 (not layover, shadow, ocean or invalid) and DN > 0 in both
bands. gamma0 dB = 20 log10(DN) - 83.0, the catalogue's 10 log10(DN^2) - 83.0.

Acquisitions whose paddock median is implausible are dropped and counted. The NISAR tree test
found windows that passed the mask but held empty data near -150 dB.

Step 3, season features. Revisit is sparse (median 6 dates on covered trials, against about 50
Sentinel-2 dates), so the 13 twenty-day bins would be mostly empty. Instead, per trial over day
90-350 of its own season: median, maximum, minimum and range of HH, HV and HV-HH, plus the number
of acquisitions. That is 13 columns. A second set adds the HH, HV and HV-HH of the acquisition
nearest day 260 within day 230-290, around canola flowering and cereal heading.

Both outputs are keyed by TrialCode and must be named *_SENSITIVE.
"""
import argparse
import glob
import os
import re
from collections import defaultdict

import numpy as np
import pandas as pd

CELL = 0.25
VARS = ["hh", "hv", "hvhh"]


def extract(args):
    import geopandas as gpd
    import rasterio
    from rasterio.features import geometry_mask
    from rasterio.windows import from_bounds

    rev = pd.read_csv(args.reviewed)
    good = set(rev.loc[rev.usable.astype(bool), "TrialCode"])
    T = gpd.read_file(args.review_gpkg, layer="trials")
    R = gpd.read_file(args.review_gpkg, layer="review").to_crs("EPSG:3577")
    geom_by_poly = dict(zip(R.poly_id, R.geometry))
    P = pd.read_csv(args.coverage)
    P = P[(P.n_dates >= 1) & P.TrialCode.isin(good)]
    T = T[["TrialCode", "poly_id"]].drop_duplicates("TrialCode").merge(
        P[["TrialCode", "Year", "lat", "lon"]], on="TrialCode")
    T["cx"] = np.floor(T.lon / CELL).astype(int)
    T["cy"] = np.floor(T.lat / CELL).astype(int)
    print(f"{len(T)} reviewed-good trials with L-band coverage")

    files = defaultdict(list)
    pat = re.compile(r"(\d{4}-\d{2}-\d{2})_(-?\d+)_(-?\d+)\.tif$")
    for f in glob.glob(os.path.join(args.cells, "*.tif")):
        m = pat.search(os.path.basename(f))
        if m:
            files[(int(m.group(2)), int(m.group(3)))].append((pd.Timestamp(m.group(1)), f))
    print(f"{sum(len(v) for v in files.values())} cell rasters over {len(files)} cells")

    rows, n_implaus, n_lowpx, n_nofile, n_noerode = [], 0, 0, 0, 0
    for r in T.itertuples():
        g = geom_by_poly.get(r.poly_id)
        if g is None:
            continue
        e = g.buffer(-args.erode_m)
        eroded = 1
        if e.is_empty or e.area <= 0:
            e, eroded = g, 0
            n_noerode += 1
        cand = [(t, f) for t, f in files.get((r.cx, r.cy), [])
                if t.year == r.Year and args.doy_start <= t.dayofyear <= args.doy_end]
        if not cand:
            n_nofile += 1
            continue
        for t, f in sorted(cand):
            with rasterio.open(f) as src:
                b = e.bounds
                win = from_bounds(*b, transform=src.transform).round_offsets().round_lengths()
                if win.width < 1 or win.height < 1:
                    continue
                hh, hv, msk = src.read(window=win, boundless=True, fill_value=0)
                wt = src.window_transform(win)
            inside = geometry_mask([e], out_shape=hh.shape, transform=wt, invert=True)
            n_px = int(inside.sum())
            ok = inside & ((msk & 7) == 1) & (hh > 0) & (hv > 0)
            if ok.sum() < args.min_px:
                n_lowpx += 1
                continue
            hh_db = 20 * np.log10(hh[ok].astype(float)) - 83.0
            hv_db = 20 * np.log10(hv[ok].astype(float)) - 83.0
            mh, mv = float(np.median(hh_db)), float(np.median(hv_db))
            if not (-40 <= mh <= 5 and -45 <= mv <= 0):
                n_implaus += 1
                continue
            rows.append({"TrialCode": r.TrialCode, "time": t.strftime("%Y-%m-%d"),
                         "hh_pad_median": mh, "hv_pad_median": mv,
                         "hvhh_pad_median": float(np.median(hv_db - hh_db)),
                         "n_px_paddock": n_px, "n_clear_px": int(ok.sum()),
                         "paddock_ha": float(g.area / 1e4), "eroded": eroded})
    out = pd.DataFrame(rows)
    assert "SENSITIVE" in os.path.basename(args.ts_out)
    out.to_csv(args.ts_out, index=False)
    print(f"{len(out)} trial-dates for {out.TrialCode.nunique()} trials -> {args.ts_out}")
    print(f"  dropped: implausible median {n_implaus}, < {args.min_px} valid px {n_lowpx}; "
          f"trials with no raster {n_nofile}; erosion emptied polygon {n_noerode}")
    if len(out):
        print(out[["hh_pad_median", "hv_pad_median", "hvhh_pad_median"]].describe()
              .round(2).to_string())
    return out


def features(ts, args):
    ts = ts.copy()
    # Same clear-fraction rule the Sentinel loaders apply (train_species.load).
    ts = ts[ts.n_clear_px / ts.n_px_paddock.clip(lower=1) >= 0.5]
    ts["doy"] = pd.to_datetime(ts.time).dt.dayofyear
    out = {}
    for tc, g in ts.groupby("TrialCode"):
        d = {"lb_n_acq": len(g)}
        for v in VARS:
            a = g[f"{v}_pad_median"].values
            d[f"lb_{v}_med"] = np.median(a)
            d[f"lb_{v}_max"] = a.max()
            d[f"lb_{v}_min"] = a.min()
            d[f"lb_{v}_rng"] = a.max() - a.min()
        w = g[(g.doy >= 230) & (g.doy <= 290)]
        for v in VARS:
            d[f"lbflw_{v}"] = np.nan
        if len(w):
            k = (w.doy - 260).abs().idxmin()
            for v in VARS:
                d[f"lbflw_{v}"] = w.loc[k, f"{v}_pad_median"]
        out[tc] = d
    F = pd.DataFrame.from_dict(out, orient="index")
    F.index.name = "TrialCode"
    assert "SENSITIVE" in os.path.basename(args.feat_out)
    F.to_csv(args.feat_out)
    n = F.lb_n_acq
    print(f"features for {len(F)} trials -> {args.feat_out}")
    print(f"  acquisitions per trial: median {n.median():.0f}, >=3 {int((n >= 3).sum())}; "
          f"with a day 230-290 value {int(F.lbflw_hv.notna().sum())}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cells", required=True)
    ap.add_argument("--coverage", required=True)
    ap.add_argument("--review-gpkg", required=True)
    ap.add_argument("--reviewed", required=True)
    ap.add_argument("--ts-out", required=True)
    ap.add_argument("--feat-out", required=True)
    ap.add_argument("--erode-m", type=float, default=25.0)
    ap.add_argument("--min-px", type=int, default=10)
    ap.add_argument("--doy-start", type=int, default=90)
    ap.add_argument("--doy-end", type=int, default=350)
    args = ap.parse_args()
    features(extract(args), args)


if __name__ == "__main__":
    main()
