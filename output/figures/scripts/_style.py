"""Shared colours, paths and save helper for the Scientific Data figures."""
import os
import matplotlib.pyplot as plt

OUTDIR = "/home/147/cb8590/Projects/paddock-species/output/figures"
CLASS_COLORS = {"Canola": "#f2c134", "Cereal": "#8c6d31", "Legume": "#4472c4"}
NOT_CLASSIFIED = "#bbbbbb"
CRS_ALBERS = "EPSG:3577"
SA2_SHP = "/scratch/xe2/cb8590/paddock-species-data/derived/abs/SA2_2021_AUST_GDA2020.shp"
REPORTS = "/home/147/cb8590/Projects/paddock-species/output"

plt.rcParams.update({"font.size": 8, "axes.titlesize": 9, "axes.labelsize": 8,
                     "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
                     "pdf.fonttype": 42})


def save(fig, name):
    os.makedirs(OUTDIR, exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(OUTDIR, f"{name}.{ext}"), dpi=300, bbox_inches="tight")
    plt.close(fig)
