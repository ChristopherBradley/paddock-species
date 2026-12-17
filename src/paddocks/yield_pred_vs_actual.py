#!/usr/bin/env python3
"""
Predicted vs actual yield, one row per crop group: why cereal yield ships and canola / legume
yield do not, and whether the cereal R2 is a consistent trend or only separates the extremes.

Reruns exactly the fits behind `output/YIELD_GROUP3_3INDEX.md` (train_yield.py on the ts_v2
indices, keep_reviewed, --group --crops Cereal Canola Legume; its Cereal section is identical to
`YIELD_cereal_pooled.md`) but keeps the out-of-fold predictions instead of only the summary
metrics, and asserts the recomputed R2 matches the report to 3 d.p. before plotting. HGB is
deterministic here (seed spread 0.0000 in every earlier check), so this is a true reproduction.

Drawn: the spatial split (5-fold GroupKFold on site) only, by user request 2026-11-19 — the
temporal split looks much the same, and its year+state baseline collapses to a per-state
constant (2023-24 unseen), which makes the baseline column uninformative. Both splits are still
fitted and written to the CSV and the markdown tables.

Columns: `year+state baseline` (no satellite: the bar a yield map has to beat) and `satellite
features` (the 51-column set the released `cereal_yield.joblib` uses). The `satellite +
year/state` arm is fitted and saved to the CSV but not drawn (adds nothing qualitative).

Diagnostics in the report, per crop / split / arm:
  - OLS slope of predicted on actual. 1.0 = no shrinkage; a flat middle with the ends pulled in
    gives a slope well below 1 even when R2 is respectable.
  - mean predicted yield in fixed bands of actual yield (the calibration curve drawn on the
    scatter; 1 t/ha for cereal, 0.5 t/ha for canola and legume). A consistent trend = the band
    means climb the 1:1 line all the way along.
  - Spearman rho within the inner 80% / inner 50% of actual yields. If the model only separated
    extremes these collapse towards 0. R2 on a trimmed range is NOT comparable with the
    full-range R2 (trimming shrinks the variance of y), so rho is the fair within-range number.

SENSITIVE: reads TrialCodes and per-trial yields. The predictions CSV and the figure carry
per-trial yields and are named *_SENSITIVE (gitignored). The markdown report is band-level
aggregates only and is safe to commit. A hand-written "## Reading" section in an existing
report is carried over when the report is regenerated.

    cd src/paddocks && PYTHONPATH=/g/data/xe2/cb8590/models/pylibs OMP_NUM_THREADS=1 \
      /g/data/xe2/John/geospatenv/bin/python yield_pred_vs_actual.py \
        --indices "$D/samgeo/ts_v2/*_SENSITIVE.csv" --labeled $D/nvt_trials_labeled.csv \
        --keep $D/keep_arms/keep_reviewed_SENSITIVE.csv --yields "$XLSX" \
        --report $REPO/output/YIELD_GROUP3_3INDEX.md \
        --out-csv $D/yield_pred_vs_actual_SENSITIVE.csv \
        --out-fig $REPO/output/figures/yield_pred_vs_actual_SENSITIVE.png \
        --out-md $REPO/output/YIELD_PRED_VS_ACTUAL.md
"""
import argparse
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import r2_score, mean_absolute_error
from sklearn.model_selection import GroupKFold

from train_species import BANDS, GROUP, build_features, family
from train_yield import load_ts, load_yield

CROPS = ["Cereal", "Canola", "Legume"]
CROP_LABEL = {"Cereal": "Cereal (Wheat, Barley, Oat)", "Canola": "Canola",
              "Legume": "Legume (five species pooled)"}
REPORT_ARMS = ("year+state baseline", "satellite features", "satellite + year/state")
ARMS = list(REPORT_ARMS)
DRAWN = ["year+state baseline", "satellite features"]
# With --s1 a fourth arm, "satellite features (no s1)", is inserted after the baseline: the same
# rows and features minus the @s1 columns, asserted against --report-ctl, so the two drawn
# satellite rows differ only by Sentinel-1.
ARM_LABEL = {"year+state baseline": "Year + state only, no satellite",
             "satellite features": "Satellite features"}   # overridden by --arm-label
SPLIT_LABEL = {"temporal": "temporal split (train <=2022, test 2023-24)",
               "spatial": "spatial split (5-fold GroupKFold on site)"}
# Same hexes as CLASS_COLORS in output/figures/scripts/_style.py (the paper's class colours).
CROP_COLOR = {"Canola": "#f2c134", "Cereal": "#8f3b1a", "Legume": "#4472c4"}
BAND_W = {"Cereal": 1.0, "Canola": 0.5, "Legume": 0.5}   # t/ha; actual-yield bands
MIN_TRIALS = 60   # train_yield.py skips a crop below this


def report_r2(path):
    """{(crop, split, arm): (n, R2)} parsed from the report; a missing temporal table is skipped
    (train_yield.py only writes it when the 2023-24 test set has >= 30 trials)."""
    text = open(path).read()
    out = {}
    for crop in CROPS:
        m = re.search(rf"^## {crop}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
        if not m:
            continue
        sec = m.group(1)
        for split in ["temporal", "spatial"]:
            t = re.search(rf"^### {split} transfer.*?\n\n((?:\|.*\n)+)", sec, re.M)
            if not t:
                continue
            for arm in REPORT_ARMS:   # the three rows train_yield.py writes, never the no-s1 arm
                r = re.search(rf"^\| {re.escape(arm)} \| (\d+) \| \*\*([-\d.]+)\*\*", t.group(1),
                              re.M)
                out[crop, split, arm] = (int(r.group(1)), float(r.group(2)))
    return out


def load_matrix(args):
    """Same row set, feature matrix and metadata as train_yield.py --group, including its
    multi-source assembly (--bands with --bands-keep-families gives the classifier's nine-index
    set: each source's columns get an @source suffix and the sources are inner-joined)."""
    lab = pd.read_csv(args.labeled).drop_duplicates("TrialCode")
    keep = set(pd.read_csv(args.keep).TrialCode)
    Y = load_yield(args.yields)
    sources = []
    t = load_ts(args.indices)
    sources.append(("indices", t, [c for c in t.columns if c.endswith("_pad_median")]))
    if args.bands:
        t = load_ts(args.bands)
        sources.append(("bands", t, [b for b in BANDS if b in t.columns]))
    if args.s1:
        t = load_ts(args.s1)
        sources.append(("s1", t, [c for c in t.columns if c.endswith("_pad_median")]))
    parts = []
    for name, t, cols in sources:
        t = t[t.TrialCode.isin(keep)]
        n = t.groupby("TrialCode").size()
        t = t[t.TrialCode.isin(set(n[n >= args.min_obs].index))]
        f = build_features(t, cols, False, lab)
        if name == "bands" and args.bands_keep_families is not None:
            fams = set(args.bands_keep_families)
            f = f[[c for c in f.columns if family(c) in fams]]
        if len(sources) > 1:
            f = f.add_suffix(f"@{name}")
        parts.append(f)
    F = parts[0] if len(parts) == 1 else parts[0].join(parts[1:], how="inner")
    F = F.loc[:, F.notna().any()]
    meta = lab.set_index("TrialCode").reindex(F.index)[["crop", "Year", "site", "state"]].copy()
    meta["species"] = meta["crop"]
    meta["crop"] = meta["crop"].map(GROUP)
    F = F.join(Y[["yield_tha"]])
    ok = F.yield_tha.notna() & meta.crop.notna()
    F, meta = F[ok], meta[ok]
    feat_cols = [c for c in F.columns if c != "yield_tha"]
    return F, meta, feat_cols


def predictions(F, meta, feat_cols, crop):
    """Out-of-fold predictions for one crop group, every arm, both splits."""
    sel = (meta.crop == crop).values
    sub, m = F[sel], meta[sel]
    y = sub.yield_tha.values
    X = sub[feat_cols].values
    B = pd.get_dummies(m[["Year", "state"]].astype(str)).values.astype(float)
    arms = {"year+state baseline": B}
    if "satellite features (no s1)" in ARMS:
        nos1 = [c for c in feat_cols if not c.endswith("@s1")]
        arms["satellite features (no s1)"] = sub[nos1].values
    arms.update({"satellite features": X, "satellite + year/state": np.hstack([X, B])})
    rows = []
    tr = (m.Year <= 2022).values
    te = ~tr
    if te.sum() >= 30:
        for nm, XX in arms.items():
            mo = HistGradientBoostingRegressor(random_state=0).fit(XX[tr], y[tr])
            rows.append(pd.DataFrame({"TrialCode": sub.index[te], "split": "temporal",
                                      "arm": nm, "pred": mo.predict(XX[te])}))
    gk = GroupKFold(n_splits=5)
    for nm, XX in arms.items():
        pred = np.full(len(y), np.nan)
        for a, b in gk.split(XX, y, groups=m.site.values):
            mo = HistGradientBoostingRegressor(random_state=0).fit(XX[a], y[a])
            pred[b] = mo.predict(XX[b])
        rows.append(pd.DataFrame({"TrialCode": sub.index, "split": "spatial", "arm": nm,
                                  "pred": pred}))
    P = pd.concat(rows, ignore_index=True)
    side = m[["species", "Year", "state", "site"]].copy()
    side["crop"] = crop
    side["actual"] = y
    return P.merge(side, left_on="TrialCode", right_index=True, how="left")


def band_table(d, w):
    edges = np.arange(0, np.ceil(d.actual.max() / w) * w + w, w)
    rows = []
    for b, g in d.groupby(pd.cut(d.actual, edges, right=False), observed=True):
        rows.append({"band": f"{b.left:g}-{b.right:g}", "n": len(g),
                     "mean_actual": g.actual.mean(), "mean_pred": g.pred.mean(),
                     "mean_resid": (g.pred - g.actual).mean(),
                     "mae": mean_absolute_error(g.actual, g.pred)})
    return pd.DataFrame(rows)


def panel_stats(d):
    y, p = d.actual.values, d.pred.values
    slope, intercept = np.polyfit(y, p, 1)
    out = {"n": len(d), "R2": r2_score(y, p), "slope": slope, "intercept": intercept,
           "rho": spearmanr(y, p)[0], "rmse": float(np.sqrt(np.mean((p - y) ** 2))),
           "mae": mean_absolute_error(y, p)}
    for name, lo, hi in [("inner80", 10, 90), ("inner50", 25, 75)]:
        a, b = np.percentile(y, [lo, hi])
        s = (y >= a) & (y <= b)
        out[name] = {"lo": a, "hi": b, "n": int(s.sum()), "rho": spearmanr(y[s], p[s])[0],
                     "R2": r2_score(y[s], p[s]), "mae": mean_absolute_error(y[s], p[s])}
    return out


def draw(P, stats, bands, crops, split, out):
    """2 rows (arms) x 3 columns (crop groups): landscape, for slides."""
    plt.rcParams.update({"font.size": 8, "axes.titlesize": 8.5, "axes.labelsize": 8,
                         "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7})
    fig, axes = plt.subplots(len(DRAWN), len(crops),
                             figsize=(3.5 * len(crops), 3.45 * len(DRAWN)))
    for j, crop in enumerate(crops):
        dc = P[(P.crop == crop) & (P.split == split) & P.arm.isin(DRAWN)]
        top = np.ceil(max(dc.actual.max(), dc.pred.max()))
        lim = (0, top)
        for i, arm in enumerate(DRAWN):
            ax = axes[i, j]
            d = dc[dc.arm == arm]
            ax.scatter(d.actual, d.pred, s=9, c=CROP_COLOR[crop], alpha=0.45, linewidths=0)
            ax.plot(lim, lim, color="#888888", linestyle="--", linewidth=0.8, zorder=1)
            st = stats[crop, split, arm]
            xs = np.array([d.actual.min(), d.actual.max()])
            ax.plot(xs, st["slope"] * xs + st["intercept"], color="#333333", linewidth=1.0)
            big = bands[crop, split, arm].query("n >= 10")
            ax.plot(big.mean_actual, big.mean_pred, color="black", marker="D", markersize=4,
                    linewidth=0.9, markerfacecolor="white", markeredgewidth=0.9, zorder=4)
            ax.text(0.03, 0.97,
                    f"R$^2$ {st['R2']:.2f}   RMSE {st['rmse']:.2f}   MAE {st['mae']:.2f} t/ha"
                    f"   n {st['n']}",
                    transform=ax.transAxes, va="top", ha="left", fontsize=7.5)
            ax.set_title(f"{CROP_LABEL[crop]}\n{ARM_LABEL[arm]}", loc="left")
            ax.set_xlim(lim); ax.set_ylim(lim)
            ax.set_aspect("equal")
            ax.grid(color="#e1e0d9", linewidth=0.5)
            ax.set_axisbelow(True)
            ax.spines[["top", "right"]].set_visible(False)
        axes[-1, j].set_xlabel("NVT single-site yield (t/ha)")
    for ax in axes[:, 0]:
        ax.set_ylabel("Predicted yield (t/ha)")
    handles = [Line2D([], [], color="#888888", linestyle="--", linewidth=0.8, label="1:1"),
               Line2D([], [], color="#333333", linewidth=1.0, label="OLS, predicted on actual"),
               Line2D([], [], color="black", marker="D", markersize=4, markerfacecolor="white",
                      linewidth=0.9,
                      label="Mean predicted per band of actual yield "
                            "(1 t/ha cereal, 0.5 t/ha canola and legume; n >= 10)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False,
               bbox_to_anchor=(0.5, -0.005))
    fig.suptitle(f"Out-of-fold predicted vs actual NVT trial yield, {SPLIT_LABEL[split]}",
                 fontsize=9, y=0.995)
    fig.tight_layout(rect=(0, 0.03, 1, 0.985))
    fig.savefig(out, dpi=200, bbox_inches="tight")
    plt.close(fig)


def write_md(stats, bands, rep, comp, draw_split, out, args, n_feat):
    L = ["# Predicted vs actual yield by crop group — why cereal yield ships and canola / "
         "legume yield do not", "",
         f"Written by `src/paddocks/yield_pred_vs_actual.py` ({n_feat} satellite features: "
         f"{'indices + bands, families ' + ' '.join(args.bands_keep_families or []) if args.bands else 'indices only'}{' + Sentinel-1 vv/vh/vh-vv' if args.s1 else ''}). "
         f"Same fits as `{os.path.basename(args.report)}` (recomputed R2 asserted equal to the "
         "report at 3 d.p.), keeping the out-of-fold predictions. Figure: "
         f"`output/figures/{os.path.basename(args.out_fig)}` (per-trial points, gitignored; "
         f"{draw_split} split only). Predictions for both splits and all three arms: "
         f"`$D/{os.path.basename(args.out_csv)}`.", "",
         "Band-level aggregates only below; no site-level records.", "",
         "## Reproduction check", "",
         "| crop | split | arm | n | R2 report | R2 recomputed |", "|---|---|---|---|---|---|"]
    for (crop, split, arm), st in stats.items():
        n_rep, r2_rep = rep[crop, split, arm]
        L.append(f"| {crop} | {split} | {arm} | {st['n']} | {r2_rep:.3f} | {st['R2']:.3f} |")
    L += ["", "## Species composition", ""] + [f"- {crop}: {comp[crop]}" for crop in comp]
    L += ["", "## Shrinkage and within-range ranking", "",
          "`slope` is OLS of predicted on actual (1.0 = no shrinkage towards the mean). `rho` "
          "is Spearman. The inner-80% / inner-50% columns restrict to trials whose ACTUAL yield "
          "lies between the 10th-90th / 25th-75th percentiles: if the model only separated "
          "extremes, rho within those ranges would fall towards 0. R2 on a trimmed range is "
          "shown for completeness but is not comparable with the full-range R2 (the variance "
          "of y shrinks with the range, so it always drops).", "",
          "| crop | split | arm | n | R2 | RMSE | MAE | slope | rho all | inner 80% range t/ha "
          "| n | rho | R2 | MAE | inner 50% range t/ha | n | rho | R2 | MAE |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for (crop, split, arm), st in stats.items():
        if arm not in DRAWN:
            continue
        a, b = st["inner80"], st["inner50"]
        L.append(f"| {crop} | {split} | {arm} | {st['n']} | {st['R2']:.3f} | {st['rmse']:.2f} | "
                 f"{st['mae']:.2f} | {st['slope']:.2f} | {st['rho']:.2f} | "
                 f"{a['lo']:.2f}-{a['hi']:.2f} | {a['n']} | {a['rho']:.2f} | {a['R2']:.2f} | "
                 f"{a['mae']:.2f} | {b['lo']:.2f}-{b['hi']:.2f} | {b['n']} | {b['rho']:.2f} | "
                 f"{b['R2']:.2f} | {b['mae']:.2f} |")
    L += ["", f"## Mean prediction per band of actual yield ({draw_split} split)", "",
          "`mean_resid` = mean(predicted - actual) in the band; negative at the top and "
          "positive at the bottom is regression to the mean. Bands with n < 10 are kept in the "
          "table but not drawn.", ""]
    for (crop, split, arm), bt in bands.items():
        if arm not in DRAWN or split != draw_split:
            continue
        L += [f"### {crop} — {arm}", "",
              "| actual band t/ha | n | mean actual | mean predicted | mean resid | MAE |",
              "|---|---|---|---|---|---|"]
        for r in bt.itertuples():
            L.append(f"| {r.band} | {r.n} | {r.mean_actual:.2f} | {r.mean_pred:.2f} | "
                     f"{r.mean_resid:+.2f} | {r.mae:.2f} |")
        L.append("")
    text = "\n".join(L) + "\n"
    # keep a hand-written "## Reading" section from the previous version, if there is one
    if os.path.exists(out):
        m = re.search(r"^## Reading.*?(?=^## )", open(out).read(), re.S | re.M)
        if m:
            text = text.replace("## Reproduction check", m.group(0) + "## Reproduction check", 1)
    with open(out, "w") as f:
        f.write(text)
    print(text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indices", required=True)
    ap.add_argument("--bands", help="glob of 10-band time series, as train_yield.py --bands")
    ap.add_argument("--bands-keep-families", nargs="*", default=None,
                    help="with --bands: keep only these derived-index families, e.g. the "
                         "classifier's ndre2 vi2 vi3 vdvi vci evi2_sharma")
    ap.add_argument("--s1", help="Sentinel-1 paddock time series, as train_yield.py --s1")
    ap.add_argument("--report-ctl", help="with --s1: the train_yield.py report for the same rows "
                                         "WITHOUT --s1, which the no-S1 arm is asserted against")
    ap.add_argument("--arm-label", default=ARM_LABEL["satellite features"],
                    help="panel title for the satellite arm")
    ap.add_argument("--arm-label-nos1", default="Satellite features without Sentinel-1",
                    help="with --s1: panel title for the no-S1 arm")
    ap.add_argument("--labeled", required=True)
    ap.add_argument("--keep", required=True)
    ap.add_argument("--yields", required=True)
    ap.add_argument("--min-obs", type=int, default=10)
    ap.add_argument("--crops", nargs="+", default=CROPS)
    ap.add_argument("--draw-split", default="spatial", choices=["spatial", "temporal"])
    ap.add_argument("--report", required=True, help="YIELD_GROUP3_3INDEX.md to check against")
    ap.add_argument("--out-csv", required=True)
    ap.add_argument("--out-fig", required=True)
    ap.add_argument("--out-md", required=True)
    args = ap.parse_args()
    assert "SENSITIVE" in args.out_csv and "SENSITIVE" in args.out_fig
    ARM_LABEL["satellite features"] = args.arm_label
    if args.s1:
        assert args.report_ctl, "--s1 needs --report-ctl (same rows, fitted without --s1)"
        ARMS.insert(1, "satellite features (no s1)")
        DRAWN.insert(1, "satellite features (no s1)")
        ARM_LABEL["satellite features (no s1)"] = args.arm_label_nos1

    rep = report_r2(args.report)
    if args.s1:
        for (crop, split, arm), v in report_r2(args.report_ctl).items():
            if arm == "satellite features":
                rep[crop, split, "satellite features (no s1)"] = v
    F, meta, feat_cols = load_matrix(args)
    print(f"{len(F)} trials, {len(feat_cols)} features; by group "
          f"{meta.crop.value_counts().to_dict()}")
    parts, comp = [], {}
    for crop in args.crops:
        n = int((meta.crop == crop).sum())
        if n < MIN_TRIALS:
            print(f"{crop}: only {n} trials, skipped (train_yield.py skips < {MIN_TRIALS})")
            continue
        parts.append(predictions(F, meta, feat_cols, crop))
        counts = meta.species[meta.crop == crop].value_counts()
        comp[crop] = ", ".join(f"{sp} {k} ({k / n:.1%})" for sp, k in counts.items())
    P = pd.concat(parts, ignore_index=True)
    P.to_csv(args.out_csv, index=False)

    stats, bands = {}, {}
    for crop in comp:
        for split in ["temporal", "spatial"]:
            for arm in ARMS:
                d = P[(P.crop == crop) & (P.split == split) & (P.arm == arm)]
                if d.empty:
                    continue
                stats[crop, split, arm] = panel_stats(d)
                bands[crop, split, arm] = band_table(d, BAND_W[crop])
                n_rep, r2_rep = rep[crop, split, arm]
                assert stats[crop, split, arm]["n"] == n_rep, (crop, split, arm, len(d), n_rep)
                assert abs(stats[crop, split, arm]["R2"] - r2_rep) < 5e-4, \
                    (crop, split, arm, stats[crop, split, arm]["R2"], r2_rep)
    print("R2 reproduces the report for every crop/split/arm")
    draw(P, stats, bands, list(comp), args.draw_split, args.out_fig)
    write_md(stats, bands, rep, comp, args.draw_split, args.out_md, args, len(feat_cols))
    print(f"-> {args.out_fig}\n-> {args.out_md}\n-> {args.out_csv}")


if __name__ == "__main__":
    main()
