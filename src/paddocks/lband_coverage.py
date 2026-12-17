#!/usr/bin/env python3
"""
Step 0 of the ALOS-2 L-band test (output/NISAR_CROPS_PLAN.md section 3.4): how many PALSAR-2
ScanSAR acquisitions fall on each NVT trial between day 90 and day 350 of its season.

PRIVACY. The Earth Engine query is one Australia-wide box, the same for every run. No trial
geometry, TrialCode, crop, date or yield goes to Google. The footprints come back to gadi and
the trial intersection happens here. Scene metadata is public, so `--scenes-out` is not
sensitive; `--per-trial-out` is keyed by TrialCode and must be named *_SENSITIVE.

Two passes:
  1. `--fetch`: list every scene of JAXA/ALOS/PALSAR-2/Level2_2/ScanSAR in the box and year
     range, with its footprint, pass direction, beam and incidence range, into `--scenes-out`.
  2. Count, per trial, the distinct acquisition DATES whose footprint contains the trial point
     and whose day of year lies in [doy-start, doy-end]. Adjacent frames of one pass overlap,
     so counting scenes rather than dates would double-count.

Gate (from the plan): median trial-season >= 3 acquisitions AND >= 80 % of the fixed test
rows have >= 1. The script prints both numbers; it does not decide.
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

COLL = "JAXA/ALOS/PALSAR-2/Level2_2/ScanSAR"
AUS_BOX = [112.0, -44.0, 154.0, -10.0]
PROPS = ["system:time_start", "PassDirection", "BeamID", "ObservationMode",
         "IncAngleNearRange", "IncAngleFarRange", "RSP_Path_Number", "RSP_Frame_Number",
         "Polarizations"]


def fetch(args):
    import ee
    email = json.load(open(args.key))["client_email"]
    ee.Initialize(ee.ServiceAccountCredentials(email, args.key), project=args.project)
    box = ee.Geometry.Rectangle(AUS_BOX)
    rows = []
    for y in range(args.year_start, args.year_end + 1):
        c = (ee.ImageCollection(COLL).filterBounds(box)
             .filterDate(f"{y}-01-01", f"{y + 1}-01-01"))
        fc = ee.FeatureCollection(c.map(
            lambda im: ee.Feature(im.geometry(), im.toDictionary(PROPS))
            .set("id", im.get("system:index"))))
        feats = fc.getInfo()["features"]
        for f in feats:
            p = f["properties"]
            p["footprint"] = json.dumps(f["geometry"])
            rows.append(p)
        print(f"{y}: {len(feats)} scenes", flush=True)
    s = pd.DataFrame(rows)
    s["time"] = pd.to_datetime(s["system:time_start"], unit="ms")
    s = s.drop(columns=["system:time_start"]).sort_values("time")
    os.makedirs(os.path.dirname(os.path.abspath(args.scenes_out)), exist_ok=True)
    s.to_csv(args.scenes_out, index=False)
    print(f"{len(s)} scenes -> {args.scenes_out}")


def count(args):
    import geopandas as gpd
    from shapely.geometry import shape

    s = pd.read_csv(args.scenes_out, parse_dates=["time"])
    s["geometry"] = [shape(json.loads(g)) for g in s.footprint]
    S = gpd.GeoDataFrame(s.drop(columns="footprint"), geometry="geometry", crs="EPSG:4326")
    S["date"] = S.time.dt.normalize()
    S["year"] = S.time.dt.year
    S["doy"] = S.time.dt.dayofyear
    print(f"{len(S)} scenes, {S.date.nunique()} distinct dates, "
          f"{S.time.min():%Y-%m-%d} to {S.time.max():%Y-%m-%d}")
    print("observation modes:", S.ObservationMode.value_counts().to_dict())
    # The collection mixes dual-pol (HH+HV) and HH-only scenes. HV is the band the plan
    # expects to carry the crop signal, so an HH-only date does not count as coverage.
    hv = S.Polarizations.astype(str).str.contains("HV")
    print(f"dual-pol (HV present): {int(hv.sum())} of {len(S)} scenes")
    S = S[hv]

    lab = pd.read_csv(args.labeled).drop_duplicates("TrialCode")
    keep = pd.read_csv(args.keep)[["TrialCode"]]
    test = set(pd.read_csv(args.test_keep).TrialCode)
    T = keep.merge(lab[["TrialCode", "Year", "lat", "lon", "state", "crop"]], on="TrialCode")
    T = gpd.GeoDataFrame(T, geometry=gpd.points_from_xy(T.lon, T.lat), crs="EPSG:4326")
    print(f"{len(T)} reviewed-good trials, {len(test & set(T.TrialCode))} fixed test rows")

    W = S[(S.doy >= args.doy_start) & (S.doy <= args.doy_end)]
    j = gpd.sjoin(T[["TrialCode", "Year", "geometry"]], W[["date", "year", "doy",
                  "PassDirection", "BeamID", "geometry"]], predicate="within")
    j = j[j.year == j.Year]
    per = j.groupby("TrialCode").agg(
        n_dates=("date", "nunique"),
        n_asc=("PassDirection", lambda v: int((v == "Ascending").sum())),
        n_desc=("PassDirection", lambda v: int((v == "Descending").sum())),
        first_doy=("doy", "min"), last_doy=("doy", "max"))
    T = T.drop(columns="geometry").merge(per, on="TrialCode", how="left")
    T["n_dates"] = T.n_dates.fillna(0).astype(int)
    T["is_test"] = T.TrialCode.isin(test)
    if args.per_trial_out:
        assert "SENSITIVE" in os.path.basename(args.per_trial_out)
        T.to_csv(args.per_trial_out, index=False)

    def summ(g):
        n = g.n_dates
        return pd.Series({"trials": len(g), "median": n.median(),
                          "p25": n.quantile(.25), "p75": n.quantile(.75),
                          ">=1 %": 100 * (n >= 1).mean(), ">=3 %": 100 * (n >= 3).mean()})

    by_year = T.groupby("Year").apply(summ)
    by_state = T.groupby("state").apply(summ)
    allr = summ(T)
    testr = summ(T[T.is_test])
    print("\nby year\n", by_year.round(1).to_string())
    print("\nby state\n", by_state.round(1).to_string())
    print("\nall reviewed-good\n", allr.round(1).to_string())
    print("\nfixed test rows\n", testr.round(1).to_string())
    gate1 = allr["median"] >= 3
    gate2 = testr[">=1 %"] >= 80
    print(f"\nGATE: median >= 3: {gate1} ({allr['median']:.1f}); "
          f"test rows with >= 1: {gate2} ({testr['>=1 %']:.1f} %)")
    if args.summary_out:
        with open(args.summary_out, "w") as fh:
            json.dump({"by_year": by_year.reset_index().to_dict("records"),
                       "by_state": by_state.reset_index().to_dict("records"),
                       "all": allr.to_dict(), "test": testr.to_dict(),
                       "gate_median": bool(gate1), "gate_test": bool(gate2)},
                      fh, indent=1, default=float)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--key", default="/home/147/cb8590/gee-uploader-key.json")
    ap.add_argument("--project", default="ee-christopher-bradley")
    ap.add_argument("--year-start", type=int, default=2017)
    ap.add_argument("--year-end", type=int, default=2024)
    ap.add_argument("--scenes-out", required=True)
    ap.add_argument("--labeled")
    ap.add_argument("--keep")
    ap.add_argument("--test-keep")
    ap.add_argument("--doy-start", type=int, default=90)
    ap.add_argument("--doy-end", type=int, default=350)
    ap.add_argument("--per-trial-out")
    ap.add_argument("--summary-out")
    args = ap.parse_args()
    if args.fetch:
        fetch(args)
    if args.labeled:
        count(args)


if __name__ == "__main__":
    main()
