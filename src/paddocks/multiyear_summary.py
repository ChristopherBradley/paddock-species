#!/usr/bin/env python3
"""
One aggregate summary of the nine national 9 km maps (2017-2025): the numbers behind the
manuscript's Table 1 and Table 8, the ABARES state comparison for every season, and the
diagnosis of 2017's excess polygons.

CLASSIFIED means `pred` is set and `abstain_reason` is empty or `no_crop_shape`, the same
definition the 2024 manuscript totals use (`--count-as-classified no_crop_shape` in the ABS job).

STATE TOTALS. Each classified polygon is assigned to the state containing its centroid (SA2 2021
boundaries dissolved to STE_NAME21). ABARES rows are matched on crop_year == map season, the
convention the ABS/ABARES table in the manuscript already uses, and rows whose status says
forecast are dropped.

2017. The per-tile polygon count of each season is divided by the median count of that tile over
the other eight seasons. If 2017's excess is fragmentation from a sparse Sentinel-2 series, the
ratio should be high almost everywhere, sit mostly in sub-5 ha polygons, and come with fewer
clear observations per polygon.

Aggregate only: no trial data is read.

    python3 multiyear_summary.py --out ../../output/MULTIYEAR_NATIONAL_SUMMARY.md \
        --tile-csv $D/multiyear/tile_counts.csv
"""
import argparse
import os

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
YEARS = [2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
CROPS = ["Canola", "Cereal", "Legume"]
COLS = ["area_ha", "abstain_reason", "pred", "n_obs", "stub"]


def final_path(y):
    return f"{D}/national{y}_9km/national_{y}_crops_final.gpkg"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tile-csv", required=True)
    ap.add_argument("--sa2", default=f"{D}/abs/SA2_2021_AUST_GDA2020.shp")
    ap.add_argument("--abares", default=f"{D}/abs/abares_state_area.csv")
    args = ap.parse_args()

    states = gpd.read_file(args.sa2)[["STE_NAME21", "geometry"]]
    states = states[states.geometry.notna()].dissolve("STE_NAME21").reset_index().to_crs(3577)

    rows, state_rows, tiles = [], [], []
    for y in YEARS:
        f = final_path(y)
        g = pyogrio.read_dataframe(f, layer="crops", columns=COLS)
        g["abstain_reason"] = g["abstain_reason"].fillna("")
        cls = g["pred"].isin(CROPS) & g["abstain_reason"].isin(["", "no_crop_shape"])
        c = g[cls]
        area = c.groupby("pred")["area_ha"].sum().reindex(CROPS, fill_value=0.0)
        rows.append(dict(
            season=y, polygons=len(g), classified=int(cls.sum()),
            good=int((g["pred"].isin(CROPS) & (g["abstain_reason"] == "")).sum()),
            classified_area_mha=area.sum() / 1e6,
            **{f"share_{k.lower()}": 100 * area[k] / area.sum() for k in CROPS},
            below_5ha=int((g["abstain_reason"] == "area_below_min").sum()),
            no_crop_signal=int((g["abstain_reason"] == "no_crop_signal").sum()),
            too_few_obs=int((g["abstain_reason"] == "too_few_observations").sum()),
            blob=int((g["abstain_reason"] == "unsegmented_blob").sum()),
            median_area_ha=float(g["area_ha"].median()),
            median_n_obs=float(g["n_obs"].median()),
            size_gb=os.path.getsize(f) / 1e9))
        tiles.append(g.groupby(g["stub"].str.replace(r"_\d{4}_", "_", regex=True)).size().rename(y))  # stubs embed the season

        # state totals from classified-polygon centroids
        cg = c.index.to_numpy()
        geo = pyogrio.read_dataframe(f, layer="crops", columns=[], fid_as_index=False)
        pts = gpd.GeoDataFrame(c[["pred", "area_ha"]].reset_index(drop=True),
                               geometry=geo.geometry.iloc[cg].centroid.reset_index(drop=True),
                               crs=geo.crs)
        del geo
        j = gpd.sjoin(pts, states, predicate="within", how="left")
        s = j.groupby(["STE_NAME21", "pred"])["area_ha"].sum().rename("map_ha").reset_index()
        s["season"] = y
        state_rows.append(s)
        print(f"{y}: {len(g):,} polygons, {int(cls.sum()):,} classified", flush=True)

    T = pd.DataFrame(rows)
    S = pd.concat(state_rows, ignore_index=True).rename(columns={"STE_NAME21": "state", "pred": "group"})

    # ---- ABARES state comparison ----
    B = pd.read_csv(args.abares)
    B = B[~B["status"].astype(str).str.strip().str.lower().isin(["f", "forecast"])]  # f = forecast
    B = B[B.state != "Australia"].groupby(["state", "group", "crop_year"])["area_ha"].sum().reset_index()
    B = B.rename(columns={"crop_year": "season", "area_ha": "abares_ha"})
    SB = S.merge(B, on=["state", "group", "season"], how="inner")
    SB = SB[SB.abares_ha > 0]
    SB["ape"] = 100 * (SB.map_ha / SB.abares_ha - 1).abs()
    SB["ratio"] = SB.map_ha / SB.abares_ha

    # ---- per-tile counts, 2017 diagnosis ----
    tc = pd.concat(tiles, axis=1).fillna(0)
    os.makedirs(os.path.dirname(args.tile_csv), exist_ok=True)
    tc.to_csv(args.tile_csv)
    ratio = {}
    for y in YEARS:
        others = tc.drop(columns=y).median(axis=1)
        r = (tc[y] / others.replace(0, np.nan)).dropna()
        ratio[y] = r

    L = ["# National 9 km maps 2017-2025: aggregate summary", "",
         "Written by `src/paddocks/multiyear_summary.py`. Aggregate only. Classified = `pred` set and "
         "`abstain_reason` empty or `no_crop_shape`.", "",
         "## Per season", "",
         "| season | polygons | classified | classified % | companion (good) | classified area (M ha) | "
         "canola / cereal / legume area share (%) | final gpkg (GB) |", "|---|---:|---:|---:|---:|---:|---|---:|"]
    for r in rows:
        L.append(f"| {r['season']} | {r['polygons']:,} | {r['classified']:,} | "
                 f"{100 * r['classified'] / r['polygons']:.1f} | {r['good']:,} | {r['classified_area_mha']:.2f} | "
                 f"{r['share_canola']:.1f} / {r['share_cereal']:.1f} / {r['share_legume']:.1f} | {r['size_gb']:.2f} |")
    L += ["", "## Abstain reasons and polygon size", "",
          "| season | area_below_min | no_crop_signal | too_few_observations | unsegmented_blob | "
          "median polygon area (ha) | median clear observations |", "|---|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        L.append(f"| {r['season']} | {r['below_5ha']:,} | {r['no_crop_signal']:,} | {r['too_few_obs']:,} | "
                 f"{r['blob']:,} | {r['median_area_ha']:.1f} | {r['median_n_obs']:.0f} |")
    L += ["", "## Polygons per tile relative to the other eight seasons", "",
          "Ratio = a tile's polygon count that season / its median count over the other eight seasons.", "",
          "| season | median ratio | tiles with ratio > 1.25 (%) | tiles with ratio < 0.8 (%) |", "|---|---:|---:|---:|"]
    for y in YEARS:
        r = ratio[y]
        L.append(f"| {y} | {r.median():.2f} | {100 * (r > 1.25).mean():.1f} | {100 * (r < 0.8).mean():.1f} |")
    L += ["", "## Classified area against ABARES, by state", "",
          f"ABARES rows not flagged as forecast; statuses present: "
          f"{sorted(pd.read_csv(args.abares)['status'].astype(str).unique())}.", "",
          "| season | state-groups | canola median abs error (%) | cereal (%) | legume (%) | "
          "national map/ABARES area ratio (all groups) |", "|---|---:|---:|---:|---:|---:|"]
    for y in YEARS:
        q = SB[SB.season == y]
        if q.empty:
            L.append(f"| {y} | 0 | - | - | - | - |")
            continue
        med = {g: q[q.group == g]["ape"].median() for g in CROPS}
        nat = q.map_ha.sum() / q.abares_ha.sum()
        L.append(f"| {y} | {len(q)} | {med['Canola']:.1f} | {med['Cereal']:.1f} | {med['Legume']:.1f} | {nat:.2f} |")
    L += ["", "Area-weighted error (sum of |map - ABARES| over states / sum of ABARES) and national "
          "map/ABARES ratio per group:", "",
          "| season | canola weighted error (%) | cereal (%) | legume (%) | canola ratio | cereal ratio | legume ratio |",
          "|---|---:|---:|---:|---:|---:|---:|"]
    for y in YEARS:
        q = SB[SB.season == y]
        if q.empty:
            continue
        we, nr = {}, {}
        for g in CROPS:
            r = q[q.group == g]
            we[g] = 100 * (r.map_ha - r.abares_ha).abs().sum() / r.abares_ha.sum()
            nr[g] = r.map_ha.sum() / r.abares_ha.sum()
        L.append(f"| {y} | {we['Canola']:.1f} | {we['Cereal']:.1f} | {we['Legume']:.1f} | "
                 f"{nr['Canola']:.2f} | {nr['Cereal']:.2f} | {nr['Legume']:.2f} |")
    can = SB[SB.group == "Canola"]
    L += ["", f"Canola over all state-seasons: median absolute error {can['ape'].median():.1f} % "
              f"over {len(can)} state-seasons (states with ABARES canola area > 0).", ""]
    L += ["## Mapped classified area by state and season (ha)", "",
          "| season | state | canola | cereal | legume |", "|---|---|---:|---:|---:|"]
    P = S.pivot_table(index=["season", "state"], columns="group", values="map_ha", aggfunc="sum").fillna(0)
    for (y, st), v in P.iterrows():
        L.append(f"| {y} | {st} | {v.get('Canola', 0):,.0f} | {v.get('Cereal', 0):,.0f} | {v.get('Legume', 0):,.0f} |")
    open(args.out, "w").write("\n".join(L) + "\n")
    SB.to_csv(os.path.join(os.path.dirname(args.tile_csv), "state_vs_abares.csv"), index=False)
    print("->", args.out)


if __name__ == "__main__":
    main()
