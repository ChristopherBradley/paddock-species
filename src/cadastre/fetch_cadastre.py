"""Download open state cadastral parcel polygons from public ArcGIS REST and GeoServer WFS services.

Each source is paged by keyset on an integer key (key >= cursor, sorted by key), so the
download resumes after a kill and never relies on large offsets. Pages are grouped into
GeoParquet part files (EPSG:7844, GDA2020 lon/lat) named with their cursor range, so a rerun
continues after the last part on disk. `merge` streams the parts into one GeoParquet file.

Usage (copyq only, it is the queue with internet; see fetch_cadastre.pbs):
    python fetch_cadastre.py list
    python fetch_cadastre.py fetch nsw_lot --outroot /scratch/xe2/cb8590/cadastre [--limit-pages 2]
    python fetch_cadastre.py merge nsw_lot --outroot /scratch/xe2/cb8590/cadastre [--cleanup]

Output: <outroot>/<state>/<source>/parts/part_NNNNN_<from>_<to>.parquet while running,
<outroot>/<state>/<source>.parquet after merge, and <outroot>/<state>/<source>_meta.json
(URL, licence, expected count, rows written, dates).
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys
import time

import geopandas as gpd
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import requests

UA = "research-data-fetch/1.0 (python-requests)"
CRS = "EPSG:7844"

NSW_FS = "https://portal.spatial.nsw.gov.au/server/rest/services/NSW_Land_Parcel_Property_Theme_multiCRS/FeatureServer"
QLD_MS = "https://spatial-gis.information.qld.gov.au/arcgis/rest/services/PlanningCadastre/QSCF_LandParcelPropertyFramework/MapServer"
VIC_WFS = "https://opendata.maps.vic.gov.au/geoserver/wfs"

SOURCES = {
    "nsw_lot": dict(state="nsw", kind="arcgis", url=f"{NSW_FS}/8", key="OBJECTID", page=2000,
                    extra={"resultType": "standard"},
                    licence="CC BY 4.0 (DCS Spatial Services, NSW Land Parcel and Property Theme)"),
    "nsw_property": dict(state="nsw", kind="arcgis", url=f"{NSW_FS}/12", key="OBJECTID", page=2000,
                         extra={"resultType": "standard"},
                         licence="CC BY 4.0 (DCS Spatial Services, NSW Land Parcel and Property Theme)"),
    "vic_parcel": dict(state="vic", kind="wfs", url=VIC_WFS, layer="open-data-platform:v_parcel_mp",
                       key="parcel_ufi", page=5000,
                       licence="CC BY 4.0 (Vicmap Property - Parcel Polygon with Parcel Detail)"),
    "vic_property": dict(state="vic", kind="wfs", url=VIC_WFS, layer="open-data-platform:property_view",
                         key="ufi", page=5000, licence="CC BY 4.0 (Vicmap Property - Property Polygon)"),
    "qld_parcel": dict(state="qld", kind="arcgis", url=f"{QLD_MS}/115", key="objectid", page=2000,
                       licence="CC BY 4.0 (Queensland Spatial Cadastral Fabric, Cadastral parcels)"),
    "qld_rural_property": dict(state="qld", kind="arcgis", url=f"{QLD_MS}/155", key="objectid", page=2000,
                               licence="CC BY 4.0 (Queensland Rural Properties)"),
    "tas_parcel": dict(state="tas", kind="arcgis",
                       url="https://services.thelist.tas.gov.au/arcgis/rest/services/Public/CadastreParcels/MapServer/0",
                       key="OBJECTID", page=2000, licence="CC BY 3.0 AU (Land Tasmania, LIST Cadastral Parcels)"),
    "act_block": dict(state="act", kind="arcgis",
                      url="https://services1.arcgis.com/E5n4f1VY84i0xSjy/arcgis/rest/services/ACTGOV_BLOCKS/FeatureServer/0",
                      key="OBJECTID", page=2000, extra={"resultType": "standard"},
                      licence="CC BY 4.0 (ACT Government, ACTGOV BLOCK)"),
}


def log(msg, fh=None):
    line = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {msg}"
    print(line, flush=True)
    if fh is not None:
        fh.write(line + "\n")


def get(session, url, params, tries=6):
    """GET with backoff. Returns parsed JSON or raises after `tries` failures."""
    wait = 10
    for i in range(tries):
        try:
            r = session.get(url, params=params, timeout=300)
            r.raise_for_status()
            d = r.json()
            if isinstance(d, dict) and "error" in d:
                raise RuntimeError(f"server error: {d['error']}")
            return d
        except Exception as e:  # network, HTTP, JSON or server-side error
            if i == tries - 1:
                raise
            print(f"  retry {i + 1} in {wait}s after: {str(e)[:200]}", flush=True)
            time.sleep(wait)
            wait = min(wait * 2, 300)


def expected_count(session, src):
    if src["kind"] == "arcgis":
        return get(session, f"{src['url']}/query", {"where": "1=1", "returnCountOnly": "true", "f": "json"})["count"]
    r = session.get(src["url"], params={"service": "WFS", "version": "2.0.0", "request": "GetFeature",
                                        "typeNames": src["layer"], "resultType": "hits"}, timeout=300)
    r.raise_for_status()
    txt = r.text
    i = txt.find('numberMatched="')
    return int(txt[i + 15:txt.find('"', i + 15)])


def fetch_page(session, src, cursor):
    """Rows with key >= cursor, sorted by key, at most src['page'] of them, as a GeoDataFrame."""
    k = src["key"]
    if src["kind"] == "arcgis":
        params = {"where": f"{k}>={cursor}", "outFields": "*", "orderByFields": k,
                  "resultRecordCount": src["page"], "outSR": "7844", "returnGeometry": "true", "f": "geojson"}
        params.update(src.get("extra", {}))
        d = get(session, f"{src['url']}/query", params)
    else:
        params = {"service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": src["layer"],
                  "count": src["page"], "sortBy": k, "CQL_FILTER": f"{k}>={cursor}",
                  "outputFormat": "application/json", "srsName": "EPSG:7844"}
        d = get(session, src["url"], params)
    crs = (d.get("crs") or {}).get("properties", {}).get("name", "")
    if crs and "7844" not in crs:
        raise RuntimeError(f"unexpected CRS in response: {crs}")
    feats = d.get("features", [])
    if not feats:
        return None
    gdf = gpd.GeoDataFrame.from_features(feats, crs=CRS)
    gdf[k] = pd.to_numeric(gdf[k]).astype("int64")
    return gdf


def parts_dir(outroot, name):
    return os.path.join(outroot, SOURCES[name]["state"], name, "parts")


def resume_state(pdir):
    parts = sorted(glob.glob(os.path.join(pdir, "part_*.parquet")))
    if not parts:
        return 0, 0
    last = os.path.basename(parts[-1])[:-8].split("_")  # part_NNNNN_from_to
    return int(last[1]) + 1, int(last[3])


def write_part(pdir, idx, frames, start, end):
    gdf = pd.concat(frames, ignore_index=True)
    gdf = gpd.GeoDataFrame(gdf, geometry="geometry", crs=CRS)
    final = os.path.join(pdir, f"part_{idx:05d}_{start}_{end}.parquet")
    tmp = os.path.join(pdir, f".tmp_{idx:05d}.parquet")
    gdf.to_parquet(tmp, index=False)
    os.replace(tmp, final)
    return final, len(gdf)


def meta_path(outroot, name):
    return os.path.join(outroot, SOURCES[name]["state"], f"{name}_meta.json")


def cmd_fetch(a):
    src = SOURCES[a.source]
    pdir = parts_dir(a.outroot, a.source)
    os.makedirs(pdir, exist_ok=True)
    session = requests.Session()
    session.headers["User-Agent"] = UA
    logf = open(os.path.join(os.path.dirname(pdir), "progress.log"), "a", buffering=1)

    mpath = meta_path(a.outroot, a.source)
    meta = json.load(open(mpath)) if os.path.exists(mpath) else {}
    if "expected_count" not in meta:
        meta.update(source=a.source, state=src["state"], url=src["url"], layer=src.get("layer"),
                    key=src["key"], licence=src["licence"], crs=CRS,
                    started_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                    expected_count=expected_count(session, src))
        json.dump(meta, open(mpath, "w"), indent=1)
    idx, cursor = resume_state(pdir)
    log(f"{a.source}: expected {meta['expected_count']:,} rows, resuming at part {idx} cursor {cursor}", logf)

    frames, nrows, part_start, pages, t0 = [], 0, cursor, 0, time.time()
    done = False
    while not done:
        gdf = fetch_page(session, src, cursor)
        pages += 1
        if gdf is None:
            done = True
        else:
            keys = gdf[src["key"]]
            kmax = int(keys.max())
            if int(keys.min()) == kmax:  # whole page is one key: keep it and step past it
                keep, cursor = gdf, kmax + 1
            else:  # drop the last key group (it may be split across pages); refetch it next time
                keep, cursor = gdf[keys < kmax], kmax
            frames.append(keep)
            nrows += len(keep)
        if frames and (nrows >= a.part_rows or done or (a.limit_pages and pages >= a.limit_pages)):
            path, n = write_part(pdir, idx, frames, part_start, cursor)
            log(f"Saved: {path} ({n:,} rows, {pages} pages this run, {time.time() - t0:.0f}s)", logf)
            idx, frames, nrows, part_start = idx + 1, [], 0, cursor
        if a.limit_pages and pages >= a.limit_pages:
            log(f"{a.source}: stopping after --limit-pages {a.limit_pages}", logf)
            return
        time.sleep(a.sleep)

    total = sum(pq.ParquetFile(p).metadata.num_rows for p in glob.glob(os.path.join(pdir, "part_*.parquet")))
    meta.update(fetched_rows=total, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    json.dump(meta, open(mpath, "w"), indent=1)
    log(f"{a.source}: FETCH DONE {total:,} rows on disk vs {meta['expected_count']:,} expected", logf)


def cmd_merge(a):
    pdir = parts_dir(a.outroot, a.source)
    parts = sorted(glob.glob(os.path.join(pdir, "part_*.parquet")))
    if not parts:
        sys.exit(f"no parts in {pdir}")
    schemas = [pq.read_schema(p) for p in parts]
    geo = json.loads(schemas[0].metadata[b"geo"])
    bboxes = [json.loads(s.metadata[b"geo"])["columns"]["geometry"].get("bbox") for s in schemas]
    bboxes = [b for b in bboxes if b]
    if bboxes:
        geo["columns"]["geometry"]["bbox"] = [min(b[0] for b in bboxes), min(b[1] for b in bboxes),
                                              max(b[2] for b in bboxes), max(b[3] for b in bboxes)]
    unified = pa.unify_schemas([s.remove_metadata() for s in schemas], promote_options="permissive")
    unified = unified.with_metadata({b"geo": json.dumps(geo).encode()})
    out = os.path.join(a.outroot, SOURCES[a.source]["state"], f"{a.source}.parquet")
    tmp = out + ".tmp"
    n = 0
    with pq.ParquetWriter(tmp, unified, compression="zstd") as w:
        for p in parts:
            t = pq.read_table(p)
            for f in unified:  # columns missing from this part become nulls
                if f.name not in t.column_names:
                    t = t.append_column(f.name, pa.nulls(len(t), f.type))
            t = t.select(unified.names).cast(unified)
            w.write_table(t, row_group_size=100_000)
            n += len(t)
    os.replace(tmp, out)
    mpath = meta_path(a.outroot, a.source)
    meta = json.load(open(mpath)) if os.path.exists(mpath) else {}
    meta.update(merged_rows=n, merged_file=out, merged_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"))
    json.dump(meta, open(mpath, "w"), indent=1)
    exp = meta.get("expected_count")
    print(f"Saved: {out} ({n:,} rows, expected {exp})", flush=True)
    if a.cleanup:
        if pq.ParquetFile(out).metadata.num_rows == n and exp and n >= 0.999 * exp:
            for p in parts:
                os.remove(p)
            os.rmdir(pdir)
            print(f"removed {len(parts)} part files", flush=True)
        else:
            print(f"kept parts: merged {n} rows vs expected {exp}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    f = sub.add_parser("fetch")
    f.add_argument("source", choices=sorted(SOURCES))
    f.add_argument("--outroot", default="/scratch/xe2/cb8590/cadastre")
    f.add_argument("--part-rows", type=int, default=50_000)
    f.add_argument("--sleep", type=float, default=0.5, help="seconds between requests (politeness)")
    f.add_argument("--limit-pages", type=int, default=0, help="smoke test: stop after N pages")
    m = sub.add_parser("merge")
    m.add_argument("source", choices=sorted(SOURCES))
    m.add_argument("--outroot", default="/scratch/xe2/cb8590/cadastre")
    m.add_argument("--cleanup", action="store_true", help="delete parts if merged rows >= 99.9%% of expected")
    a = ap.parse_args()
    if a.cmd == "list":
        for k, v in SOURCES.items():
            print(f"{k:20s} {v['state']}  {v['kind']:6s} {v.get('layer') or v['url']}")
    elif a.cmd == "fetch":
        cmd_fetch(a)
    else:
        cmd_merge(a)


if __name__ == "__main__":
    main()
