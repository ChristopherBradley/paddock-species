#!/usr/bin/env python3
"""Fig 7 -- The nine national seasons against ABARES, and crop sequences on consensus fields.

(a) Mapped classified area and ABARES sown area per crop group, 2017-2025, summed over the
state-group rows of multiyear/state_vs_abares.csv. That is the table behind the ABARES columns
of output/MULTIYEAR_NATIONAL_SUMMARY.md, so forecast rows and states with no ABARES area are
already excluded. (b) Class in the next season on consensus fields classified in two
consecutive seasons, parsed from output/CONSENSUS_NATIONAL.md. Aggregate statistics only.
"""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from _style import CLASS_COLORS, REPORTS, save

STATE_CSV = "/scratch/xe2/cb8590/paddock-species-data/derived/multiyear/state_vs_abares.csv"
CLASSES = list(CLASS_COLORS)

nat = pd.read_csv(STATE_CSV).groupby(["season", "group"])[["map_ha", "abares_ha"]].sum() / 1e6
all_groups = nat.groupby("season").sum()
ratio = (all_groups["map_ha"] / all_groups["abares_ha"]).round(2)

text = open(f"{REPORTS}/CONSENSUS_NATIONAL.md").read()
trans = np.array([[float(v) for v in re.findall(r"[\d.]+", m.group(1))]
                  for m in re.finditer(r"^\| (?:Canola|Cereal|Legume) \|((?: [\d.]+ \|){3})$", text, re.M)])
assert trans.shape == (3, 3), trans.shape
pairs = re.search(r"Season pairs: ([\d,]+)", text).group(1)

fig = plt.figure(figsize=(7.2, 4.8))
gs = fig.add_gridspec(3, 2, width_ratios=[1.25, 1], hspace=0.25, wspace=0.45)
seasons = nat.index.get_level_values("season").unique()
for k, cls in enumerate(CLASSES):
    ax = fig.add_subplot(gs[k, 0])
    g = nat.xs(cls, level="group")
    ax.plot(seasons, g["abares_ha"], color="#333333", linestyle="--", marker="s", markersize=2.5,
            linewidth=0.9, label="ABARES sown area")
    ax.plot(seasons, g["map_ha"], color=CLASS_COLORS[cls], marker="o", markersize=3, linewidth=1.4,
            label="Mapped classified area")
    ax.set_ylim(0, g.to_numpy().max() * 1.15)
    ax.set_xticks(seasons)
    if k < 2:
        ax.tick_params(labelbottom=False)
    else:
        ax.set_xticklabels([str(s) for s in seasons], rotation=45)
    ax.text(0.02, 0.92, cls, transform=ax.transAxes, va="top", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    if k == 0:
        ax.set_title("(a)", loc="left", fontweight="bold")
    if k == 1:
        ax.set_ylabel("Area (M ha)")
    if k == 2:
        ax.legend(frameon=False, loc="lower right", fontsize=6.5)

ax = fig.add_subplot(gs[:, 1])
ax.imshow(trans, cmap="Blues", vmin=0, vmax=100)
for i in range(3):
    for j in range(3):
        ax.text(j, i, f"{trans[i, j]:.1f}%", ha="center", va="center", fontsize=7.5,
                color="white" if trans[i, j] > 60 else "black")
ax.set_xticks(range(3), CLASSES)
ax.set_yticks(range(3), CLASSES)
ax.set_xlabel("Class in the following season")
ax.set_ylabel("Class in season")
ax.set_title("(b)", loc="left", fontweight="bold")

save(fig, "Fig07_multiyear")
print(f"-> Fig07_multiyear: national map/ABARES ratio {ratio.to_dict()}, transitions {trans.tolist()}, "
      f"{pairs} season pairs")
