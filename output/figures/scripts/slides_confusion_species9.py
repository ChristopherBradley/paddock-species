#!/usr/bin/env python3
"""Slide version of the nine-species confusion matrices (temporal + spatial transfer).

Counts are parsed from output/SPECIES_MODEL_9index.md, written by step 3 of
src/paddocks/train_rf_9index_legume_species.pbs -- the same invocation that wrote
output/figures/confusion_species9_9index_{temporal,spatial}.png. Nine-index
HistGradientBoostingClassifier, 543 fixed test trials, macro F1 0.364 / 0.328.

Differs from the archival figure in two ways, both for legibility on a projector:
classes are reordered into Cereal / Canola / Legume blocks so the 3-group collapse is
visible as block structure, and the colour scale is capped below 1.0 so the many small
off-diagonal fractions are not washed out. Aggregate counts only -- no site-level records.
"""
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = "/home/147/cb8590/Projects/paddock-species"
REPORT = f"{REPO}/output/SPECIES_MODEL_9index.md"
OUTDIR = f"{REPO}/output/figures"

# Order the report writes its matrices in (alphabetical).
SRC = ["Barley", "Canola", "Chickpea", "Faba Bean", "Field Pea", "Lentil", "Lupin", "Oat", "Wheat"]
# Slide order: the three groups the shipped classifier actually uses.
GROUPS = [("Cereal", ["Wheat", "Barley", "Oat"]),
          ("Canola", ["Canola"]),
          ("Legume", ["Chickpea", "Faba Bean", "Field Pea", "Lentil", "Lupin"])]
ORDER = [c for _, members in GROUPS for c in members]
IDX = [SRC.index(c) for c in ORDER]

text = open(REPORT).read()
f1s = [float(x) for x in re.findall(r"\*\*macro F1 ([\d.]+),", text)]
mats = []
for block in re.findall(r"Confusion \(row = truth, col = predicted\):\s*\n\n((?:\|.*\n)+)", text):
    rows = [ln for ln in block.strip().splitlines() if ln.startswith("| **")]
    mats.append(np.array([[int(v) for v in re.findall(r"\|(\d+)", r)] for r in rows]))
assert len(mats) == 2 and len(f1s) == 2, (len(mats), f1s)
assert all(m.shape == (9, 9) for m in mats), [m.shape for m in mats]
assert all(m.sum() == 543 for m in mats), [m.sum() for m in mats]

mats = [m[np.ix_(IDX, IDX)] for m in mats]
n = len(ORDER)
# Block boundaries, for the Cereal / Canola / Legume separator lines.
cuts = np.cumsum([len(m) for _, m in GROUPS])[:-1]

plt.rcParams.update({"font.size": 13, "pdf.fonttype": 42, "font.family": "sans-serif"})


def panel(ax, cm, title, f1, ylabel=True):
    frac = np.divide(cm, cm.sum(1, keepdims=True), out=np.zeros(cm.shape, float),
                     where=cm.sum(1, keepdims=True) > 0)
    im = ax.imshow(frac, cmap="Blues", vmin=0, vmax=0.9)
    ax.set_xticks(range(n), ORDER, rotation=45, ha="right", fontsize=12)
    ax.set_yticks(range(n), ORDER, fontsize=12)
    ax.set_xlabel("predicted", fontsize=13, labelpad=8)
    if ylabel:
        ax.set_ylabel("true", fontsize=13, labelpad=8)
    ax.set_title(f"{title}\nmacro F1 {f1:.2f}   (chance {1/n:.2f})", fontsize=14, pad=12)
    for i in range(n):
        for j in range(n):
            if cm[i, j]:
                ax.text(j, i, cm[i, j], ha="center", va="center", fontsize=11.5,
                        weight="bold" if i == j else "normal",
                        color="white" if frac[i, j] > 0.5 else "#222222")
    # Thin white grid only -- the group blocks are named down the left margin instead.
    ax.set_xticks(np.arange(-.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-.5, n, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1.2)
    ax.tick_params(which="minor", length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    return im


def group_brackets(ax):
    """Label the Cereal / Canola / Legume blocks down the left of the leftmost panel."""
    start = 0
    for name, members in GROUPS:
        mid = start + (len(members) - 1) / 2
        ax.annotate(name, xy=(-0.42, 1 - (mid + 0.5) / n), xycoords="axes fraction",
                    rotation=90, ha="center", va="center", fontsize=13,
                    color="#444444", weight="bold")
        start += len(members)


def render(matrices, titles, f1list, name, figsize):
    fig, axes = plt.subplots(1, len(matrices), figsize=figsize)
    axes = np.atleast_1d(axes)
    for k, (ax, cm, t, f1) in enumerate(zip(axes, matrices, titles, f1list)):
        im = panel(ax, cm, t, f1, ylabel=(k == 0))
    group_brackets(axes[0])
    cb = fig.colorbar(im, ax=list(axes), fraction=0.035, pad=0.02, extend="max")
    cb.set_label("fraction of true class", fontsize=12)
    cb.ax.tick_params(labelsize=11)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUTDIR, f"{name}.{ext}"), dpi=200, bbox_inches="tight",
                    facecolor="white")
    plt.close(fig)
    print(f"-> {OUTDIR}/{name}.png")


def write_csv(cm, name):
    """Counts + row totals in the slide class order, for colouring by hand in Excel/Sheets."""
    path = os.path.join(OUTDIR, f"{name}.csv")
    with open(path, "w") as f:
        f.write("true\\predicted," + ",".join(ORDER) + ",total,recall\n")
        for i, c in enumerate(ORDER):
            tot = cm[i].sum()
            f.write(f"{c}," + ",".join(str(v) for v in cm[i])
                    + f",{tot},{cm[i, i] / tot:.3f}\n")
        f.write("total," + ",".join(str(v) for v in cm.sum(0)) + f",{cm.sum()},\n")
    print(f"-> {path}")


TITLES = ["Temporal transfer  (train ≤ 2022, test 2023–24)",
          "Spatial transfer  (5-fold GroupKFold on site)"]
render(mats, TITLES, f1s, "slides_confusion_species9", (16.5, 7.6))
render(mats[:1], TITLES[:1], f1s[:1], "slides_confusion_species9_temporal", (9.0, 7.6))
write_csv(mats[0], "slides_confusion_species9_temporal")
write_csv(mats[1], "slides_confusion_species9_spatial")
