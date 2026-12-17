#!/usr/bin/env python3
"""
How many fields repeat between seasons, by IoU threshold and number of seasons.

Re-uses the matching of `national_consensus.py` (5-300 ha polygons from the nine released maps,
every pair of seasons, edges at IoU >= 0.5) and then, for each threshold in --ious, keeps the
edges at or above it, joins them into connected components and counts components by the number
of distinct seasons they span (2-9). One GeoPackage per threshold holds every component found
in at least --min-years seasons, with n_seasons_found and crop_<year>, so any season threshold
can be applied by filtering. The outline is the medoid: the member with the highest mean IoU to
the component's other members (the released layer used the largest member).

    python3 consensus_grid.py --out-dir DIR --report ../../output/CONSENSUS_IOU_GRID.md --workers 13
"""
import argparse
import multiprocessing as mp
import os

import numpy as np
import pandas as pd
import pyogrio
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

import national_consensus as nc

YEARS = nc.YEARS
MAPS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_{y}_crops_final.gpkg"


def load(y, lo, hi, bbox=None):
    """nc.load on the /g/data copies of the released maps (identical to the scratch ones)."""
    import shapely
    g = pyogrio.read_dataframe(MAPS.format(y=y), layer="crops", bbox=bbox,
                               columns=["area_ha", "abstain_reason", "pred", "confidence"])
    g = g[(g.area_ha >= lo) & (g.area_ha <= hi)].reset_index(drop=True)
    geom = g.geometry.to_numpy()
    bad = ~shapely.is_valid(geom)
    if bad.any():
        geom[bad] = shapely.make_valid(geom[bad])
    ab = g["abstain_reason"].fillna("")
    cls = g["pred"].isin(nc.CROPS) & ab.isin(["", "no_crop_shape"])
    return (np.asarray(geom), shapely.area(geom), g["pred"].where(cls, None).to_numpy(object),
            g["confidence"].where(cls, np.nan).to_numpy(float))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--ious", default="0.5,0.6,0.7,0.8,0.9")
    ap.add_argument("--min-years", type=int, default=2)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--bbox")
    args = ap.parse_args()
    ious = [float(v) for v in args.ious.split(",")]
    bbox = tuple(float(v) for v in args.bbox.split(",")) if args.bbox else None
    os.makedirs(args.out_dir, exist_ok=True)

    G, A, C, F, O = [], [], [], [], []
    off = 0
    for y in YEARS:
        g, ar, c, cf = load(y, 5.0, 300.0, bbox)
        G.append(g); A.append(ar); C.append(c); F.append(cf); O.append(off)
        off += len(g)
        nc.log(f"{y}: {len(g):,} polygons")
    nc.GEOMS, nc.AREAS, nc.OFFS = G, A, O
    N = off
    year_of = np.concatenate([np.full(len(g), y) for g, y in zip(G, YEARS)])
    crop = np.concatenate(C)
    area = np.concatenate(A) / 1e4
    pairs = [(a, b, min(ious)) for a in range(len(YEARS)) for b in range(a + 1, len(YEARS))]
    U, V, W = [], [], []
    with mp.get_context("fork").Pool(args.workers) as pool:
        for u, v, w in pool.imap_unordered(nc.match_pair, pairs):
            U.append(u); V.append(v); W.append(w)
    U, V, W = np.concatenate(U), np.concatenate(V), np.concatenate(W)
    nc.log(f"{len(U):,} edges at IoU >= {min(ious)}")
    geom_all = np.concatenate(G)

    rows = []
    for t in ious:
        k = W >= t
        u, v, w = U[k], V[k], W[k]
        ncomp, lab = connected_components(coo_matrix((np.ones(len(u)), (u, v)), shape=(N, N)), directed=False)
        nodes = pd.DataFrame(dict(node=np.arange(N), comp=lab, year=year_of, crop=crop, area=area))
        ny = nodes.groupby("comp")["year"].nunique()
        cnt = ny.value_counts().reindex(range(1, 10), fill_value=0)
        rows.append(dict(iou=t, **{f"y{n}": int(cnt[n]) for n in range(1, 10)}))
        nc.log(f"IoU {t}: " + ", ".join(f"{n}:{cnt[n]:,}" for n in range(2, 10)))
        keep = ny[ny >= args.min_years].index
        K = nodes[nodes.comp.isin(keep)]
        # medoid: highest mean IoU to the other members of the component
        E = pd.DataFrame(dict(a=np.r_[u, v], iou=np.r_[w, w]))
        miou = E.groupby("a")["iou"].mean()
        K = K.assign(miou=K.node.map(miou).fillna(0.0))
        med = K.loc[K.groupby("comp")["miou"].idxmax()]
        P = (K.assign(is_med=K.node.isin(med.node))
              .sort_values(["comp", "year", "is_med", "miou"], ascending=[True, True, False, False])
              .drop_duplicates(["comp", "year"]))
        crops_w = P.pivot(index="comp", columns="year", values="crop")
        med = med.set_index("comp").loc[crops_w.index]
        out = pd.DataFrame(dict(field_id=np.arange(1, len(med) + 1), area_ha=med.area.values.round(2),
                                outline_season=med.year.values,
                                n_seasons_found=ny.loc[crops_w.index].values,
                                n_seasons_classified=crops_w.notna().sum(axis=1).values))
        for y in YEARS:
            out[f"crop_{y}"] = crops_w[y].values if y in crops_w else None
        import geopandas as gpd
        gdf = gpd.GeoDataFrame(out, geometry=geom_all[med.node.values], crs="EPSG:3577")
        f = f"{args.out_dir}/consensus_iou{int(round(t * 100))}_min{args.min_years}.gpkg"
        if os.path.exists(f + ".part"):
            os.remove(f + ".part")
        pyogrio.write_dataframe(gdf, f + ".part", layer="consensus", driver="GPKG")
        os.replace(f + ".part", f)
        nc.log(f"wrote {len(gdf):,} -> {f}")

    T = pd.DataFrame(rows)
    L = ["# Fields repeated between seasons, by IoU threshold and number of seasons", "",
         "Written by `src/paddocks/consensus_grid.py` from the nine released maps (polygons of 5-300 ha). "
         "Each cell is the number of fields (connected groups of polygons from different seasons, every "
         "link at or above the IoU threshold) found in exactly that many seasons. Aggregate only.", "",
         "| IoU | " + " | ".join(f"{n} seasons" for n in range(1, 10)) + " | found in >= 2 | found in >= 5 |",
         "|---|" + "---:|" * 11]
    for r in rows:
        ge2 = sum(r[f"y{n}"] for n in range(2, 10)); ge5 = sum(r[f"y{n}"] for n in range(5, 10))
        L.append(f"| {r['iou']:.1f} | " + " | ".join(f"{r[f'y{n}']:,}" for n in range(1, 10))
                 + f" | {ge2:,} | {ge5:,} |")
    L += ["", f"GeoPackages (one per threshold, fields found in at least {args.min_years} seasons, "
              f"medoid outline): `{args.out_dir}`", ""]
    open(args.report, "w").write("\n".join(L) + "\n")
    T.to_csv(os.path.join(args.out_dir, "iou_grid.csv"), index=False)
    nc.log(f"report -> {args.report}")


if __name__ == "__main__":
    main()
