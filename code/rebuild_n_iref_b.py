#!/usr/bin/env python3
"""rebuild_n_iref_b.py — Module N10b (2026-12-24), addendum to N10 (PREREG_N10b_addendum_2026-12-24.md, written before the run):
the change in the onset gap on the 2020-2022 cohorts alone and on cohorts formed by 2020, and the relative-scale (logit, Poisson)
changes on cohorts formed by 2019. Helpers copied verbatim from rebuild_n_relative.py (twoway_ols, design, glm_twoway) and
rebuild_n_reviewer.py (did, did_fe). Output: results_rebuild/N_iref_b{suffix}.json"""
import argparse, json, os, sys, time, warnings
import numpy as np, pandas as pd
import statsmodels.api as sm

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
A = ap.parse_args(); D = A.data; SFX = A.suffix
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy().reset_index(drop=True)
log(f"appointment-direction pairs formed by 2022: {len(eq):,}")
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["equal_window_3y"]

def twoway_ols(y, X, g1, g2):   # as rebuild_k_timing.py
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))

def design(df, x, fe):
    st = pd.concat([df.assign(y=df["pre_onset_3y"].astype(float), post=0), df.assign(y=df["out_onset_3y"].astype(float), post=1)], ignore_index=True)
    cols = {"const": np.ones(len(st)), "x": st[x].astype(float).values, "post": st["post"].astype(float).values, "x_post": (st[x] * st["post"]).astype(float).values}
    X = pd.DataFrame(cols)
    if fe:   # formation-year effects and formation-year x post effects (first cohort as the base, so the main post term and the constant stay)
        d1 = pd.get_dummies(st["by"].astype(int), prefix="by", drop_first=True).astype(float); d2 = d1.mul(st["post"].values, axis=0).add_prefix("post_")
        X = pd.concat([X, d1.reset_index(drop=True), d2.reset_index(drop=True)], axis=1)
    return st, X

def glm_twoway(y, X, g1, g2, family):
    mod = sm.GLM(y, X, family=family)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        base = mod.fit(maxiter=200)
        g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
        Vs = []
        for g in (pd.factorize(g1)[0], pd.factorize(g2)[0], g12):
            r = mod.fit(maxiter=200, start_params=base.params, cov_type="cluster", cov_kwds={"groups": g, "use_correction": False, "df_correction": False})
            Vs.append(np.asarray(r.cov_params()))
    V = Vs[0] + Vs[1] - Vs[2]
    return np.asarray(base.params), np.sqrt(np.maximum(np.diag(V), 0)), bool(base.converged)

def did(df, pre, post, exp="exposed"):                                                          # rebuild_k_timing.py:374-380
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    X = np.column_stack([np.ones(len(st)), st[exp], st["post"], st[exp] * st["post"]])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"pre_gap_pp": round(100 * b[1], 3), "post_change_clean_pp": round(100 * b[2], 3), "diff_in_gaps_pp": round(100 * b[3], 3),
            "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2), "ci95_pp": [round(100 * (b[3] - 1.96 * se[3]), 2), round(100 * (b[3] + 1.96 * se[3]), 2)],
            "method": "stacked pre/post (3y each) rows per directional pair; exposed x post; two-way clustered (src, dst)"}
def did_fe(df, pre, post, extra=(), exp="exposed", cell=None):                                   # rebuild_k_timing.py:385-395
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    grp = st[cell].astype(str) if cell else st["by"].astype(int)
    cohort = pd.get_dummies(grp, prefix="c", drop_first=True).astype(float)
    cols = [st[exp].values, st["post"].values, (st[exp] * st["post"]).values] + [st[e_].values for e_ in extra] + [(st[e_] * st["post"]).values for e_ in extra]
    X = np.column_stack([np.ones(len(st)), *cols, cohort.values, (cohort.values * st["post"].values[:, None])])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"pre_gap_pp": round(100 * b[1], 3), "se_pre_pp": round(100 * se[1], 3), "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2),
            "controls": [("cell FE + cell x post FE" if cell else "formation-year FE + formation-year x post FE")] + [f"{e_} (+ x post)" for e_ in extra]}


from scipy.stats import norm as _norm
Z = 1.645
def lim(d):
    d = dict(d); d["upper95_one_sided_pp"] = round(d["diff_in_gaps_pp"] + Z * d["se_pp"], 3); d["lower95_one_sided_pp"] = round(d["diff_in_gaps_pp"] - Z * d["se_pp"], 3); return d
KS = json.load(open(f"{A.out}/N_sorting{SFX}.json"))["N4_power_and_revelation_lag"]["windows"]
KR = json.load(open(f"{A.out}/N_relative{SFX}.json"))["cells"]
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "prereg": "reviews/ten_round/PREREG_N10b_addendum_2026-12-24.md (sha256 71bc410b…)"}
late = eq[eq.by >= 2020]; by20 = eq[eq.by <= 2020]; mat = eq[eq.by <= 2019]
# Deviation 1 (PREREG_N10b): N4 used a half-open post window [t, t + 1,095 days); rebuild it here and reproduce N4 with it
from collections import defaultdict
rest_ = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"]); rest_["cik"] = norm_cik(rest_["company_fkey"])
rest_ = rest_[rest_.file_date.notna() & (rest_.file_date <= pd.Timestamp("2025-12-31"))]
RB = defaultdict(list)
for c_, b_ in zip(rest_.cik, rest_.res_begin_date):
    if pd.notna(b_): RB[c_].append(b_)
yr_ = pd.Timedelta(days=365)
by20 = by20.copy(); by20["post_onset_3y_halfopen"] = [int(any(t <= b < t + 3 * yr_ for b in RB.get(d, ()))) for d, t in zip(by20.dst, by20.birth)]
OUT_n_boundary = int((by20["post_onset_3y_halfopen"] != by20["out_onset_3y"]).sum())
ctrl = [("full did any", did(eq, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["did_onset"]["diff_in_gaps_pp"], 0.0015),
        ("by2020 FE any, half-open window", did_fe(by20, "pre_onset_3y", "post_onset_3y_halfopen")["diff_in_gaps_pp"], KS["onset_3y_exposed"]["diff_in_gaps_pp"], 0.0015),
        ("by2020 FE any SE, half-open window", did_fe(by20, "pre_onset_3y", "post_onset_3y_halfopen")["se_pp"], KS["onset_3y_exposed"]["se_pp"], 0.0015),
        ("by2020 FE recent, half-open window", did_fe(by20, "pre_onset_3y", "post_onset_3y_halfopen", exp="exposed5y")["diff_in_gaps_pp"], KS["onset_3y_exposed5y"]["diff_in_gaps_pp"], 0.0015)]
st, X = design(eq, "exposed", True); j = list(X.columns).index("x_post"); bg, seg, _ = glm_twoway(st["y"].values, X.values, st["src"].values, st["dst"].values, sm.families.Poisson())
ctrl.append(("full Poisson FE any", round(float(bg[j]), 6), KR["any__fe"]["poisson_log_rr"]["change"], 0.0005))
OUT["known_answer_controls"] = [{"control": c, "recomputed": v, "published": p, "pass": bool(abs(v - p) <= tol)} for c, v, p, tol in ctrl]
for c in OUT["known_answer_controls"]: log(f"  {'PASS' if c['pass'] else 'FAIL'} {c['control']}: {c['recomputed']} vs {c['published']}")
if not all(c["pass"] for c in OUT["known_answer_controls"]): sys.exit("known-answer control failed")
def block(df):
    return {"n_pairs": int(len(df)), **{f"{lab}__{k}": lim(f(df)) for x, lab in (("exposed", "any"), ("exposed5y", "recent"))
            for k, f in (("unadjusted", lambda d, x=x: did(d, "pre_onset_3y", "out_onset_3y", x)), ("fe", lambda d, x=x: did_fe(d, "pre_onset_3y", "out_onset_3y", exp=x)))}}
OUT["late_cohorts_2020_2022"] = block(late)
OUT["formed_by_2020"] = block(by20); OUT["formed_by_2020"]["n_post_outcomes_differing_halfopen_vs_closed"] = OUT_n_boundary
OUT["formed_by_2019_relative"] = {}
for x, lab in (("exposed", "any"), ("exposed5y", "recent")):
    for fe in (False, True):
        st, X = design(mat, x, fe); j = list(X.columns).index("x_post"); cell = {}
        for fam_lab, fam in (("logit", sm.families.Binomial()), ("poisson_log_rr", sm.families.Poisson())):
            bg, seg, conv = glm_twoway(st["y"].values, X.values, st["src"].values, st["dst"].values, fam); ul = bg[j] + 1.645 * seg[j]
            cell[fam_lab] = {"change": round(float(bg[j]), 6), "se": round(float(seg[j]), 6), "z": round(float(bg[j] / seg[j]), 2), "upper_limit": round(float(ul), 6),
                             "relative_widening_not_excluded": round(float(np.exp(ul) - 1), 6), "converged": conv}
        OUT["formed_by_2019_relative"][f"{lab}__{'fe' if fe else 'nofe'}"] = cell
    pre_c, post_c = mat.loc[mat[x] == 0, "pre_onset_3y"].mean(), mat.loc[mat[x] == 0, "out_onset_3y"].mean(); pre_e, post_e = mat.loc[mat[x] == 1, "pre_onset_3y"].mean(), mat.loc[mat[x] == 1, "out_onset_3y"].mean()
    gpre = 100 * (pre_e - pre_c); OUT["formed_by_2019_relative"][f"{lab}__rates"] = {"clean_rate_pre": round(float(pre_c), 6), "clean_rate_post": round(float(post_c), 6),
        "gap_pp_pre": round(float(gpre), 3), "gap_pp_post": round(float(100 * (post_e - post_c)), 3), "pp_change_implied_by_proportional_risk": round(float(gpre * (post_c / pre_c - 1)), 3)}
# share of the full-versus-mature difference not covered by the mechanical truncation component (0.05 to 0.18 pp, Section 4.2)
OUT["decomposition_note"] = {"full_any_unadjusted": KJ["did_onset"]["diff_in_gaps_pp"], "mature_any_unadjusted": did(mat, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"],
                             "difference": round(did(mat, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"] - KJ["did_onset"]["diff_in_gaps_pp"], 3), "truncation_component_range_pp": "computed from the result files in N_claims (derived: mechanical_narrowing_if_post_gap_persists_pp_range); a typed range was removed 2026-12-26"}
L = OUT["late_cohorts_2020_2022"]; R = OUT["formed_by_2019_relative"]
chk = {"a_late_delta_in_[-4,1]": all(-4 <= L[k]["diff_in_gaps_pp"] <= 1 for k in L if "__" in k),
       "a_late_se_in_[1.2,2.5]": all(1.2 <= L[k]["se_pp"] <= 2.5 for k in L if "__" in k),
       "a_late_delta_negative": all(L[k]["diff_in_gaps_pp"] < 0 for k in L if "__" in k),
       "BUG_late_abs_delta_le_6": all(abs(L[k]["diff_in_gaps_pp"]) <= 6 for k in L if "__" in k),
       "b_by2020_unadjusted_any_in_[0,1.5]": 0 <= OUT["formed_by_2020"]["any__unadjusted"]["diff_in_gaps_pp"] <= 1.5,
       "c_mature_poisson_fe_any_in_[0.02,0.15]": 0.02 <= R["any__fe"]["poisson_log_rr"]["change"] <= 0.15,
       "c_mature_poisson_fe_any_se_in_[0.04,0.08]": 0.04 <= R["any__fe"]["poisson_log_rr"]["se"] <= 0.08,
       "c_mature_implied_any_in_[-0.9,-0.3]": -0.9 <= R["any__rates"]["pp_change_implied_by_proportional_risk"] <= -0.3,
       "BUG_logit_poisson_within_0.1": all(abs(v["logit"]["change"] - v["poisson_log_rr"]["change"]) <= 0.1 for k, v in R.items() if "rates" not in k)}
OUT["preregistration_check"] = {"passed": int(sum(bool(v) for v in chk.values())), "total": len(chk), "items": {k: bool(v) for k, v in chk.items()}}
json.dump(OUT, open(f"{A.out}/N_iref_b{SFX}.json", "w"), indent=1)
log(f"wrote N_iref_b{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
