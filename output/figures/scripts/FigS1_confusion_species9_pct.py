#!/usr/bin/env python3
"""Supplementary Figure S1: nine-crop confusion matrices as row percentages (v3, Cal's and Justin's comments).

Counts come from slides_confusion_species9_{temporal,spatial}.csv (written by slides_confusion_species9.py
from output/SPECIES_MODEL_9index.md): nine-index HistGradientBoostingClassifier on the 543 fixed test
trials. Each row is one true crop and sums to 100%. Aggregate counts only, no site-level records.
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

D = "/home/147/cb8590/Projects/paddock-species/output/figures"
OUT = f"{D}/v3"
GROUPS = [("Cereal", 3), ("Canola", 1), ("Legume", 5)]
plt.rcParams.update({"font.size": 8, "axes.titlesize": 9})


def load(split):
    t = pd.read_csv(f"{D}/slides_confusion_species9_{split}.csv", index_col=0)
    t = t.drop(index="total")
    names = [c for c in t.columns if c not in ("total", "recall")]
    cm = t[names].to_numpy(int)
    return names, cm


def panel(ax, names, cm, title):
    n = len(names)
    pct = cm / cm.sum(1, keepdims=True) * 100
    ax.imshow(pct, cmap="Blues", vmin=0, vmax=100)
    for i in range(n):
        for j in range(n):
            if cm[i, j]:
                ax.text(j, i, f"{pct[i, j]:.0f}", ha="center", va="center", fontsize=7,
                        color="white" if pct[i, j] > 55 else "#222222",
                        weight="bold" if i == j else "normal")
    ax.set_xticks(range(n), names, rotation=45, ha="right")
    ax.set_yticks(range(n), [f"{c} ({cm[i].sum()})" for i, c in enumerate(names)])
    ax.set_xlabel("Predicted crop")
    ax.set_title(title, loc="left")
    ax.set_xticks(np.arange(-.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-.5, n, 1), minor=True)
    ax.grid(which="minor", color="white", linewidth=1)
    ax.tick_params(which="minor", length=0)
    cut = np.cumsum([k for _, k in GROUPS])[:-1] - 0.5
    for c in cut:
        ax.axhline(c, color="#444444", lw=0.8)
        ax.axvline(c, color="#444444", lw=0.8)
    for s in ax.spines.values():
        s.set_visible(False)


fig, axes = plt.subplots(1, 2, figsize=(8.2, 4.0))
for k, (ax, split, title) in enumerate(zip(axes, ["temporal", "spatial"],
                                          ["(a) Temporal transfer", "(b) Spatial transfer"])):
    names, cm = load(split)
    panel(ax, names, cm, title)
    if k == 0:
        ax.set_ylabel("True crop (test trials)")
fig.tight_layout(w_pad=3)
os.makedirs(OUT, exist_ok=True)
fig.savefig(f"{OUT}/FigS1_confusion_species9_pct.png", dpi=250, bbox_inches="tight")
fig.savefig(f"{OUT}/FigS1_confusion_species9_pct.pdf", bbox_inches="tight")
print(f"{OUT}/FigS1_confusion_species9_pct.png")
