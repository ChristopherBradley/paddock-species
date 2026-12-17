#!/bin/bash
# Fetch FTW one site at a time, then merge.
#
# ftw_fetch.py picks candidate files AND row groups from the bounding box of ALL sites at once.
# For sites spread across the grain belt (121E..151E) that box is most of the continent, so it
# reads enormous row groups and then throws almost all of them away -- the run that prompted
# this was killed on a login node after 3 of 15 files in 26 minutes, with no traceback.
# One site per invocation keeps each bbox small, which is what makes the range reads cheap.
#
#   ./ftw_fetch_per_site.sh <sites.csv> <index.csv> <out.gpkg> [buffer_m]
#
# Fails loudly: any site that errors is reported and the script exits non-zero. Do NOT pipe
# this to tail -- that is what hid the original failure behind tail's exit code.
set -uo pipefail

SITES=$1
INDEX=$2
OUT=$3
BUF=${4:-1500}
PY=/g/data/xe2/John/geospatenv/bin/python
HERE=$(cd "$(dirname "$0")" && pwd)
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

head -1 "$SITES" > "$WORK/hdr.csv"
n=$(($(wc -l < "$SITES") - 1))
fail=0
parts=()
for i in $(seq 1 "$n"); do
    cat "$WORK/hdr.csv" > "$WORK/site_$i.csv"
    sed -n "$((i + 1))p" "$SITES" >> "$WORK/site_$i.csv"
    name=$(cut -d, -f1 "$WORK/site_$i.csv" | tail -1)
    echo "=== [$i/$n] $name"
    if $PY "$HERE/ftw_fetch.py" fetch --index "$INDEX" --sites "$WORK/site_$i.csv" \
           --buffer-m "$BUF" --out "$WORK/part_$i.gpkg" 2>&1 | grep -vE "FutureWarning|as_dt =|warnings.warn"; then
        parts+=("$WORK/part_$i.gpkg")
    else
        echo "  !! FAILED: $name (exit ${PIPESTATUS[0]})"
        fail=$((fail + 1))
    fi
done

echo "=== merging ${#parts[@]} parts (failures: $fail)"
[ ${#parts[@]} -gt 0 ] || { echo "nothing fetched"; exit 1; }
$PY - "$OUT" "${parts[@]}" <<'EOF'
import sys
import geopandas as gpd
import pandas as pd
out, parts = sys.argv[1], sys.argv[2:]
gs = [gpd.read_file(p) for p in parts]
g = gpd.GeoDataFrame(pd.concat(gs, ignore_index=True), geometry="geometry", crs=gs[0].crs)
g.to_file(out, driver="GPKG")
print(f"wrote {out}: {len(g)} polygons from {len(parts)} parts")
EOF
exit $((fail > 0))
