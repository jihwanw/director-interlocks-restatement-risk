"""Module Q10 (2027-01-03): pre-appointment onset gap on onsets already filed at the appointment, and on the rest.
Pre-specified in prereg/PREREG_Q10_prefiled_onsets_2027-01-03.md (sha256 recorded in the output) before the first run.
Estimators copied from rebuild_k_timing.py (twoway_ols lines 349-356, gap lines 371-376, gap_yearfe lines 470-473). Run from the repository root:
    python code/rebuild_q10_prefiled_onsets.py --suffix _art
"""
import argparse, hashlib, json, re
from pathlib import Path
import numpy as np, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
MEMO = "prereg/PREREG_Q10_prefiled_onsets_2027-01-03.md"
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

P = pd.read_csv(f"data/pair_base_k{A.suffix}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}); P["src"] = norm_cik(P["src"]).values; P["dst"] = norm_cik(P["dst"]).values; P["row"] = np.arange(len(P))
R = pd.read_csv("data/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"], usecols=["company_fkey", "file_date", "res_begin_date"])
R["dst"] = norm_cik(R["company_fkey"]).values; R = R[R.file_date.notna() & (R.file_date <= H) & R.res_begin_date.notna()]
m = P[["row", "dst", "birth"]].merge(R[["dst", "file_date", "res_begin_date"]], on="dst", how="inner")
m = m[(m.res_begin_date >= m.birth - W) & (m.res_begin_date <= m.birth - D1)]
P["pre_onset_rebuilt"] = P.row.isin(m.row).astype(int)
P["pre_onset_filed_before"] = P.row.isin(m.loc[m.file_date < m.birth, "row"]).astype(int)
P["pre_onset_filed_after"] = P.row.isin(m.loc[m.file_date >= m.birth, "row"]).astype(int)
KA = {"K1_rebuilt_equals_stored": {"mismatches": int((P.pre_onset_rebuilt != P.pre_onset_3y.astype(int)).sum())},
      "K1_union_equals_rebuilt": {"mismatches": int(((P.pre_onset_filed_before | P.pre_onset_filed_after) != P.pre_onset_rebuilt).sum())}}
KA["K1_rebuilt_equals_stored"]["pass"] = KA["K1_rebuilt_equals_stored"]["mismatches"] == 0; KA["K1_union_equals_rebuilt"]["pass"] = KA["K1_union_equals_rebuilt"]["mismatches"] == 0
eq = P[(P.src_is_origin.astype(str) == "True") & (P.by <= 2022)].copy()
ST = json.load(open(f"{A.out}/K_rebuild{A.suffix}.json"))["K1_pairs"]["equal_window_3y"]["pre_onset"]
g0 = gap(eq, "pre_onset_rebuilt", "exposed")
KA["K2_full_gap_reproduced"] = {"found": [g0["diff_pp"], g0["se_pp"]], "stored": [ST["diff_pp"], ST["se_pp"]], "pass": bool(abs(g0["diff_pp"] - ST["diff_pp"]) < 0.001 and abs(g0["se_pp"] - ST["se_pp"]) < 0.001)}
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "prereg": f"{MEMO} (sha256 {MEMO_SHA[:8]}…)", "n_pairs": int(len(eq)),
       "share_pre_onset_pairs_with_a_filed_before_onset": round(float(eq.pre_onset_filed_before.sum() / max(eq.pre_onset_rebuilt.sum(), 1)), 4), "known_answers": KA, "estimates": {}}
for ex in ("exposed", "exposed5y"):
    for o in ("pre_onset_filed_before", "pre_onset_filed_after"):
        OUT["estimates"][f"{ex}:{o}"] = {"unadjusted": gap(eq, o, ex), "formation_year_fe": gap_yearfe(eq, o, ex)}
E = OUT["estimates"]; chk = {}
def rng(k, lo, hi, slo, shi):
    u = E[k]["unadjusted"]; chk[f"{k}_in_[{lo},{hi}]"] = bool(lo <= u["diff_pp"] <= hi); chk[f"{k}_se_in_[{slo},{shi}]"] = bool(slo <= u["se_pp"] <= shi)
rng("exposed:pre_onset_filed_before", 0.5, 2.0, 0.4, 0.8); rng("exposed:pre_onset_filed_after", -0.5, 1.5, 0.3, 0.7)
chk["exposed5y:pre_onset_filed_before_in_[0.2,2.0]"] = bool(0.2 <= E["exposed5y:pre_onset_filed_before"]["unadjusted"]["diff_pp"] <= 2.0)
ssum = E["exposed:pre_onset_filed_before"]["unadjusted"]["diff_pp"] + E["exposed:pre_onset_filed_after"]["unadjusted"]["diff_pp"]
chk["sum_within_0.5_of_1.787"] = bool(abs(ssum - 1.787) <= 0.5)
bug = [k for k, v in E.items() for s in ("unadjusted", "formation_year_fe") if abs(v[s]["diff_pp"]) > 4 or not 0.2 <= v[s]["se_pp"] <= 1.2]
fb = E["exposed:pre_onset_filed_before"]["unadjusted"]
OUT.update({"sum_of_two_gaps_pp": round(ssum, 4), "preregistration_check": {"items": chk, "passed": int(sum(chk.values())), "total": len(chk)}, "bug_boundary_flags": bug,
            "reading_rule_outcome": 1 if (fb["diff_pp"] > 0 and abs(fb["t"]) >= 1.96) else 2})
json.dump(OUT, open(f"{A.out}/Q10_prefiled_onsets{A.suffix}.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("known_answers", "share_pre_onset_pairs_with_a_filed_before_onset", "sum_of_two_gaps_pp", "preregistration_check", "bug_boundary_flags", "reading_rule_outcome")}, indent=1))
print(json.dumps({k: (v["unadjusted"]["diff_pp"], v["unadjusted"]["se_pp"], v["formation_year_fe"]["diff_pp"], v["formation_year_fe"]["se_pp"]) for k, v in E.items()}, indent=1))
