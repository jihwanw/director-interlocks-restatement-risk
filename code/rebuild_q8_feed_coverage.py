"""Module Q8 (2026-12-31): within-firm estimates on firm-years covered by the Audit Analytics director feed.
Pre-specified in prereg/PREREG_Q8_feed_coverage_2026-12-31.md (sha256 recorded in the output) before the first run.
Estimator and specifications copied from rebuild_k_timing.py (lines 916-918, 935-938). Run from the repository root:
    python code/rebuild_q8_feed_coverage.py --suffix _art
"""
import argparse, hashlib, json, re
from pathlib import Path
import numpy as np, pandas as pd
from linearmodels.panel import PanelOLS
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
MEMO = "prereg/PREREG_Q8_feed_coverage_2026-12-31.md"
_s = open(Path(__file__).resolve().parent.parent / MEMO, "rb").read(); _m = re.search(rb"\n## (Deviation|Outcome)", _s); MEMO_SHA = hashlib.sha256(_s[:_m.start() if _m else len(_s)]).hexdigest()
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

p = pd.read_csv(f"data/integrated_panel_k{A.suffix}.csv", dtype={"gvkey": str, "cik": str}); p["cik"] = norm_cik(p["cik"]).values
d = pd.read_csv("data/directors_officers_full.csv", usecols=["company_fkey", "eff_date"], dtype={"company_fkey": str})
d["cik"] = norm_cik(d["company_fkey"]).values; d["eff_date"] = pd.to_datetime(d["eff_date"], errors="coerce"); d = d.dropna(subset=["eff_date"])
first_year = d.groupby("cik")["eff_date"].min().dt.year
p["first_year"] = p["cik"].map(first_year)
ctrl = ["degree_lag", "betweenness_lag", "size", "leverage", "roa"]
SPECS = {"row13_flow": ("restate_onset", "nexp5_lag1", ["nnew_lag1"] + ctrl + ["had_prior_restate"], "lag1_onset_exposed5y_plus_prior"),
         "row14_stock": ("restate_onset", "nexp5_boy", ["nalive_boy"] + ctrl + ["had_prior_restate"], "boy_stock_onset_exposed5y_plus_prior"),
         "row16_inbound": ("restate_onset", "nexp5_in_lag1", ["nnew_in_lag1", "nnew_out_lag1", "nexp5_out_lag1"] + ctrl + ["had_prior_restate"], "lag1_onset_inbound_recent5y_plus_prior")}
def est(df):
    pp = df.set_index(["gvkey", "year"]); out = {}
    for k, (dep, x, cs, _) in SPECS.items():
        r = PanelOLS(pp[dep], pp[[x] + cs], entity_effects=True, time_effects=True, drop_absorbed=True).fit(cov_type="clustered", cluster_entity=True)
        out[k] = {"coef": float(r.params[x]), "se": float(r.std_errors[x]), "t": round(float(r.tstats[x]), 2), "coef_pp": round(100 * float(r.params[x]), 3), "se_pp": round(100 * float(r.std_errors[x]), 3), "n": int(r.nobs)}
    return out
K = json.load(open(f"{A.out}/K_rebuild{A.suffix}.json"))["K2_panel"]["models"]
full = est(p)
KA = {"K1_full_reproduces_stored": {k: {"found": full[k]["coef"], "stored": K[v[3]]["exposure_coef"]["coef"], "pass": bool(abs(full[k]["coef"] - K[v[3]]["exposure_coef"]["coef"]) < 1e-6 and abs(full[k]["se"] - K[v[3]]["exposure_coef"]["se"]) < 1e-6)} for k, v in SPECS.items()}}
s1 = p[p["first_year"].notna() & (p["year"] >= p["first_year"])].copy(); s2 = p[p["first_year"].notna() & (p["year"] > p["first_year"])].copy()
drop = p.loc[~p.index.isin(s1.index)]
KA["K2_dropped_rows_are_outside_coverage"] = {"n_dropped": int(len(drop)), "pass": bool(len(s1) < len(p) and (drop["first_year"].isna() | (drop["year"] < drop["first_year"])).all())}
R = {"S1_from_first_event_year": est(s1), "S2_after_first_event_year": est(s2)}
cov = {"firm_years_full": int(len(p)), "firm_years_no_feed_event": int(p["first_year"].isna().sum()), "firm_years_before_first_event_year": int((p["first_year"].notna() & (p["year"] < p["first_year"])).sum()),
       "firm_years_S1": int(len(s1)), "firm_years_S2": int(len(s2)), "onset_rate_full": round(float(p.restate_onset.mean()), 4), "onset_rate_S1": round(float(s1.restate_onset.mean()), 4)}
rng = {"row13_flow": ((0.20, 0.80), (0.24, 0.35)), "row14_stock": ((0.15, 0.70), (0.15, 0.25)), "row16_inbound": ((0.20, 0.90), (0.33, 0.50))}
checks = {}
for s in ("S1_from_first_event_year", "S2_after_first_event_year"):
    for k, ((lo, hi), (slo, shi)) in rng.items():
        c, se_ = R[s][k]["coef_pp"], R[s][k]["se_pp"]
        checks[f"{s}:{k}_coef_in_[{lo},{hi}]"] = bool(lo <= c <= hi); checks[f"{s}:{k}_se_in_[{slo},{shi}]"] = bool(slo <= se_ <= shi)
        checks[f"{s}:{k}_bug_boundary_ok"] = bool(abs(c) <= 3 and 0.05 <= se_ <= 1.0)
rule1 = all(abs(R["S1_from_first_event_year"][k]["coef_pp"] - full[k]["coef_pp"]) <= 0.15 and np.sign(R["S1_from_first_event_year"][k]["coef_pp"]) == np.sign(full[k]["coef_pp"]) for k in SPECS)
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": A.suffix, "prereg": f"{MEMO} (sha256 {MEMO_SHA[:8]}…)", "coverage": cov, "full_panel": full,
       **R, "known_answers": KA, "preregistration_check": {"items": checks, "passed": int(sum(checks.values())), "total": len(checks)}, "reading_rule_outcome": 1 if rule1 else 2}
json.dump(OUT, open(f"{A.out}/Q8_feed_coverage{A.suffix}.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("coverage", "known_answers", "preregistration_check", "reading_rule_outcome")}, indent=1))
print(json.dumps({s: {k: (v["coef_pp"], v["se_pp"], v["n"]) for k, v in R[s].items()} for s in R}, indent=1))
