#!/usr/bin/env python3
"""Fig 4 -- Confusion matrices of the released classifier, temporal and spatial transfer.

Counts are parsed from output/GROUP3_MODEL_shipped_plus_sharma6.md, the nine-index
HistGradientBoostingClassifier behind the manuscript's Table 2 (macro F1 0.890 temporal, 0.892
spatial). Both splits score the same 543 fixed test trials. Aggregate counts only.
"""
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from _style import REPORTS, save

REPORT = f"{REPORTS}/GROUP3_MODEL_shipped_plus_sharma6.md"
CLASSES = ["Canola", "Cereal", "Legume"]

text = open(REPORT).read()
f1s = [float(x) for x in re.findall(r"\*\*macro F1 ([\d.]+),", text)]
mats = []
for block in re.findall(r"Confusion \(row = truth, col = predicted\):\s*\n\n((?:\|.*\n)+)", text):
    rows = [line for line in block.strip().splitlines() if line.startswith("| **")]
    mats.append(np.array([[int(v) for v in re.findall(r"\|(\d+)", r)] for r in rows]))
assert len(mats) == 2 and len(f1s) == 2, (len(mats), f1s)
assert all(m.sum() == 543 for m in mats), [m.sum() for m in mats]

fig, axes = plt.subplots(1, 2, figsize=(7.2, 3.4))
for ax, cm, letter, split, f1 in zip(axes, mats, "ab", ["Temporal transfer", "Spatial transfer"], f1s):
    row_pct = cm / cm.sum(axis=1, keepdims=True)
    ax.imshow(row_pct, cmap="Blues", vmin=0, vmax=1)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cm[i, j]}\n({100 * row_pct[i, j]:.0f}%)", ha="center", va="center",
                    fontsize=7.5, color="white" if row_pct[i, j] > 0.6 else "black")
    ax.set_xticks(range(3), CLASSES)
    ax.set_yticks(range(3), CLASSES)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("Trial crop group")
    ax.set_title(f"({letter}) {split}, macro F1 {f1:.3f}", loc="left", fontsize=8.5)

fig.tight_layout()
save(fig, "Fig04_confusion_matrices")
print(f"-> Fig04_confusion_matrices: macro F1 {f1s}, matrices {[m.tolist() for m in mats]}")
