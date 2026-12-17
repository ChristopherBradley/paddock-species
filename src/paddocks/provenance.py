#!/usr/bin/env python3
"""
provenance.py -- which models made a map layer, written into the GeoPackage itself.

WHY. The released annual maps carry `pred` from one classifier and `yield_tha` from one yield
model, and nothing in the files said which. When the yield model changed (51 -> 153 features,
cereal and legume, output/NEXT_STEPS.md section 2), the only way to know which layers had to be
re-run was to reconstruct it from reports (output/LAYER_PROVENANCE.md). From now on
predict_tile.py stamps every output with the classifier, the yield model(s) and the predict
settings, and the national steps carry the stamp forward.

WHERE. GeoPackage dataset metadata: one item, PADDOCK_SPECIES_PROVENANCE, holding a JSON
document, in the standard gpkg_metadata / gpkg_metadata_reference tables in GDAL's own XML
format. That is what lets it travel without changing the pipeline:
  * no extra layer, so `ogr2ogr ... -nln crops` (merge_national.pbs, run_national.sh
    `classified`) and every reader that opens the first layer are unaffected;
  * no extra file, so no extra inodes (MULTIYEAR_9KM_RUN.md section 4);
  * merge_tile_boundaries.py, merge_overlaps.py and `cp` to /g/data copy the whole file, so the
    stamp goes with it. The steps that build a NEW file (merge from many chunks, `classified` via
    ogr2ogr) restamp explicitly rather than rely on ogr2ogr copying metadata.
Readable with `ogrinfo -so <gpkg>` (GDAL lists it under "Metadata"), with sqlite3, or with
`python provenance.py show <gpkg>`.

STRUCTURE. {"schema": 1, "method": {...}, "run": {...}, "history": [...]}. `method` is what has
to be identical for two outputs to be comparable: classifier and yield models (file, sha256,
feature set, number of features, fit date), predict settings, code commit. `run` is what differs
between chunks of one run (time, output name, polygon count). `merge` refuses chunks whose
`method` differs, so a season can never silently mix two yield models.

    python provenance.py show national_2024_crops_final.gpkg
    python provenance.py collect --glob "$M/pred/p*.gpkg" > prov.json     # exit 3 if mixed
    python provenance.py stamp-json national_2024_crops.gpkg --step merge < prov.json
    python provenance.py copy SRC.gpkg DST.gpkg --step classified
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import xml.etree.ElementTree as ET

KEY = "PADDOCK_SPECIES_PROVENANCE"
GDAL_URI = "http://gdal.org"
REPO = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MIXED_EXIT = 3


def utcnow():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


_SHA = {}


def sha256(path):
    path = os.path.realpath(path)
    st = os.stat(path)
    k = (path, st.st_size, st.st_mtime_ns)
    if k not in _SHA:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for blk in iter(lambda: f.read(1 << 20), b""):
                h.update(blk)
        _SHA[k] = h.hexdigest()
    return _SHA[k]


def code_version():
    """Commit of this repo and whether src/paddocks has uncommitted changes to tracked files.
    None when git is unavailable (never fails the caller)."""
    try:
        head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True,
                              text=True, timeout=30).stdout.strip() or None
        dirty = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--untracked-files=no",
                                "--", "src/paddocks"], capture_output=True, text=True,
                               timeout=30).stdout.strip()
        return {"git_commit": head, "git_dirty_src_paddocks": bool(dirty)}
    except Exception:
        return {"git_commit": None, "git_dirty_src_paddocks": None}


def bundle_sources(bundle):
    """[(kind, value_cols), ...] for a classifier or yield bundle, old or new."""
    return [tuple(s) for s in (bundle.get("sources") or [(bundle.get("kind"), bundle.get("value_cols"))])]


def feature_set_name(bundle):
    """Human name of a bundle's feature set, e.g. '9-index (ndvi, ndyi, cfi, ndre2, ...)'.
    Bundles written by fit_yield_model.py since 2026-12-11 store it; older ones are inferred from
    their column names (the 51-feature cereal model -> '3-index (ndvi, ndyi, cfi)')."""
    if bundle.get("feature_set"):
        return bundle["feature_set"]
    from train_species import family
    fams = []
    for c in bundle.get("columns") or []:
        f = family(c).replace("_pad_median", "")
        if f not in fams:
            fams.append(f)
    return f"{len(fams)}-index ({', '.join(fams)})"


def model_info(path, bundle=None):
    """What a stamp records about one model file. `bundle` is the loaded joblib; without it the
    JSON sidecar beside the joblib is read instead."""
    if bundle is None:
        side = os.path.splitext(path)[0] + ".json"
        if os.path.exists(side):
            bundle = json.load(open(side))
        else:
            import joblib
            bundle = joblib.load(path)
    st = os.stat(path)
    info = {
        "file": os.path.basename(path),
        "path": os.path.realpath(path),
        "sha256": sha256(path),
        "size_bytes": st.st_size,
        "file_mtime_utc": dt.datetime.fromtimestamp(st.st_mtime, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fitted_utc": bundle.get("fitted_utc"),
        "feature_set": feature_set_name(bundle) if bundle.get("columns") else None,
        "n_features": len(bundle.get("columns") or []),
        "sources": [k for k, _ in bundle_sources(bundle)],
        "n_train": bundle.get("n_train"),
        "train_years": bundle.get("train_years"),
        "bin_step": bundle.get("bin_step"),
    }
    for k in ("crop", "target", "classes", "species_counts", "git_commit"):
        if k in bundle:
            info[k] = bundle[k]
    return info


# ------------------------------------------------------------------------------------------------
# GeoPackage metadata, GDAL format
# ------------------------------------------------------------------------------------------------
_DDL = [
    """CREATE TABLE IF NOT EXISTS gpkg_metadata (
         id INTEGER CONSTRAINT m_pk PRIMARY KEY ASC NOT NULL,
         md_scope TEXT NOT NULL DEFAULT 'dataset',
         md_standard_uri TEXT NOT NULL,
         mime_type TEXT NOT NULL DEFAULT 'text/xml',
         metadata TEXT NOT NULL DEFAULT '')""",
    """CREATE TABLE IF NOT EXISTS gpkg_metadata_reference (
         reference_scope TEXT NOT NULL,
         table_name TEXT,
         column_name TEXT,
         row_id_value INTEGER,
         timestamp DATETIME NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
         md_file_id INTEGER NOT NULL,
         md_parent_id INTEGER,
         CONSTRAINT crmr_mfi_fk FOREIGN KEY (md_file_id) REFERENCES gpkg_metadata(id),
         CONSTRAINT crmr_mpi_fk FOREIGN KEY (md_parent_id) REFERENCES gpkg_metadata(id))""",
    """CREATE TABLE IF NOT EXISTS gpkg_extensions (
         table_name TEXT, column_name TEXT, extension_name TEXT NOT NULL,
         definition TEXT NOT NULL, scope TEXT NOT NULL,
         CONSTRAINT ge_tce UNIQUE (table_name, column_name, extension_name))""",
]
_EXT_DEF = "http://www.geopackage.org/spec120/#extension_metadata"


def _ensure_tables(con):
    for q in _DDL:
        con.execute(q)
    for t in ("gpkg_metadata", "gpkg_metadata_reference"):
        if not con.execute("SELECT 1 FROM gpkg_extensions WHERE table_name=? AND extension_name='gpkg_metadata'",
                           (t,)).fetchone():
            con.execute("INSERT INTO gpkg_extensions (table_name, column_name, extension_name, definition, scope) "
                        "VALUES (?, NULL, 'gpkg_metadata', ?, 'read-write')", (t, _EXT_DEF))


def _gdal_row(con):
    """(id, xml) of GDAL's dataset-level metadata row, or None."""
    return con.execute(
        "SELECT m.id, m.metadata FROM gpkg_metadata m JOIN gpkg_metadata_reference r ON r.md_file_id = m.id "
        "WHERE r.reference_scope = 'geopackage' AND m.md_standard_uri = ? AND m.mime_type = 'text/xml' "
        "ORDER BY m.id LIMIT 1", (GDAL_URI,)).fetchone()


def _set_item(xml_text, key, value):
    """Set one item of GDAL's default metadata domain, keeping every other item and domain."""
    root = ET.fromstring(xml_text) if xml_text else ET.Element("GDALMultiDomainMetadata")
    md = next((m for m in root.findall("Metadata") if not m.get("domain")), None)
    if md is None:
        md = ET.SubElement(root, "Metadata")
    for e in md.findall("MDI"):
        if e.get("key") == key:
            md.remove(e)
    e = ET.SubElement(md, "MDI", key=key)
    e.text = value
    return ET.tostring(root, encoding="unicode")


def _get_item(xml_text, key):
    root = ET.fromstring(xml_text)
    for md in root.findall("Metadata"):
        if md.get("domain"):
            continue
        for e in md.findall("MDI"):
            if e.get("key") == key:
                return e.text
    return None


def stamp(gpkg, prov):
    """Write `prov` (a dict) into the GeoPackage's dataset metadata, replacing an older stamp."""
    text = json.dumps(prov, default=str)
    con = sqlite3.connect(gpkg, timeout=60)
    try:
        _ensure_tables(con)
        row = _gdal_row(con)
        if row:
            con.execute("UPDATE gpkg_metadata SET metadata=? WHERE id=?", (_set_item(row[1], KEY, text), row[0]))
        else:
            cur = con.execute("INSERT INTO gpkg_metadata (md_scope, md_standard_uri, mime_type, metadata) "
                              "VALUES ('dataset', ?, 'text/xml', ?)", (GDAL_URI, _set_item(None, KEY, text)))
            con.execute("INSERT INTO gpkg_metadata_reference (reference_scope, table_name, column_name, "
                        "row_id_value, md_file_id, md_parent_id) VALUES ('geopackage', NULL, NULL, NULL, ?, NULL)",
                        (cur.lastrowid,))
        con.commit()
    finally:
        con.close()


def read(gpkg):
    """The stamp as a dict, or None for a file written before stamping existed."""
    con = sqlite3.connect(f"file:{os.path.abspath(gpkg)}?mode=ro", uri=True, timeout=60)
    try:
        if not con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='gpkg_metadata'").fetchone():
            return None
        row = _gdal_row(con)
        if not row:
            return None
        v = _get_item(row[1], KEY)
        return json.loads(v) if v else None
    finally:
        con.close()


def add_step(gpkg, step, **info):
    """Append one processing step to an existing stamp. Never raises: provenance must not be the
    reason a national step fails after hours of work."""
    try:
        p = read(gpkg)
        if p is None:
            return False
        p.setdefault("history", []).append(dict(step=step, utc=utcnow(), output=os.path.basename(gpkg), **info))
        stamp(gpkg, p)
        return True
    except Exception as e:      # noqa: BLE001
        print(f"provenance: could not add step {step} to {gpkg}: {e}", file=sys.stderr)
        return False


def signature(method):
    """What must match for two outputs to belong in one map: the model files (by sha256) and the
    settings. The code commit is reported but not compared, so a documentation commit mid-run does
    not block a merge."""
    if method is None:
        return "null"
    s = {k: v for k, v in method.items() if k != "code"}
    s["classifier"] = (method.get("classifier") or {}).get("sha256")
    s["yield_models"] = {c: y.get("sha256") for c, y in (method.get("yield_models") or {}).items()}
    return json.dumps(s, sort_keys=True, default=str)


def collect(paths):
    """One stamp for a file merged from many: the shared `method` when every input agrees, and
    the list of distinct methods (with counts) either way. Returns (prov, mixed)."""
    variants, codes = {}, set()
    for p in paths:
        s = read(p)
        m = s.get("method") if s else None
        v = variants.setdefault(signature(m), {"method": m, "n_inputs": 0,
                                               "example_input": os.path.basename(p), "years": set()})
        v["n_inputs"] += 1
        if s:
            v["years"].update((s.get("run") or {}).get("years") or [])
            codes.add(json.dumps((m or {}).get("code"), sort_keys=True))
    vs = sorted(variants.values(), key=lambda v: -v["n_inputs"])
    for v in vs:
        v["years"] = sorted(v["years"])
    mixed = len(vs) > 1
    prov = {"schema": 1,
            "method": vs[0]["method"] if len(vs) == 1 else None,
            "run": {"step": "merge", "n_inputs": len(paths),
                    "n_unstamped": sum(v["n_inputs"] for v in vs if v["method"] is None),
                    "mixed": mixed, "code_versions": [json.loads(c) for c in sorted(codes)]},
            "variants": vs if (mixed or (vs and vs[0]["method"] is None)) else [],
            "history": []}
    return prov, mixed


def describe(p):
    """Short human summary of a stamp."""
    if p is None:
        return "no provenance stamp (written before 2026-12-11; see output/LAYER_PROVENANCE.md)"
    lines = []
    m = p.get("method")
    if m is None:
        lines.append(f"MIXED or unstamped inputs: {len(p.get('variants', []))} variant(s)")
        for v in p.get("variants", []):
            lines.append(f"  {v['n_inputs']} inputs (e.g. {v['example_input']}): "
                         + (describe({'method': v['method']}).replace('\n', '\n  ') if v["method"] else "unstamped"))
        return "\n".join(lines)
    c = m.get("classifier") or {}
    lines.append(f"pred      <- {c.get('file')} ({c.get('feature_set')}, {c.get('n_features')} features, "
                 f"sha256 {str(c.get('sha256'))[:12]})")
    ym = m.get("yield_models") or {}
    if not ym:
        lines.append("yield_tha <- none")
    for crop, y in ym.items():
        lines.append(f"yield_tha on pred={crop} <- {y.get('file')} ({y.get('feature_set')}, {y.get('n_features')} "
                     f"features, fitted {y.get('fitted_utc') or 'unknown, file ' + str(y.get('file_mtime_utc'))}, "
                     f"sha256 {str(y.get('sha256'))[:12]})")
    code = m.get("code") or {}
    lines.append(f"code      {code.get('git_commit')} (src/paddocks dirty: {code.get('git_dirty_src_paddocks')})")
    s = m.get("settings") or {}
    if s:
        lines.append("settings  " + ", ".join(f"{k}={v}" for k, v in s.items()))
    for h in p.get("history", []):
        lines.append(f"step      {h.get('step')} {h.get('utc')} -> {h.get('output')}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("show", help="print the stamp of one or more GeoPackages")
    s.add_argument("gpkg", nargs="+")
    s.add_argument("--json", action="store_true", help="the raw JSON instead of the summary")
    c = sub.add_parser("collect", help="combined stamp of many chunk files, JSON to stdout; exit 3 if mixed")
    c.add_argument("--glob", required=True)
    c.add_argument("--allow-mixed", action="store_true")
    j = sub.add_parser("stamp-json", help="stamp a GeoPackage with JSON read from stdin")
    j.add_argument("gpkg")
    j.add_argument("--step", required=True)
    k = sub.add_parser("copy", help="copy the stamp of SRC into DST and record the step")
    k.add_argument("src")
    k.add_argument("dst")
    k.add_argument("--step", required=True)
    a = ap.parse_args()

    if a.cmd == "show":
        for g in a.gpkg:
            p = read(g)
            print(f"== {g}")
            print(json.dumps(p, indent=2) if a.json else describe(p))
    elif a.cmd == "collect":
        paths = sorted(p for p in glob.glob(a.glob) if os.path.getsize(p) > 0)
        if not paths:
            raise SystemExit(f"no non-empty file matches {a.glob}")
        prov, mixed = collect(paths)
        print(json.dumps(prov, default=str))
        print(describe(prov), file=sys.stderr)
        if mixed and not a.allow_mixed:
            print(f"REFUSING: the {len(paths)} inputs were made by {len(prov['variants'])} different "
                  f"model/setting combinations. Re-predict the odd ones out, or pass --allow-mixed "
                  f"(ALLOW_MIXED_PROVENANCE=1 in merge_national.pbs) to merge them knowingly.", file=sys.stderr)
            sys.exit(MIXED_EXIT)
    elif a.cmd == "stamp-json":
        prov = json.loads(sys.stdin.read())
        prov.setdefault("history", []).append({"step": a.step, "utc": utcnow(), "output": os.path.basename(a.gpkg)})
        stamp(a.gpkg, prov)
        print(f"stamped {a.gpkg}")
    elif a.cmd == "copy":
        p = read(a.src)
        if p is None:
            print(f"{a.src} has no stamp; nothing copied to {a.dst}")
            return
        p.setdefault("history", []).append({"step": a.step, "utc": utcnow(), "output": os.path.basename(a.dst),
                                            "from": os.path.basename(a.src)})
        stamp(a.dst, p)
        print(f"stamp copied {a.src} -> {a.dst}")


if __name__ == "__main__":
    main()
