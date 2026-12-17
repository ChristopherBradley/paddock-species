#!/usr/bin/env python3
"""
drop_gpkg_column.py -- remove one attribute column from GeoPackages in place.

WHY. The ABS calibration of cereal yield was withdrawn on 2026-09-21: ABS and ABARES are
comparison series only, so `yield_tha_calibrated` (yield_tha x 0.6248) must not ship. The code
no longer writes it (predict_tile.py, merge_tile_boundaries.py). This removes it from maps that
were already produced, which is far cheaper than re-running the merge.

HOW. SQLite >= 3.35 `ALTER TABLE ... DROP COLUMN`, inside one transaction per file, so a kill
mid-file rolls back. GDAL's R-tree triggers call ST_* functions that plain sqlite lacks, and the
schema check after DROP COLUMN re-parses them, so the Python versions are registered first.
Files without the column are skipped, so re-running is a no-op. Each file is checked after the
drop: same row count, same count and sum of `yield_tha`, and the column gone. A mismatch raises
before the commit.

Map attributes only, no site-level records.

    python3 drop_gpkg_column.py --column yield_tha_calibrated FILE.gpkg [FILE.gpkg ...] [--dry-run]
"""
import argparse
import sqlite3
import sys
import time

from merge_tile_boundaries import register_gpkg_functions


def feature_tables(con, column):
    rows = con.execute("SELECT table_name FROM gpkg_contents WHERE data_type = 'features'").fetchall()
    return [t for (t,) in rows
            if any(r[1] == column for r in con.execute(f'PRAGMA table_info("{t}")'))]


def fingerprint(con, table):
    cols = [r[1] for r in con.execute(f'PRAGMA table_info("{table}")')]
    n = con.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
    if "yield_tha" not in cols:
        return n, None, None
    ny, sy = con.execute(f'SELECT COUNT(yield_tha), ROUND(TOTAL(yield_tha), 4) FROM "{table}"').fetchone()
    return n, ny, sy


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--column", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    print(f"sqlite {sqlite3.sqlite_version}", flush=True)

    failed = 0
    for path in args.files:
        t0 = time.time()
        con = sqlite3.connect(path, isolation_level=None)
        try:
            tables = feature_tables(con, args.column)
            if not tables:
                print(f"SKIP {path}: no {args.column}", flush=True)
                continue
            register_gpkg_functions(con)
            for table in tables:
                before = fingerprint(con, table)
                if args.dry_run:
                    print(f"DRY {path} [{table}] rows {before[0]:,}", flush=True)
                    continue
                con.execute("BEGIN")
                con.execute(f'ALTER TABLE "{table}" DROP COLUMN "{args.column}"')
                if con.execute("SELECT 1 FROM sqlite_master WHERE name = 'gpkg_data_columns'").fetchone():
                    con.execute("DELETE FROM gpkg_data_columns WHERE table_name = ? AND column_name = ?",
                                (table, args.column))
                after = fingerprint(con, table)
                gone = args.column not in [r[1] for r in con.execute(f'PRAGMA table_info("{table}")')]
                if after != before or not gone:
                    con.execute("ROLLBACK")
                    raise RuntimeError(f"check failed: before {before} after {after} gone {gone}")
                con.execute("COMMIT")
                print(f"DONE {path} [{table}] rows {after[0]:,}, yield_tha n {after[1]} sum {after[2]}, "
                      f"{time.time() - t0:.0f}s", flush=True)
        except Exception as e:
            failed += 1
            print(f"FAIL {path}: {e}", flush=True)
        finally:
            con.close()
    if failed:
        sys.exit(f"{failed} file(s) failed")


if __name__ == "__main__":
    main()
