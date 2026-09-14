#!/usr/bin/env python3
"""Fig 7 -- The nine national seasons against ABARES and ABS, and crop sequences on consensus fields.

(a) National area per crop group, 2017-2025, as three series:
    - mapped classified area, summed over area_ha of every classified polygon in each final
      GeoPackage (multiyear/national_classified_area.csv, the same sums as the draft's Table 3);
    - ABARES sown area, the "Australia" rows of abs/abares_state_area.csv summed within each group,
      forecast rows dropped (none fall in 2017-2025);
    - ABS sown area for 2022-2024, parsed from the reference-series table of
      output/ABS_COMPARISON_NATIONAL_2024_9km.md (the draft's Table 3).
(b) Class in the next season on consensus fields classified in two consecutive seasons, parsed
from output/CONSENSUS_NATIONAL.md. Aggregate statistics only.
"""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from _style import CLASS_COLORS, REPORTS, save

D = "/scratch/xe2/cb8590/paddock-species-data/derived"
CLASSES = list(CLASS_COLORS)
SEASONS = list(range(2017, 2026))

mapped = pd.read_csv(f"{D}/multiyear/national_classified_area.csv").pivot(index="season", columns="group", values="map_ha")
assert list(mapped.index) == SEASONS, mapped.index

B = pd.read_csv(f"{D}/abs/abares_state_area.csv")
B = B[(B.state == "Australia") & B.crop_year.isin(SEASONS)]
assert not B.status.astype(str).str.strip().str.lower().isin(["f", "forecast"]).any()
abares = B.groupby(["crop_year", "group"]).area_ha.sum().unstack()

text = open(f"{REPORTS}/ABS_COMPARISON_NATIONAL_2024_9km.md").read()
abs_rows = re.findall(r"^\| (20\d\d) \| (Canola|Cereal|Legume) \| ([\d,]+) \| ([\d,]+) \| [\d.]+ \|$", text, re.M)
abs_ = pd.DataFrame([(int(y), g, float(a.replace(",", ""))) for y, g, a, _ in abs_rows],
                    columns=["season", "group", "ha"]).pivot(index="season", columns="group", values="ha")
assert list(abs_.index) == [2022, 2023, 2024], abs_.index

text = open(f"{REPORTS}/CONSENSUS_NATIONAL.md").read()
trans = np.array([[float(v) for v in re.findall(r"[\d.]+", m.group(1))]
                  for m in re.finditer(r"^\| (?:Canola|Cereal|Legume) \|((?: [\d.]+ \|){3})$", text, re.M)])
assert trans.shape == (3, 3), trans.shape
pairs = re.search(r"Season pairs: ([\d,]+)", text).group(1)

fig = plt.figure(figsize=(7.2, 4.8))
gs = fig.add_gridspec(3, 2, width_ratios=[1.25, 1], hspace=0.25, wspace=0.45)
for k, cls in enumerate(CLASSES):
    ax = fig.add_subplot(gs[k, 0])
    ax.plot(SEASONS, abares.loc[SEASONS, cls] / 1e6, color="#333333", linestyle="--", marker="s", markersize=2.5,
            linewidth=0.9, label="ABARES sown area")
    ax.plot(abs_.index, abs_[cls] / 1e6, color="#333333", linestyle="none", marker="^", markersize=5,
            markerfacecolor="white", markeredgewidth=1.0, label="ABS sown area")
    ax.plot(SEASONS, mapped.loc[SEASONS, cls] / 1e6, color=CLASS_COLORS[cls], marker="o", markersize=3,
            linewidth=1.4, label="Mapped classified area")
    top = max(abares.loc[SEASONS, cls].max(), abs_[cls].max(), mapped[cls].max()) / 1e6
    ax.set_ylim(0, top * 1.18)
    ax.set_xticks(SEASONS)
    if k < 2:
        ax.tick_params(labelbottom=False)
    else:
        ax.set_xticklabels([str(s) for s in SEASONS], rotation=45)
    ax.text(0.02, 0.92, cls, transform=ax.transAxes, va="top", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    if k == 0:
        ax.set_title("(a)", loc="left", fontweight="bold")
    if k == 1:
        ax.set_ylabel("Area (M ha)")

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

handles = [plt.Line2D([], [], color="#333333", linestyle="--", marker="s", markersize=2.5, linewidth=0.9),
           plt.Line2D([], [], color="#333333", linestyle="none", marker="^", markersize=5,
                      markerfacecolor="white", markeredgewidth=1.0),
           plt.Line2D([], [], color="#777777", marker="o", markersize=3, linewidth=1.4)]
fig.legend(handles, ["ABARES sown area", "ABS sown area", "Mapped classified area (colour by class)"],
           loc="lower left", bbox_to_anchor=(0.585, 0.07), frameon=False, fontsize=7)

save(fig, "Fig07_multiyear")
r_abares = (mapped.loc[SEASONS, CLASSES] / abares.loc[SEASONS, CLASSES]).round(2)
r_abares["all"] = (mapped.loc[SEASONS, CLASSES].sum(axis=1) / abares.loc[SEASONS, CLASSES].sum(axis=1)).round(2)
r_abs = (mapped.loc[abs_.index, CLASSES] / abs_[CLASSES]).round(2)
r_abs["all"] = (mapped.loc[abs_.index, CLASSES].sum(axis=1) / abs_[CLASSES].sum(axis=1)).round(2)
print("-> Fig07_multiyear\nmapped / ABARES:\n" + r_abares.to_string() + "\nmapped / ABS:\n" + r_abs.to_string()
      + f"\ntransitions {trans.tolist()}, {pairs} season pairs")
