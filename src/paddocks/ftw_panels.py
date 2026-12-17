#!/usr/bin/env python3
"""
Shared renderer: FTW against SAM at one location, one row per year.

Split out of ftw_examples.py once the comparison had to be year-separated. Both the NVT-site
version (ftw_examples.py, SENSITIVE) and the ordinary-paddock version (ftw_public_examples.py,
committable) draw the identical grid through this, so the two sets stay comparable by
construction rather than by two copies of the same plotting code agreeing by luck.

Grid: rows = years, columns = [FTW, SAM]. Every panel gets the SAME retention filter
(5-300 ha, compactness <= 8 by default), recomputed from geometry for both sources -- see
`tag_filter`. Imagery is that year's clearest spring scene, so each row is internally
consistent: a 2025 boundary layer is never shown over 2024 imagery.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

FTW_COLOR = "magenta"
SAM_COLOR = "cyan"


def draw_source(ax, g, col, rgb, ext, x, y, half_m, filter_mode, title,
                point=False, highlight_col="contains_trial"):
    """One panel: imagery, polygons, optional trial point and its containing polygon."""
    if rgb is not None:
        ax.imshow(rgb, extent=ext, interpolation="nearest")
    npass = int(g.passes_filter.sum()) if len(g) else 0
    if len(g):
        keep = g if filter_mode == "off" else g[g.passes_filter]
        if filter_mode == "dim":
            fail = g[~g.passes_filter]
            if len(fail):
                fail.boundary.plot(ax=ax, color=col, linewidth=0.6, alpha=0.30)
        if len(keep):
            keep.boundary.plot(ax=ax, color=col, linewidth=1.3)
        if highlight_col in g.columns:
            gc = g[g[highlight_col]]
            if len(gc) and (filter_mode != "drop" or bool(gc.passes_filter.iloc[0])):
                gc.boundary.plot(ax=ax, color=col, linewidth=3)
    if point:
        ax.plot(x, y, "o", mfc="yellow", mec="black", ms=9)
    ax.set_xlim(x - half_m, x + half_m)
    ax.set_ylim(y - half_m, y + half_m)
    ax.set_title(title(len(g), npass), fontsize=10.5)
    ax.set_xticks([])
    ax.set_yticks([])
    return npass


def filter_caption(min_ha, max_ha, max_compact, filter_mode):
    if filter_mode == "off":
        return "no size filter"
    return (f"filter {min_ha:g}–{max_ha:g} ha, compactness ≤ {max_compact:g}"
            f" ({filter_mode})")


def year_grid(rows, suptitle, out_png, half_m, filter_mode, point=False, dpi=140):
    """rows: list of dicts with year, x, y, rgb, ext, date, ftw, sam, ftw_note, sam_note."""
    n = len(rows)
    fig, axes = plt.subplots(n, 2, figsize=(13, 6.4 * n), squeeze=False)
    for i, r in enumerate(rows):
        datestr = "no clear scene" if r["date"] is None else f"S2 {r['date']}"
        for j, (g, col, name, note) in enumerate(
                [(r["ftw"], FTW_COLOR, "Fields of the World", r["ftw_note"]),
                 (r["sam"], SAM_COLOR, "SAM (this study)", r["sam_note"])]):
            def title(ntot, npass, name=name, note=note, year=r["year"], datestr=datestr):
                count = (f"{ntot} polygons" if filter_mode == "off"
                         else f"{npass} of {ntot} polygons pass")
                return f"{name} {year}: {count}{note}\n{datestr}"
            draw_source(axes[i][j], g, col, r["rgb"], r["ext"], r["x"], r["y"],
                        half_m, filter_mode, title, point=point)
    fig.suptitle(suptitle, fontsize=13, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 1 - 0.035 / n])
    fig.savefig(out_png, dpi=dpi)
    plt.close(fig)


def ftw_for_year(ftw_all, year):
    """One annual vintage of FTW. The file holds a complete layer per year (2024 and 2025 for
    Australia), so drawing it unfiltered stacks both on top of each other."""
    if year and "time" in ftw_all.columns:
        return ftw_all[pd.to_datetime(ftw_all["time"], errors="coerce").dt.year == year]
    return ftw_all
