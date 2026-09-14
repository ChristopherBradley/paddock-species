"""Parse the per-SA2 tables of an ABS_COMPARISON_NATIONAL_<year>_9km.md report.

Both tables are aggregates of the released map against public ABS statistics, so they hold no
GRDC site-level records.
"""
import re
import pandas as pd

from _style import REPORTS

NUM = r"([-+]?[\d,]*\.?\d+)"


def _num(s):
    return float(s.replace(",", ""))


def read_abs_report(year):
    text = open(f"{REPORTS}/ABS_COMPARISON_NATIONAL_{year}_9km.md").read()
    # | SA2 | state | year | cover | mapped crop ha | ABS crop ha | sample | canola map | canola ABS | error |
    share_re = re.compile(
        rf"^\| ([^|]+?) \| ([^|]+?) \| {year} \| (\d+) % \| {NUM} \| {NUM} \| {NUM} % \| {NUM} % \| {NUM} % \| {NUM} \|$",
        re.M)
    share = pd.DataFrame(
        [(m[1], m[2], int(m[3]), _num(m[4]), _num(m[5]), _num(m[7]), _num(m[8])) for m in share_re.finditer(text)],
        columns=["sa2", "state", "cover", "mapped_ha", "abs_ha", "canola_map", "canola_abs"])
    # | SA2 | year | cover | covered ha | mapped crop ha | crop share of covered land | ABS crop share of SA2 | ratio |
    area_re = re.compile(
        rf"^\| ([^|]+?) \| {year} \| (\d+) % \| {NUM} \| {NUM} \| {NUM} % \| {NUM} % \| {NUM} \|$", re.M)
    area = pd.DataFrame(
        [(m[1], int(m[2]), _num(m[5]), _num(m[6]), _num(m[7])) for m in area_re.finditer(text)],
        columns=["sa2", "cover", "crop_share_map", "crop_share_abs", "ratio"])
    return share, area
