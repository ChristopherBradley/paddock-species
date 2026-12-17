#!/usr/bin/env python3
"""
Fit the deployable yield regressor — the missing sibling of `fit_map_model.py`
(output/YIELD_FEASIBILITY.md #1). Unlike `train_yield.py`, which VALIDATES with held-out years
and sites, this fits on every usable row: the paddock being predicted at map time is never in
the training set anyway, and withholding rows only makes the shipped model worse.

Ships one crop at a time. Default target is `Cereal` (Wheat+Barley+Oat pooled through GROUP in
train_species.py, matching what the crop-type classifier itself predicts), because the
classifier's `Cereal` polygons are the ones this model has to score at inference time — training
on Wheat+Barley alone (as `output/YIELD_FEASIBILITY.md` first framed it) would leave Oat
paddocks scored by an out-of-distribution model. See `output/YIELD_cereal_pooled.md` for the
measured cost of pooling against wheat and barley scored separately.

Canola is intentionally NOT supported here: `YIELD_FEASIBILITY.md` found optical-only canola
yield (R2 0.27) does not beat guessing the year and state (R2 0.29) — shipping it would be worse
than leaving the column empty, which `predict_tile.py`'s abstain path already knows how to do.

Legume (the five species pooled through GROUP) is supported since 2026-12-11, on the nine-index
features below; it is pooled, so it reads as "yield if this were a typical legume"
(COMMENT_RESPONSES.md section 2).

FEATURES. `--indices` alone gives the original 51 features (NDVI/NDYI/CFI, the model in the nine
released maps, `cereal_yield.joblib`). `--indices` plus `--bands --bands-keep-families ndre2 vi2
vi3 vdvi vci evi2_sharma` gives the classifier's own 153 features (nine indices), assembled exactly
as train_yield.py and yield_pred_vs_actual.py assemble them (indices first, then bands; each
source's columns suffixed "@indices"/"@bands"; sources inner-joined), so the model is the one
validated in YIELD_GROUP3_9INDEX.md (spatial R2 0.564 cereal, 0.458 legume). The bundle records
`sources` so predict_tile.py runs and joins the same zonal passes; `--match-classifier` refuses
a feature set the classifier's passes do not compute (a two-source model with a source missing
predicts confident garbage, not an error: memory multi-source-model-bundle-silent-nan).

    # 51 features, cereal (the released maps)
    python3 fit_yield_model.py --indices "$D/samgeo/ts_v2/*_SENSITIVE.csv" \
        --labeled $D/nvt_trials_labeled.csv --keep $D/keep_arms/keep_reviewed_SENSITIVE.csv \
        --yields "$XLSX" --crop Cereal --group --out $D/models/cereal_yield.joblib
    # 153 features, cereal and legume (fit_yield_153.pbs)
    python3 fit_yield_model.py --indices "$D/samgeo/ts_v2/*_SENSITIVE.csv" \
        --bands "$D/samgeo/bands_ts/*_SENSITIVE.csv" \
        --bands-keep-families ndre2 vi2 vi3 vdvi vci evi2_sharma \
        --match-classifier $D/models/group3_map_sharma6.joblib \
        --labeled ... --keep ... --yields "$XLSX" --crop Legume --group \
        --out $D/models/legume_yield_153.joblib
"""
import argparse
import datetime as dt
import glob
import json
import os

import numpy as np
import pandas as pd

from provenance import code_version, feature_set_name
from train_species import BANDS, GROUP, build_features, family
from train_yield import load_yield

SUPPORTED_CROPS = ("Cereal", "Legume")   # Canola: see the docstring


def load(pats, min_clear_frac=0.5):
    files = sorted({f for p in pats for f in glob.glob(p)})
    if not files:
        raise SystemExit(f"no files matched {pats}")
    t = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    t = t.drop_duplicates(["TrialCode", "time"])
    return t[t.n_clear_px / t.n_px_paddock.clip(lower=1) >= min_clear_frac]


def check_against_classifier(path, sources, columns, bin_step):
    """Refuse a yield model predict_tile.py could not feed from the classifier's zonal passes.
    Returns what the bundle records about the classifier."""
    from provenance import bundle_sources, sha256
    side = os.path.splitext(path)[0] + ".json"
    if path.endswith(".json"):
        CB, jl = json.load(open(path)), os.path.splitext(path)[0] + ".joblib"
    elif os.path.exists(side):
        CB, jl = json.load(open(side)), path
    else:
        import joblib
        CB, jl = joblib.load(path), path
    csrc = {k: list(v) for k, v in bundle_sources(CB)}
    for name, _, cols in sources:
        if name not in csrc:
            raise SystemExit(f"--match-classifier: the classifier has no '{name}' source "
                             f"(it has {sorted(csrc)}), so predict_tile.py would never compute "
                             f"these columns and they would all be NaN")
        if list(cols) != csrc[name]:
            raise SystemExit(f"--match-classifier: '{name}' value columns differ from the "
                             f"classifier's ({cols} vs {csrc[name]})")
    if CB.get("bin_step") != bin_step:
        raise SystemExit(f"--match-classifier: bin step {bin_step} vs the classifier's "
                         f"{CB.get('bin_step')}; predict_tile.py bins once, with the classifier's")
    ccols = set(CB["columns"])
    # Multi-source: the suffixed names must match. Single-source: predict_tile.py scores from the
    # unsuffixed frames, so compare against the classifier's names with the suffix removed.
    ref = ccols if len(sources) > 1 else {c.split("@")[0] for c in ccols}
    extra = [c for c in columns if c not in ref]
    if extra:
        raise SystemExit(f"--match-classifier: {len(extra)} yield columns are not classifier "
                         f"features, e.g. {extra[:3]}")
    missing = sorted(ccols - set(columns)) if len(sources) > 1 else []
    print(f"--match-classifier: {len(columns)} of the classifier's {len(ccols)} columns"
          + (f"; not used (all-NaN for this crop): {missing}" if missing else ""))
    return {"file": os.path.basename(jl), "sha256": sha256(jl) if os.path.exists(jl) else None,
            "n_features": len(ccols), "columns_not_used": missing}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--indices", nargs="*", default=[],
                    help="per-pixel-then-median NDVI/NDYI/CFI series (ts_v2)")
    ap.add_argument("--bands", nargs="*", default=[],
                    help="10-band median series (bands_ts, extract_paddock.py --all-bands); "
                         "build_features() derives the band indices from them")
    ap.add_argument("--bands-keep-families", nargs="*", default=None,
                    help="with --bands: keep only these derived-index families after "
                         "build_features(), e.g. the Sharma6 set ndre2 vi2 vi3 vdvi vci "
                         "evi2_sharma. Same semantics as train_yield.py / fit_map_model.py.")
    ap.add_argument("--match-classifier", default=None,
                    help="classifier joblib (or its .json sidecar) this model will ride alongside "
                         "in predict_tile.py. Refuses to save unless every source and value column "
                         "the yield model needs is one the classifier's zonal passes compute, the "
                         "bin step is the same, and every feature column is one of the "
                         "classifier's; records the classifier's sha256 in the bundle.")
    ap.add_argument("--feature-set", default=None,
                    help="name recorded in the bundle and in every map's provenance stamp; "
                         "default inferred from the columns, e.g. '9-index (ndvi, ndyi, cfi, "
                         "ndre2, vi2, vi3, vdvi, vci, evi2_sharma)'")
    ap.add_argument("--labeled", required=True)
    ap.add_argument("--keep", required=True)
    ap.add_argument("--yields", required=True, help="NVT xlsx")
    ap.add_argument("--crop", default="Cereal",
                    help="value of the (grouped, if --group) crop column to train on: Cereal or "
                         "Legume with --group")
    ap.add_argument("--group", action="store_true",
                    help="map species to the classifier's 3-group label (GROUP in "
                         "train_species.py) before selecting --crop")
    ap.add_argument("--min-obs", type=int, default=10)
    ap.add_argument("--bin-step", type=int, default=None,
                    help="DOY bin width; must match the classifier this model rides "
                         "alongside in predict_tile.py")
    ap.add_argument("--seed", type=int, default=0)
    # No ABS calibration factor (removed 2026-09-21): ABS and ABARES are comparison series
    # only, so the model ships trial-scale yield. See output/YIELD_CALIBRATION.md.
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    import joblib
    from sklearn.ensemble import HistGradientBoostingRegressor

    if not (args.indices or args.bands):
        raise SystemExit("give --indices and/or --bands")
    if args.group and args.crop not in SUPPORTED_CROPS:
        raise SystemExit(f"--crop {args.crop}: only {SUPPORTED_CROPS} are supported (canola yield "
                         f"does not beat year+state, see the docstring)")
    lab = pd.read_csv(args.labeled).drop_duplicates("TrialCode")
    keep = set(pd.read_csv(args.keep).TrialCode)

    # The same per-source assembly as train_yield.py (and yield_pred_vs_actual.py's load_matrix):
    # indices first, then bands, so the fitted model is the validated one column for column.
    # With one source the column names are unsuffixed, which keeps the 51-feature path
    # byte-identical to the model in the released maps.
    sources = []
    if args.indices:
        t = load(args.indices)
        sources.append(("indices", t, [c for c in t.columns if c.endswith("_pad_median")]))
    if args.bands:
        t = load(args.bands)
        sources.append(("bands", t, [b for b in BANDS if b in t.columns]))
    parts = []
    for name, t, cols in sources:
        t = t[t.TrialCode.isin(keep)]
        n = t.groupby("TrialCode").size()
        t = t[t.TrialCode.isin(set(n[n >= args.min_obs].index))]
        print(f"{name}: {t.TrialCode.nunique()} paddocks, {len(cols)} value columns")
        f = build_features(t, cols, False, lab, args.bin_step)
        if name == "bands" and args.bands_keep_families is not None:
            fams = set(args.bands_keep_families)
            keep_cols = [c for c in f.columns if family(c) in fams]
            print(f"--bands-keep-families {sorted(fams)}: dropped {f.shape[1] - len(keep_cols)} "
                  f"other columns, {len(keep_cols)} remain")
            f = f[keep_cols]
        if len(sources) > 1:
            f = f.add_suffix(f"@{name}")
        parts.append(f)
    F = parts[0] if len(parts) == 1 else parts[0].join(parts[1:], how="inner")
    value_cols, kind = sources[-1][2], sources[-1][0]   # last source, for old readers only
    meta = lab.set_index("TrialCode").reindex(F.index)[["crop", "Year", "site", "state"]].copy()
    if args.group:
        meta["species"] = meta["crop"]
        meta["crop"] = meta["crop"].map(GROUP)

    Y = load_yield(args.yields)
    F = F.join(Y[["yield_tha"]])

    sel = (meta.crop == args.crop) & F.yield_tha.notna()
    F, meta = F[sel], meta[sel]
    if len(F) < 60:
        raise SystemExit(f"only {len(F)} usable {args.crop} trials with a yield label — "
                          f"too few to fit")

    feat_cols = [c for c in F.columns if c != "yield_tha"]
    Ffeat = F[feat_cols]
    # Same reasoning as fit_map_model.py: an all-NaN column carries nothing, but it must be
    # DECLARED in `columns` or a tile that does have it would shift the matrix.
    Ffeat = Ffeat.loc[:, Ffeat.notna().any()]
    y = F.yield_tha.values

    reg = HistGradientBoostingRegressor(random_state=args.seed)
    reg.fit(Ffeat.values, y)
    print(f"fitted on {Ffeat.shape[0]} {args.crop} paddocks x {Ffeat.shape[1]} features, "
          f"yield median {np.median(y):.2f} t/ha")
    if "species" in meta.columns:
        print(meta["species"].value_counts().to_string())

    classifier = None
    if args.match_classifier:
        classifier = check_against_classifier(args.match_classifier, sources, list(Ffeat.columns),
                                              args.bin_step)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    bundle = {
        "model": reg,
        "columns": list(Ffeat.columns),
        # Every source the matrix was built from, in join order. predict_tile.py runs one zonal
        # pass per classifier source and joins (and suffixes) these the same way;
        # `kind`/`value_cols` describe only the last one and exist for older readers.
        "sources": [(name, cols) for name, _, cols in sources],
        "bands_keep_families": args.bands_keep_families,
        "value_cols": value_cols,
        "kind": kind,
        "crop": args.crop,
        "n_train": int(Ffeat.shape[0]),
        "train_years": sorted(int(v) for v in meta.Year.dropna().unique()),
        "yield_median": float(np.median(y)),
        "yield_sd": float(np.std(y)),
        "species_counts": ({k: int(v) for k, v in meta["species"].value_counts().items()}
                           if "species" in meta.columns else {}),
        "min_obs": args.min_obs,
        "min_clear_frac": 0.5,
        "bin_step": args.bin_step,
        "seed": args.seed,
        "fitted_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {"indices": args.indices, "bands": args.bands, "keep": os.path.basename(args.keep),
                   "labeled": os.path.basename(args.labeled), "yields": os.path.basename(args.yields)},
        "classifier": classifier,
        **{k: v for k, v in code_version().items()},
    }
    bundle["feature_set"] = args.feature_set or feature_set_name(bundle)
    print(f"feature set: {bundle['feature_set']}, {len(bundle['columns'])} columns")
    joblib.dump(bundle, args.out)
    side = os.path.splitext(args.out)[0] + ".json"
    with open(side, "w") as fh:
        json.dump({k: v for k, v in bundle.items() if k != "model"}, fh, indent=2)
    print(f"-> {args.out}\n-> {side}")


if __name__ == "__main__":
    main()
