#!/usr/bin/env python3
"""Fig 6 (v4) -- Mapped cereal yield against ABARES, nationally and by state, 2017-2025.

Chris, v3 doc 2026-12-09: keep yield, no multiplicative factor, say plainly it is coarse, and compare it with
state-years (R^2 and MAE) as line plots. Map yield = map production / map area over classified cereal polygons,
with the uncalibrated (trial-scale) yield_tha of the released maps (51-feature model). ABARES and ABS pool wheat,
barley and oats, as the yield model does. ABS is 2022-2024 only. State-seasons enter the statistics when ABARES
cereal area is at least 200,000 ha (n = 45), as in GDOC_COMMENT_ANALYSES.md. Aggregates only: no trial yield.
Writes figures/v4/Fig06_yield_states.png and prints the statistics.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from _style import CLASS_COLORS

G = "/scratch/xe2/cb8590/paddock-species-data/derived/gdoc_comments"
OUT = "/home/147/cb8590/Projects/paddock-species/output/figures/v4/Fig06_yield_states"
YEARS = list(range(2017, 2026))
MAPC = CLASS_COLORS["Cereal"]
REFC = "#333333"
mp = pd.read_csv(f"{G}/cereal_production_map.csv").rename(columns={"season": "year"})
ab = pd.read_csv(f"{G}/abares_cereal_production.csv").rename(columns={"crop_year": "year"})
ob = pd.read_csv(f"{G}/abs_cereal_production.csv").rename(columns={"crop_year": "year"})
mp["map_y"] = mp.map_prod_raw_t / mp.map_area_ha
ab["abares_y"] = ab.prod_t / ab.area_ha
ob["abs_y"] = ob.prod_t / ob.area_ha
# national map row: sum states
nat = mp.groupby("year")[["map_prod_raw_t", "map_area_ha"]].sum()
nat["map_y"] = nat.map_prod_raw_t / nat.map_area_ha
nat["state"] = "Australia"
mp = pd.concat([mp[mp.state != "Australia"], nat.reset_index()], ignore_index=True)
df = mp.merge(ab[["state", "year", "area_ha", "abares_y"]], on=["state", "year"], how="left")
df = df.merge(ob[["state", "year", "abs_y"]], on=["state", "year"], how="left")
df = df[df.year.isin(YEARS)]

st = df[(df.state != "Australia") & (df.area_ha >= 200_000)].dropna(subset=["abares_y"])
r = np.corrcoef(st.map_y, st.abares_y)[0, 1]
mae = (st.map_y - st.abares_y).abs().mean()
bias = (st.map_y - st.abares_y).median()
mape = ((st.map_y - st.abares_y).abs() / st.abares_y).median()
na = df[df.state == "Australia"].set_index("year").sort_index()
r_nat = np.corrcoef(na.map_y, na.abares_y)[0, 1]
mae_nat = (na.map_y - na.abares_y).abs().mean()
# within-state year-to-year: correlation of anomalies from each state's mean
an = st.assign(ma=st.map_y - st.groupby("state").map_y.transform("mean"),
               aa=st.abares_y - st.groupby("state").abares_y.transform("mean"))
r_anom = np.corrcoef(an.ma, an.aa)[0, 1]
print(f"state-seasons n={len(st)} r={r:.3f} r2={r*r:.3f} MAE={mae:.2f} t/ha median bias={bias:+.2f} "
      f"median abs % err={mape*100:.1f}%")
print(f"national 9 seasons r={r_nat:.3f} r2={r_nat**2:.3f} MAE={mae_nat:.2f} t/ha "
      f"map mean {na.map_y.mean():.2f} ABARES mean {na.abares_y.mean():.2f}")
print(f"within-state seasonal anomalies r={r_anom:.3f} r2={r_anom**2:.3f}")

panels = ["Australia", "New South Wales", "Victoria", "South Australia", "Western Australia", "Queensland"]
short = {"Australia": "Australia", "New South Wales": "NSW", "Victoria": "Vic", "South Australia": "SA",
         "Western Australia": "WA", "Queensland": "Qld"}
fig, axes = plt.subplots(2, 3, figsize=(7.2, 4.2), sharex=True, sharey=True)
for ax, s in zip(axes.flat, panels):
    d = df[df.state == s].set_index("year").reindex(YEARS)
    ax.plot(YEARS, d.map_y, color=MAPC, marker="o", markersize=3.5, linewidth=2, label="Map (trial scale)")
    ax.plot(YEARS, d.abares_y, color=REFC, linestyle="--", marker="s", markersize=3, linewidth=1.2,
            label="ABARES")
    if d.abs_y.notna().any():
        ax.plot(YEARS, d.abs_y, color="#888888", linestyle="none", marker="^", markersize=4, label="ABS")
    ax.set_title(short[s], loc="left", fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e5e5e5", linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_ylim(0, 6)
    ax.set_xticks([2017, 2019, 2021, 2023, 2025])
for ax in axes[:, 0]:
    ax.set_ylabel("Cereal yield (t/ha)")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, frameon=False, loc="upper center", ncol=3, fontsize=8)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(OUT + ".png", dpi=300)
fig.savefig(OUT + ".pdf")
print("->", OUT + ".png")
