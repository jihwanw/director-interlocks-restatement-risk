"""Module Q9 helper (2026-12-31): firm-years covered by the Audit Analytics director feed.
Rule copied from rebuild_q8_feed_coverage.py (S1): a registrant is covered from the calendar year of its first event of any kind
in data/directors_officers_full.csv onward. Pre-specified in prereg/PREREG_Q9_feed_coverage_all_panel_2026-12-31.md."""
import numpy as np, pandas as pd
def _norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
def first_event_year(directors_file="data/directors_officers_full.csv"):
    d = pd.read_csv(directors_file, usecols=["company_fkey", "eff_date"], dtype={"company_fkey": str})
    d["cik"] = _norm_cik(d["company_fkey"]).values; d["eff_date"] = pd.to_datetime(d["eff_date"], errors="coerce"); d = d.dropna(subset=["eff_date"])
    return d.groupby("cik")["eff_date"].min().dt.year
def feed_covered(panel, cik_col="cik", year_col="year", directors_file="data/directors_officers_full.csv"):
    """Return the rows of `panel` in feed-covered firm-years; the input frame is not modified."""
    fy = _norm_cik(panel[cik_col]).map(first_event_year(directors_file)).values
    fy = pd.to_numeric(pd.Series(fy), errors="coerce").values
    keep = ~np.isnan(fy) & (panel[year_col].values >= np.where(np.isnan(fy), np.inf, fy))   # registrants without a feed event are never covered
    return panel.loc[keep].copy()
