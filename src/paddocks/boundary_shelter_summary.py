#!/usr/bin/env python3
"""
Summarise boundary_shelter.py output: shelter by crop and season, untreed field-boundary length as a range,
planting-strip area for several belt widths, and state totals. Writes CSVs, figures and a markdown report.

    python3 boundary_shelter_summary.py --layer consensus --in-dir $V/shelter \
        --report output/BOUNDARY_SHELTER.md --fig-dir output/figures/v3

Field subsets
  all       every field of the layer
  cropping  classified as canola, cereal or legume in at least 2 of the 9 seasons, and under 20% tree cover
            inside the outline (drops forest blocks and woody remnants that SAM outlined as fields)

Untreed boundary length (shared boundaries counted once), from widest to narrowest definition
  U_r1        no tree pixel within one pixel (10 m) of the boundary sample, 2025 TERN layer
  U_r2        no tree pixel within two pixels (20 m)
  U_run100    U_r1, only untreed runs of at least 100 m
  U_internal  U_r1, only boundary shared with a neighbouring field (internal fences)
"""
import argparse
import glob
import os

import numpy as np
import pandas as pd

YEARS = list(range(2017, 2026))
CROPS = ["Canola", "Cereal", "Legume"]
COL = {"Canola": "#e0a800", "Cereal": "#8f3b1a", "Legume": "#4472c4"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
WIDTHS = [5, 10, 20, 30]
LAYER_GPKG = {
    "consensus": ("/g/data/xe2/cb8590/paddock-species-national-9km/national_consensus_2017_2025.gpkg",
                  "consensus", "field_id"),
    "paddocks": ("/g/data/xe2/cb8590/paddock-species-national-9km/national_paddocks_2017_2025.gpkg",
                 "paddocks", "paddock_id"),
}
SA2 = "/scratch/xe2/cb8590/paddock-species-data/derived/abs/SA2_2021_AUST_GDA2020.shp"
VARIANTS = {"U_r1": "No tree cover within 10 m", "U_run100": "Untreed runs of 100 m or more",
            "U_r2": "No tree cover within 20 m"}
RANGE_KEYS = list(VARIANTS)  # definitions that bound the length range; U_internal is a subset, reported apart


def md(df, index=True):
    """Markdown table without the tabulate dependency."""
    x = df.reset_index() if index else df
    cols = [str(c) for c in x.columns]
    fmt = lambda v: f"{v:,}" if isinstance(v, (int, np.integer)) else (f"{v:g}" if isinstance(v, float) else str(v))
    rows = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    rows += ["| " + " | ".join(fmt(v) for v in r) + " |" for r in x.itertuples(index=False)]
    return "\n".join(rows)


def load(layer, in_dir):
    import pyogrio
    path, lyr, idcol = LAYER_GPKG[layer]
    s = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f"{in_dir}/{layer}_0*.parquet"))],
                  ignore_index=True)
    cols = [idcol, "n_seasons_classified"] + [f"crop_{y}" for y in YEARS]
    a = pyogrio.read_dataframe(path, layer=lyr, read_geometry=False, columns=cols)
    d = s.merge(a, on=idcol, how="left", validate="one_to_one")
    d["U_r1"] = d.len_untreed_m
    d["U_r2"] = d.len_m - d.len_treed_r2_m
    d["U_run100"] = d.len_untreed_run100_m
    d["U_internal"] = d.len_untreed_shared_m
    d["cropping"] = (d.n_seasons_classified >= 2) & (d.tree_frac_inside < 0.2)
    return d


def add_state(d):
    import geopandas as gpd
    cx = d.cell.str.split("_").str[0].astype(int)
    cy = d.cell.str.split("_").str[1].astype(int)
    cells = pd.DataFrame({"cell": d.cell, "x": (cx + 0.5) * 10000, "y": (cy + 0.5) * 10000}).drop_duplicates("cell")
    pts = gpd.GeoDataFrame(cells, geometry=gpd.points_from_xy(cells.x, cells.y), crs="EPSG:3577")
    sa2 = gpd.read_file(SA2, columns=["STE_NAME21"]).to_crs(3577)
    sa2 = sa2[~sa2.geometry.is_empty & sa2.geometry.notna()]
    j = gpd.sjoin_nearest(pts, sa2, how="left", max_distance=20000).drop_duplicates("cell")
    return d.merge(j[["cell", "STE_NAME21"]].rename(columns={"STE_NAME21": "state"}), on="cell", how="left")


def wmean(v, w):
    m = np.isfinite(v) & np.isfinite(w)
    return float((v[m] * w[m]).sum() / w[m].sum()) if w[m].sum() > 0 else np.nan


def shelter_by_crop(d):
    rows = []
    for y in YEARS:
        for c in CROPS + ["Not classified"]:
            m = (d[f"crop_{y}"] == c) if c in CROPS else ~d[f"crop_{y}"].isin(CROPS)
            m &= d.cropping
            rows.append(dict(year=y, crop=c, n=int(m.sum()),
                             sheltered=wmean(d.loc[m, f"shelt_{y}"].to_numpy(float),
                                             d.loc[m, "farm_px"].to_numpy(float))))
    return pd.DataFrame(rows)


def crop_mix_by_shelter(d, y=2024):
    m = d.cropping & d[f"crop_{y}"].isin(CROPS)
    bins = [-0.01, 0.1, 0.3, 0.6, 1.0]
    labels = ["<10%", "10-30%", "30-60%", ">60%"]
    k = pd.cut(d.loc[m, f"shelt_{y}"], bins, labels=labels)
    t = pd.crosstab(k, d.loc[m, f"crop_{y}"], values=d.loc[m, "area_ha_check"], aggfunc="sum").fillna(0)
    return (t.div(t.sum(axis=1), axis=0) * 100).round(1), t.sum(axis=1)


def lengths(d, by=None):
    g = d.groupby(by) if by else [(None, d)]
    rows = []
    for k, x in g:
        r = dict(group=k, fields=len(x), area_Mha=x.area_ha_check.sum() / 1e6,
                 boundary_km=x.len_m.sum() / 1e3, treed_r1_km=x.len_treed_r1_m.sum() / 1e3)
        for v in list(VARIANTS) + ["U_internal"]:
            r[f"{v}_km"] = x[v].sum() / 1e3
        w = x.farm_px.to_numpy(float)
        r["sheltered_2025"] = wmean(x.shelt_2025.to_numpy(float), w)
        r["newshelt_100m"] = wmean(x.newshelt_100m.to_numpy(float), w)
        r["newshelt_200m"] = wmean(x.newshelt_200m.to_numpy(float), w)
        rows.append(r)
    return pd.DataFrame(rows)


def style(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(INK2)
    ax.tick_params(colors=INK2, labelcolor=INK)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)


def figures(sbc, nat, mix, fig_dir, tag):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8, "font.family": "DejaVu Sans"})
    os.makedirs(fig_dir, exist_ok=True)

    # Figure A: sheltered share of farmland by crop and season (direct labels, no legend box needed)
    fig, ax = plt.subplots(figsize=(4.6, 3.0))
    for c in CROPS:
        x = sbc[sbc.crop == c]
        ax.plot(x.year, x.sheltered * 100, color=COL[c], lw=2, marker="o", ms=4,
                markeredgecolor="white", markeredgewidth=1)
        ax.annotate(c, (x.year.iloc[-1], x.sheltered.iloc[-1] * 100), xytext=(6, 0),
                    textcoords="offset points", va="center", color=INK, fontsize=8)
    style(ax)
    ax.set_xlim(2016.6, 2026.3)
    ax.set_xticks(YEARS)
    ax.set_xticklabels([str(y)[2:] if i else str(y) for i, y in enumerate(YEARS)])
    ax.set_ylabel("Sheltered share of farmland (%)")
    ax.set_title("Shelter by crop group and season", loc="left", color=INK)
    ax.set_ylim(0, 25)
    fig.savefig(f"{fig_dir}/shelter_by_crop_{tag}.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # Figure B: untreed boundary length (range) and strip area by belt width
    n = nat[nat.group == "cropping"].iloc[0]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(width_ratios=[1.1, 1]))
    keys = RANGE_KEYS
    vals = [n[f"{k}_km"] / 1e3 for k in keys]
    yy = np.arange(len(keys))[::-1]
    a1.barh(yy, vals, color="#8a8a8a", height=0.55)
    for yv, v in zip(yy, vals):
        a1.annotate(f"{v:,.0f}", (v, yv), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5,
                    color=INK)
    a1.set_yticks(yy)
    a1.set_yticklabels([VARIANTS[k] for k in keys])
    a1.set_xlabel("Untreed field boundary ('000 km)")
    a1.set_title("(a) Untreed boundary length", loc="left", color=INK)
    style(a1)
    a1.grid(axis="y", visible=False)
    a1.grid(axis="x", color=GRID, lw=0.6)
    a1.set_xlim(0, max(vals) * 1.2)
    lo_k, hi_k = min(vals), max(vals)
    wa = np.array(WIDTHS)
    lo_a, hi_a = wa * lo_k * 1e3 / 1e4 / 1e6 * 1e3, wa * hi_k * 1e3 / 1e4 / 1e6 * 1e3  # M ha
    xp = np.arange(len(wa))
    a2.vlines(xp, lo_a, hi_a, color=INK2, lw=2)
    a2.scatter(xp, hi_a, s=28, color=INK2, zorder=3, edgecolor="white", linewidth=1)
    a2.scatter(xp, lo_a, s=28, color=INK2, zorder=3, edgecolor="white", linewidth=1)
    for w, l, h in zip(xp, lo_a, hi_a):
        a2.annotate(f"{l:.2f}-{h:.2f}", (w, h), xytext=(0, 6), textcoords="offset points", ha="center",
                    fontsize=7.5, color=INK)
    a2.set_xticks(xp)
    a2.set_xticklabels([f"{w} m" for w in wa])
    a2.set_xlabel("Belt width")
    a2.set_ylabel("Strip area (M ha)")
    a2.set_ylim(0, hi_a.max() * 1.2)
    a2.set_xlim(-0.6, len(wa) - 0.4)
    a2.set_title("(b) Area of belts on those boundaries", loc="left", color=INK)
    style(a2)
    fig.tight_layout(w_pad=2.5)
    fig.savefig(f"{fig_dir}/boundary_opportunity_{tag}.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # Figure D: the three panels the manuscript uses, in one row
    fig, (b1, b2, b3) = plt.subplots(1, 3, figsize=(9.0, 2.8), gridspec_kw=dict(width_ratios=[1.1, 1.0, 1.0]),
                                     layout="constrained")
    for c in CROPS:
        x = sbc[sbc.crop == c]
        b1.plot(x.year, x.sheltered * 100, color=COL[c], lw=2, marker="o", ms=3.5, markeredgecolor="white",
                markeredgewidth=0.8, label=c)
    b1.set_ylim(0, 25); b1.set_xticks(YEARS[::2]); b1.set_ylabel("Sheltered farmland (%)")
    b1.legend(frameon=False, fontsize=7, loc="lower left", ncol=3, handlelength=1.2, columnspacing=0.8)
    b1.set_title("(a) Shelter by crop group", loc="left", color=INK)
    style(b1)
    yy = np.arange(len(keys))[::-1]
    b2.barh(yy, vals, color="#8a8a8a", height=0.55)
    for yv, v in zip(yy, vals):
        b2.annotate(f"{v:,.0f}", (v, yv), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7)
    short = {"U_r1": "No tree cover\nwithin 10 m", "U_run100": "Untreed runs\nof 100 m or more",
             "U_r2": "No tree cover\nwithin 20 m"}
    b2.set_yticks(yy); b2.set_yticklabels([short[k] for k in keys], fontsize=7)
    b2.set_xlabel("Untreed boundary ('000 km)"); b2.set_xlim(0, max(vals) * 1.25)
    b2.set_title("(b) Untreed paddock boundary", loc="left", color=INK)
    style(b2); b2.grid(axis="y", visible=False); b2.grid(axis="x", color=GRID, lw=0.6)
    b3.vlines(xp, lo_a, hi_a, color=INK2, lw=2)
    b3.scatter(np.r_[xp, xp], np.r_[lo_a, hi_a], s=22, color=INK2, zorder=3, edgecolor="white", linewidth=0.8)
    for w, l, h in zip(xp, lo_a, hi_a):
        b3.annotate(f"{l:.1f}-{h:.1f}", (w, h), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=7)
    b3.set_xticks(xp); b3.set_xticklabels([f"{w} m" for w in wa]); b3.set_xlabel("Belt width")
    b3.set_ylabel("Belt area (M ha)"); b3.set_ylim(0, hi_a.max() * 1.22); b3.set_xlim(-0.6, len(wa) - 0.4)
    b3.set_title("(c) Area of belts on those boundaries", loc="left", color=INK)
    style(b3)
    fig.savefig(f"{fig_dir}/shelter_combined_{tag}.png", dpi=250, bbox_inches="tight")
    plt.close(fig)

    # Figure C: crop mix by shelter class (100% stacked bars with 2 px gaps, legend plus direct labels)
    fig, ax = plt.subplots(figsize=(4.6, 2.6))
    yy = np.arange(len(mix))[::-1]
    left = np.zeros(len(mix))
    for c in CROPS:
        v = mix[c].to_numpy()
        ax.barh(yy, v, left=left, color=COL[c], height=0.6, edgecolor="white", linewidth=1.5, label=c)
        for yi, (l, vv) in enumerate(zip(left, v)):
            if vv >= 8:
                ax.annotate(f"{vv:.0f}%", (l + vv / 2, yy[yi]), ha="center", va="center", fontsize=7,
                            color="white" if c != "Canola" else INK)
        left += v
    ax.set_yticks(yy)
    ax.set_yticklabels(mix.index.astype(str))
    ax.set_ylabel("Sheltered share of field, 2024")
    ax.set_xlabel("Share of field area (%)")
    ax.set_xlim(0, 100)
    ax.legend(ncol=3, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=7.5)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.savefig(f"{fig_dir}/crop_mix_by_shelter_{tag}.png", dpi=250, bbox_inches="tight")
    plt.close(fig)


def report(d, sbc, nat, st, mix, mix_n, out, tag, fig_dir):
    c = nat[nat.group == "cropping"].iloc[0]
    a = nat[nat.group == "all"].iloc[0]
    keys = RANGE_KEYS
    lo_k, hi_k = min(c[f"{k}_km"] for k in keys), max(c[f"{k}_km"] for k in keys)
    L = []
    L.append(f"# Field boundaries and shelterbelts ({tag} layer)\n")
    L.append("Script `src/paddocks/boundary_shelter.py` (PBS, 4 x 14 cores, about 3.6 SU) and "
             "`src/paddocks/boundary_shelter_summary.py`. Tree and shelter layers: TERN deposit "
             "Sentinel-2 `shelter_categories` 2017-2025 (shelterbelts2). Tree cover on the boundary uses the 2025 layer.\n")
    L.append("## Fields\n")
    L.append(f"- All fields: {int(a.fields):,} ({a.area_Mha:.1f} M ha).")
    L.append(f"- Cropping fields (classified in 2 or more seasons, under 20% tree cover inside): "
             f"{int(c.fields):,} ({c.area_Mha:.1f} M ha).\n")
    L.append("## Untreed boundary length, cropping fields (shared boundaries counted once)\n")
    L.append(f"- Total boundary: {c.boundary_km:,.0f} km; within 10 m of tree cover: {c.treed_r1_km:,.0f} km "
             f"({c.treed_r1_km / c.boundary_km * 100:.0f}%).")
    for k in keys:
        L.append(f"- {VARIANTS[k]}: {c[f'{k}_km']:,.0f} km")
    L.append(f"\nRange: {lo_k:,.0f} to {hi_k:,.0f} km. Of the widest definition, {c.U_internal_km:,.0f} km is "
             f"boundary shared with another mapped field (within 30 m), so an internal fence line.\n")
    L.append("## Belt area on untreed boundaries (length range x width)\n")
    for w in WIDTHS:
        lo, hi = lo_k * 1e3 * w / 1e4, hi_k * 1e3 * w / 1e4
        L.append(f"- {w} m: {lo / 1e6:.2f} to {hi / 1e6:.2f} M ha "
                 f"({lo / (c.area_Mha * 1e6) * 100:.1f}% to {hi / (c.area_Mha * 1e6) * 100:.1f}% of the field area)")
    L.append("\n## Shelter now and the upper bound from boundary belts (2025, farmland-weighted)\n")
    L.append(f"- Sheltered now: {c.sheltered_2025 * 100:.1f}% of farmland in cropping fields.")
    L.append(f"- Unsheltered farmland within 100 m of an untreed boundary: {c.newshelt_100m * 100:.1f}%; "
             f"within 200 m: {c.newshelt_200m * 100:.1f}%. No wind direction, so an upper bound.\n")
    L.append("## Sheltered share of farmland by crop group and season (cropping fields)\n")
    L.append(f"![]({os.path.relpath(fig_dir, os.path.dirname(out))}/shelter_by_crop_{tag}.png)\n")
    p = sbc.pivot(index="year", columns="crop", values="sheltered").mul(100).round(1)
    p.index = p.index.astype(str)
    L.append(md(p) + "\n")
    L.append("## Crop mix by shelter class, 2024 (share of field area)\n")
    L.append(f"![]({os.path.relpath(fig_dir, os.path.dirname(out))}/crop_mix_by_shelter_{tag}.png)\n")
    mm = mix.copy()
    mm["field area (M ha)"] = (mix_n / 1e6).round(2)
    L.append(md(mm) + "\n")
    L.append("## By state, cropping fields\n")
    L.append(f"![]({os.path.relpath(fig_dir, os.path.dirname(out))}/boundary_opportunity_{tag}.png)\n")
    s = st[["group", "fields", "area_Mha", "U_r1_km", "U_r2_km", "U_run100_km", "U_internal_km",
            "sheltered_2025", "newshelt_200m"]].copy()
    s["sheltered_2025"] = (s.sheltered_2025 * 100).round(1)
    s["newshelt_200m"] = (s.newshelt_200m * 100).round(1)
    for k in ["U_r1_km", "U_r2_km", "U_run100_km", "U_internal_km"]:
        s[k] = s[k].round(0).astype(int)
    s["area_Mha"] = s.area_Mha.round(2)
    L.append(md(s.rename(columns={"group": "state"}), index=False) + "\n")
    L.append("## Caveats\n")
    L.append("- Tree cover is the 2025 TERN Sentinel-2 layer at 10 m, so narrow or sparse rows can be missed.")
    L.append("- The consensus outline is one season's segmentation, so some outer boundaries follow roads or "
             "creeks that already carry trees just outside 20 m.")
    L.append("- Strip area is length x width. It ignores corners, gateways and laneways, and planting on a shared "
             "boundary takes land from both fields.")
    open(out, "w").write("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", default="consensus", choices=list(LAYER_GPKG))
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--fig-dir", required=True)
    ap.add_argument("--csv-dir")
    a = ap.parse_args()
    d = add_state(load(a.layer, a.in_dir))
    sbc = shelter_by_crop(d)
    nat = pd.concat([lengths(d).assign(group="all"), lengths(d[d.cropping]).assign(group="cropping")])
    st = lengths(d[d.cropping], by="state").sort_values("U_r1_km", ascending=False)
    mix, mix_n = crop_mix_by_shelter(d)
    csv_dir = a.csv_dir or a.in_dir
    sbc.to_csv(f"{csv_dir}/{a.layer}_shelter_by_crop.csv", index=False)
    nat.to_csv(f"{csv_dir}/{a.layer}_national_lengths.csv", index=False)
    st.to_csv(f"{csv_dir}/{a.layer}_state_lengths.csv", index=False)
    figures(sbc, nat, mix, a.fig_dir, a.layer)
    report(d, sbc, nat, st, mix, mix_n, a.report, a.layer, a.fig_dir)
    print(open(a.report).read())


if __name__ == "__main__":
    main()
