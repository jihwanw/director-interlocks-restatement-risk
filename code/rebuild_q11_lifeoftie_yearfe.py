"""Module Q11 (2027-01-03): life-of-tie reference gaps with formation-year effects.
Pre-specified in prereg/PREREG_Q11_lifeoftie_yearfe_2027-01-03.md (sha256 recorded in the output) before the first run.
Estimators copied from rebuild_k_timing.py (twoway_ols lines 349-356, gap lines 371-376, gap_yearfe lines 470-473). Run from the repository root:
    python code/rebuild_q11_lifeoftie_yearfe.py --suffix _art
"""
import argparse, hashlib, json, re
from pathlib import Path
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
MEMO = "prereg/PREREG_Q11_lifeoftie_yearfe_2027-01-03.md"
_s = open(Path(__file__).resolve().parent.parent / MEMO, "rb").read(); _m = re.search(rb"\n## (Deviation|Outcome)", _s); MEMO_SHA = hashlib.sha256(_s[:_m.start() if _m else len(_s)]).hexdigest()
H = pd.Timestamp("2025-12-31"); W = pd.Timedelta(days=1095); D1 = pd.Timedelta(days=1)
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
def twoway_ols(y, X, g1, g2):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))
def gap(df, out, exp):
    X = np.column_stack([np.ones(len(df)), df[exp].values]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"exposed_rate": round(float(df.loc[df[exp] == 1, out].mean()), 4), "clean_rate": round(float(df.loc[df[exp] == 0, out].mean()), 4),
            "diff_pp": round(100 * b[1], 4), "se_pp": round(100 * se[1], 4), "t": round(float(b[1] / se[1]), 2), "n_rows": int(len(df))}
def gap_yearfe(df, out, exp):
    yd_ = pd.get_dummies(df["by"].astype(int), drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(df)), df[exp].values, yd_]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"diff_pp": round(100 * b[1], 4), "se_pp": round(100 * se[1], 4), "t": round(float(b[1] / se[1]), 2)}

P = pd.read_csv(f"data/pair_base_k{A.suffix}.csv", dtype={"src": str, "dst": str})
base = P[P.src_is_origin.astype(str) == "True"].copy()
K1 = json.load(open(f"{A.out}/K_rebuild{A.suffix}.json"))["K1_pairs"]
KA = {}
for ex, key in (("exposed", "outcome_onset_in_window"), ("exposed5y", "outcome_onset_in_window_exposed5y")):
    g = gap(base, "out_onset", ex); st = K1[key]
    KA[f"K1_{ex}"] = {"found": [g["diff_pp"], g["se_pp"]], "stored": [st["diff_pp"], st["se_pp"]], "pass": bool(abs(g["diff_pp"] - st["diff_pp"]) < 0.001 and abs(g["se_pp"] - st["se_pp"]) < 0.001)}
E = {}
for lab, df in (("all_pairs", base), ("formed_by_2019", base[base.by <= 2019])):
    for ex in ("exposed", "exposed5y"):
        E[f"{lab}:{ex}"] = {"unadjusted": gap(df, "out_onset", ex), "formation_year_fe": gap_yearfe(df, "out_onset", ex)}
chk = {}
a, r = E["all_pairs:exposed"]["formation_year_fe"], E["all_pairs:exposed5y"]["formation_year_fe"]
chk["any_fe_in_[0.5,2.5]"] = bool(0.5 <= a["diff_pp"] <= 2.5); chk["any_fe_se_in_[0.5,1.0]"] = bool(0.5 <= a["se_pp"] <= 1.0)
chk["recent_fe_in_[1.5,5.5]"] = bool(1.5 <= r["diff_pp"] <= 5.5); chk["recent_fe_se_in_[0.6,1.2]"] = bool(0.6 <= r["se_pp"] <= 1.2)
bug = [k for k, v in E.items() for s in v if abs(v[s]["diff_pp"]) > 8 or not 0.3 <= v[s]["se_pp"] <= 2.0]
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "prereg": f"{MEMO} (sha256 {MEMO_SHA[:8]}…)", "n_pairs": int(len(base)), "known_answers": KA, "estimates": E,
       "preregistration_check": {"items": chk, "passed": int(sum(chk.values())), "total": len(chk)}, "bug_boundary_flags": bug,
       "reading_rule_outcome": 1 if r["diff_pp"] > max(2.18, 2.55) else 2}
json.dump(OUT, open(f"{A.out}/Q11_lifeoftie_yearfe{A.suffix}.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("known_answers", "preregistration_check", "bug_boundary_flags", "reading_rule_outcome")}, indent=1))
print(json.dumps({k: (v["unadjusted"]["diff_pp"], v["unadjusted"]["se_pp"], v["formation_year_fe"]["diff_pp"], v["formation_year_fe"]["se_pp"]) for k, v in E.items()}, indent=1))
