#!/usr/bin/env python3
"""
Steps 4-6 of the ALOS-2 L-band test (output/NISAR_CROPS_PLAN.md section 3.4): does adding L-band
backscatter to the optical models improve crop type or yield, on rows that every arm can answer?

ONE ROW SET PER COMPARISON. Every arm in a comparison is fitted and scored on the same rows, splits
and test rows, built once here, so a difference can only come from the features. This is the
discipline of make_keep_s1both.py and S1_MODEL.md section 2.
  * keep A, `keep_lbandboth`: reviewed-good trials with >= --min-obs optical observations AND
    >= --min-lband usable L-band acquisitions. Arms: optical, optical + L-band, optical + L-band
    with the flowering-window value, L-band only.
  * keep B: keep A intersected with keep_s1both. Arms: optical, optical + L-band, optical + S1,
    optical + S1 + L-band.
Radar blocks are joined LEFT onto the optical block, as `train_species.py --s1` does.

FEATURE BLOCKS ARE BUILT THE WAY THE BASELINE SCRIPTS BUILD THEM, using their own functions:
  * classifiers (group3, species) and cereal yield: the 153-feature "nine-index" set, i.e.
    --indices plus --bands --bands-keep-families ndre2 vi2 vi3 vdvi vci evi2_sharma
  * canola yield: the 51 features from --indices alone, as in CANOLA_YIELD_s1ctl.md
  * classifier model: HGB max_iter 400, learning rate 0.06, class-balanced (train_species.mk)
  * yield model: HGB regressor at defaults (train_yield.fit_eval)
  * temporal split: train <= 2022, test 2023-24 (classifiers score only --test-keep rows)
  * spatial split: 5-fold GroupKFold on site, pooled out-of-fold predictions
`--sanity` refits the optical arm on all reviewed-good rows first, so the report can show this
harness reproduces the published baselines before any L-band number is read.

SIGNIFICANCE: HGB is deterministic here, so seeds give no spread. Every difference gets a paired
bootstrap over the scored rows (2,000 resamples, resamples missing a class skipped).

Report is aggregate only. Per-row predictions go to --pred-out (*_SENSITIVE).
"""
import argparse
import glob
import os
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.metrics import classification_report, f1_score, mean_squared_error, r2_score
from sklearn.model_selection import GroupKFold

from train_species import GROUP, BANDS, build_features, family
from train_yield import load_yield

SHARMA6 = ["ndre2", "vi2", "vi3", "vdvi", "vci", "evi2_sharma"]
CEREALS = ["Wheat", "Barley", "Oat"]
SHUF = "shuffled L-band"
PUBLISHED = {"group3": (0.890, 0.892), "species": (0.364, 0.328), "cereal_yield": (0.486, 0.564)}


def load(pats):
    files = sorted({f for p in pats for f in glob.glob(p)})
    if not files:
        raise SystemExit(f"no files matched {pats}")
    t = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    t = t.drop_duplicates(["TrialCode", "time"])
    return t[t.n_clear_px / t.n_px_paddock.clip(lower=1) >= 0.5]


def pad_cols(t):
    return [c for c in t.columns if c.endswith("_pad_median")]


def optical_cls(tb, ti, lab, K, min_obs):
    """train_species.py with --bands then --indices: keep_obs from the first source (bands)."""
    tb = tb[tb.TrialCode.isin(K)]
    n = tb.groupby("TrialCode").size()
    ko = set(n[n >= min_obs].index)
    fb = build_features(tb[tb.TrialCode.isin(ko)], [b for b in BANDS if b in tb.columns],
                        False, None, 20)
    fb = fb[[c for c in fb.columns if family(c) in SHARMA6]].add_suffix("@bands")
    t = ti[ti.TrialCode.isin(K) & ti.TrialCode.isin(ko)]
    fi = build_features(t, pad_cols(ti), False, None, 20).add_suffix("@indices")
    return fb.join(fi, how="inner"), ko


def optical_yield(ti, tb, lab, K, min_obs):
    """train_yield.py: indices first, then bands, min_obs per source, inner join."""
    parts = []
    srcs = [("indices", ti, pad_cols(ti))]
    if tb is not None:
        srcs.append(("bands", tb, [b for b in BANDS if b in tb.columns]))
    for name, t, cols in srcs:
        t = t[t.TrialCode.isin(K)]
        n = t.groupby("TrialCode").size()
        f = build_features(t[t.TrialCode.isin(set(n[n >= min_obs].index))], cols, False, None)
        if name == "bands":
            f = f[[c for c in f.columns if family(c) in SHARMA6]]
        if len(srcs) > 1:
            f = f.add_suffix(f"@{name}")
        parts.append(f)
    return parts[0] if len(parts) == 1 else parts[0].join(parts[1:], how="inner")


def s1_block(t1, K, ko):
    t = t1[t1.TrialCode.isin(K) & t1.TrialCode.isin(ko)]
    return build_features(t, pad_cols(t1), False, None, 20).add_suffix("@s1")


def clf():
    return HistGradientBoostingClassifier(max_iter=400, learning_rate=0.06,
                                          class_weight="balanced", random_state=0)


def reg():
    return HistGradientBoostingRegressor(random_state=0)


def run_arm(F, y, meta, kind, scorable):
    """Temporal and spatial predictions for one feature matrix. Returns dict of arrays."""
    F = F.loc[:, F.notna().any()]
    X = F.values
    mk = clf if kind == "cls" else reg
    tr = (meta.Year <= 2022).values
    te = ~tr & scorable
    m = mk().fit(X[tr], y[tr])
    pt = m.predict(X[te])
    groups = meta.site.fillna(meta.index.to_series()).values
    ps = np.empty(len(y), dtype=object if kind == "cls" else float)
    for a, b in GroupKFold(n_splits=5).split(X, y, groups):
        ps[b] = mk().fit(X[a], y[a]).predict(X[b])
    return {"n_feat": X.shape[1], "tr": tr, "te": te, "pt": pt, "ps": ps}


def score(kind, yt, yp):
    if kind == "cls":
        return f1_score(yt, yp, average="macro")
    return r2_score(yt, yp)


def boot(kind, yt, pa, pb, n=2000, seed=0):
    """Paired bootstrap of score(b) - score(a) and, for yield, of RMSE(b) - RMSE(a)."""
    rng = np.random.default_rng(seed)
    yt, pa, pb = np.asarray(yt), np.asarray(pa), np.asarray(pb)
    k = len(np.unique(yt)) if kind == "cls" else 0
    d, dr = [], []
    for _ in range(n):
        ix = rng.integers(0, len(yt), len(yt))
        if kind == "cls" and len(np.unique(yt[ix])) < k:
            continue
        d.append(score(kind, yt[ix], pb[ix]) - score(kind, yt[ix], pa[ix]))
        if kind == "reg":
            dr.append(mean_squared_error(yt[ix], pb[ix]) ** .5
                      - mean_squared_error(yt[ix], pa[ix]) ** .5)
    d = np.array(d)
    out = {"lo": np.percentile(d, 2.5), "hi": np.percentile(d, 97.5),
           "p_gt0": 100 * (d > 0).mean(), "n_boot": len(d)}
    if dr:
        dr = np.array(dr)
        out.update(rmse_lo=np.percentile(dr, 2.5), rmse_hi=np.percentile(dr, 97.5))
    return out


def evaluate(target, blocks, arms, rows, lab, Y, test_keep, n_boot):
    """Fit every arm of one target on identical rows. Returns (results, predictions)."""
    meta = lab.set_index("TrialCode").loc[rows, ["crop", "Year", "site", "state"]]
    if target in ("group3", "species"):
        kind = "cls"
        y = (meta.crop.map(GROUP) if target == "group3" else meta.crop).values
        scorable = meta.index.isin(test_keep)
        sel = np.ones(len(meta), bool)
    else:
        kind = "reg"
        crops = CEREALS if target == "cereal_yield" else ["Canola"]
        yy = Y.yield_tha.reindex(meta.index)
        sel = (meta.crop.isin(crops) & yy.notna()).values
        meta, y = meta[sel], yy.values[sel]
        scorable = np.ones(len(meta), bool)
    res, preds = {}, []
    for arm, names in arms:
        F = pd.concat([blocks[b].reindex(rows) for b in names], axis=1)[sel]
        t0 = time.time()
        r = run_arm(F, y, meta, kind, scorable)
        r["y"] = y
        r["scorable"] = scorable
        r["kind"] = kind
        res[arm] = r
        print(f"  {target:13s} {arm:24s} {r['n_feat']:4d} feat  "
              f"temporal {score(kind, y[r['te']], r['pt']):.3f}  "
              f"spatial {score(kind, y[scorable], r['ps'][scorable]):.3f}  "
              f"({time.time() - t0:.0f} s)", flush=True)
        p = pd.DataFrame({"TrialCode": meta.index, "target": target, "arm": arm, "y": y,
                          "pred_spatial": r["ps"]})
        p.loc[r["te"], "pred_temporal"] = r["pt"]
        preds.append(p)
    base = arms[0][0]
    for arm, _ in arms[1:]:
        a, b = res[base], res[arm]
        b["boot_t"] = boot(kind, y[a["te"]], a["pt"], b["pt"], n_boot)
        sc = scorable
        b["boot_s"] = boot(kind, y[sc], a["ps"][sc], b["ps"][sc], n_boot)
    return res, pd.concat(preds)


def fmt_table(target, res, arms):
    kind = res[arms[0][0]]["kind"]
    metric = "macro F1" if kind == "cls" else "R²"
    any_r = res[arms[0][0]]
    n_tr, n_te = int(any_r["tr"].sum()), int(any_r["te"].sum())
    n_sp = int(any_r["scorable"].sum())
    L = [f"Train {n_tr}, temporal test {n_te}, spatial scored {n_sp}.", "",
         f"| Arm | Features | Temporal {metric} | Difference (95% interval) | Resamples above 0 (%) "
         f"| Spatial {metric} | Difference (95% interval) | Resamples above 0 (%) |",
         "|---|---|---|---|---|---|---|---|"]
    b0 = res[arms[0][0]]
    y0, sc0 = b0["y"], b0["scorable"]
    s0t, s0s = score(kind, y0[b0["te"]], b0["pt"]), score(kind, y0[sc0], b0["ps"][sc0])
    shuf = [a for a, _ in arms if a.startswith(SHUF)]
    for arm, _ in arms:
        if arm.startswith(SHUF):
            continue
        r = res[arm]
        y, sc = r["y"], r["scorable"]
        st, ss = score(kind, y[r["te"]], r["pt"]), score(kind, y[sc], r["ps"][sc])
        if "boot_t" in r:
            bt, bs = r["boot_t"], r["boot_s"]
            b0 = res[arms[0][0]]
            dt = st - score(kind, y[b0["te"]], b0["pt"])
            ds = ss - score(kind, y[sc], b0["ps"][sc])
            L.append(f"| {arm} | {r['n_feat']} | {st:.3f} | {dt:+.3f} ({bt['lo']:+.3f} to "
                     f"{bt['hi']:+.3f}) | {bt['p_gt0']:.0f} | {ss:.3f} | {ds:+.3f} "
                     f"({bs['lo']:+.3f} to {bs['hi']:+.3f}) | {bs['p_gt0']:.0f} |")
        else:
            L.append(f"| {arm} | {r['n_feat']} | {st:.3f} | | | {ss:.3f} | | |")
    if shuf:
        # Null for "13 more columns": the real L-band values, shuffled across trials. Its spread
        # is how far adding uninformative columns moves this booster on these rows.
        dt = np.array([score(kind, y0[res[a]["te"]], res[a]["pt"]) - s0t for a in shuf])
        ds = np.array([score(kind, y0[sc0], res[a]["ps"][sc0]) - s0s for a in shuf])
        L.append(f"| optical + shuffled L-band ({len(shuf)} permutations) | "
                 f"{res[shuf[0]]['n_feat']} | {s0t + dt.mean():.3f} | {dt.mean():+.3f} "
                 f"(range {dt.min():+.3f} to {dt.max():+.3f}) | | {s0s + ds.mean():.3f} | "
                 f"{ds.mean():+.3f} (range {ds.min():+.3f} to {ds.max():+.3f}) | |")
    if kind == "reg":
        L += ["", "| Arm | Temporal RMSE (t/ha) | Difference (95% interval) | Spatial RMSE (t/ha) "
              "| Difference (95% interval) |", "|---|---|---|---|---|"]
        for arm, _ in arms:
            if arm.startswith(SHUF):
                continue
            r = res[arm]
            y = r["y"]
            rt = mean_squared_error(y[r["te"]], r["pt"]) ** .5
            rs = mean_squared_error(y, r["ps"]) ** .5
            if "boot_t" in r:
                bt, bs = r["boot_t"], r["boot_s"]
                b0 = res[arms[0][0]]
                dt = rt - mean_squared_error(y[b0["te"]], b0["pt"]) ** .5
                ds = rs - mean_squared_error(y, b0["ps"]) ** .5
                L.append(f"| {arm} | {rt:.3f} | {dt:+.3f} ({bt['rmse_lo']:+.3f} to "
                         f"{bt['rmse_hi']:+.3f}) | {rs:.3f} | {ds:+.3f} ({bs['rmse_lo']:+.3f} "
                         f"to {bs['rmse_hi']:+.3f}) |")
            else:
                L.append(f"| {arm} | {rt:.3f} | | {rs:.3f} | |")
    return L


def per_class(res, arm_a, arm_b):
    a, b = res[arm_a], res[arm_b]
    y, sc = a["y"], a["scorable"]
    L = ["| Crop | Test rows | Temporal F1, " + arm_a + " | Temporal F1, " + arm_b +
         " | Spatial rows | Spatial F1, " + arm_a + " | Spatial F1, " + arm_b + " |",
         "|---|---|---|---|---|---|---|"]
    rt = {k: classification_report(y[a["te"]], p, output_dict=True, zero_division=0)
          for k, p in [("a", a["pt"]), ("b", b["pt"])]}
    rs = {k: classification_report(y[sc], p[sc].astype(str), output_dict=True, zero_division=0)
          for k, p in [("a", a["ps"]), ("b", b["ps"])]}
    for c in sorted(set(y)):
        n_t = int(rt["a"].get(c, {}).get("support", 0))
        n_s = int(rs["a"].get(c, {}).get("support", 0))
        f = lambda d: f"{d[c]['f1-score']:.2f}" if c in d else "-"
        L.append(f"| {c} | {n_t} | {f(rt['a'])} | {f(rt['b'])} | {n_s} | {f(rs['a'])} | "
                 f"{f(rs['b'])} |")
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indices", required=True)
    ap.add_argument("--bands", required=True)
    ap.add_argument("--s1", required=True)
    ap.add_argument("--lband", required=True, help="lband_features_SENSITIVE.csv")
    ap.add_argument("--labeled", required=True)
    ap.add_argument("--yields", required=True)
    ap.add_argument("--keep", required=True, help="keep_reviewed_SENSITIVE.csv")
    ap.add_argument("--keep-s1", required=True, help="keep_s1both_SENSITIVE.csv")
    ap.add_argument("--test-keep", required=True)
    ap.add_argument("--keep-out", required=True, help="keep_lbandboth_SENSITIVE.csv")
    ap.add_argument("--min-obs", type=int, default=10)
    ap.add_argument("--min-lband", type=int, default=3)
    ap.add_argument("--targets", nargs="+",
                    default=["group3", "species", "cereal_yield", "canola_yield"])
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--n-perm", type=int, default=5,
                    help="shuffled-L-band control arms on keep A (0 to skip)")
    ap.add_argument("--sanity", action="store_true")
    ap.add_argument("--out", required=True)
    ap.add_argument("--pred-out", required=True)
    args = ap.parse_args()
    assert "SENSITIVE" in os.path.basename(args.pred_out)
    assert "SENSITIVE" in os.path.basename(args.keep_out)

    lab = pd.read_csv(args.labeled).drop_duplicates("TrialCode")
    Y = load_yield(args.yields)
    ti, tb, t1 = load([args.indices]), load([args.bands]), load([args.s1])
    keep = set(pd.read_csv(args.keep).TrialCode)
    test_keep = set(pd.read_csv(args.test_keep).TrialCode)
    LB = pd.read_csv(args.lband).set_index("TrialCode")
    lb_cols = [c for c in LB.columns if c.startswith("lb_")]
    flw_cols = [c for c in LB.columns if c.startswith("lbflw_")]

    out = ["# ALOS-2 L-band against the optical models: results", "",
           "Generated by `src/paddocks/lband_compare.py`. Aggregate only.", ""]
    all_preds = []

    if args.sanity:
        out += ["## Harness check on all reviewed-good rows", "",
                "| Target | Rows | Temporal (this harness) | Published | Spatial (this harness) "
                "| Published |", "|---|---|---|---|---|---|"]
        Ocls, _ = optical_cls(tb, ti, lab, keep, args.min_obs)
        Oy = optical_yield(ti, tb, lab, keep, args.min_obs)
        for target in [t for t in ["group3", "species", "cereal_yield"] if t in args.targets]:
            O = Ocls if target in ("group3", "species") else Oy
            rows = O.index[O.index.isin(set(lab.TrialCode))]
            res, _ = evaluate(target, {"O": O}, [("optical", ["O"])], rows, lab, Y,
                              test_keep, 0)
            r = res["optical"]
            k, y, sc = r["kind"], r["y"], r["scorable"]
            pub = PUBLISHED[target]
            out.append(f"| {target} | {len(y)} | {score(k, y[r['te']], r['pt']):.3f} | {pub[0]:.3f} "
                       f"| {score(k, y[sc], r['ps'][sc]):.3f} | {pub[1]:.3f} |")
        out.append("")

    # keep A: optical >= min_obs (checked inside the block builders) and L-band >= min_lband
    lb_ok = set(LB.index[LB.lb_n_acq >= args.min_lband])
    KA = keep & lb_ok
    KB = KA & set(pd.read_csv(args.keep_s1).TrialCode)
    Ocls_A, ko_A = optical_cls(tb, ti, lab, KA, args.min_obs)
    pd.DataFrame({"TrialCode": sorted(Ocls_A.index)}).to_csv(args.keep_out, index=False)
    nA_te = len(set(Ocls_A.index) & test_keep)
    print(f"keep A: {len(KA)} reviewed-good with >= {args.min_lband} L-band acquisitions, "
          f"{len(Ocls_A)} with optical, {nA_te} fixed test rows -> {args.keep_out}")
    out += ["## Row sets", "",
            f"- Keep A: {len(Ocls_A)} reviewed-good trials with at least {args.min_obs} clear "
            f"optical observations and at least {args.min_lband} usable L-band acquisitions. "
            f"{nA_te} of them are fixed test rows (2023-24).",
            ""]

    for keep_name, K in [("A", KA), ("B", KB)]:
        Oc, ko = optical_cls(tb, ti, lab, K, args.min_obs)
        Oy153 = optical_yield(ti, tb, lab, K, args.min_obs)
        Oy51 = optical_yield(ti, None, lab, K, args.min_obs)
        L_ = LB[lb_cols].add_suffix("@lband")
        Lf = LB[lb_cols + flw_cols].add_suffix("@lband")
        S1 = s1_block(t1, K, ko)
        if keep_name == "B":
            out.append(f"- Keep B: keep A intersected with the Sentinel-1 keep set, "
                       f"{len(Oc)} trials, {len(set(Oc.index) & test_keep)} fixed test rows.")
            out.append("")
        for target in args.targets:
            if target in ("group3", "species"):
                O = Oc
            elif target == "cereal_yield":
                O = Oy153
            else:
                O = Oy51
            rows = O.index
            blocks = {"O": O, "L": L_, "Lf": Lf, "S1": S1}
            if keep_name == "A":
                arms = [("optical", ["O"]), ("optical + L-band", ["O", "L"]),
                        ("optical + L-band + flowering", ["O", "Lf"]), ("L-band only", ["L"])]
                Lr = L_.reindex(rows)
                for k in range(args.n_perm):
                    perm = np.random.default_rng(100 + k).permutation(len(rows))
                    blocks[f"Lsh{k}"] = pd.DataFrame(Lr.values[perm], index=rows,
                                                     columns=Lr.columns)
                    arms.append((f"{SHUF} {k}", ["O", f"Lsh{k}"]))
            else:
                arms = [("optical", ["O"]), ("optical + L-band", ["O", "L"]),
                        ("optical + S1", ["O", "S1"]), ("optical + S1 + L-band", ["O", "S1", "L"])]
            print(f"keep {keep_name}, {target}: {len(rows)} rows", flush=True)
            res, preds = evaluate(target, blocks, arms, rows, lab, Y, test_keep, args.n_boot)
            preds["keep"] = keep_name
            all_preds.append(preds)
            out += [f"## Keep {keep_name}: {target}", ""] + fmt_table(target, res, arms) + [""]
            if target == "species" and keep_name == "A":
                out += ["Per-class F1, optical against optical + L-band:", ""]
                out += per_class(res, "optical", "optical + L-band") + [""]
            with open(args.out, "w") as fh:
                fh.write("\n".join(out) + "\n")

    pd.concat(all_preds).to_csv(args.pred_out, index=False)
    with open(args.out, "w") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"-> {args.out}\n-> {args.pred_out}")


if __name__ == "__main__":
    main()
