#!/usr/bin/env python3
"""
Report on the multi-year paddock layer (paddock_layer.py): counts and sizes, how often each paddock was
segmented and classified, the label and segmentation status in every season, crop sequences, and a
comparison with the consensus layer. Reads the chunk parquets (attributes only) so it fits a login node.

    python3 paddock_layer_report.py --in-dir $V/paddocks --report ../../output/PADDOCK_LAYER.md \
        --fig-dir ../../output/figures/v3
"""
import argparse
import glob
import os
from collections import Counter

import numpy as np
import pandas as pd

YEARS = list(range(2017, 2026))
CROPS = ["Canola", "Cereal", "Legume"]
LABELS = ["Canola", "Cereal", "Legume", "NoCrop", "Unclassified", "Mixed", "None"]
COL = {"Canola": "#e0a800", "Cereal": "#8f3b1a", "Legume": "#4472c4", "NoCrop": "#9ab87a",
       "Unclassified": "#c4c4c4", "Mixed": "#8a8a8a"}
CONS = "/g/data/xe2/cb8590/paddock-species-national-9km/national_consensus_2017_2025.gpkg"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"


def md(df, index=True):
    x = df.reset_index() if index else df
    cols = [str(c) for c in x.columns]
    f = lambda v: f"{v:,}" if isinstance(v, (int, np.integer)) else (f"{v:.1f}" if isinstance(v, float) else str(v))
    return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join(f(v) for v in r) + " |" for r in x.itertuples(index=False)])


def load(in_dir):
    cols = (["area_ha", "edge_years_mean", "n_seasons_present", "n_seasons_classified", "n_crop_groups",
             "n_seasons_split", "n_seasons_merged"] + [f"crop_{y}" for y in YEARS] +
            [f"status_{y}" for y in YEARS])
    parts = []
    for f in sorted(glob.glob(f"{in_dir}/paddocks_*.parquet")):
        d = pd.read_parquet(f, columns=cols)
        for c in d.columns:
            if d[c].dtype == object:
                d[c] = d[c].astype("category")
        parts.append(d)
    d = pd.concat(parts, ignore_index=True)
    for c in d.columns:
        if d[c].dtype == object:
            d[c] = d[c].astype("category")
    return d


def sequences(d, k):
    a = np.stack([d[f"crop_{y}"].astype(str).to_numpy() for y in YEARS], axis=1)
    cnt = Counter()
    for i in range(len(YEARS) - k + 1):
        w = a[:, i:i + k]
        ok = np.isin(w, CROPS).all(axis=1)
        cnt.update(map(tuple, w[ok]))
    n = sum(cnt.values())
    return n, [(" - ".join(s), c / n * 100) for s, c in cnt.most_common(8)]


def transitions(d):
    t = Counter()
    for y0, y1 in zip(YEARS[:-1], YEARS[1:]):
        a, b = d[f"crop_{y0}"].astype(str), d[f"crop_{y1}"].astype(str)
        ok = a.isin(CROPS) & b.isin(CROPS)
        t.update(zip(a[ok], b[ok]))
    m = pd.DataFrame(0.0, index=CROPS, columns=CROPS)
    for (i, j), c in t.items():
        m.loc[i, j] = c
    return (m.div(m.sum(axis=1), axis=0) * 100).round(1), int(m.values.sum())


def figure(d, fig_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 9})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(7.4, 2.9), gridspec_kw=dict(width_ratios=[1, 1.35]))
    # (a) paddocks by number of seasons classified
    v = d.n_seasons_classified.value_counts().reindex(range(10), fill_value=0)
    area = d.groupby("n_seasons_classified").area_ha.sum().reindex(range(10), fill_value=0) / 1e6
    a1.bar(v.index, area.values, color="#8a8a8a", width=0.7)
    a1.set_xticks(range(10))
    a1.set_xlabel("Seasons classified as a crop group (of 9)")
    a1.set_ylabel("Paddock area (M ha)")
    a1.set_title("(a) Paddocks by seasons classified", loc="left", color=INK)
    for s in ("top", "right"):
        a1.spines[s].set_visible(False)
    a1.grid(axis="y", color=GRID, lw=0.6); a1.set_axisbelow(True)
    # (b) label of the paddock in each season, by area, for paddocks classified in 2+ seasons
    c = d[d.n_seasons_classified >= 2]
    labs = ["Canola", "Cereal", "Legume", "NoCrop", "Unclassified", "Mixed"]
    bottom = np.zeros(len(YEARS))
    for lab in labs:
        h = np.array([c.loc[c[f"crop_{y}"] == lab, "area_ha"].sum() / 1e6 for y in YEARS])
        a2.bar(YEARS, h, bottom=bottom, color=COL[lab], width=0.7, edgecolor="white", linewidth=1, label=lab)
        bottom += h
    a2.set_xticks(YEARS)
    a2.set_xticklabels([str(y)[2:] if i else str(y) for i, y in enumerate(YEARS)])
    a2.set_ylabel("Area (M ha)")
    a2.set_title("(b) Label in each season, paddocks classified 2+ seasons", loc="left", color=INK)
    h, l = a2.get_legend_handles_labels()
    a2.legend(h[::-1], l[::-1], ncol=1, frameon=False, fontsize=7, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    for s in ("top", "right"):
        a2.spines[s].set_visible(False)
    a2.grid(axis="y", color=GRID, lw=0.6); a2.set_axisbelow(True)
    fig.tight_layout(w_pad=2)
    os.makedirs(fig_dir, exist_ok=True)
    fig.savefig(f"{fig_dir}/paddock_layer_summary.png", dpi=250, bbox_inches="tight")
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in-dir", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--fig-dir", required=True)
    a = ap.parse_args()
    d = load(a.in_dir)
    figure(d, a.fig_dir)
    crop2 = d.n_seasons_classified >= 2
    L = ["# Multi-year paddock layer (boundary persistence)\n",
         "Script `src/paddocks/paddock_layer.py` (method in its docstring), PBS 4 x 14 cores plus a rerun of "
         "1,433 cells after a bug fix, about 12 SU. Output `/g/data/xe2/cb8590/paddock-species-national-9km/"
         "national_paddocks_2017_2025.gpkg`, layer `paddocks`. Report script `src/paddocks/paddock_layer_report.py`.\n",
         "## Size and coverage\n",
         f"- Paddocks: {len(d):,}, {d.area_ha.sum() / 1e6:.1f} M ha. Median {d.area_ha.median():.1f} ha "
         f"(quartiles {d.area_ha.quantile(.25):.1f} and {d.area_ha.quantile(.75):.1f} ha).",
         f"- Classified as canola, cereal or legume in at least one season: {(d.n_seasons_classified >= 1).sum():,} "
         f"({d.area_ha[d.n_seasons_classified >= 1].sum() / 1e6:.1f} M ha).",
         f"- In at least two seasons: {crop2.sum():,} ({d.area_ha[crop2].sum() / 1e6:.1f} M ha). "
         "These are the cropping paddocks used below.",
         f"- Never classified: {(d.n_seasons_classified == 0).sum():,} "
         f"({d.area_ha[d.n_seasons_classified == 0].sum() / 1e6:.1f} M ha), mostly pasture and other land that "
         "SAM outlined in at least two seasons.\n",
         "![](figures/v3/paddock_layer_summary.png)\n"]
    v = pd.DataFrame({"paddocks": d.n_seasons_classified.value_counts().sort_index(),
                      "area_Mha": d.groupby("n_seasons_classified").area_ha.sum() / 1e6})
    v.index.name = "seasons classified"
    L.append(md(v) + "\n")
    L.append("## Label and segmentation status per season, cropping paddocks\n")
    c = d[crop2]
    rows = []
    for y in YEARS:
        r = {"season": str(y)}
        for lab in LABELS:
            r[lab] = (c[f"crop_{y}"] == lab).mean() * 100
        pres = c[f"status_{y}"] != "absent"
        for st in ["single", "split", "merged"]:
            r[f"{st} (% of present)"] = (c.loc[pres, f"status_{y}"] == st).mean() * 100
        rows.append(r)
    L.append("Share of cropping paddocks (%) with each label, and the segmentation status among paddocks "
             "present that season.\n")
    L.append(md(pd.DataFrame(rows), index=False) + "\n")
    L.append(f"- Paddocks split in at least one season: {(c.n_seasons_split >= 1).mean() * 100:.1f}%; merged "
             f"into a larger polygon in at least one season: {(c.n_seasons_merged >= 1).mean() * 100:.1f}%.\n")
    L.append("## Crop sequences, cropping paddocks\n")
    m, n = transitions(c)
    L.append(f"Crop group in the next season, % of {n:,} consecutive classified pairs (rows: this season).\n")
    L.append(md(m) + "\n")
    for k in (3, 4):
        n, top = sequences(c, k)
        L.append(f"Most common {k}-season sequences ({n:,} runs of {k} classified seasons):\n")
        L.append(md(pd.DataFrame(top, columns=["sequence", "share (%)"]), index=False) + "\n")
    g = c[c.n_seasons_classified >= 5]
    L.append(f"Crop groups grown on paddocks classified in 5 or more seasons ({len(g):,}): "
             + ", ".join(f"{k} group{'s' if k > 1 else ''} {v:.1f}%"
                         for k, v in (g.n_crop_groups.value_counts(normalize=True).sort_index() * 100).items()) + ".\n")
    try:
        import pyogrio
        ci = pyogrio.read_info(CONS, layer="consensus")
        L.append("## Against the consensus layer\n")
        L.append(f"- Consensus layer: {ci['features']:,} fields (IoU >= 0.5 in at least 5 of 9 seasons, 5-300 ha). "
                 f"Paddock layer: {len(d):,} paddocks, of which {crop2.sum():,} are classified in 2 or more seasons.")
        L.append("- The paddock layer keeps fields that were split or merged in some seasons, which the IoU rule "
                 "drops or chains into a neighbour.\n")
    except Exception:  # noqa: BLE001
        pass
    L.append("## Not yet done\n")
    L.append("- NoCrop is one label for every paddock below the presence gate. Splitting it into bare fallow and "
             "green pasture needs the season's NDVI curve per paddock (one feature pass, see NEXT_STEPS).")
    open(a.report, "w").write("\n".join(L))
    print("\n".join(L))


if __name__ == "__main__":
    main()
