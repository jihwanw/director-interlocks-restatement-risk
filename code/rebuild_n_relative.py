#!/usr/bin/env python3
"""
rebuild_n_relative.py — Module N9 (2026-12-07; round-6 venue request NE1): the pre/post comparison of equation (4) on a relative scale.

The headline change in the exposed-clean onset gap is in percentage points, over two windows in which the clean group's onset rate falls
(25.2 -> 17.0 percent for any exposure). An unchanged pp gap is therefore a relative widening. This module re-estimates the stacked
pre/post model (rows = appointment-direction pairs x {pre, post}; y = three-year window onset; regressors exposure, post, exposure x post,
with and without formation-year x post fixed effects) as (a) the linear probability model of module K (known-answer control: must reproduce
K_rebuild did_onset / did_onset_cohortFE / did_onset_cohortFE_recent to 0.001 pp), (b) a logit (coefficient on exposure x post = change in
the log odds ratio) and (c) a Poisson GLM with robust SE (coefficient = change in the log relative risk; the usual substitute for a
log-binomial model). Standard errors are two-way clustered by origin and destination by inclusion-exclusion (V_src + V_dst - V_src#dst),
each one-way covariance from statsmodels' cluster-robust estimator without small-sample corrections so that the three combine.
Also reported: the relative gap (exposed minus clean, over clean) in each window and the pp change that proportional risk would imply
(pre-gap x (clean_post / clean_pre - 1)). Pre-registration: 30_R0_SN_2026-12/reviews/sn_focus/PREREG_N9_relative_scale_2026-12-07.md.
Output: results_rebuild/N_relative{suffix}.json. Run from the repository root: python code/rebuild_n_relative.py --suffix _art
"""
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

OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "n_pairs": int(len(eq)),
       "definitions": {"rows": "appointment-direction pairs formed 2004-2022 x {pre, post} three-year windows", "outcome": "a misstated period begins in the window",
                       "coefficient": "exposure x post: change in the exposed-clean difference (LPM, pp), in the log odds ratio (logit) or in the log relative risk (Poisson with robust SE)",
                       "se": "two-way clustered by origin and destination (inclusion-exclusion of one-way cluster-robust covariances without small-sample corrections)",
                       "upper_limit": "one-sided 95 percent upper limit, coefficient + 1.645 SE; relative_widening_not_excluded = exp(upper limit) - 1"},
       "known_answer_controls": [], "cells": {}, "relative_gaps": {}}
ctrl_targets = {("exposed", False): KJ["did_onset"], ("exposed", True): KJ["did_onset_cohortFE"], ("exposed5y", True): KJ["did_onset_cohortFE_recent"]}
for x, lab in (("exposed", "any"), ("exposed5y", "recent")):
    for fe in (False, True):
        st, X = design(eq, x, fe); j = list(X.columns).index("x_post")
        b, se = twoway_ols(st["y"].values, X.values, st["src"].values, st["dst"].values)
        lpm = {"change_pp": round(100 * b[j], 3), "se_pp": round(100 * se[j], 3), "pre_gap_pp": round(100 * b[1], 3)}
        if (x, fe) in ctrl_targets:
            tgt = ctrl_targets[(x, fe)]; ok = abs(lpm["change_pp"] - tgt["diff_in_gaps_pp"]) < 0.0015 and abs(lpm["se_pp"] - tgt["se_pp"]) < 0.0015
            OUT["known_answer_controls"].append({"cell": f"{lab}__{'fe' if fe else 'nofe'}", "recomputed": [lpm["change_pp"], lpm["se_pp"]], "published": [tgt["diff_in_gaps_pp"], tgt["se_pp"]], "pass": bool(ok)})
            log(f"  {'PASS' if ok else 'FAIL'} LPM control {lab} {'FE' if fe else 'no FE'}: {lpm['change_pp']:+.3f} ({lpm['se_pp']:.3f}) vs {tgt['diff_in_gaps_pp']:+.3f} ({tgt['se_pp']:.3f})")
            if not ok: sys.exit("known-answer control failed")
        cell = {"lpm": lpm}
        for fam_lab, fam in (("logit", sm.families.Binomial()), ("poisson_log_rr", sm.families.Poisson())):
            bg, seg, conv = glm_twoway(st["y"].values, X.values, st["src"].values, st["dst"].values, fam)
            ul = bg[j] + 1.645 * seg[j]
            # six decimals so that a percent printed to one decimal is rounded once (a four-decimal store put 0.1035 at a 10.35 boundary and printed 10.3 for 10.35144)
            cell[fam_lab] = {"change": round(float(bg[j]), 6), "se": round(float(seg[j]), 6), "z": round(float(bg[j] / seg[j]), 2), "upper_limit": round(float(ul), 6), "relative_widening_not_excluded": round(float(np.exp(ul) - 1), 6),
                             "lower_limit": round(float(bg[j] - 1.645 * seg[j]), 6), "pre_coef": round(float(bg[1]), 6), "converged": conv}
            log(f"  {lab} {'FE' if fe else 'no FE'} {fam_lab}: change {bg[j]:+.4f} ({seg[j]:.4f}), z {bg[j]/seg[j]:+.2f}, upper limit {ul:+.4f} (relative widening not excluded {100*(np.exp(ul)-1):.1f} percent)")
        OUT["cells"][f"{lab}__{'fe' if fe else 'nofe'}"] = cell
    # relative gaps and the proportional-risk implication from the window rates
    pre_c, post_c = eq.loc[eq[x] == 0, "pre_onset_3y"].mean(), eq.loc[eq[x] == 0, "out_onset_3y"].mean(); pre_e, post_e = eq.loc[eq[x] == 1, "pre_onset_3y"].mean(), eq.loc[eq[x] == 1, "out_onset_3y"].mean()
    gap_pre, gap_post = 100 * (pre_e - pre_c), 100 * (post_e - post_c); implied = gap_pre * (post_c / pre_c - 1)
    OUT["relative_gaps"][lab] = {"clean_rate_pre": round(float(pre_c), 6), "clean_rate_post": round(float(post_c), 6), "exposed_rate_pre": round(float(pre_e), 6), "exposed_rate_post": round(float(post_e), 6),
                                 "gap_pp_pre": round(float(gap_pre), 3), "gap_pp_post": round(float(gap_post), 3), "relative_gap_pre": round(float((pre_e - pre_c) / pre_c), 6), "relative_gap_post": round(float((post_e - post_c) / post_c), 6),
                                 "pp_change_observed_unadjusted": round(float(gap_post - gap_pre), 3), "pp_change_implied_by_proportional_risk": round(float(implied), 3), "observed_minus_implied_pp": round(float(gap_post - gap_pre - implied), 3),
                                 "log_rr_change_from_rates": round(float(np.log(post_e / post_c) - np.log(pre_e / pre_c)), 6)}
    log(f"  {lab}: clean rate {100*pre_c:.1f} -> {100*post_c:.1f}; relative gap {100*(pre_e-pre_c)/pre_c:.1f} -> {100*(post_e-post_c)/post_c:.1f} percent; proportional-risk pp change {implied:+.2f}; observed {gap_post-gap_pre:+.2f}")

# ---- pre-registration check (PREREG_N9, written before the run)
c = OUT["cells"]; rg = OUT["relative_gaps"]
chk = {"NE1_any_nofe_logrr_in_[0.02,0.06]": bool(0.02 <= c["any__nofe"]["poisson_log_rr"]["change"] <= 0.06),
       "NE1_any_nofe_se_in_[0.04,0.07]": bool(0.04 <= c["any__nofe"]["poisson_log_rr"]["se"] <= 0.07),
       "NE1_any_nofe_z_below_1.5": bool(abs(c["any__nofe"]["poisson_log_rr"]["z"]) < 1.5),
       "NE1_any_fe_logrr_in_[0.03,0.12]": bool(0.03 <= c["any__fe"]["poisson_log_rr"]["change"] <= 0.12),
       "NE1_any_fe_upper_limit_in_[0.10,0.22]": bool(0.10 <= c["any__fe"]["poisson_log_rr"]["upper_limit"] <= 0.22),
       "NE1_recent_nofe_logrr_in_[0.08,0.14]": bool(0.08 <= c["recent__nofe"]["poisson_log_rr"]["change"] <= 0.14),
       "NE1_recent_nofe_z_in_[1.5,2.5]": bool(1.5 <= c["recent__nofe"]["poisson_log_rr"]["z"] <= 2.5),
       "NE1_recent_fe_logrr_in_[0.02,0.12]": bool(0.02 <= c["recent__fe"]["poisson_log_rr"]["change"] <= 0.12),
       "NE1_recent_fe_z_below_1.5": bool(abs(c["recent__fe"]["poisson_log_rr"]["z"]) < 1.5),
       "NE1_logit_poisson_within_0.03_every_cell": bool(all(abs(v["logit"]["change"] - v["poisson_log_rr"]["change"]) <= 0.03 for v in c.values())),
       "NE1_implied_pp_any_-0.58": bool(abs(rg["any"]["pp_change_implied_by_proportional_risk"] - (-0.58)) < 0.02),
       "NE1_implied_pp_recent_-0.83": bool(abs(rg["recent"]["pp_change_implied_by_proportional_risk"] - (-0.83)) < 0.02),
       "NE1_bugfirst_no_z_above_4": bool(all(abs(v[f]["z"]) <= 4 for v in c.values() for f in ("logit", "poisson_log_rr"))),
       "NE1_bugfirst_fe_sign_matches_pp": bool(all(np.sign(c[k]["poisson_log_rr"]["change"]) == np.sign(c[k]["lpm"]["change_pp"]) for k in ("any__fe", "recent__fe"))),
       "NE1_bugfirst_logit_poisson_within_0.1": bool(all(abs(v["logit"]["change"] - v["poisson_log_rr"]["change"]) <= 0.1 for v in c.values()))}
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
log(f"pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}: " + ", ".join(k for k, v in chk.items() if not v))
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_relative{SFX}.json", "w"), indent=1); log(f"wrote {A.out}/N_relative{SFX}.json")
