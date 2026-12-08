"""Shared paths and study settings."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
OUT_TABLEAU = ROOT / "outputs" / "tableau"
OUT_FIG = ROOT / "outputs" / "figures"
OUT_TAB = ROOT / "outputs" / "tables"

# Study window: two pre-mandate years, then the mandate (memo dated 2025-01-20) onward.
START = (2023, 1)
END = (2026, 10)          # latest month published on data.opm.gov as of 2026-12-08
MANDATE_MONTH = "2025-01"

# Sub-agencies smaller than this (average pre-period headcount) are dropped: rates too noisy.
MIN_HEADCOUNT = 500

OPM_API = "https://data.opm.gov/api/v1/files"
HTTP_HEADERS = {"User-Agent": "federal-rto-retention-study (public research)"}

for p in (RAW, INTERIM, PROCESSED, OUT_TABLEAU, OUT_FIG, OUT_TAB):
    p.mkdir(parents=True, exist_ok=True)


def months(start=START, end=END):
    y, m = start
    while (y, m) <= end:
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def weighted_median(values, weights):
    """Value at which cumulative weight first reaches half the total."""
    import pandas as pd
    d = pd.DataFrame({"v": values, "w": weights}).dropna().sort_values("v")
    return d.v[d.w.cumsum() >= d.w.sum() / 2].iloc[0]
