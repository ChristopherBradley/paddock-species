# Checking the digitised field outlines in QGIS

One page. Expect about 1.5 minutes per point on average (see the end).

## What you get

`digitised_outlines_<batch>.gpkg` loads with its own styles. It has five layers.

- **reference** (thick yellow). The only layer you edit. It has one proposed outline per point, with Claude's rating and reason.
- **candidates** (cyan dashes, numbered 0 to 2). The three SAM masks for each point.
- **points** (red crosses, labelled with the pid). These are the sample points.
- **chips** (white dashes, labelled with the capture date). These are the image footprints.
- **auto** (orange dots). The untouched proposals, kept for provenance.

`chips/<pid>.tif` is the exact image SAM saw: Esri World Imagery at 0.5 m (1 m where Esri has nothing finer). Drag the folder into QGIS. `png/<pid>.png` is the same view as a picture, for a quick look without QGIS.

## Order

Work through each state in `seq` order. The order is part of the random sample, so don't skip around. Points marked `main = 1` come first. Only use the next reserve point (`main = 0`) to replace a point you set to `out_of_domain`.

## For each point

1. Zoom to the point at about 1:5,000 with its chip underneath. Don't turn on any of the products being scored (annual maps, field layer, FTW). The check stays blind to them.
2. Is the red cross inside an arable field? A field is land managed as one unit. You can tell by one crop, stubble or tillage pattern, or by a sown pasture in a cropping area.
   - If it isn't, set `status = out_of_domain` and write a short `note`. The point might be on trees, a house or yard, a road or track, a dam or channel, or timbered or rocky grazing land with no field edge. Move on.
3. Find the field's edge. It can be a fence line, road, track, tree line or channel. It can also be a sharp change in crop, stubble or tillage. A centre pivot circle counts as its own field.
4. Compare the yellow outline with that edge:
   - It follows the edge within about 10 m (one Sentinel-2 pixel) all the way round: set `status = ok`.
   - A cyan candidate is right: put its number in `use_mask` and set `status = ok`.
   - Only part of it is wrong: use the Vertex tool to move vertices, or Reshape Features to redraw a stretch. Set `status = fixed`.
   - It is mostly wrong: delete the geometry and draw the field with Add Polygon (snapping off). Set `status = fixed`.
   - You can't see the edge (cloud, haze or a very ambiguous field): set `status = unsure` and add a `note`.
5. Where the field runs past the chip edge, leave the outline cut at the chip edge. The scoring ignores that part.
6. Optional: write the minutes you spent in `minutes`. It helps cost the full run.

## Rules of thumb

- A track that runs right across a field is an edge, so split the field there. A track that stops inside the field is ignored.
- Leave tree clumps, dams and bare patches inside a field in the field unless they are larger than about 0.5 ha.
- If two crops share one fenced field with a straight sowing edge between them, outline the part with the point. Treat that edge as the boundary.
- If the image is from a different season than you expect, judge the field in this image. The scoring handles the date.
- Save edits often (Ctrl+S on the layer). When finished, send the .gpkg back or leave it in place on gadi.

## Expected time

These are Claude's estimates from the 30-point pilot mix. Fill in `minutes` on the pilot so the full run can be costed on your real pace.

| What you do | Share of pilot points | Minutes each |
|---|---|---|
| Confirm `ok` | 50 % | 0.75 |
| Set `out_of_domain` | 20 % | 0.5 |
| Swap in a candidate (`use_mask`) | 7 % | 1 |
| Edit vertices | 17 % | 3 |
| Redraw | 7 % | 5 |

That averages about 1.4 minutes, or about 1.5 with moving between points. So the pilot takes about 45 minutes. The full sample (about 375 listed points to reach 300 fields) takes about 9 hours, which is easiest done in 1-hour sittings.

Claude's `claude_rating` and `claude_reason` are a first opinion to speed you up. Your `status` decides what goes into the reference.
