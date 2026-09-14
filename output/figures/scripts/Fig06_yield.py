#!/usr/bin/env python3
"""Fig 6 -- The released cereal yield model and its ABS calibration.

The national maps were scored by models/cereal_yield.joblib, the 51-feature model on NDVI, NDYI
and CFI (its bundle lists 51 columns). No legume yield model was applied.
(a) R^2 by feature set and split, parsed from output/YIELD_cereal_pooled.md, the validation of
that feature set. (b) The 2022 calibration factor applied to the NVT cereal median, against the
ABS implied yield, parsed from output/YIELD_CALIBRATION.md. Aggregate metrics only: no per-trial
scatter is drawn, since each point would be one NVT trial's yield record.
"""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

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

cal = open(f"{REPORTS}/YIELD_CALIBRATION.md").read()
factor = float(re.search(r"\*\*Factor = [\d.]+ / [\d.]+ = ([\d.]+)\*\*", cal).group(1))
years, abs_y, nvt_y = [], [], []
for m in re.finditer(r"^\| (\d{4}) \((?:fit|check)\) \| ([\d.]+) t/ha \| ([\d.]+) t/ha \|$", cal, re.M):
    years.append(int(m.group(1)))
    abs_y.append(float(m.group(2)))
    nvt_y.append(float(m.group(3)))
assert years == [2022, 2023, 2024], years
calibrated = np.array(nvt_y) * factor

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
ax.plot(years, abs_y, color="#333333", linestyle="--", marker="s", markersize=3.5, linewidth=0.9,
        label="ABS implied yield")
ax.plot(years, calibrated, color=COLOR, marker="o", markersize=4, linewidth=1.4,
        label=f"NVT median x {factor}")
for yr, c, a in zip(years[1:], calibrated[1:], abs_y[1:]):
    ax.annotate(f"{100 * (c - a) / a:+.1f}%", (yr, c), textcoords="offset points", xytext=(0, -12),
                ha="center", fontsize=7)
ax.set_xticks(years, ["2022\n(fit)", "2023", "2024"])
ax.set_xlim(2021.6, 2024.4)
ax.set_ylim(0, 4)
ax.set_ylabel("Cereal yield (t/ha)")
ax.legend(frameon=False, loc="lower left")
ax.set_title("(b)", loc="left", fontweight="bold")

for ax in axes:
    ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout()
save(fig, "Fig06_yield")
print("-> Fig06_yield:", {f"{s}/{a}": v for (s, a), v in r2.items()},
      f"factor {factor}, calibrated {np.round(calibrated, 3).tolist()} vs ABS {abs_y}")
