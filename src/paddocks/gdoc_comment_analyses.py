#!/usr/bin/env python3
"""
Analyses behind output/manuscript_scidata/GDOC_COMMENT_RESPONSES.md: the co-author comments and
bracket notes on the "NVT Cropping Polygons" Google Doc (2026-09-14). Each part writes a section
of output/GDOC_COMMENT_ANALYSES.md and can be run on its own.

  light (login node): trends, sa2ratio, consensus, abares, states2024
  heavy (PBS, gdoc_comment_analyses.pbs): maps (nine final GeoPackages, attributes only),
                                          sa2shares (2024 classified polygons with geometry)

STATE ASSIGNMENT in `maps` uses the tile centre, not the polygon centroid, so no geometry is read.
A polygon in a tile that straddles a state border can land in the neighbouring state. The state
totals in MULTIYEAR_NATIONAL_SUMMARY.md use centroids, so small differences are expected.

Aggregate only: no NVT trial data is read.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import pandas as pd

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
G = "/g/data/xe2/cb8590/paddock-species-national-9km"
REPO = "/home/147/cb8590/Projects/paddock-species"
OUT = f"{D}/gdoc_comments"
YEARS = list(range(2017, 2026))
CROPS = ["Canola", "Cereal", "Legume"]
STATE_BY_DIGIT = {"1": "New South Wales", "2": "Victoria", "3": "Queensland", "4": "South Australia",
                  "5": "Western Australia", "6": "Tasmania", "7": "Northern Territory",
                  "8": "Australian Capital Territory"}


def md_table(df, floatfmt="{:,.2f}"):
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "---|" * len(cols)]
    for i in range(len(df)):
        cells = []
        for c in cols:
            v = df[c].iloc[i]
            if c in ("season", "year") and isinstance(v, (float, np.floating, int, np.integer)):
                cells.append(str(int(v)))
            elif isinstance(v, (float, np.floating)):
                cells.append("" if np.isnan(v) else floatfmt.format(v))
            elif isinstance(v, (int, np.integer)):
                cells.append(str(v) if c in ("season", "year") else f"{v:,}")
            else:
                cells.append(str(v))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def abares_national():
    a = pd.read_csv(f"{D}/abs/abares_state_area.csv")
    a = a[(a.state == "Australia") & (a.status != "f")]
    return a.groupby(["crop_year", "group"]).area_ha.sum().unstack()


# ---------------------------------------------------------------- trends (Justin: "seems low?")
def part_trends():
    m = pd.read_csv(f"{D}/multiyear/national_classified_area.csv")
    mapped = m.pivot(index="season", columns="group", values="map_ha")
    ab = abares_national().reindex(mapped.index)
    rows = []
    for g in CROPS:
        both = pd.concat([mapped[g], ab[g]], axis=1, keys=["map", "abares"]).dropna()
        r = np.corrcoef(both["map"], both["abares"])[0, 1]
        dm, da = both["map"].diff().dropna(), both["abares"].diff().dropna()
        rows.append(dict(group=g, seasons=len(both), pearson_r=r,
                         same_direction=f"{int((np.sign(dm) == np.sign(da)).sum())} of {len(dm)}",
                         map_mean_Mha=both["map"].mean() / 1e6, abares_mean_Mha=both["abares"].mean() / 1e6))
    share_m = mapped[CROPS].div(mapped[CROPS].sum(axis=1), axis=0) * 100
    share_a = ab[CROPS].div(ab[CROPS].sum(axis=1), axis=0) * 100
    yr = pd.DataFrame({"season": mapped.index})
    for g in CROPS:
        yr[f"{g} map (M ha)"] = mapped[g].values / 1e6
        yr[f"{g} ABARES (M ha)"] = ab[g].values / 1e6
    yr["legume share map (%)"] = share_m["Legume"].values
    yr["legume share ABARES (%)"] = share_a["Legume"].values
    yr["canola share map (%)"] = share_m["Canola"].values
    yr["canola share ABARES (%)"] = share_a["Canola"].values
    return ("## Trends over nine seasons against ABARES (national)\n\n"
            "Pearson r across seasons between mapped classified area and ABARES sown area, and how "
            "often the year-on-year change has the same sign. ABARES forecast rows are excluded.\n\n"
            + md_table(pd.DataFrame(rows)) + "\n\n" + md_table(yr) + "\n")


# ------------------------------------------------ sa2ratio (the 1.10 over-call vs national under-call)
def part_sa2ratio():
    sys.path.insert(0, f"{REPO}/output/figures/scripts")
    from _abs_report import read_abs_report
    rows = []
    for y in (2022, 2023, 2024):
        share, area = read_abs_report(y)
        s = share[share.cover >= 50].copy()
        a = area[area.cover >= 50]
        s["expected"] = s.abs_ha * s.cover / 100
        rows.append(dict(year=y, sa2s=len(s), median_ratio=a.ratio.median(),
                         area_weighted_ratio=s.mapped_ha.sum() / s.expected.sum(),
                         share_ratio_above_1=f"{100 * (a.ratio > 1).mean():.0f}%",
                         mapped_Mha=s.mapped_ha.sum() / 1e6, abs_expected_Mha=s.expected.sum() / 1e6))
    return ("## SA2 area ratio: median against area-weighted\n\n"
            "Same 50%-covered SA2s as the manuscript. `area_weighted_ratio` is total mapped crop area "
            "over total ABS sown area spread over the covered fraction. Note `cover` is rounded to a "
            "whole percent in the source report.\n\n" + md_table(pd.DataFrame(rows)) + "\n")


# ------------------------------------------------------------- consensus (Justin: rotations)
def part_consensus():
    import pyogrio
    cols = ["area_ha", "n_seasons_found", "n_seasons_classified", "n_crop_groups"] + [f"crop_{y}" for y in YEARS]
    c = pyogrio.read_dataframe(f"{G}/national_consensus_2017_2025.gpkg", columns=cols, read_geometry=False)
    out = ["## Consensus layer: seasons, crop groups and sequences\n"]
    for col in ("n_seasons_found", "n_seasons_classified", "n_crop_groups"):
        vc = c[col].value_counts().sort_index()
        t = pd.DataFrame({col: vc.index, "fields": vc.values, "share (%)": 100 * vc.values / len(c)})
        out += [f"### {col}\n", md_table(t, "{:,.1f}"), ""]
    code = {"Canola": "Ca", "Cereal": "Ce", "Legume": "L"}
    M = c[[f"crop_{y}" for y in YEARS]].apply(lambda s: s.map(code)).to_numpy(dtype=object)
    for k in (3, 4):
        seqs = []
        for j in range(len(YEARS) - k + 1):
            w = M[:, j:j + k]
            ok = np.all(pd.notna(w), axis=1)
            seqs.extend("-".join(r) for r in w[ok])
        vc = pd.Series(seqs).value_counts()
        t = pd.DataFrame({"sequence": vc.index[:12], "windows": vc.values[:12],
                          "share (%)": 100 * vc.values[:12] / vc.sum()})
        out += [f"### Most common {k}-season sequences (every run of {k} consecutive classified seasons, "
                f"n = {vc.sum():,})\n", md_table(t, "{:,.1f}"), ""]
        if k == 4:
            for pat in ("Ce-Ca-L-Ce", "Ce-L-Ca-Ce", "Ce-Ca-Ce-L", "Ca-Ce-L-Ce"):
                out.append(f"- `{pat}`: {vc.get(pat, 0):,} windows ({100 * vc.get(pat, 0) / vc.sum():.2f}%)")
            out.append("")
    # canola return interval
    gaps = []
    for row in M:
        idx = [i for i, v in enumerate(row) if v == "Ca"]
        gaps.extend(np.diff(idx))
    g = pd.Series(gaps).value_counts().sort_index()
    out += ["### Seasons between canola crops on the same field (any two canola seasons in sequence, "
            "unclassified seasons in between are allowed)\n",
            md_table(pd.DataFrame({"gap (seasons)": g.index, "pairs": g.values,
                                   "share (%)": 100 * g.values / g.sum()}), "{:,.1f}"), ""]
    ever = {k: int((M == v).any(axis=1).sum()) for k, v in code.items()}
    out.append("Fields ever classified as each group: " +
               ", ".join(f"{k} {v:,} ({100 * v / len(c):.1f}%)" for k, v in ever.items()) + ".\n")
    return "\n".join(out)


# ----------------------------------------------------------- abares production (Justin: yield sums)
def abares_cereal_production():
    sys.path.insert(0, f"{REPO}/src/paddocks")
    from abares_fetch import fy_to_crop_year
    xl = pd.ExcelFile(f"{D}/abs/03_AustCropRrt20260602_StateCropData_v1.0.0.xlsx")
    rows = []
    for sheet in [s for s in xl.sheet_names if s != "Index"]:
        d = xl.parse(sheet, header=None)
        hdr = next((i for i in range(len(d))
                    if d.iloc[i].astype(str).str.match(r"^\d{4}[–-]\d{2}").sum() >= 5), None)
        if hdr is None:
            continue
        lab_c = next(c for c in d.columns if str(d.iat[hdr, c]).strip() == "Crops")
        unit_c = lab_c + 1
        years = {c: fy_to_crop_year(d.iat[hdr, c]) for c in d.columns if fy_to_crop_year(d.iat[hdr, c])}
        crop = None
        for i in range(hdr + 1, len(d)):
            label = str(d.iat[i, lab_c]).strip() if not pd.isna(d.iat[i, lab_c]) else ""
            unit = str(d.iat[i, unit_c]).strip() if not pd.isna(d.iat[i, unit_c]) else ""
            if label in ("Wheat", "Barley", "Oats"):
                crop = label
            elif crop and label in ("Area", "Production"):
                key = "area_ha" if "000 ha" in unit else ("prod_t" if unit == "kt" else None)
                if key is None:
                    continue
                for c, (yr, status) in years.items():
                    v = d.iat[i, c]
                    if pd.notna(v) and isinstance(v, (int, float)):
                        rows.append(dict(state=sheet, crop=crop, crop_year=yr, status=status,
                                         key=key, value=float(v) * 1000))
            elif label and label[0].isupper() and label not in ("Winter crops", "Summer crops"):
                crop = None
    t = pd.DataFrame(rows)
    t = t[t.status != "f"]
    return t.pivot_table(index=["state", "crop_year"], columns="key", values="value", aggfunc="sum").reset_index()


def abs_cereal_production():
    r = pd.read_csv(f"{D}/abs/abs_broadacre_raw.csv", dtype={"REGION": str})
    r = r[r.REGION.str.len() == 9]
    r["year"] = r.TIME_PERIOD.str[:4].astype(int)
    r["state"] = r.REGION.str[0].map(STATE_BY_DIGIT)
    keep = {f"Broad{c}_{k}": k for c in ("Wheat", "Barley", "Oats") for k in ("Area_Total", "Prod_Levy")}
    r = r[r.DATAITEM.isin(keep)]
    r["key"] = r.DATAITEM.map(keep).map({"Area_Total": "area_ha", "Prod_Levy": "prod_t"})
    t = r.pivot_table(index=["state", "year"], columns="key", values="OBS_VALUE", aggfunc="sum").reset_index()
    nat = t.groupby("year")[["area_ha", "prod_t"]].sum().reset_index().assign(state="Australia")
    return pd.concat([t, nat], ignore_index=True).rename(columns={"year": "crop_year"})


def part_abares():
    t = abares_cereal_production()
    os.makedirs(OUT, exist_ok=True)
    t.to_csv(f"{OUT}/abares_cereal_production.csv", index=False)
    abs_t = abs_cereal_production()
    abs_t.to_csv(f"{OUT}/abs_cereal_production.csv", index=False)
    return f"(ABARES cereal rows: {len(t)}, ABS rows: {len(abs_t)})"


# ------------------------------------------- states2024 (bracket: abstained or unsegmented fields?)
def part_states2024():
    import pyogrio
    st = tile_states()
    g = pyogrio.read_dataframe(f"{G}/national_2024_crops_final.gpkg", layer="crops",
                               columns=["area_ha", "abstain_reason", "pred", "stub"], read_geometry=False)
    g["abstain_reason"] = g.abstain_reason.fillna("")
    cls = g.pred.isin(CROPS) & g.abstain_reason.isin(["", "no_crop_shape"])
    g["reason"] = np.where(cls, "classified", g.abstain_reason)
    g["state"] = g.stub.str.extract(r"(r\d+_c\d+)$")[0].map(st)
    t = g.pivot_table(index="state", columns="reason", values="area_ha", aggfunc="sum").fillna(0) / 1e6
    ab = pd.read_csv(f"{D}/abs/abares_state_area.csv")
    ab = ab[(ab.crop_year == 2024) & (ab.status != "f")].groupby("state").area_ha.sum() / 1e6
    t["ABARES (three groups)"] = ab
    t["ABARES minus classified"] = t["ABARES (three groups)"] - t["classified"]
    t = t[t["ABARES (three groups)"].fillna(0) > 0.1].reset_index()
    t.columns = [c if c == "state" else f"{c} (M ha)" for c in t.columns]
    return ("## 2024 area by outcome and state against ABARES\n\n"
            "Tile-centre state assignment. Blob polygons carry no NDVI amplitude in 93% of cases, so how much "
            "of their area is crop cannot be read from the map.\n\n" + md_table(t) + "\n")


# --------------------------------------------------------------------------- maps (heavy)
def tile_states():
    import geopandas as gpd
    a = pd.read_csv(f"{D}/national2024_9km/aois.csv")
    a["rc"] = a.stub.str.extract(r"(r\d+_c\d+)$")[0]
    pts = gpd.GeoDataFrame(a[["rc"]], geometry=gpd.points_from_xy(a.lon, a.lat), crs="EPSG:4326")
    s = gpd.read_file(f"{D}/abs/SA2_2021_AUST_GDA2020.shp")[["STE_NAME21", "geometry"]]
    s = s[s.geometry.notna()].dissolve("STE_NAME21").reset_index().to_crs("EPSG:4326")
    j = gpd.sjoin_nearest(pts.to_crs(3577), s.to_crs(3577), how="left")
    return j.drop_duplicates("rc").set_index("rc")["STE_NAME21"]


def part_maps():
    import pyogrio
    os.makedirs(OUT, exist_ok=True)
    st = tile_states()
    cols = ["area_ha", "abstain_reason", "pred", "ndvi_amp", "yield_tha", "stub"]
    ab_rows, prod_rows, yq_rows = [], [], []
    for y in YEARS:
        g = pyogrio.read_dataframe(f"{G}/national_{y}_crops_final.gpkg", layer="crops",
                                   columns=cols, read_geometry=False)
        g["abstain_reason"] = g.abstain_reason.fillna("")
        cls = g.pred.isin(CROPS) & g.abstain_reason.isin(["", "no_crop_shape"])
        g["reason"] = np.where(cls, "classified", g.abstain_reason)
        g["amp_pass"] = g.ndvi_amp >= 0.35
        for reason, h in g.groupby("reason"):
            ab_rows.append(dict(season=y, reason=reason, polygons=len(h), area_ha=h.area_ha.sum(),
                                area_amp_ge_035_ha=h.loc[h.amp_pass, "area_ha"].sum(),
                                area_amp_missing_ha=h.loc[h.ndvi_amp.isna(), "area_ha"].sum()))
        ce = g[cls & (g.pred == "Cereal")].copy()
        ce["state"] = ce.stub.str.extract(r"(r\d+_c\d+)$")[0].map(st)
        ce["prod_raw_t"] = ce.area_ha * ce.yield_tha
        agg = ce.groupby("state").agg(map_area_ha=("area_ha", "sum"),
                                      map_prod_raw_t=("prod_raw_t", "sum"),
                                      no_yield_polygons=("yield_tha", lambda s: int(s.isna().sum()))).reset_index()
        agg.loc[len(agg)] = ["Australia", *agg[["map_area_ha", "map_prod_raw_t", "no_yield_polygons"]].sum().values]
        prod_rows.append(agg.assign(season=y))
        q = ce.yield_tha.dropna()
        yq_rows.append(dict(season=y, polygons=len(q), p01=q.quantile(.01), p05=q.quantile(.05), p50=q.median(),
                            p95=q.quantile(.95), p99=q.quantile(.99), min=q.min(), max=q.max(),
                            below_1_tha=f"{100 * (q < 1).mean():.1f}%", above_8_tha=f"{100 * (q > 8).mean():.1f}%"))
        print(f"{y}: {len(g):,} polygons, {int(cls.sum()):,} classified", flush=True)
    pd.DataFrame(ab_rows).to_csv(f"{OUT}/abstain_area.csv", index=False)
    pd.concat(prod_rows).to_csv(f"{OUT}/cereal_production_map.csv", index=False)
    pd.DataFrame(yq_rows).to_csv(f"{OUT}/cereal_yield_quantiles.csv", index=False)


def section_maps():
    ab = pd.read_csv(f"{OUT}/abstain_area.csv")
    piv = ab.pivot(index="season", columns="reason", values="area_ha") / 1e6
    amp = ab.pivot(index="season", columns="reason", values="area_amp_ge_035_ha") / 1e6
    t = pd.DataFrame({"season": piv.index})
    for r in ["classified", "no_crop_shape", "no_crop_signal", "unsegmented_blob", "too_few_observations", "area_below_min"]:
        if r in piv:
            t[f"{r} (M ha)"] = piv[r].values
    t["all polygons (M ha)"] = piv.sum(axis=1).values
    for r in ["unsegmented_blob", "too_few_observations", "area_below_min"]:
        if r in amp:
            t[f"{r} with ndvi_amp >= 0.35 (M ha)"] = amp[r].values
    ab_nat = abares_national()
    t["ABARES all groups (M ha)"] = ab_nat.reindex(piv.index)[CROPS].sum(axis=1).values / 1e6
    t["ABARES minus classified (M ha)"] = t["ABARES all groups (M ha)"] - t["classified (M ha)"]
    # no_crop_shape is counted as classified in the manuscript; its own column is empty here
    t = t.drop(columns=[c for c in t.columns if t[c].isna().all()])
    out = ["## Where the missing crop area sits (national, all groups)\n",
           "Area of every polygon in each final map by outcome. `ndvi_amp >= 0.35` marks abstained polygons "
           "that would have passed the presence gate (blobs and small polygons carry an amplitude only where it "
           "was computed). The last two columns compare classified area with ABARES sown area for the three groups.\n",
           md_table(t), ""]
    pr = pd.read_csv(f"{OUT}/cereal_production_map.csv")
    abares = pd.read_csv(f"{OUT}/abares_cereal_production.csv")
    abs_t = pd.read_csv(f"{OUT}/abs_cereal_production.csv")
    m = pr.merge(abares, left_on=["state", "season"], right_on=["state", "crop_year"], how="left",
                 suffixes=("", "_abares"))
    m = m.merge(abs_t.rename(columns={"area_ha": "abs_area_ha", "prod_t": "abs_prod_t"}),
                left_on=["state", "season"], right_on=["state", "crop_year"], how="left")
    m["map_yield_raw"] = m.map_prod_raw_t / m.map_area_ha
    m["abares_yield"] = m.prod_t / m.area_ha
    m["abs_yield"] = m.abs_prod_t / m.abs_area_ha
    nat = m[m.state == "Australia"]
    tn = pd.DataFrame({"season": nat.season, "map cereal area (M ha)": nat.map_area_ha / 1e6,
                       "ABARES W+B+O area (M ha)": nat.area_ha / 1e6,
                       "map production, raw (Mt)": nat.map_prod_raw_t / 1e6,
                       "ABARES W+B+O production (Mt)": nat.prod_t / 1e6,
                       "ABS W+B+O production (Mt)": nat.abs_prod_t / 1e6,
                       "map yield, trial-scale (t/ha)": nat.map_yield_raw, "ABARES yield (t/ha)": nat.abares_yield,
                       "ABS yield (t/ha)": nat.abs_yield})
    out += ["## Cereal production and yield against ABARES and ABS\n",
            "Mapped production is the sum over classified cereal polygons of area times yield. ABARES and ABS "
            "figures pool wheat, barley and oats, the same crops as the yield model. ABS covers 2022-2024 only. "
            "ABARES forecast rows are excluded.\n", md_table(tn), ""]
    s = m[(m.state != "Australia") & m.area_ha.notna() & (m.area_ha > 2e5)]
    r_y = np.corrcoef(s.map_yield_raw, s.abares_yield)[0, 1]
    r_p = np.corrcoef(s.map_prod_raw_t, s.prod_t)[0, 1]
    ape_y = (100 * (s.map_yield_raw - s.abares_yield).abs() / s.abares_yield).median()
    bias_y = (100 * (s.map_yield_raw - s.abares_yield) / s.abares_yield).median()
    ny = nat.dropna(subset=["abares_yield"])
    r_nat = np.corrcoef(ny.map_yield_raw, ny.abares_yield)[0, 1]
    out += [f"State-seasons with ABARES cereal area above 200,000 ha: n = {len(s)}. Mapped trial-scale yield "
            f"against ABARES implied yield: r = {r_y:.2f}, median absolute error {ape_y:.1f}%, median signed "
            f"error {bias_y:+.1f}%. Mapped production against ABARES production: r = {r_p:.2f}. "
            f"National yield across {len(ny)} seasons: r = {r_nat:.2f}.\n"]
    ts = pd.DataFrame({"season": s.season, "state": s.state, "map yield (t/ha)": s.map_yield_raw,
                       "ABARES yield (t/ha)": s.abares_yield,
                       "map / ABARES production": s.map_prod_raw_t / s.prod_t,
                       "map / ABARES area": s.map_area_ha / s.area_ha})
    out += [md_table(ts.sort_values(["state", "season"])), ""]
    yq = pd.read_csv(f"{OUT}/cereal_yield_quantiles.csv")
    out += ["## Trial-scale yield predicted on mapped cereal polygons\n",
            "The training trials ranged from 0.33 to 9.20 t/ha with a median of 3.97 t/ha "
            "(YIELD_GROUP3_3INDEX.md).\n", md_table(yq), ""]
    return "\n".join(out)


# ---------------------------------------------------------------- sa2shares (heavy, figure)
def part_sa2shares():
    import geopandas as gpd
    import pyogrio
    sys.path.insert(0, f"{REPO}/output/figures/scripts")
    from _abs_report import read_abs_report
    os.makedirs(OUT, exist_ok=True)
    share, _ = read_abs_report(2024)
    names = set(share.loc[share.cover >= 50, "sa2"])
    P = pyogrio.read_dataframe(f"{G}/national_2024_crops_final_classified.gpkg", layer="crops",
                               columns=["predicted_crop_type", "area_ha"])
    P["geometry"] = P.geometry.centroid
    S = gpd.read_file(f"{D}/abs/SA2_2021_AUST_GDA2020.shp")[["SA2_CODE21", "SA2_NAME21", "geometry"]]
    S = S[S.geometry.notna()].to_crs(P.crs)
    J = gpd.sjoin(P, S, how="inner", predicate="within")
    J = J[J.SA2_NAME21.isin(names)]
    mp = J.pivot_table(index=["SA2_CODE21", "SA2_NAME21"], columns="predicted_crop_type", values="area_ha",
                       aggfunc="sum").reindex(columns=CROPS).fillna(0).reset_index()
    r = pd.read_csv(f"{D}/abs/abs_broadacre_raw.csv", dtype={"REGION": str})
    r = r[(r.REGION.str.len() == 9) & (r.TIME_PERIOD.str[:4] == "2024") & r.DATAITEM.str.endswith("_Area_Total")]
    w = r.pivot_table(index="REGION", columns="DATAITEM", values="OBS_VALUE", aggfunc="sum").fillna(0)
    get = lambda c: w[c] if c in w else 0
    abs_g = pd.DataFrame({
        "Canola": get("BroadCanola_Area_Total"),
        "Cereal": get("BroadWheat_Area_Total") + get("BroadBarley_Area_Total"),
        "Legume": get("BroadLupins_Area_Total") + get("BroadChickpeas_Area_Total")
                  + get("BroadFababeans_Area_Total") + get("BroadLentils_Area_Total"),
        "Oats": get("BroadOats_Area_Total"), "Fieldpeas": get("BroadFieldpeas_Area_Total")}).reset_index()
    t = mp.merge(abs_g, left_on="SA2_CODE21", right_on="REGION", suffixes=("_map", "_abs"))
    t.to_csv(f"{OUT}/sa2_class_area_2024.csv", index=False)


def section_sa2shares(make_figure=True):
    t = pd.read_csv(f"{OUT}/sa2_class_area_2024.csv")
    mt = t[[f"{c}_map" for c in CROPS]].sum(axis=1)
    variants = {"as published (no oats, no field peas)": (0, 0), "with oats in cereal": (1, 0),
                "with field peas in legume": (0, 1), "with both": (1, 1)}
    out = ["## Per-class shares against ABS, 2024, the manuscript's 50%-covered SA2s\n",
           f"Recomputed from the final 2024 classified map by polygon centroid. The as-published canola row "
           f"reproduces the manuscript (13.7% against 19.2%, r = 0.76). n = {len(t)}.\n"]
    rows = []
    for name, (oats, peas) in variants.items():
        at = t[[f"{c}_abs" for c in CROPS]].copy()
        at["Cereal_abs"] += oats * t.Oats
        at["Legume_abs"] += peas * t.Fieldpeas
        tot = at.sum(axis=1)
        for c in CROPS:
            ms, as_ = 100 * t[f"{c}_map"] / mt, 100 * at[f"{c}_abs"] / tot
            ok = tot > 0
            rows.append(dict(ABS_grouping=name, cls=c, map_median=ms[ok].median(), abs_median=as_[ok].median(),
                             r=np.corrcoef(ms[ok], as_[ok])[0, 1], median_abs_error=(ms[ok] - as_[ok]).abs().median()))
    out += [md_table(pd.DataFrame(rows)), ""]
    if make_figure:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        sys.path.insert(0, f"{REPO}/output/figures/scripts")
        from _style import CLASS_COLORS, save
        at = t[[f"{c}_abs" for c in CROPS]]
        tot = at.sum(axis=1)
        fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.7))
        for ax, c, lab in zip(axes, CROPS, "abc"):
            x, y = 100 * t[f"{c}_abs"] / tot, 100 * t[f"{c}_map"] / mt
            lim = 100 if c == "Cereal" else 60
            ax.plot([0, lim], [0, lim], color="#666666", linewidth=0.8, linestyle="--", zorder=1)
            ax.scatter(x, y, s=10, color=CLASS_COLORS[c], edgecolor="#333333", linewidth=0.3, zorder=2)
            ax.set_xlim(0, lim)
            ax.set_ylim(0, lim)
            ax.set_aspect("equal")
            ax.spines[["top", "right"]].set_visible(False)
            ax.set_xlabel(f"ABS {c.lower()} share (%)")
            ax.set_ylabel(f"Mapped {c.lower()} share (%)")
            ax.text(0.04, 0.95, f"r = {np.corrcoef(x, y)[0, 1]:.2f}", transform=ax.transAxes, va="top")
            ax.set_title(f"({lab}) {c}", loc="left", fontweight="bold")
        fig.tight_layout()
        save(fig, "Fig05_abs_validation_by_class")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("parts", nargs="+",
                    choices=["trends", "sa2ratio", "consensus", "abares", "maps", "sa2shares", "states2024", "report"])
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    for p in args.parts:
        if p == "report":
            continue
        res = globals()[f"part_{p}"]()
        if isinstance(res, str):
            open(f"{OUT}/section_{p}.md", "w").write(res)
            print(res[:3000])
    if "report" in args.parts:
        secs = []
        for p in ["trends", "sa2ratio", "consensus", "states2024"]:
            f = f"{OUT}/section_{p}.md"
            if os.path.exists(f):
                secs.append(open(f).read())
        if os.path.exists(f"{OUT}/abstain_area.csv"):
            secs.append(section_maps())
        if os.path.exists(f"{OUT}/sa2_class_area_2024.csv"):
            secs.append(section_sa2shares())
        head = ("# Analyses for the Google Doc comments, 2026-09-14\n\n"
                "Written by `src/paddocks/gdoc_comment_analyses.py`. Aggregate only, no trial data. "
                "Read alongside `output/manuscript_scidata/GDOC_COMMENT_RESPONSES.md`.\n")
        open(f"{REPO}/output/GDOC_COMMENT_ANALYSES.md", "w").write(head + "\n" + "\n".join(secs))
        print("-> output/GDOC_COMMENT_ANALYSES.md")


if __name__ == "__main__":
    main()
