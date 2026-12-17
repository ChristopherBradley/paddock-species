#!/usr/bin/env python3
"""
Side-by-side Fields of the World (FTW) and SAM boundaries at a sample of 2024 NVT trials, as
PNG panels over the clearest spring Sentinel-2 scene plus one GeoPackage of everything drawn.

FTW_COMPARISON.md gives the numbers over all 557 trials. This gives the user something to look
at (2026-09-12: "I want more example comparisons to compare FTW with SAM. Either png's or gpkg's
that I can copy to my local computer to see for myself"). Sites are sampled per state and
spread across the outcomes the comparison found: both sources give a passing polygon, FTW
contains the point where SAM does not, FTW's polygon is at least 3x SAM's (merged fields), and
everything else.

    python3 ftw_examples.py --detail .../ftw_site_detail_SENSITIVE.csv \
        --sites .../nvt_trials_labeled.csv --ftw .../ftw_2024_sites_SENSITIVE.gpkg \
        --sam .../national_2024_crops_final.gpkg --out-dir .../ftw/examples --per-state 8

Both panels apply the SAME retention filter (--min-ha/--max-ha/--max-compactness, the
pipeline's own 5-300 ha and compactness <= 8), recomputed from geometry for both sources so
neither is judged on the other's stored columns. This matters: the released SAM map already
had that filter applied in production, so drawing FTW raw against it was not a like-for-like
picture. --filter-mode dim (default) keeps failing polygons visible but faint, which shows
what each source proposes AND what survives; drop hides them; off restores the old behaviour.

Runs on a login node: each site is one small dc.load (about 2 km square at 10 m). Every output
carries a TrialCode and coordinates, so every file is SENSITIVE and stays on /scratch.
"""
import argparse
import os

import numpy as np
import pandas as pd

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from ftw_panels import ftw_for_year, filter_caption, year_grid  # noqa: E402

ALBERS = "EPSG:3577"
FMASK_CLEAR = 1
REFL_SCALE = 10000.0
MIN_HA, MAX_HA, MAX_COMPACT = 5.0, 300.0, 8.0


def pick_sites(detail, sites, per_state, seed):
    d = detail.merge(sites[["TrialCode", "lat", "lon", "Year"]], on="TrialCode")
    d = d[d.Year == 2024].copy()
    d["outcome"] = np.select(
        [(d.ftw_pass == 1) & (d.sam_pass == 1),
         (d.ftw_contains == 1) & (d.sam_contains == 0),
         (d.ftw_contains == 1) & (d.sam_contains == 1) & (d.ftw_area_ha >= 3 * d.sam_area_ha)],
        ["both_pass", "ftw_only", "ftw_merged"], default="other")
    rng = np.random.default_rng(seed)
    chosen = []
    for st, g in d.groupby("state"):
        pools = {oc: gg.sample(frac=1, random_state=int(rng.integers(1e9)))
                 for oc, gg in g.groupby("outcome")}
        order = ["both_pass", "ftw_only", "ftw_merged", "other"]
        n = 0
        while n < min(per_state, len(g)):
            for oc in order:
                if oc in pools and len(pools[oc]) and n < per_state:
                    chosen.append(pools[oc].iloc[0])
                    pools[oc] = pools[oc].iloc[1:]
                    n += 1
    return pd.DataFrame(chosen).reset_index(drop=True)


def clearest_rgb(dc, x0, x1, y0, y1, start, end):
    ds = dc.load(product=["ga_s2am_ard_3", "ga_s2bm_ard_3", "ga_s2cm_ard_3"],
                 x=(x0, x1), y=(y0, y1), crs=ALBERS, time=(start, end),
                 measurements=["nbart_red", "nbart_green", "nbart_blue", "oa_fmask"],
                 output_crs=ALBERS, resolution=(-10, 10), group_by="solar_day")
    if ds.time.size == 0:
        return None, None, None
    clear = (ds.oa_fmask == FMASK_CLEAR).mean(dim=("x", "y")).values
    i = int(np.argmax(clear))
    s = ds.isel(time=i)
    rgb = np.dstack([s.nbart_red.values, s.nbart_green.values, s.nbart_blue.values]).astype(float)
    rgb = np.clip(rgb / REFL_SCALE / 0.30, 0, 1)
    ext = [float(ds.x.min()) - 5, float(ds.x.max()) + 5, float(ds.y.min()) - 5, float(ds.y.max()) + 5]
    return rgb, ext, str(ds.time.values[i])[:10]


def select_ftw(g, label, year=0):
    """Keep one FTW label class and one annual vintage.

    FTW ships three classes -- `field`, `field_boundaries` (hairline strips between fields,
    median area 0.0 ha) and `non_field_background` -- and one complete layer PER YEAR. Drawing
    the file as fetched therefore stacks ~10x more polygons than there are fields, twice over,
    which reads as catastrophic fragmentation and is nothing of the sort. ftw_compare.py's
    numbers have always selected `field` + one year; this is the same selection for the plots.
    """
    n0 = len(g)
    if label != "all" and "label" in g.columns:
        g = g[g.label == label]
    if year and "time" in g.columns:
        g = g[pd.to_datetime(g["time"], errors="coerce").dt.year == year]
    print(f"FTW: {n0} polygons -> {len(g)} after label={label}, year={year or 'all'}", flush=True)
    return g.copy()


def tag_filter(g, min_ha, max_ha, max_compact):
    """Recompute area, compactness and pass/fail from geometry, for either source.

    Deliberately not trusting stored columns: the released SAM map carries its own area_ha
    and compactness from production, FTW carries none, and a comparison where each side is
    measured by a different ruler is the thing this filter exists to stop.
    """
    if not len(g):
        g["area_ha"] = []
        g["compactness"] = []
        g["passes_filter"] = []
        return g
    g["area_ha"] = g.geometry.area / 1e4
    g["compactness"] = g.geometry.length / np.sqrt(g.geometry.area)
    g["passes_filter"] = g.area_ha.between(min_ha, max_ha) & (g.compactness <= max_compact)
    return g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--detail", required=True)
    ap.add_argument("--sites", required=True)
    ap.add_argument("--ftw", required=True)
    ap.add_argument("--sam", required=True, nargs="+", metavar="YEAR=PATH",
                    help="released map per year, e.g. 2024=/path/2024.gpkg 2025=/path/2025.gpkg")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--per-state", type=int, default=8)
    ap.add_argument("--half-m", type=float, default=1000.0, help="half-width of the drawn box")
    ap.add_argument("--season-start", default="08-01", help="MM-DD, applied within each year")
    ap.add_argument("--season-end", default="10-15", help="MM-DD, applied within each year")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--no-imagery", action="store_true")
    ap.add_argument("--min-ha", type=float, default=MIN_HA)
    ap.add_argument("--max-ha", type=float, default=MAX_HA)
    ap.add_argument("--max-compactness", type=float, default=MAX_COMPACT)
    ap.add_argument("--filter-mode", choices=["off", "dim", "drop"], default="dim",
                    help="how to treat polygons failing the retention filter")
    ap.add_argument("--ftw-label", default="field",
                    help="FTW label class to draw; 'all' keeps every class")
    ap.add_argument("--ftw-years", type=int, nargs="+", default=None,
                    help="FTW vintages to draw as rows; defaults to the --sam years")
    a = ap.parse_args()

    import geopandas as gpd
    from shapely.geometry import Point, box
    os.makedirs(a.out_dir, exist_ok=True)

    detail = pd.read_csv(a.detail)
    sites = pd.read_csv(a.sites)
    S = pick_sites(detail, sites, a.per_state, a.seed)
    print(f"{len(S)} sites: " + ", ".join(f"{k} {v}" for k, v in S.outcome.value_counts().items()), flush=True)

    ftw = gpd.read_file(a.ftw).to_crs(ALBERS)
    ftw = select_ftw(ftw, a.ftw_label)
    sam_maps = dict(kv.split("=", 1) for kv in a.sam)
    sam_maps = {int(k): v for k, v in sam_maps.items()}
    years = a.ftw_years or sorted(sam_maps)
    missing = [y for y in years if y not in sam_maps]
    assert not missing, f"no --sam map given for year(s) {missing}"
    print(f"years: {years}", flush=True)

    dc = None
    if not a.no_imagery:
        os.environ.setdefault("DATACUBE_CONFIG_PATH",
                              "/g/data/v10/public/modules/dea/20231204/datacube.conf")
        import datacube
        dc = datacube.Datacube(app="ftw_examples")

    pts = gpd.GeoDataFrame(S, geometry=[Point(xy) for xy in zip(S.lon, S.lat)], crs="EPSG:4326").to_crs(ALBERS)
    out_ftw, out_sam, out_aoi = [], [], []
    for k, r in pts.iterrows():
        x, y = r.geometry.x, r.geometry.y
        aoi = box(x - a.half_m, y - a.half_m, x + a.half_m, y + a.half_m)
        rows, notes = [], []
        for year in years:
            f = ftw_for_year(ftw, year)
            f = f[f.intersects(aoi)].copy()
            s_ = gpd.read_file(sam_maps[year], bbox=aoi.bounds).to_crs(ALBERS)
            s_ = s_[s_.intersects(aoi)].copy()
            f = tag_filter(f, a.min_ha, a.max_ha, a.max_compactness)
            s_ = tag_filter(s_, a.min_ha, a.max_ha, a.max_compactness)
            for g in (f, s_):
                g["TrialCode"] = r.TrialCode
                g["year"] = year
                g["contains_trial"] = g.geometry.contains(r.geometry)
            out_ftw.append(f)
            out_sam.append(s_)

            fc, sc = f[f.contains_trial], s_[s_.contains_trial]
            fa = (f", containing {fc.area_ha.iloc[0]:.0f} ha"
                  f"{'' if fc.passes_filter.iloc[0] else ' (fails filter)'}" if len(fc) else ", no containing polygon")
            if len(sc):
                lab = sc.pred.iloc[0] if pd.notna(sc.pred.iloc[0]) else sc.abstain_reason.iloc[0]
                sa = f", containing {sc.area_ha.iloc[0]:.0f} ha, {lab}"
            else:
                sa = ", no containing polygon"
            notes.append(f"{year}: FTW{fa} | SAM{sa}")

            rgb, ext, date = (None, None, None)
            if dc is not None:
                try:
                    rgb, ext, date = clearest_rgb(dc, x - a.half_m, x + a.half_m,
                                                  y - a.half_m, y + a.half_m,
                                                  f"{year}-{a.season_start}", f"{year}-{a.season_end}")
                except Exception as e:
                    print(f"  imagery failed at {r.TrialCode} {year}: {type(e).__name__}", flush=True)
            rows.append({"year": year, "x": x, "y": y, "rgb": rgb, "ext": ext, "date": date,
                         "ftw": f, "sam": s_, "ftw_note": fa, "sam_note": sa})

        out_aoi.append(gpd.GeoDataFrame({"TrialCode": [r.TrialCode], "crop": [r.crop], "state": [r.state],
                                         "outcome": [r.outcome]}, geometry=[aoi], crs=ALBERS))
        sup = (f"{r.TrialCode} ({r.crop}, {r.state}, {r.outcome}) \u2014 "
               f"{filter_caption(a.min_ha, a.max_ha, a.max_compactness, a.filter_mode)}")
        year_grid(rows, sup, os.path.join(a.out_dir, f"ftw_vs_sam_{r.state}_{r.TrialCode}_SENSITIVE.png"),
                  a.half_m, a.filter_mode, point=True, dpi=110)
        print(f"  {k + 1}/{len(pts)} {r.TrialCode} {r.state} {r.outcome}: " + " || ".join(notes), flush=True)

    gp = os.path.join(a.out_dir, "ftw_vs_sam_examples_SENSITIVE.gpkg")
    if os.path.exists(gp):
        os.remove(gp)
    pd.concat(out_aoi).to_file(gp, layer="aoi", driver="GPKG")
    pts.drop(columns=[c for c in pts.columns if c in ("lat", "lon")]).to_file(gp, layer="trial_points", driver="GPKG")
    F = pd.concat(out_ftw)
    F["time"] = F["time"].astype(str)
    F.to_file(gp, layer="ftw", driver="GPKG")
    pd.concat(out_sam).to_file(gp, layer="sam", driver="GPKG")
    S.to_csv(os.path.join(a.out_dir, "ftw_vs_sam_examples_SENSITIVE.csv"), index=False)
    print(f"wrote {gp} and {len(pts)} PNGs to {a.out_dir}")


if __name__ == "__main__":
    main()
