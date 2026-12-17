#!/usr/bin/env python3
"""
NVT site continuity: how often the same plot / paddock / named site is reused
across years, and for how many years in a row.

Reads the trial-level table written by src/explore_nvt_sites.py (one row per
TrialCode: Year, crop, lat, lon, SiteDescription ...). Groups trials into
"sites" at three spatial granularities:

  plot    - identical GPS coordinate (NVT records the trial-block corner)
  paddock - complete-linkage cluster, all trials within PADDOCK_M of each other
  named   - the NVT SiteDescription (a locality / host farm name)

For every site it reports the years used, the longest run of consecutive
years, and the crop(s) sown each year. Aggregates are printed; the full
ranking (site names, coordinates, TrialCodes) is NDA-sensitive and is written
only to output/NVT_SITE_CONTINUITY_SENSITIVE.md (gitignored by *SENSITIVE*).

Usage:
    python src/nvt_site_continuity.py [paddock_m]
"""
import os
import sys
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import pdist, squareform

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANDIDATES = [
    "/scratch/xe2/cb8590/paddock-species-data/derived/nvt_trials_labeled.csv",
    os.path.join(REPO, "data", "derived", "nvt_trials_labeled.csv"),
]
OUT = os.path.join(REPO, "output", "NVT_SITE_CONTINUITY_SENSITIVE.md")
PADDOCK_M = float(sys.argv[1]) if len(sys.argv) > 1 else 1000.0
FARM_M = 5000.0
R = 6371000.0


def load():
    for p in CANDIDATES:
        if os.path.exists(p):
            t = pd.read_csv(p)
            break
    else:
        sys.exit("nvt_trials_labeled.csv not found; run src/explore_nvt_sites.py first")
    t["Year"] = t["Year"].astype(int)
    t = t.sort_values(["Year", "TrialCode"]).reset_index(drop=True)
    return t


def xy_metres(lat, lon):
    """Equirectangular projection; exact enough for the <10 km pairs that matter."""
    lat0 = np.radians(lat.mean())
    x = R * np.radians(lon) * np.cos(lat0)
    y = R * np.radians(lat)
    return np.column_stack([x, y])


def cluster(xy, thresh_m):
    z = linkage(xy, method="complete")
    return fcluster(z, t=thresh_m, criterion="distance")


def longest_run(years):
    ys = sorted(set(years))
    best = (1, ys[0], ys[0])
    start = prev = ys[0]
    for y in ys[1:]:
        if y == prev + 1:
            prev = y
        else:
            start = prev = y
        if prev - start + 1 > best[0]:
            best = (prev - start + 1, start, prev)
    return best


def abbrev_map(crops):
    fixed = {"Wheat": "W", "Barley": "B", "Canola": "C", "Oat": "O", "Lupin": "L",
             "Chickpea": "Cp", "Field Pea": "FP", "Faba Bean": "FB", "Lentil": "Le"}
    m = {}
    for c in sorted(crops):
        m[c] = fixed.get(c, "".join(w[0] for w in c.split())[:2])
    return m


def crop_seq(sub, years, ab):
    """One cell per year: crops sown that year (count suffix if >1 trial)."""
    cells = []
    for y in years:
        s = sub[sub["Year"] == y]
        if s.empty:
            cells.append("·")
            continue
        vc = s["crop"].value_counts()
        cells.append("+".join(f"{ab[c]}{'x%d' % n if n > 1 else ''}"
                              for c, n in sorted(vc.items())))
    return cells


def summarise(t, key, years, ab, xy=None):
    rows = []
    for sid, sub in t.groupby(key):
        run, r0, r1 = longest_run(sub["Year"])
        n_coords = sub[["lat", "lon"]].drop_duplicates().shape[0]
        extent = 0.0
        if xy is not None and len(sub) > 1:
            extent = pdist(xy[sub.index]).max()
        # mean shift of the per-year centroid between consecutive used years
        cen = sub.groupby("Year")[["lat", "lon"]].mean()
        shifts = []
        yrs = list(cen.index)
        for a, b in zip(yrs, yrs[1:]):
            if b == a + 1:
                d = pdist(xy_metres(cen.loc[[a, b], "lat"].values,
                                    cen.loc[[a, b], "lon"].values))[0]
                shifts.append(d)
        rows.append({
            key: sid,
            "names": " / ".join(sorted(sub["site"].astype(str).unique())),
            "state": "/".join(sorted(sub["state"].astype(str).unique())),
            "lat": sub["lat"].mean(), "lon": sub["lon"].mean(),
            "n_trials": len(sub), "n_years": sub["Year"].nunique(),
            "n_plots": n_coords, "extent_m": extent,
            "run": run, "run_from": r0, "run_to": r1,
            "median_shift_m": float(np.median(shifts)) if shifts else np.nan,
            "seq": crop_seq(sub, years, ab),
            "crops": sorted(sub["crop"].unique()),
            "codes": ",".join(sub["TrialCode"]),
        })
    df = pd.DataFrame(rows)
    return df.sort_values(["run", "n_years", "n_trials"],
                          ascending=[False, False, False]).reset_index(drop=True)


def retention(t, key, years):
    """P(site used in y+1 | used in y) and P(used in y-1 | used in y)."""
    sets = {y: set(t.loc[t["Year"] == y, key]) for y in years}
    fwd, back = [], []
    for y in years[:-1]:
        fwd.append((y, len(sets[y]), len(sets[y] & sets[y + 1])))
    for y in years[1:]:
        back.append((y, len(sets[y]), len(sets[y] & sets[y - 1])))
    return fwd, back


def md_table(df, cols, headers):
    out = ["| " + " | ".join(headers) + " |", "|" + "---|" * len(headers)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(out)


def main():
    t = load()
    years = list(range(int(t["Year"].min()), int(t["Year"].max()) + 1))
    ab = abbrev_map(t["crop"].unique())
    xy = xy_metres(t["lat"].values, t["lon"].values)
    t["plot"] = t.groupby(["lat", "lon"]).ngroup() + 1
    t["paddock"] = cluster(xy, PADDOCK_M)
    t["farm"] = cluster(xy, FARM_M)

    lines = []
    P = lines.append
    P("# NVT site continuity (SENSITIVE: site names, coordinates, TrialCodes)\n")
    P(f"Source: `nvt_trials_labeled.csv` ({len(t)} usable trials, "
      f"{years[0]}-{years[-1]}). Generated by `src/nvt_site_continuity.py`.\n")
    P("Site granularities: **plot** = identical GPS; **paddock** = complete-linkage "
      f"cluster with every trial within {PADDOCK_M:.0f} m of every other; **farm** = "
      f"same at {FARM_M:.0f} m; **named** = NVT `SiteDescription`.\n")
    P("Crop codes: " + ", ".join(f"{v}={k}" for k, v in ab.items()) +
      ". `·` = site not used that year; `Wx2` = two wheat trials.\n")

    # ---- counts ---------------------------------------------------------
    P("## 1. Distinct sites vs site-years\n")
    P("| granularity | distinct sites | site-years | trials | trials per site-year |")
    P("|---|---|---|---|---|")
    agg = {}
    for key in ("plot", "paddock", "farm", "site"):
        n_sites = t[key].nunique()
        n_sy = t[[key, "Year"]].drop_duplicates().shape[0]
        agg[key] = (n_sites, n_sy)
        P(f"| {key} | {n_sites} | {n_sy} | {len(t)} | {len(t) / n_sy:.2f} |")
    P("")

    P("GPS granularity by year (how many trials share one recorded coordinate):\n")
    P("| year | trials | distinct GPS | trials per GPS | paddock clusters | named sites |")
    P("|---|---|---|---|---|---|")
    for y in years:
        s = t[t["Year"] == y]
        n_gps = s["plot"].nunique()
        P(f"| {y} | {len(s)} | {n_gps} | {len(s) / n_gps:.2f} | {s['paddock'].nunique()} | "
          f"{s['site'].nunique()} |")
    P("")

    tables = {}
    for key in ("plot", "paddock", "farm", "site"):
        tables[key] = summarise(t, key, years, ab, xy)

    # ---- run-length distribution ---------------------------------------
    P("## 2. Longest consecutive run per site\n")
    P("Number of sites whose longest run of consecutive years is N:\n")
    P("| run (years) | " + " | ".join(f"{k}" for k in tables) + " |")
    P("|---|" + "---|" * len(tables))
    for n in range(len(years), 0, -1):
        P(f"| {n} | " + " | ".join(str(int((tables[k]['run'] == n).sum()))
                                   for k in tables) + " |")
    P("")
    P("Number of sites used in N distinct years (not necessarily consecutive):\n")
    P("| years used | " + " | ".join(f"{k}" for k in tables) + " |")
    P("|---|" + "---|" * len(tables))
    for n in range(len(years), 0, -1):
        P(f"| {n} | " + " | ".join(str(int((tables[k]['n_years'] == n).sum()))
                                   for k in tables) + " |")
    P("")
    for key in ("paddock", "site"):
        d = tables[key]
        both = ((d["run_from"] == years[0]) & (d["run_to"] == years[-1])).sum()
        left = ((d["run_from"] == years[0]) & (d["run_to"] != years[-1])).sum()
        right = ((d["run_from"] != years[0]) & (d["run_to"] == years[-1])).sum()
        inner = len(d) - both - left - right
        P(f"Censoring ({key}): longest run touches both {years[0]} and {years[-1]}: "
          f"{both}; starts {years[0]} only: {left}; ends {years[-1]} only: {right}; "
          f"fully inside the window: {inner}.\n")

    # ---- year-on-year retention ----------------------------------------
    P("## 3. Year-on-year retention\n")
    P("P(site also used next year | used this year) and P(also used previous year | used this year).\n")
    for key in ("plot", "paddock", "site"):
        fwd, back = retention(t, key, years)
        P(f"**{key}**\n")
        P("| year | sites used | also used next year | % | also used previous year | % |")
        P("|---|---|---|---|---|---|")
        for (y, n, nf), (_, _, nb) in zip(fwd + [(years[-1], 0, 0)],
                                          [(years[0], 0, 0)] + back):
            n = len(set(t.loc[t["Year"] == y, key]))
            fs = f"{nf} | {100 * nf / n:.0f}%" if y != years[-1] else "– | –"
            bs = f"{nb} | {100 * nb / n:.0f}%" if y != years[0] else "– | –"
            P(f"| {y} | {n} | {fs} | {bs} |")
        tot_f = sum(nf for _, _, nf in fwd); tot_n_f = sum(n for _, n, _ in fwd)
        tot_b = sum(nb for _, _, nb in back); tot_n_b = sum(n for _, n, _ in back)
        P(f"| all | | {tot_f}/{tot_n_f} | {100 * tot_f / tot_n_f:.0f}% | "
          f"{tot_b}/{tot_n_b} | {100 * tot_b / tot_n_b:.0f}% |\n")

    # ---- how far trials move within a named site -------------------------
    P("## 4. How far a named site moves between consecutive years\n")
    d = tables["site"]
    s = d["median_shift_m"].dropna()
    P(f"Named sites with >= 2 consecutive years: {len(s)}. Median (over sites) of the "
      f"median year-to-year centroid shift: {s.median():.0f} m. Share of sites whose "
      f"median shift is <= 100 m: {100 * (s <= 100).mean():.0f}%, <= 1 km: "
      f"{100 * (s <= 1000).mean():.0f}%, <= 5 km: {100 * (s <= 5000).mean():.0f}%, "
      f"> 5 km: {100 * (s > 5000).mean():.0f}%.\n")
    pad_per_site = t.groupby("site")["paddock"].nunique()
    P(f"Paddock clusters per named site: median {pad_per_site.median():.0f}, "
      f"mean {pad_per_site.mean():.1f}, max {pad_per_site.max()} "
      f"({pad_per_site.idxmax()}). Named sites with a single paddock cluster across all "
      f"their years: {(pad_per_site == 1).sum()} / {len(pad_per_site)}.\n")
    farm_per_site = t.groupby("site")["farm"].nunique()
    P(f"Farm clusters ({FARM_M / 1000:.0f} km) per named site: median "
      f"{farm_per_site.median():.0f}, mean {farm_per_site.mean():.1f}; single-farm named "
      f"sites: {(farm_per_site == 1).sum()} / {len(farm_per_site)}.\n")

    # ---- crop sequence patterns ----------------------------------------
    P("## 5. Crop sequences at multi-year paddocks\n")
    d = tables["paddock"]
    multi = d[d["n_years"] >= 2]
    mono = multi["crops"].apply(len) == 1
    P(f"Paddock clusters used in >= 2 years: {len(multi)}; of these, the same single "
      f"crop every year: {mono.sum()} ({100 * mono.mean():.0f}%).\n")
    # consecutive-year crop transitions at paddock level
    trans = {}
    for pid, sub in t.groupby("paddock"):
        by = sub.groupby("Year")["crop"].agg(lambda s: tuple(sorted(set(s))))
        for a, b in zip(by.index, by.index[1:]):
            if b == a + 1:
                for ca in by[a]:
                    for cb in by[b]:
                        trans[(ca, cb)] = trans.get((ca, cb), 0) + 1
    tr = pd.Series(trans).sort_values(ascending=False)
    same = sum(v for (a, b), v in trans.items() if a == b)
    P(f"Consecutive-year crop transitions within a paddock cluster: {tr.sum()}; same "
      f"crop again next year: {same} ({100 * same / tr.sum():.0f}%). Top transitions:\n")
    P("| from | to | n |")
    P("|---|---|---|")
    for (a, b), v in tr.head(15).items():
        P(f"| {a} | {b} | {v} |")
    P("")

    # ---- full rankings --------------------------------------------------
    def ranking(key, title, limit=None):
        d = tables[key].copy()
        if limit:
            d = d.head(limit)
        d["rank"] = np.arange(1, len(d) + 1)
        d["run_s"] = d.apply(lambda r: f"{r.run} ({r.run_from}-{r.run_to})", axis=1)
        d["lat_s"] = d["lat"].map(lambda v: f"{v:.5f}")
        d["lon_s"] = d["lon"].map(lambda v: f"{v:.5f}")
        d["ext_s"] = d["extent_m"].map(lambda v: f"{v:.0f}")
        d["shift_s"] = d["median_shift_m"].map(lambda v: "–" if pd.isna(v) else f"{v:.0f}")
        for i, y in enumerate(years):
            d[str(y)] = d["seq"].map(lambda s, i=i: s[i])
        P(f"## {title}\n")
        cols = ["rank", key, "names", "state", "lat_s", "lon_s", "n_trials", "n_years",
                "n_plots", "ext_s", "shift_s", "run_s"] + [str(y) for y in years]
        heads = ["#", key, "SiteDescription", "state", "lat", "lon", "trials", "years",
                 "plots", "extent m", "yr shift m", "longest run"] + [str(y) for y in years]
        P(md_table(d, cols, heads))
        P("")

    ranking("paddock", f"6. All paddock clusters ({PADDOCK_M:.0f} m) ranked by longest run")
    ranking("site", "7. All named sites ranked by longest run")
    ranking("plot", "8. Exact-GPS plots used in >= 2 years, ranked by longest run",
            limit=int((tables["plot"]["n_years"] >= 2).sum()))

    P("## 9. TrialCodes for the top 10 paddock clusters\n")
    for _, r in tables["paddock"].head(10).iterrows():
        P(f"- paddock {r['paddock']} ({r['names']}): {r['codes']}")
    P("")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("\n".join(lines))
    print(f"wrote {OUT}")

    # ---- console: aggregate sections 1-5 only (no site-level records) -----
    stop = next(i for i, l in enumerate(lines) if l.startswith("## 6."))
    print("\n".join(lines[:stop]))


if __name__ == "__main__":
    main()
