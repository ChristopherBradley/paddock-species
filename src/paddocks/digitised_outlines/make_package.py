#!/usr/bin/env python
"""Build the QGIS checking package: one GeoPackage with default styles, plus the PNG and chip folders.

Layers of DIR/digitised_outlines_<label>.gpkg:
  reference   EDIT THIS ONE. A copy of the proposed outlines with Claude's rating and reason, and
              empty columns for the checker: status (ok | fixed | out_of_domain | unsure),
              use_mask (0/1/2 to take a SAM candidate instead), note, minutes.
  auto        the untouched SAM proposals (provenance; read only)
  candidates  all three SAM masks per point, labelled with mask_idx
  points      the sample points of this batch, in list order
  chips       chip footprints with capture date, resolution and provider
Styles are written to the GeoPackage's layer_styles table, so QGIS draws them on load.

    make_package.py --dir DIR --ratings ratings.csv --label pilot
"""
import argparse
import os
import sqlite3
from datetime import datetime

import pandas as pd

QML_POLY = """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.28" styleCategories="Symbology|Labeling">
 <renderer-v2 type="singleSymbol" symbollevels="0" enableorderby="0" forceraster="0">
  <symbols>
   <symbol type="fill" name="0" alpha="1" clip_to_extent="1" force_rhr="0">
    <layer class="SimpleLine" enabled="1" locked="0" pass="0">
     <Option type="Map">
      <Option type="QString" name="line_color" value="{color}"/>
      <Option type="QString" name="line_width" value="{width}"/>
      <Option type="QString" name="line_width_unit" value="MM"/>
      <Option type="QString" name="line_style" value="{style}"/>
     </Option>
    </layer>
   </symbol>
  </symbols>
 </renderer-v2>
 {labels}
</qgis>"""

LABELS = """<labeling type="simple"><settings calloutType="simple">
  <text-style fieldName="{field}" fontSize="11" textColor="{color}" fontWeight="75"/>
  <placement placement="1"/></settings></labeling>"""

QML_POINT = """<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.28" styleCategories="Symbology|Labeling">
 <renderer-v2 type="singleSymbol" symbollevels="0" enableorderby="0" forceraster="0">
  <symbols>
   <symbol type="marker" name="0" alpha="1" clip_to_extent="1" force_rhr="0">
    <layer class="SimpleMarker" enabled="1" locked="0" pass="0">
     <Option type="Map">
      <Option type="QString" name="name" value="cross2"/>
      <Option type="QString" name="color" value="255,0,0,255"/>
      <Option type="QString" name="outline_color" value="255,0,0,255"/>
      <Option type="QString" name="outline_width" value="0.8"/>
      <Option type="QString" name="size" value="5"/>
     </Option>
    </layer>
   </symbol>
  </symbols>
 </renderer-v2>
 {labels}
</qgis>"""


def write_styles(gpkg, styles):
    con = sqlite3.connect(gpkg)
    con.execute("""CREATE TABLE IF NOT EXISTS layer_styles (
        id INTEGER PRIMARY KEY AUTOINCREMENT, f_table_catalog TEXT(256), f_table_schema TEXT(256),
        f_table_name TEXT(256), f_geometry_column TEXT(256), styleName TEXT(30), styleQML TEXT,
        styleSLD TEXT, useAsDefault BOOLEAN, description TEXT, owner TEXT(30), ui TEXT(30),
        update_time DATETIME DEFAULT CURRENT_TIMESTAMP)""")
    for layer, qml in styles.items():
        con.execute("DELETE FROM layer_styles WHERE f_table_name=?", (layer,))
        con.execute("INSERT INTO layer_styles (f_table_catalog, f_table_schema, f_table_name, "
                    "f_geometry_column, styleName, styleQML, styleSLD, useAsDefault, description, "
                    "owner, ui, update_time) VALUES ('', '', ?, 'geom', ?, ?, '', 1, '', '', '', ?)",
                    (layer, layer, qml, datetime.now().isoformat()))
    con.commit(); con.close()


def main():
    import geopandas as gpd
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--label", default="pilot")
    a = ap.parse_args()
    src = os.path.join(a.dir, "outlines_auto.gpkg")
    out = os.path.join(a.dir, f"digitised_outlines_{a.label}.gpkg")
    tmp = out + ".part.gpkg"
    if os.path.exists(tmp):
        os.remove(tmp)
    auto = gpd.read_file(src, layer="auto")
    cand = gpd.read_file(src, layer="candidates")
    chips = gpd.read_file(src, layer="chips")
    rt = pd.read_csv(a.ratings)
    pts = pd.read_csv(os.path.join(a.dir, "sample", "sample_points.csv"))
    pts = pts[pts.pid.isin(auto.pid)]
    ref = auto.merge(rt[["pid", "rating", "use_mask", "reason"]].rename(
        columns={"rating": "claude_rating", "use_mask": "claude_use_mask",
                 "reason": "claude_reason"}), on="pid", how="left")
    ref = ref.merge(pts[["pid", "seq", "main"]], on="pid", how="left")
    for c, v in (("status", ""), ("use_mask", ""), ("note", ""), ("minutes", "")):
        ref[c] = v
    ref = ref[["pid", "state", "seq", "main", "claude_rating", "claude_use_mask", "claude_reason",
               "status",
               "use_mask", "note", "minutes", "mask_idx", "sam_score", "area_ha", "edge_frac",
               "capture_date", "provider", "geometry"]]
    ref = gpd.GeoDataFrame(ref, geometry="geometry", crs=auto.crs).sort_values(["state", "seq"])
    for layer, g in (("reference", ref), ("auto", auto), ("candidates", cand),
                     ("points", gpd.GeoDataFrame(pts, geometry=gpd.points_from_xy(pts.x, pts.y),
                                                 crs="EPSG:3577")), ("chips", chips)):
        g.to_file(tmp, layer=layer, driver="GPKG")
    poly = lambda color, width, style, labels="": QML_POLY.format(
        color=color, width=width, style=style, labels=labels)
    write_styles(tmp, {
        "reference": poly("255,230,0,255", "0.7", "solid"),
        "auto": poly("255,140,0,255", "0.4", "dot"),
        "candidates": poly("0,230,255,255", "0.35", "dash",
                           LABELS.format(field="mask_idx", color="0,230,255,255")),
        "chips": poly("255,255,255,255", "0.4", "dash",
                      LABELS.format(field="capture_date", color="255,255,255,255")),
        "points": QML_POINT.format(labels=LABELS.format(field="pid", color="255,0,0,255")),
    })
    os.replace(tmp, out)
    print(f"wrote {out}: {len(ref)} reference outlines")


if __name__ == "__main__":
    main()
