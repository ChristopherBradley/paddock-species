#!/usr/bin/env python3
"""Fig 5 -- The final 2024 map against ABS sown area, per SA2.

Both panels use the 151 SA2s at least 50% covered by the 9 km tiles, parsed from
output/ABS_COMPARISON_NATIONAL_2024_9km.md. (a) Canola share of classified crop area, mapped
against ABS. (b) Share of the covered land the map calls crop against the share ABS records as
sown, where a point above the 1:1 line is an area over-call. Aggregate statistics only.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from _style import CLASS_COLORS, save
from _abs_report import read_abs_report

YEAR = 2024
share, area = read_abs_report(YEAR)
share = share[share["cover"] >= 50]
area = area[area["cover"] >= 50]
assert len(share) == len(area) == 151, (len(share), len(area))
r = np.corrcoef(share["canola_map"], share["canola_abs"])[0, 1]
ratio = area["ratio"].median()

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.5))

ax = axes[0]
lim = 60
ax.plot([0, lim], [0, lim], color="#666666", linewidth=0.8, linestyle="--", zorder=1)
ax.scatter(share["canola_abs"], share["canola_map"], s=12, color=CLASS_COLORS["Canola"],
           edgecolor="#7a5c00", linewidth=0.4, zorder=2)
ax.set_xlim(0, lim)
ax.set_ylim(0, lim)
ax.set_xlabel("ABS canola share of crop area (%)")
ax.set_ylabel("Mapped canola share of classified area (%)")
ax.text(0.04, 0.95, f"r = {r:.2f}, n = {len(share)}", transform=ax.transAxes, va="top")
ax.set_title("(a)", loc="left", fontweight="bold")

ax = axes[1]
lim = max(area["crop_share_abs"].max(), area["crop_share_map"].max()) * 1.05
ax.plot([0, lim], [0, lim], color="#666666", linewidth=0.8, linestyle="--", zorder=1)
ax.scatter(area["crop_share_abs"], area["crop_share_map"], s=12, color=CLASS_COLORS["Cereal"],
           edgecolor="#3d2f12", linewidth=0.4, zorder=2)
ax.set_xlim(0, lim)
ax.set_ylim(0, lim)
ax.set_xlabel("ABS sown share of covered land (%)")
ax.set_ylabel("Mapped crop share of covered land (%)")
ax.text(0.04, 0.95, f"median ratio {ratio:.2f}, n = {len(area)}", transform=ax.transAxes, va="top")
ax.set_title("(b)", loc="left", fontweight="bold")

for ax in axes:
    ax.set_aspect("equal")
    ax.spines[["top", "right"]].set_visible(False)

fig.tight_layout()
save(fig, "Fig05_abs_validation")
print(f"-> Fig05_abs_validation: r {r:.3f}, median area ratio {ratio:.3f}, n {len(share)}")
