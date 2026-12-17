#!/usr/bin/env python3
"""
backfill_union_yield.py -- give cereal (and legume) polygons made by the tile-boundary union a yield,
in place.

WHY. merge_tile_boundaries.py built each `union` row from ATTR_COLS, which did not include the
yield columns, so every cereal polygon merged across a tile boundary shipped with a null yield
(45,883 of 289,524 cereal polygons in 2024). merge_tile_boundaries.py now carries the yield; this
script repairs maps already produced.

RULE (user decision 2026-09-14). The union takes `yield_tha` of its
largest fragment that has a yield. Fragments are the fids in `merged_from_fid`, which index the
boundary step's input (national_<year>_crops.gpkg). Only rows with boundary_action 'union...',
pred in --crops and a null yield are touched, so re-running is a no-op. Since 2026-12-11 the
fragment must also have been predicted as the union's class, because each class's yield comes from
its own model (cereal and legume, predict_tile.py); for the cereal-only released maps that is
the same rule. On maps made by the current merge_tile_boundaries.py, which carries the yield
itself, this finds nothing to do.

A CSV log (fid, source_fid, source_area_ha, largest_fragment_used, yield_tha) is written
beside the map. Setting those fids back to null reverses the
change. Map attributes only, no site-level records.

    python3 backfill_union_yield.py --final $M/national_2024_crops_final.gpkg \
        --fragments $M/national_2024_crops.gpkg --log $M/union_yield_backfill.csv [--dry-run]
"""
import argparse
import sqlite3

import pandas as pd

from merge_tile_boundaries import register_gpkg_functions


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--final", required=True)
    ap.add_argument("--fragments", required=True, help="the boundary step's input GeoPackage")
    ap.add_argument("--log", required=True)
    ap.add_argument("--layer", default="crops")
    ap.add_argument("--crops", nargs="+", default=["Cereal", "Legume"],
                    help="classes that carry a yield (the released maps: Cereal only)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    con = sqlite3.connect(args.final)
    inc = ",".join(f"'{c}'" for c in args.crops)
    todo = pd.read_sql(f"SELECT fid, pred, merged_from_fid FROM {args.layer} WHERE boundary_action LIKE 'union%' "
                       f"AND pred IN ({inc}) AND yield_tha IS NULL", con)
    n_cereal_null = con.execute(f"SELECT COUNT(*) FROM {args.layer} WHERE pred IN ({inc}) "
                                f"AND yield_tha IS NULL").fetchone()[0]
    print(f"{len(todo):,} union {'/'.join(args.crops)} rows without yield "
          f"({n_cereal_null:,} such rows without yield in all)")
    if todo.empty:
        return

    pairs = [(int(f), p, int(s)) for f, p, ms in zip(todo.fid, todo.pred, todo.merged_from_fid)
             for s in str(ms).split(";") if s]
    src = pd.DataFrame(pairs, columns=["fid", "union_pred", "source_fid"])
    frag = sqlite3.connect(f"file:{args.fragments}?mode=ro", uri=True)
    ids = sorted(src.source_fid.unique())
    parts = []
    for i in range(0, len(ids), 900):
        chunk = ids[i:i + 900]
        parts.append(pd.read_sql(f"SELECT fid AS source_fid, area_ha AS source_area_ha, pred AS source_pred, yield_tha "
                                 f"FROM {args.layer} WHERE fid IN ({','.join('?' * len(chunk))})", frag,
                                 params=[int(x) for x in chunk]))
    frag.close()
    src = src.merge(pd.concat(parts), on="source_fid", how="left")
    missing = src.source_area_ha.isna().sum()
    if missing:
        raise SystemExit(f"{missing} fragment fids not found in {args.fragments}: wrong fragments file?")

    src = src.sort_values(["fid", "source_area_ha"], ascending=[True, False])
    largest = src.groupby("fid").head(1).set_index("fid")
    pick = src[src.yield_tha.notna() & (src.source_pred == src.union_pred)].groupby("fid").head(1).set_index("fid")
    pick["largest_fragment_used"] = pick.source_fid == largest.loc[pick.index, "source_fid"]
    no_source = sorted(set(todo.fid) - set(pick.index))
    print(f"{len(pick):,} get a yield: {int(pick.largest_fragment_used.sum()):,} from their largest fragment, "
          f"{int((~pick.largest_fragment_used).sum()):,} from a smaller one because the largest had none; "
          f"{len(no_source):,} have no fragment with a yield and stay null")

    out = pick.reset_index()[["fid", "source_fid", "source_area_ha", "largest_fragment_used",
                              "yield_tha"]]
    if args.dry_run:
        print(out.head().to_string(index=False))
        return
    out.to_csv(args.log, index=False)
    register_gpkg_functions(con)
    with con:
        con.executemany(f"UPDATE {args.layer} SET yield_tha = ? WHERE fid = ? AND yield_tha IS NULL",
                        [(float(a), int(f)) for f, a in zip(out.fid, out.yield_tha)])
    after = con.execute(f"SELECT COUNT(*) FROM {args.layer} WHERE pred IN ({inc}) AND yield_tha IS NULL").fetchone()[0]
    con.close()
    print(f"updated; {'/'.join(args.crops)} rows without yield now {after:,} (was {n_cereal_null:,}); log {args.log}")
    from provenance import add_step
    add_step(args.final, "backfill_union_yield", updated=int(len(out)))


if __name__ == "__main__":
    main()
