#!/usr/bin/env python3
"""Fig 6 -- The released cereal yield model, and the map's yield against ABARES and ABS.

The national maps were scored by models/cereal_yield.joblib, the 51-feature model on NDVI, NDYI
and CFI (its bundle lists 51 columns). No legume yield model was applied.
(a) R^2 by feature set and split, parsed from output/YIELD_cereal_pooled.md, the validation of
that feature set. (b) National cereal yield of each final map, as the area-weighted mean of
yield_tha over classified cereal polygons (map production / map area), against the implied
yield (production / area, wheat, barley and oats pooled) of ABARES for 2017-2025 and ABS for
2022-2024. The map and official sums are from gdoc_comment_analyses.py (derived/gdoc_comments).
No calibration is applied: ABS and ABARES are comparison series only (2026-09-21).
Aggregate metrics only: no per-trial point or NVT yield statistic is drawn.
"""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from _style import CLASS_COLORS, REPORTS, save

ARMS = {"year+state baseline": "Year and state\nbaseline", "satellite features": "Satellite\nfeatures",
        "satellite + year/state": "Satellite, year\nand state"}
SPLITS = {"temporal": "Temporal transfer", "spatial": "Spatial transfer"}
COLOR = CLASS_COLORS["Cereal"]

text = open(f"{REPORTS}/YIELD_cereal_pooled.md").read()
assert "features: indices (51 columns)" in text
section = re.search(r"^## Cereal\n(.*?)(?=^## |\Z)", text, re.S | re.M).group(1)
r2 = {}
for split in SPLITS:
    table = re.search(rf"^### {split} transfer.*?\n\n((?:\|.*\n)+)", section, re.M).group(1)
    for arm in ARMS:
        m = re.search(rf"^\| {re.escape(arm)} \| (\d+) \| \*\*([-\d.]+)\*\*", table, re.M)
        r2[split, arm] = float(m.group(2))

G = "/scratch/xe2/cb8590/paddock-species-data/derived/gdoc_comments"
nat = lambda df, key: df[df.state == "Australia"].set_index(key).sort_index()
mp = nat(pd.read_csv(f"{G}/cereal_production_map.csv"), "season")
ab = nat(pd.read_csv(f"{G}/abares_cereal_production.csv"), "crop_year")
ob = nat(pd.read_csv(f"{G}/abs_cereal_production.csv"), "crop_year")
years = list(range(2017, 2026))
map_y = (mp.map_prod_raw_t / mp.map_area_ha).reindex(years)
abares_y = (ab.prod_t / ab.area_ha).reindex(years)
abs_y = (ob.prod_t / ob.area_ha).reindex(years)
assert map_y.notna().all() and abares_y.notna().all() and abs_y.notna().sum() == 3
r_nat = np.corrcoef(map_y, abares_y)[0, 1]

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.2), gridspec_kw={"width_ratios": [1.5, 1]})

ax = axes[0]
x = np.arange(len(ARMS))
w = 0.38
for k, (split, label) in enumerate(SPLITS.items()):
    vals = [r2[split, a] for a in ARMS]
    bars = ax.bar(x + (k - 0.5) * w, vals, w, label=label, color=COLOR,
                  alpha=1.0 if split == "spatial" else 0.45, edgecolor="#333333", linewidth=0.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + (0.02 if v >= 0 else -0.02), f"{v:.2f}",
                ha="center", va="bottom" if v >= 0 else "top", fontsize=6.8)
ax.axhline(0, color="black", linewidth=0.6)
ax.set_xticks(x, list(ARMS.values()))
ax.set_ylabel("R$^2$")
ax.set_ylim(-0.8, 0.75)
ax.legend(frameon=False, loc="lower right")
ax.set_title("(a)", loc="left", fontweight="bold")

ax = axes[1]
ax.plot(years, map_y, color=COLOR, marker="o", markersize=4, linewidth=1.4, label="Map (trial-scale)")
ax.plot(years, abares_y, color="#333333", linestyle="--", marker="s", markersize=3.5, linewidth=0.9,
        label="ABARES implied yield")
ax.plot(years, abs_y, color="#888888", linestyle="none", marker="^", markersize=4.5,
        label="ABS implied yield")
ax.set_xticks(years[::2])
ax.set_ylim(0, 5)
ax.set_ylabel("Cereal yield (t/ha)")
ax.legend(frameon=False, loc="lower left")
ax.set_title("(b)", loc="left", fontweight="bold")

for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
save(fig, "Fig06_yield")
print("-> Fig06_yield:", {f"{s}/{a}": v for (s, a), v in r2.items()},
      f"r(map, ABARES) {r_nat:.2f}, map/ABARES {np.round((map_y / abares_y).values, 2).tolist()}, "
      f"map/ABS {np.round((map_y / abs_y).dropna().values, 2).tolist()}")
