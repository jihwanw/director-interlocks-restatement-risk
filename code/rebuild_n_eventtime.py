#!/usr/bin/env python3
"""
rebuild_n_eventtime.py — Module N7-D (2026-12-05, round-2 review request D): the exposed-clean gap in the destination's restatement filings and
misstatement onsets in each relative year from three years before to three years after formation, with formation-year effects (the cohort-adjusted
analogue of Figure 4), plus the pre-formation trend of the adjusted gap.

Inputs: data/pair_base_k{suffix}.csv, data/restatements_with_dates.csv (repository root, --suffix _art). Sample: module K `eq` (appointment-direction
pairs formed 2004-2022). Yearly indicators exactly as rebuild_k_timing.py:523-530 (filing in [t+k*365d, t+(k+1)*365d); onset: misstated-period begin
in the same half-open year); known-answer control: the unadjusted yearly gaps must equal K1_pairs.event_time_gaps to 0.001 pp.
Adjusted gap: linear probability model of the yearly indicator on exposure and formation-year dummies, two-way clustered SE (gap_yearfe of module K).
Pre-trend: the adjusted gap's change from year -3 to -1 (and its SE from the stacked two-year regression with exposure x year), for each outcome and
exposure definition; post-minus-pre average of the adjusted yearly gaps.
Pre-registered ranges: PREREG_N7_round2_requests_2026-12-05.md, section D.  Output: results_rebuild/N_eventtime{suffix}.json
"""
import argparse, json, os, sys, time
from collections import defaultdict
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
A = ap.parse_args(); D = A.data; SFX = A.suffix
HORIZON = pd.Timestamp("2025-12-31")
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
def twoway_ols(y, X, g1, g2):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))
def gap(df, out, exp="exposed"):                                                                 # rebuild_k_timing.py:358
    X = np.column_stack([np.ones(len(df)), df[exp].values]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"diff_pp": round(100 * b[1], 3), "se_pp": round(100 * se[1], 3)}
def gap_yearfe(df, out, exp):                                                                    # rebuild_k_timing.py:457
    yd_ = pd.get_dummies(df["by"].astype(int), drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(df)), df[exp].values, yd_]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"diff_pp": round(100 * b[1], 3), "se_pp": round(100 * se[1], 3), "t": round(float(b[1] / se[1]), 2)}

log("inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"]); rest["cik"] = norm_cik(rest.company_fkey)
rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON)]
rf = defaultdict(list); ro = defaultdict(list)
for c, f, b in zip(rest.cik, rest.file_date, rest.res_begin_date):
    rf[c].append(f)
    if pd.notna(b): ro[c].append((b, f))
def yr_ind(dates, lo, hi): return int(any(lo <= d_ < hi for d_ in dates))

log("yearly indicators, k = -3..2")
Y = {}
for k_ in range(-3, 3):
    lo_ = eq["birth"] + pd.to_timedelta(k_ * 365, unit="D"); hi_ = eq["birth"] + pd.to_timedelta((k_ + 1) * 365, unit="D")
    eq[f"yf_{k_}"] = np.array([yr_ind(rf.get(d_, ()), a_, b_) for d_, a_, b_ in zip(eq.dst, lo_, hi_)])
    eq[f"yo_{k_}"] = np.array([int(any(a_ <= bb_ < b_ for bb_, f_ in ro.get(d_, ()))) for d_, a_, b_ in zip(eq.dst, lo_, hi_)])

log("known-answer control: unadjusted yearly gaps vs K1_pairs.event_time_gaps")
KE = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["event_time_gaps"]
mism = []
for k_ in range(-3, 3):
    for lab, col, exp in (("file", f"yf_{k_}", "exposed"), ("onset", f"yo_{k_}", "exposed"), ("file_recent5y", f"yf_{k_}", "exposed5y"), ("onset_recent5y", f"yo_{k_}", "exposed5y")):
        g = gap(eq, col, exp)
        if abs(g["diff_pp"] - KE[str(k_)][lab]["diff_pp"]) > 0.0015: mism.append((k_, lab, g["diff_pp"], KE[str(k_)][lab]["diff_pp"]))
log(f"  {'PASS' if not mism else 'FAIL'}: {len(mism)} mismatches in 24 cells")
if mism: sys.exit(f"known-answer control failed: {mism}")

log("adjusted yearly gaps and pre-trends")
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "n_pairs": int(len(eq)), "adjusted": {}, "unadjusted": {}, "pretrend": {},
       "known_answer_controls": {"unadjusted_yearly_gaps_vs_K1_pairs_event_time_gaps": {"cells": 24, "mismatches_above_0.0015pp": len(mism), "pass": not mism}}}   # 2026-12-05 22:3x: recorded in the file, not only in the log
for k_ in range(-3, 3):
    OUT["adjusted"][str(k_)] = {}; OUT["unadjusted"][str(k_)] = {}
    for lab, col, exp in (("file", f"yf_{k_}", "exposed"), ("onset", f"yo_{k_}", "exposed"), ("file_recent5y", f"yf_{k_}", "exposed5y"), ("onset_recent5y", f"yo_{k_}", "exposed5y")):
        OUT["adjusted"][str(k_)][lab] = gap_yearfe(eq, col, exp); OUT["unadjusted"][str(k_)][lab] = gap(eq, col, exp)
def trend(pre_col, post_col, exp):
    """stacked two-year regression: change of the adjusted gap between two relative years (exposure x later-year coefficient), two-way clustered"""
    st = pd.concat([eq.assign(y=eq[pre_col], later=0), eq.assign(y=eq[post_col], later=1)], ignore_index=True)
    yd = pd.get_dummies(st["by"].astype(int), drop_first=True).astype(float)
    X = np.column_stack([np.ones(len(st)), st[exp].values, st["later"].values, (st[exp] * st["later"]).values, yd.values, yd.values * st["later"].values[:, None]])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"change_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2)}
for lab, pref, exp in (("file", "yf", "exposed"), ("onset", "yo", "exposed"), ("file_recent5y", "yf", "exposed5y"), ("onset_recent5y", "yo", "exposed5y")):
    adj = [OUT["adjusted"][str(k_)][lab]["diff_pp"] for k_ in range(-3, 3)]
    OUT["pretrend"][lab] = {"change_minus3_to_minus1": trend(f"{pref}_-3", f"{pref}_-1", exp), "change_minus3_to_minus2": trend(f"{pref}_-3", f"{pref}_-2", exp), "change_minus2_to_minus1": trend(f"{pref}_-2", f"{pref}_-1", exp),
                            "mean_pre_adjusted_gap_pp": round(float(np.mean(adj[:3])), 3), "mean_post_adjusted_gap_pp": round(float(np.mean(adj[3:])), 3), "post_minus_pre_mean_pp": round(float(np.mean(adj[3:]) - np.mean(adj[:3])), 3),
                            "max_abs_adjusted_minus_unadjusted_pp": round(float(max(abs(OUT["adjusted"][str(k_)][lab]["diff_pp"] - OUT["unadjusted"][str(k_)][lab]["diff_pp"]) for k_ in range(-3, 3))), 3)}
LD = json.load(open(f"{A.out}/L_identification{SFX}.json"))["D_bounds"]["drift_bounds_recent_onset"]["event_time_gaps_pp"]   # module L computed the same cohort-adjusted recent-onset series by another code path
xp = {str(k_): (OUT["adjusted"][str(k_)]["onset_recent5y"]["diff_pp"], LD[str(k_)]) for k_ in range(-3, 3)}
OUT["known_answer_controls"]["adjusted_recent_onset_vs_L_identification_D_bounds"] = {"cells": {k: {"this": a, "module_L": b} for k, (a, b) in xp.items()}, "max_abs_diff_pp": round(max(abs(a - b) for a, b in xp.values()), 4), "pass": all(abs(a - b) <= 0.0015 for a, b in xp.values())}
log(f"  cross-path check vs module L D_bounds: {'PASS' if OUT['known_answer_controls']['adjusted_recent_onset_vs_L_identification_D_bounds']['pass'] else 'FAIL'} (max |diff| {OUT['known_answer_controls']['adjusted_recent_onset_vs_L_identification_D_bounds']['max_abs_diff_pp']} pp)")
chk = {}
onset_any = [OUT["adjusted"][str(k_)]["onset"]["diff_pp"] for k_ in range(-3, 3)]; onset_rec = [OUT["adjusted"][str(k_)]["onset_recent5y"]["diff_pp"] for k_ in range(-3, 3)]
chk["D_any_pre_years_in_[0.5,2.0]"] = bool(all(0.5 <= v <= 2.0 for v in onset_any[:3]))
chk["D_any_pre_flat_within_1pp"] = bool(max(onset_any[:3]) - min(onset_any[:3]) <= 1.0)
chk["D_recent_pre_in_[0.5,2.5]"] = bool(all(0.5 <= v <= 2.5 for v in onset_rec[:3]))
chk["D_recent_post_within_1.5_of_pre_mean"] = bool(all(abs(v - np.mean(onset_rec[:3])) <= 1.5 for v in onset_rec[3:]))
chk["D_adjusted_within_0.8_of_unadjusted"] = bool(all(OUT["pretrend"][lab]["max_abs_adjusted_minus_unadjusted_pp"] <= 0.8 for lab in ("onset", "onset_recent5y")))
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_eventtime{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_eventtime{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
for lab in ("file", "onset", "file_recent5y", "onset_recent5y"):
    log(f"  {lab}: adjusted " + " ".join(f"{OUT['adjusted'][str(k_)][lab]['diff_pp']:+.2f}({OUT['adjusted'][str(k_)][lab]['se_pp']:.2f})" for k_ in range(-3, 3)) + f" | pre-trend -3->-1 {OUT['pretrend'][lab]['change_minus3_to_minus1']}")
