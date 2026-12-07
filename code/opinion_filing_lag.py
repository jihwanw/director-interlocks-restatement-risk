#!/usr/bin/env python3
"""
opinion_filing_lag.py — the lag from a fiscal year end to the filing of its SOX 404 internal-control opinion, from the Audit Analytics feed used by
rebuild_m_icfr.py (2026-12-05). The Results section said "an opinion is filed about ten weeks after the fiscal year end" without a source; this step
computes the distribution (days and weeks; all opinions with Y/N effectiveness and both dates, 2004-2025) and writes results_rebuild/M_opinion_lag{suffix}.json.
Run from the repository root:  python code/opinion_filing_lag.py --suffix _art
"""
import argparse, json, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
ic = pd.read_csv("data/sox404_icfr_wrds_2026-10-13.csv.gz", usecols=["fye_ic_op", "file_date", "ic_is_effective"], parse_dates=["fye_ic_op", "file_date"], low_memory=False)
ic = ic[ic.ic_is_effective.isin(["Y", "N"]) & ic.file_date.notna() & ic.fye_ic_op.notna() & (ic.file_date <= pd.Timestamp("2025-12-31"))]
lag = (ic.file_date - ic.fye_ic_op).dt.days; lag = lag[(lag >= 0) & (lag <= 730)]
q = lag.quantile([0.1, 0.25, 0.5, 0.75, 0.9])
out = {"n_opinions": int(len(lag)), "lag_days": {"p10": float(q[0.1]), "p25": float(q[0.25]), "median": float(q[0.5]), "p75": float(q[0.75]), "p90": float(q[0.9]), "mean": round(float(lag.mean()), 1)},
       "lag_weeks": {"median": round(float(q[0.5] / 7), 1), "p25": round(float(q[0.25] / 7), 1), "p75": round(float(q[0.75] / 7), 1)},
       "share_within_60_days": round(float((lag <= 60).mean()), 3), "share_within_90_days": round(float((lag <= 90).mean()), 3),
       "definition": "file_date minus fye_ic_op, opinions with ic_is_effective in {Y,N} and both dates, filed by 2025-12-31, lags of 0-730 days"}
json.dump(out, open(f"{A.out}/M_opinion_lag{A.suffix}.json", "w"), indent=1); print(out)
