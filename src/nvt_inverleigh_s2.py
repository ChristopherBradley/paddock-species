#!/usr/bin/env python
"""
Per-year Sentinel-2 true-colour panels of the Inverleigh NVT block, the only
trial block within 1 km that was used in all eight years 2017-2024, with that
year's trial points overlaid. A 2025 panel shows imagery only (the dataset
holds no 2025 trials).

For each year the clearest DEA S2 ARD scene between SEASON_START and
SEASON_END (spring: canola in flower, cereals green) is picked by fmask clear
fraction over the window.

Output (site coordinates -> NDA-sensitive, gitignored):
    output/figures/nvt_continuity_SENSITIVE/inverleigh_s2_by_year_SENSITIVE.png

Run under the DEA module (login node is fine, the loads are ~2.4 km boxes):
    module use /g/data/v10/public/modules/modulefiles
    module load dea/20231204
    export PROJ_NETWORK=OFF
    python src/nvt_inverleigh_s2.py
"""
import os
import sys

os.environ.setdefault("PROJ_NETWORK", "OFF")

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import datacube
from pyproj import Transformer

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV = "/scratch/xe2/cb8590/paddock-species-data/derived/nvt_trials_labeled.csv"
OUTDIR = os.path.join(REPO, "output", "figures", "nvt_continuity_SENSITIVE")
SITE = "Inverleigh"
BLOCK_RADIUS_M = 1000.0
BOX_M = 2400.0
YEARS = list(range(2017, 2026))
SEASON_START, SEASON_END = "09-10", "10-31"
PRODUCTS = ["ga_s2am_ard_3", "ga_s2bm_ard_3", "ga_s2cm_ard_3"]
BANDS = ["nbart_red", "nbart_green", "nbart_blue", "oa_fmask"]
FMASK_CLEAR = 1
YEAR_COLORS = {2017: "#e41a1c", 2018: "#ff7f00", 2019: "#ffe135", 2020: "#4daf4a",
               2021: "#00d5ff", 2022: "#377eb8", 2023: "#984ea3", 2024: "#f781bf"}


def block_trials():
    t = pd.read_csv(CSV)
    own = t[t["site"] == SITE]
    lat0, lon0 = own["lat"].median(), own["lon"].median()   # robust to the 55 km outlier
    dy = (t["lat"] - lat0) * 111320.0
    dx = (t["lon"] - lon0) * 111320.0 * np.cos(np.radians(lat0))
    blk = t[np.hypot(dx, dy) <= BLOCK_RADIUS_M].copy()
    return blk, float(blk["lat"].mean()), float(blk["lon"].mean())


def clearest_scene(dc, lat, lon, year):
    half = BOX_M / 2
    dlat = half / 111320.0
    dlon = half / (111320.0 * np.cos(np.radians(lat)))
    query = dict(product=PRODUCTS, x=(lon - dlon, lon + dlon), y=(lat - dlat, lat + dlat),
                 crs="EPSG:4326", time=(f"{year}-{SEASON_START}", f"{year}-{SEASON_END}"),
                 measurements=BANDS, output_crs="EPSG:3577", resolution=(-10, 10),
                 group_by="solar_day")
    try:
        ds = dc.load(**query)
    except Exception as e:                      # one corrupt scene kills a stacked load
        print(f"{year}: stacked load failed ({e!r}); loading scene by scene", flush=True)
        parts = []
        for d in dc.find_datasets(**{k: v for k, v in query.items()
                                     if k not in ("measurements", "output_crs",
                                                  "resolution", "group_by")}):
            try:
                q = {k: v for k, v in query.items() if k not in ("product", "time")}
                parts.append(dc.load(datasets=[d], **q))
            except Exception as e2:
                print(f"  skip {d.id}: {e2!r}", flush=True)
        if not parts:
            return None
        import xarray as xr
        ds = xr.concat(parts, dim="time").sortby("time")
    if ds.time.size == 0:
        return None
    clear = (ds["oa_fmask"] == FMASK_CLEAR).mean(dim=("x", "y")).values
    i = int(np.argmax(clear))
    s = ds.isel(time=i)
    rgb = np.dstack([s[b].values.astype("float32") / 10000.0
                     for b in ("nbart_red", "nbart_green", "nbart_blue")])
    return dict(rgb=rgb, clear=float(clear[i]), date=str(s.time.values)[:10],
                x=s["x"].values, y=s["y"].values, n_scenes=int(ds.time.size))


def stretch(rgb, lo=0.0, hi=0.30, gamma=0.85):
    return np.clip((np.clip(rgb, lo, hi) - lo) / (hi - lo), 0, 1) ** gamma


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    blk, lat, lon = block_trials()
    print(f"{len(blk)} trials in the {SITE} block; centre {lat:.5f},{lon:.5f}", flush=True)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:3577", always_xy=True)
    bx, by = tr.transform(blk["lon"].values, blk["lat"].values)
    blk["x"], blk["y"] = bx, by
    dc = datacube.Datacube(app="nvt_inverleigh_s2")

    fig, axes = plt.subplots(3, 3, figsize=(13.5, 14))
    log = []
    for ax, year in zip(axes.ravel(), YEARS):
        sc = clearest_scene(dc, lat, lon, year)
        if sc is None:
            ax.text(0.5, 0.5, f"{year}: no scene", ha="center", va="center",
                    transform=ax.transAxes)
            ax.set_xticks([]); ax.set_yticks([])
            log.append(f"{year}: no scene")
            continue
        ax.imshow(stretch(sc["rgb"]), extent=[sc["x"].min() - 5, sc["x"].max() + 5,
                                             sc["y"].min() - 5, sc["y"].max() + 5])
        s = blk[blk["Year"] == year]
        if len(s):
            # trials sharing one coordinate (2017-2020 convention) are spread on a ring
            px, py = s["x"].values.copy(), s["y"].values.copy()
            for idx in s.groupby(["x", "y"]).indices.values():
                if len(idx) > 1:
                    ang = np.linspace(0, 2 * np.pi, len(idx), endpoint=False)
                    px[idx] += 35 * np.cos(ang)
                    py[idx] += 35 * np.sin(ang)
            ax.scatter(px, py, s=70, c=YEAR_COLORS[year], edgecolors="white",
                       linewidths=1.0, zorder=4)
            crops = s["crop"].value_counts()
            ctxt = " + ".join(f"{n} {c}" if n > 1 else c for c, n in sorted(crops.items()))
        else:
            ctxt = "no trial data in the dataset" if year > 2024 else "no trials"
        ax.set_title(f"{year}: {sc['date']}, {100 * sc['clear']:.0f}% clear\n{ctxt}",
                     fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
        log.append(f"{year}: {sc['date']} clear={sc['clear']:.2f} of {sc['n_scenes']} "
                   f"scenes; trials={len(s)}")
        print(log[-1], flush=True)
    # scale bar on the first panel
    ax0 = axes[0, 0]
    x0, y0 = ax0.get_xlim()[0] + 150, ax0.get_ylim()[0] + 150
    ax0.plot([x0, x0 + 500], [y0, y0], color="white", lw=3, zorder=6)
    ax0.text(x0 + 250, y0 + 40, "500 m", color="white", ha="center", fontsize=9, zorder=6)
    handles = [Line2D([], [], marker="o", ls="", ms=8, markerfacecolor=YEAR_COLORS[y],
                      markeredgecolor="white", label=str(y)) for y in YEAR_COLORS]
    fig.legend(handles=handles, loc="lower center", ncol=8, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, 0.005))
    fig.suptitle(f"{SITE} (VIC) NVT block: the only trial block within 1 km used in all "
                 f"8 years 2017-2024\nSentinel-2 true colour, clearest spring scene each "
                 f"year ({BOX_M / 1000:.1f} km box); 2025 shown for context, no 2025 "
                 f"trials were requested", fontsize=12)
    fig.tight_layout(rect=[0, 0.03, 1, 0.95])
    out = os.path.join(OUTDIR, "inverleigh_s2_by_year_SENSITIVE.png")
    fig.savefig(out, dpi=130)
    with open(os.path.join(OUTDIR, "inverleigh_s2_scenes.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
