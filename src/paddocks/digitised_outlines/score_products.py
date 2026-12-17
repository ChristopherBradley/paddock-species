#!/usr/bin/env python
"""Score field-boundary products against the checked reference outlines (no NVT data).

Reference: one outline per in-domain sample point, from outlines_auto.gpkg (layer auto) filtered by a
ratings CSV (pid, rating), or from Chris's checked layer (same gpkg, layer reviewed, with column
status in ok/fixed). Products, read inside each chip window and clipped to it:
  annual_all         national_<Y>_crops_final.gpkg            every SAM segment of season Y
  annual_classified  national_<Y>_crops_final_classified.gpkg  the released crop map of season Y
  field_layer        national_paddocks_2017_2025.gpkg          multi-year field layer
  ftw                Fields of the World, label == field, vintage nearest the capture year
Y is the winter-crop season the image shows: the capture year, or the year before for a capture in
January to April (stubble of the last harvest), clipped to 2017-2025. FTW uses 2024 for seasons up to
2024 and 2025 after.

Per point and product, with S* the product polygon that overlaps the reference R the most:
  iou              |R n S*| / |R u S*|                 (0 when nothing overlaps)
  os, us           1 - |R n S*|/|R|, 1 - |R n S*|/|S*| (over- and under-segmentation)
  cover            share of R covered by any product polygon
  bd_mean_m        mean distance from R's boundary to S*'s boundary, both directions averaged
                   (chip-edge parts of R are left out)
  bf10             share of R's boundary within 10 m (one Sentinel-2 pixel) of S*'s boundary
  inset_m          area of R outside S* divided by the length of R's boundary (chip edge left out):
                   the mean width of the strip a product leaves off the field edge
  outset_m         the same for S* outside R
  outcome          missed (cover < 0.1) | matched (iou >= 0.5) | split (|RnS*|/|R| < 0.5) |
                   merged (|RnS*|/|S*| < 0.5) | shifted (the rest)
Estimates: area-weighted (design weight A_h / n_h, i.e. per unit of cropping area) and field-weighted
(design weight / reference area, Horvitz-Thompson for size-biased draws), with 95 % intervals from a
stratified bootstrap (2,000 draws).

    score_products.py --dir DIR --ratings ratings.csv --label pilot --out-csv scores.csv
                      --out-json summary.json [--reviewed]
"""
import argparse
import json
import os

import numpy as np
import pandas as pd

M = "/g/data/xe2/cb8590/paddock-species-national-9km"
PRODUCTS = ["annual_all", "annual_classified", "field_layer", "ftw"]


def boundary_metrics(R, S, chip, step=5.0, tol=10.0):
    from shapely.geometry import MultiPoint
    from shapely.ops import unary_union
    if S is None or S.is_empty:
        return np.nan, 0.0
    rb = R.boundary.difference(chip.exterior.buffer(1.0))
    sb = S.boundary.difference(chip.exterior.buffer(1.0))
    if rb.is_empty or sb.is_empty:
        return np.nan, np.nan

    def sample(line):
        L = line.length
        return [line.interpolate(d) for d in np.arange(0, L, step)]
    rp, sp = sample(rb), sample(sb)
    d_rs = np.array([p.distance(sb) for p in rp])
    d_sr = np.array([p.distance(rb) for p in sp])
    return float((d_rs.mean() + d_sr.mean()) / 2), float((d_rs <= tol).mean())


def score_one(R, polys, chip):
    out = dict(iou=0.0, os=1.0, us=np.nan, cover=0.0, n_overlap=0, s_area_ha=np.nan,
               bd_mean_m=np.nan, bf10=0.0, inset_m=np.nan, outset_m=np.nan, outcome="missed")
    if polys is None or len(polys) == 0:
        return out
    g = polys.geometry.intersection(chip)
    g = g[~g.is_empty & (g.area > 1.0)]
    if len(g) == 0:
        return out
    inter = g.intersection(R).area
    k = int(np.argmax(inter.values))
    S = g.iloc[k]
    I = float(inter.iloc[k])
    from shapely.ops import unary_union
    cover = float(unary_union(list(g[inter > 0])).intersection(R).area / R.area) if I > 0 else 0.0
    out.update(n_overlap=int((inter > 0.01 * R.area).sum()), cover=cover)
    if I <= 0 or cover < 0.1:
        return out
    iou = I / (R.area + S.area - I)
    a, b = I / R.area, I / S.area
    bd, bf = boundary_metrics(R, S, chip)
    L = R.boundary.difference(chip.exterior.buffer(1.0)).length
    out.update(iou=float(iou), os=float(1 - a), us=float(1 - b), s_area_ha=float(S.area / 1e4),
               bd_mean_m=bd, bf10=bf, inset_m=float((R.area - I) / L) if L > 0 else np.nan,
               outset_m=float((S.area - I) / L) if L > 0 else np.nan)
    out["outcome"] = ("matched" if iou >= 0.5 else "split" if a < 0.5 else
                      "merged" if b < 0.5 else "shifted")
    return out


def wmedian(x, w):
    o = np.argsort(x)
    x, w = np.asarray(x)[o], np.asarray(w)[o]
    c = np.cumsum(w) / w.sum()
    return float(x[np.searchsorted(c, 0.5)])


def estimates(df, weight_col, B=2000, seed=1):
    """Weighted median IoU, share matched and median boundary distance, stratified bootstrap CI."""
    rng = np.random.default_rng(seed)

    def stat(d):
        w = d[weight_col].values
        bd = d.bd_mean_m.values
        ok = np.isfinite(bd)
        return (wmedian(d.iou.values, w), float(np.average(d.outcome.eq("matched"), weights=w)),
                wmedian(bd[ok], w[ok]) if ok.any() else np.nan)
    point = stat(df)
    groups = [g for _, g in df.groupby("state")]
    boots = []
    for _ in range(B):
        d = pd.concat([g.iloc[rng.integers(0, len(g), len(g))] for g in groups])
        boots.append(stat(d))
    boots = np.array(boots)
    lo, hi = np.nanpercentile(boots, 2.5, axis=0), np.nanpercentile(boots, 97.5, axis=0)
    keys = ["median_iou", "share_matched", "median_bd_m"]
    return {k: dict(est=point[i], lo=float(lo[i]), hi=float(hi[i])) for i, k in enumerate(keys)}


def main():
    import geopandas as gpd
    from shapely.geometry import Point, box

    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--ratings", help="pid,rating csv; rating 'good' rows are scored")
    ap.add_argument("--reviewed", action="store_true", help="use layer reviewed, status ok/fixed")
    ap.add_argument("--label", default="pilot")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-json", required=True)
    a = ap.parse_args()

    gp = os.path.join(a.dir, "outlines_auto.gpkg")
    if a.reviewed:
        # The checker's layer: status ok/fixed are references; use_mask swaps in a SAM candidate.
        pk = os.path.join(a.dir, f"digitised_outlines_{a.label}.gpkg")
        ref = gpd.read_file(pk, layer="reference")
        ref = ref[ref.status.astype(str).str.strip().str.lower().isin(["ok", "fixed"])].copy()
        cand = gpd.read_file(pk, layer="candidates").set_index(["pid", "mask_idx"])
        um = pd.to_numeric(ref.use_mask, errors="coerce")
        for i in ref.index[um.notna()]:
            ref.loc[i, "geometry"] = cand.loc[(ref.at[i, "pid"], int(um[i])), "geometry"]
    else:
        # Claude's ratings: 'good' outlines, plus 'fixable' ones whose fix is a candidate swap.
        ref = gpd.read_file(gp, layer="auto")
        rt = pd.read_csv(a.ratings)
        ref = ref.merge(rt[["pid", "rating", "use_mask"]], on="pid")
        swap = (ref.rating == "fixable") & ref.use_mask.notna()
        ref = ref[(ref.rating == "good") | swap].copy()
        cand = gpd.read_file(gp, layer="candidates").set_index(["pid", "mask_idx"])
        for i in ref.index[ref.use_mask.notna()]:
            ref.loc[i, "geometry"] = cand.loc[(ref.at[i, "pid"], int(ref.at[i, "use_mask"])),
                                              "geometry"]
            ref.loc[i, "edge_frac"] = cand.loc[(ref.at[i, "pid"], int(ref.at[i, "use_mask"])),
                                               "edge_frac"]
    pts = pd.read_csv(os.path.join(a.dir, "sample", "sample_points.csv")).set_index("pid")
    chips = pd.read_csv(os.path.join(a.dir, "chips.csv"))
    chips = chips[chips.status == "ok"].drop_duplicates("pid", keep="last").set_index("pid")
    ftw_path = os.path.join(a.dir, f"ftw_{a.label}.gpkg")
    ftw = gpd.read_file(ftw_path)
    ftw = ftw[ftw.label == "field"].to_crs("EPSG:3577")
    ftw["fyear"] = pd.to_datetime(ftw["time"], errors="coerce").dt.year
    ftw["geometry"] = ftw.geometry.buffer(0)
    print(f"{len(ref)} reference outlines; FTW field polygons by year "
          f"{ftw.fyear.value_counts().to_dict()}", flush=True)

    rows = []
    for r in ref.itertuples():
        c = chips.loc[r.pid]
        p = pts.loc[r.pid]
        half = float(c.half_m)
        chip = box(c.x - half, c.y - half, c.x + half, c.y + half)
        cap = str(int(c.capture_date))
        cy, cm = int(cap[:4]), int(cap[4:6])
        season = cy if cm >= 5 else cy - 1
        Y = min(max(season, 2017), 2025)
        fy = 2024 if Y <= 2024 else 2025
        R = r.geometry.buffer(0)
        bb = chip.bounds
        src = {
            "annual_all": (f"{M}/national_{Y}_crops_final.gpkg", None),
            "annual_classified": (f"{M}/national_{Y}_crops_final_classified.gpkg", "crops"),
            "field_layer": (f"{M}/national_paddocks_2017_2025.gpkg", None),
        }
        base = dict(pid=r.pid, state=r.state, capture_date=cap, map_year=Y, ftw_year=fy,
                    ref_area_ha=R.area / 1e4, ref_edge_frac=r.edge_frac,
                    w_area=float(p.frame_ha) / float(p.n_h))
        for prod in PRODUCTS:
            if prod == "ftw":
                polys = ftw[(ftw.fyear == fy) & ftw.intersects(chip)]
            else:
                path, layer = src[prod]
                polys = gpd.read_file(path, bbox=bb, layer=layer) if layer else \
                    gpd.read_file(path, bbox=bb)
                polys = polys[[polys.geometry.name]].copy()
                polys["geometry"] = polys.geometry.buffer(0)
            rows.append(dict(base, product=prod, **score_one(R, polys, chip)))
        print(f"scored {r.pid} ({Y}, FTW {fy})", flush=True)
    df = pd.DataFrame(rows)
    # pilot design weights: A_h / (in-domain points scored in stratum h)
    nh = df[df["product"] == "annual_all"].groupby("state").size()
    df["w_area"] = df.apply(lambda x: float(pts[pts.state == x.state].frame_ha.iloc[0]) /
                            nh[x.state], axis=1)
    df["w_field"] = df.w_area / df.ref_area_ha
    df.to_csv(a.out_csv, index=False)

    summ = dict(label=a.label, n_ref=int(len(ref)), products={})
    for prod, d in df.groupby("product"):
        summ["products"][prod] = dict(
            area_weighted=estimates(d, "w_area"), field_weighted=estimates(d, "w_field"),
            outcomes=d.outcome.value_counts().to_dict(),
            unweighted_median_iou=float(d.iou.median()),
            unweighted_share_matched=float(d.outcome.eq("matched").mean()))
    with open(a.out_json, "w") as fh:
        json.dump(summ, fh, indent=1)
    for prod, s in summ["products"].items():
        aw = s["area_weighted"]
        print(f"{prod:18s} median IoU {aw['median_iou']['est']:.2f} "
              f"[{aw['median_iou']['lo']:.2f}, {aw['median_iou']['hi']:.2f}]  matched "
              f"{aw['share_matched']['est']:.0%} [{aw['share_matched']['lo']:.0%}, "
              f"{aw['share_matched']['hi']:.0%}]  {s['outcomes']}")


if __name__ == "__main__":
    main()
