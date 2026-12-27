#!/usr/bin/env python3
"""
rebuild_q3_followups.py — Module Q3 (2026-12-26): four follow-up estimates requested in review rounds 9 and 10, pre-specified in
20_IREF_2026-12-20/reviews/ten_round/PREREG_Q3_followups_2026-12-26.md (sha256 8133fe3f…) before the first run.
  Q3.1  sensitivity ranges for any exposure (drift grid of Appendix Table B.36), two calibrations;
  Q3.2  the change by formation-year group, and 2008-2014 against 2015-2019 on proxy-confirmed appointments (common dating support);
  Q3.3  partition contrasts in the change with partition-specific formation-year effects;
  Q3.4  share of post-appointment destination filings that correct periods begun before the appointment.
Inputs, sample and estimator code: copied verbatim from rebuild_n_iref.py lines 1-119 (which copied rebuild_n_reviewer.py).
Run from the repository root: python code/rebuild_q3_followups.py --suffix _art. Output: results_rebuild/Q3_followups{suffix}.json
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

# ----------------------------------------------------------------------------------------------------------------------- estimators (copied)
def twoway_ols(y, X, g1, g2):                                                                   # rebuild_k_timing.py:336-343
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))
def gap(df, out, exp="exposed"):                                                                # rebuild_k_timing.py:358-364
    X = np.column_stack([np.ones(len(df)), df[exp].values]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"exposed_rate": round(float(df.loc[df[exp] == 1, out].mean()), 4), "clean_rate": round(float(df.loc[df[exp] == 0, out].mean()), 4),
            "diff_pp": round(100 * b[1], 3), "se_pp": round(100 * se[1], 3), "t": round(float(b[1] / se[1]), 2),
            "ci95_pp": [round(100 * (b[1] - 1.96 * se[1]), 2), round(100 * (b[1] + 1.96 * se[1]), 2)],
            "n_rows": int(len(df)), "n_exposed_rows": int(df[exp].sum())}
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
def gap_yearfe(df, out, exp):                                                                   # rebuild_k_timing.py:457-460
    yd_ = pd.get_dummies(df["by"].astype(int), drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(df)), df[exp].values, yd_]); b, se = twoway_ols(df[out].values, X, df["src"].values, df["dst"].values)
    return {"diff_pp": round(100 * b[1], 3), "se_pp": round(100 * se[1], 3), "t": round(float(b[1] / se[1]), 2)}
def reg(df, y, xs, g1, g2, fe="by"):                                                            # rebuild_n_sorting.py:35-43
    d = df.dropna(subset=[y] + xs).copy()
    Xd = pd.get_dummies(d[fe].astype(int), drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(d)), d[xs].values.astype(float), Xd])
    b, se = twoway_ols(d[y].values, X, d[g1].values, d[g2].values)
    out = {"n": int(len(d)), "mean_y": round(float(d[y].mean()), 4), "fe": fe, "clusters": [g1, g2], "coef_pp": {}, "se_pp": {}, "t": {}}
    for i, x in enumerate(xs, 1):
        out["coef_pp"][x] = round(100 * float(b[i]), 3); out["se_pp"][x] = round(100 * float(se[i]), 3); out["t"][x] = round(float(b[i] / se[i]), 2)
    return out

# ----------------------------------------------------------------------------------------------------------------------- inputs (as rebuild_n_sorting.py)
log("read inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str})
pb["src"] = norm_cik(pb["src"]); pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
log(f"appointment-direction pairs formed by 2022: {len(eq):,}")
rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date", "res_end_date"])
rest["cik"] = norm_cik(rest["company_fkey"]); rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON)]
RF = defaultdict(list); RP = defaultdict(list)
for c, f, b, e in zip(rest.cik, rest.file_date, rest.res_begin_date, rest.res_end_date):
    RF[c].append(f)
    if pd.notna(b): RP[c].append((b, e if pd.notna(e) else f, f))
ic = pd.read_csv(f"{D}/sox404_icfr_wrds_2026-10-13.csv.gz", parse_dates=["fye_ic_op", "file_date"], low_memory=False)
ic["cik"] = norm_cik(ic.company_fkey); ic = ic[ic.ic_is_effective.isin(["Y", "N"]) & ic.file_date.notna()]
icg = ic.groupby(["cik", "file_date"]).agg(adverse=("ic_is_effective", lambda s: int((s == "N").any()))).reset_index().sort_values(["cik", "file_date"])
IC = defaultdict(list)
for c, f, a in zip(icg.cik, icg.file_date, icg.adverse): IC[c].append((f, a))
cw = pd.read_csv(f"{D}/cik_gvkey_crosswalk.csv", dtype=str); cw["cik"] = norm_cik(cw["company_fkey"]); cw["gvkey"] = cw["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cw = cw.drop_duplicates("cik")[["cik", "gvkey"]]
cp = pd.read_csv(f"{D}/compustat_financials.csv"); cp["gvkey"] = cp["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cp = cp[cp["assets"] > 0]
sz = cp.merge(cw, on="gvkey").assign(size=lambda d: np.log(d["assets"]))[["cik", "year", "size"]]
SZ = {(c, int(y)): s for c, y, s in zip(sz.cik, sz.year, sz["size"])}
sic = pd.read_csv(f"{D}/sec_sic_by_cik.csv", dtype=str).fillna(""); sic["cik"] = norm_cik(sic["cik"]); SIC2 = dict(zip(sic.cik, sic.sic.str[:2]))
adr = pd.read_csv(f"{D}/sec_address_by_cik.csv", dtype=str).fillna(""); adr["cik"] = norm_cik(adr["cik"]); STATE = dict(zip(adr.cik, adr.biz_state))

log("destination and origin state at appointment")
def filed_in(c, lo, hi): return int(any(lo <= f <= hi for f in RF.get(c, ())))
def filed_before(c, t): return int(any(f < t for f in RF.get(c, ())))
def undisclosed_at(c, t): return int(any(b < t and f > t for b, e, f in RP.get(c, ())))
def latest_icfr_before(c, t):
    ops = [(f, a) for f, a in IC.get(c, ()) if f < t]
    return (1, ops[-1][1]) if ops else (0, 0)
def size_before(c, t):
    for y in (t.year - 1, t.year - 2, t.year):
        if (c, y) in SZ: return SZ[(c, y)]
    return np.nan
b = eq.birth; Y3 = pd.Timedelta(days=3 * 365)
eq["dst_filed_12m"] = [filed_in(d, t - pd.Timedelta(days=365), t - pd.Timedelta(days=1)) for d, t in zip(eq.dst, b)]
eq["dst_filed_13_36m"] = [filed_in(d, t - pd.Timedelta(days=3 * 365), t - pd.Timedelta(days=366)) for d, t in zip(eq.dst, b)]
eq["dst_filed_ever_before"] = eq["dst_prior_any"].astype(int)
eq["dst_filed_before_3y"] = [filed_before(d, t - Y3) for d, t in zip(eq.dst, b)]        # (a'): filed more than three years before the appointment
eq["dst_undisclosed_at_appt"] = [undisclosed_at(d, t) for d, t in zip(eq.dst, b)]
_ic = [latest_icfr_before(d, t) for d, t in zip(eq.dst, b)]
eq["dst_has_icfr"] = [h for h, a in _ic]; eq["dst_icfr_adverse"] = [a for h, a in _ic]
eq["dst_size"] = [size_before(d, t) for d, t in zip(eq.dst, b)]
eq["src_size"] = [size_before(s, t) for s, t in zip(eq.src, b)]
eq["same_sic2"] = [int(SIC2.get(s, "") != "" and SIC2.get(s, "") == SIC2.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["same_state"] = [int(STATE.get(s, "") != "" and STATE.get(s, "") == STATE.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["sic_known_both"] = [int(SIC2.get(s, "") != "" and SIC2.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
eq["state_known_both"] = [int(STATE.get(s, "") != "" and STATE.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
assert eq.dst_filed_before_3y.le(eq.dst_filed_ever_before).all(), "a filing more than three years before the appointment is a filing before it"
log(f"shares: filed_ever {eq.dst_filed_ever_before.mean():.3f}, filed_before_3y {eq.dst_filed_before_3y.mean():.3f}, dst_size known {eq.dst_size.notna().mean():.3f}, both sizes {(eq.dst_size.notna() & eq.src_size.notna()).mean():.3f}")


# ======================================================================================================================= module Q3
from scipy.stats import norm as _norm
Z95 = _norm.ppf(0.95)
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "prereg": "reviews/ten_round/PREREG_Q3_followups_2026-12-26.md (sha256 8133fe3f…)", "n_pairs": int(len(eq))}
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["equal_window_3y"]; ET = json.load(open(f"{A.out}/N_eventtime{SFX}.json"))
IRJ = json.load(open(f"{A.out}/N_iref{SFX}.json")); Q2J = json.load(open(f"{A.out}/Q2_proxy_dates{SFX}.json")); LJ = json.load(open(f"{A.out}/L_identification{SFX}.json"))
st2 = pd.read_csv(f"{D}/q2_status_llm.csv", dtype=str)   # key = director#dst#birth, status_llm
ST = dict(zip(st2.iloc[:, 0], st2.iloc[:, 1]))
eq["q2key"] = eq["director"].astype(str) + "#" + eq["dst"].astype(str) + "#" + eq["birth"].dt.strftime("%Y-%m-%d")
eq["q2status"] = eq["q2key"].map(ST).fillna("missing")
log(f"q2 status of S1 pairs: {eq.q2status.value_counts().to_dict()}")

# ---------------------------------------------------------------- Q3.1 event-time series for any exposure (module L code path) and the drift grid
def yr_ind_onset(dst, lo, hi): return int(any(lo <= bb < hi for (bb, ee, ff) in RP.get(dst, ())))
ks = list(range(-3, 3)); rowsE = []
for k in ks:
    lo = eq.birth + pd.to_timedelta(k * 365, unit="D"); hi = eq.birth + pd.to_timedelta((k + 1) * 365, unit="D")
    rowsE.append(pd.DataFrame({"src": eq.src.values, "dst": eq.dst.values, "by": eq.by.astype(int).values, "k": k, "x": eq.exposed.values, "y": [yr_ind_onset(d_, a_, b_) for d_, a_, b_ in zip(eq.dst, lo, hi)]}))
E = pd.concat(rowsE, ignore_index=True)
Kd = pd.get_dummies(E["k"].astype(int), prefix="k").astype(float)
cells = pd.get_dummies((E["by"].astype(int).astype(str) + "#" + E["k"].astype(int).astype(str))).astype(float).values
X_ = np.column_stack([cells, (Kd.values * E["x"].values[:, None])])
b_, se_ = twoway_ols(E["y"].values, X_, E["src"].values, E["dst"].values); off = X_.shape[1] - len(ks)
beta = {str(k): round(100 * b_[off + i], 3) for i, k in enumerate(ks)}
pre = np.array([b_[off + i] for i, k in enumerate(ks) if k < 0])
max_pre = float(100 * np.max(np.abs(np.diff(pre))))
dm = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp="exposed"); d_un = did(eq, "pre_onset_3y", "out_onset_3y", "exposed")
bw = abs(LJ["D_bounds"]["placebo_formation_dates"]["minus_3y"]["exposed_yfe"]["diff_in_gaps_pp"])
controls = [("K1 did any unadjusted", d_un["diff_in_gaps_pp"], KJ["did_onset"]["diff_in_gaps_pp"]), ("K2 did any FE", dm["diff_in_gaps_pp"], KJ["did_onset_cohortFE"]["diff_in_gaps_pp"])]
controls += [(f"K3 adjusted any-exposure event-time gap k={k}", beta[str(k)], ET["adjusted"][str(k)]["onset"]["diff_pp"]) for k in ks]
def grid(center, se, half_unit):
    g = {}
    for M in (0.0, 0.5, 1.0, 2.0):
        for bj in (0.0, 0.5, 1.0, 2.0):
            h = M * half_unit + bj
            g[f"M={M},jump={bj}"] = {"point_range_pp": [round(center - h, 2), round(center + h, 2)], "ci95_range_pp": [round(center - h - 1.96 * se, 2), round(center + h + 1.96 * se, 2)]}
    return g
OUT["Q31_drift_any_exposure"] = {"event_time_gaps_adjusted_pp": beta, "center_change_pp": dm["diff_in_gaps_pp"], "center_se_pp": dm["se_pp"],
    "calibration_a_largest_yearly_movement_pp": round(max_pre, 3), "calibration_b_between_window_movement_pp": round(bw, 3),
    "grid_a": grid(dm["diff_in_gaps_pp"], dm["se_pp"], max_pre), "grid_b": grid(dm["diff_in_gaps_pp"], dm["se_pp"], bw),
    "drift_to_hide_zero_pp": dm["diff_in_gaps_pp"], "drift_to_hide_one_point_pp": round(dm["diff_in_gaps_pp"] - 1.0, 3)}

# ---------------------------------------------------------------- Q3.2 by formation-year group, and on proxy-confirmed appointments
GR = [("2004_2007", 2004, 2007), ("2008_2012", 2008, 2012), ("2013_2017", 2013, 2017), ("2018_2019", 2018, 2019), ("2020_2022", 2020, 2022)]
Q32 = {"groups": {}}
for lab, a, z in GR:
    sub = eq[(eq.by >= a) & (eq.by <= z)]
    Q32["groups"][lab] = {"n_pairs": int(len(sub))}
    for ex in ("exposed", "exposed5y"):
        Q32["groups"][lab][ex] = {"did": did(sub, "pre_onset_3y", "out_onset_3y", ex), "did_fe": did_fe(sub, "pre_onset_3y", "out_onset_3y", exp=ex)}
conf = eq[eq.q2status == "confirmed"]
controls.append(("K5 S2 confirmed-only any FE", did_fe(conf, "pre_onset_3y", "out_onset_3y", exp="exposed")["diff_in_gaps_pp"], Q2J["Q2_estimates"]["S2_confirmed_only__full__exposed__fe"]["diff_in_gaps_pp"]))
def group_contrast(df, exp, later_col):
    st = pd.concat([df.assign(y=df["pre_onset_3y"], post=0), df.assign(y=df["out_onset_3y"], post=1)], ignore_index=True)
    Ex, P, L = st[exp].values.astype(float), st["post"].values.astype(float), st[later_col].values.astype(float)
    coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values   # formation-year effects are within group by construction (groups are sets of years)
    X = np.column_stack([np.ones(len(st)), Ex, P, Ex * P, Ex * L, Ex * L * P, coh, coh * P[:, None]])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"change_earlier_group_pp": round(100 * b[3], 3), "se_earlier_pp": round(100 * se[3], 3), "later_minus_earlier_pp": round(100 * b[5], 3), "se_pp": round(100 * se[5], 3), "t": round(float(b[5] / se[5]), 2), "n_pairs": int(len(df))}
cs = conf[(conf.by >= 2008) & (conf.by <= 2019)].copy(); cs["later"] = (cs.by >= 2015).astype(int)
Q32["confirmed_2008_2014_vs_2015_2019"] = {}
for ex in ("exposed", "exposed5y"):
    e1 = did_fe(cs[cs.later == 0], "pre_onset_3y", "out_onset_3y", exp=ex); e2 = did_fe(cs[cs.later == 1], "pre_onset_3y", "out_onset_3y", exp=ex)
    Q32["confirmed_2008_2014_vs_2015_2019"][ex] = {"n_2008_2014": int((cs.later == 0).sum()), "n_2015_2019": int((cs.later == 1).sum()), "change_2008_2014_fe": e1, "change_2015_2019_fe": e2, "contrast": group_contrast(cs, ex, "later")}
OUT["Q32_by_cohort"] = Q32

# ---------------------------------------------------------------- Q3.3 partition contrasts with partition-specific formation-year effects
def triple_specific(df, same_col, known_col, exp):
    d = df if known_col is None else df[df[known_col] == 1]
    st = pd.concat([d.assign(y=d["pre_onset_3y"], post=0), d.assign(y=d["out_onset_3y"], post=1)], ignore_index=True)
    Ex, P, S = st[exp].values.astype(float), st["post"].values.astype(float), st[same_col].values.astype(float)
    coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(st)), Ex, P, S, Ex * P, Ex * S, S * P, Ex * S * P, coh, coh * P[:, None], coh * S[:, None], coh * (S * P)[:, None]])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"contrast_pp": round(100 * b[7], 3), "se_pp": round(100 * se[7], 3), "t": round(float(b[7] / se[7]), 2), "n_pairs": int(len(d))}
mat = eq[eq.by <= 2019]
Q33 = {}
for samp, df_ in (("full_sample", eq), ("formed_by_2019", mat)):
    Q33[samp] = {}
    for kind, same_col, known in (("sic2", "same_sic2", "sic_known_both"), ("state", "same_state", "state_known_both"), ("auditor", "same_current_auditor", None)):
        for ex in ("exposed", "exposed5y"):
            Q33[samp][f"{kind}__{ex}"] = triple_specific(df_, same_col, known, ex)
OUT["Q33_partition_specific_contrasts"] = Q33
# known answer for Q3.3 machinery: the common-effects contrast recomputed with the N10.1 code equals the stored value
def triple_common(df, same_col, known_col, exp):
    d = df if known_col is None else df[df[known_col] == 1]
    st = pd.concat([d.assign(y=d["pre_onset_3y"], post=0), d.assign(y=d["out_onset_3y"], post=1)], ignore_index=True)
    Ex, P, S = st[exp].values.astype(float), st["post"].values.astype(float), st[same_col].values.astype(float)
    coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(st)), Ex, P, S, Ex * P, Ex * S, S * P, Ex * S * P, coh, coh * P[:, None]])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values); return round(100 * b[7], 3)
controls.append(("K4 common-effects auditor contrast, recent", triple_common(eq, "same_current_auditor", None, "exposed5y"), IRJ["N101_delta_by_partition"]["full_sample"]["contrasts"]["auditor__exposed5y__fe"]["contrast_delta_same_minus_different_pp"]))

# ---------------------------------------------------------------- Q3.4 legacy share of post-appointment filings
RFB = defaultdict(list)
for c, f, b in zip(rest.cik, rest.file_date, rest.res_begin_date): RFB[c].append((f, b))
n_f = n_leg = n_nob = 0; pair_all_legacy = []; by_exp = {0: [0, 0], 1: [0, 0]}
for d_, t, x in zip(eq.dst, eq.birth, eq.exposed):
    fs = [(f, b) for f, b in RFB.get(d_, ()) if t <= f <= t + pd.Timedelta(days=1095)]
    if not fs: continue
    known = [(f, b) for f, b in fs if pd.notna(b)]; n_nob += len(fs) - len(known); n_f += len(known)
    leg = sum(1 for f, b in known if b < t); n_leg += leg; by_exp[int(x)][0] += leg; by_exp[int(x)][1] += len(known)
    if known: pair_all_legacy.append(int(leg == len(known)))
OUT["Q34_legacy_share"] = {"pair_filings_in_post_window_with_begin_date": int(n_f), "legacy_pair_filings": int(n_leg), "share_legacy": round(n_leg / n_f, 4),
    "pair_filings_without_begin_date": int(n_nob), "share_without_begin_date_of_all": round(n_nob / (n_f + n_nob), 4),
    "pairs_with_post_filing_with_begin_date": int(len(pair_all_legacy)), "share_pairs_all_post_filings_legacy": round(float(np.mean(pair_all_legacy)), 4),
    "share_legacy_exposed": round(by_exp[1][0] / by_exp[1][1], 4), "share_legacy_clean": round(by_exp[0][0] / by_exp[0][1], 4),
    "window": "filing date in [t, t + 1,095 days], each pair-filing counted once; legacy = misstated period began before t"}

# ---------------------------------------------------------------- controls, pre-registration check, write
OUT["known_answer_controls"] = [{"control": c, "recomputed": v, "published": p, "abs_diff": round(abs(v - p), 4), "pass": bool(abs(v - p) <= 0.0015)} for c, v, p in controls]
for c in OUT["known_answer_controls"]: log(f"  {'PASS' if c['pass'] else 'FAIL'} {c['control']}: {c['recomputed']} vs {c['published']}")
if not all(c["pass"] for c in OUT["known_answer_controls"]): sys.exit("known-answer control failed: no Q3 number is read")
ga = OUT["Q31_drift_any_exposure"]
chk = {"Q31a_calibration_in_[0.9,1.4]": 0.9 <= ga["calibration_a_largest_yearly_movement_pp"] <= 1.4,
       "Q31a_M1_point_upper_in_[0.8,1.4]": 0.8 <= ga["grid_a"]["M=1.0,jump=0.0"]["point_range_pp"][1] <= 1.4,
       "Q31b_M1_point_upper_in_[1.0,1.5]": 1.0 <= ga["grid_b"]["M=1.0,jump=0.0"]["point_range_pp"][1] <= 1.5,
       "BUG_Q31a_calibration_in_[0.3,3]": 0.3 <= ga["calibration_a_largest_yearly_movement_pp"] <= 3,
       "Q32a_group_se_in_[1.3,3.5]": all(1.3 <= Q32["groups"][g][e][k]["se_pp"] <= 3.5 for g in Q32["groups"] for e in ("exposed", "exposed5y") for k in ("did", "did_fe")),
       "BUG_Q32_no_group_abs_change_gt_10": all(abs(Q32["groups"][g][e][k]["diff_in_gaps_pp"]) <= 10 for g in Q32["groups"] for e in ("exposed", "exposed5y") for k in ("did", "did_fe")),
       "Q32b_contrast_se_in_[1.8,3.5]": all(1.8 <= v["contrast"]["se_pp"] <= 3.5 for v in Q32["confirmed_2008_2014_vs_2015_2019"].values()),
       "Q33_all_abs_t_lt_2.5": all(abs(v["t"]) < 2.5 for s_ in Q33.values() for v in s_.values()),
       "BUG_Q33_bounds": all(abs(v["contrast_pp"]) <= 8 and v["se_pp"] >= 0.8 for s_ in Q33.values() for v in s_.values()),
       "Q34_share_in_[0.55,0.85]": 0.55 <= OUT["Q34_legacy_share"]["share_legacy"] <= 0.85,
       "BUG_Q34_share_in_[0.2,0.98]": 0.2 <= OUT["Q34_legacy_share"]["share_legacy"] <= 0.98}
OUT["preregistration_check"] = {"items": chk, "passed": int(sum(chk.values())), "total": len(chk)}
for k, v in chk.items(): log(f"  {'held' if v else 'MISS'} {k}")
json.dump(OUT, open(f"{A.out}/Q3_followups{SFX}.json", "w"), indent=1, default=float)
log(f"wrote {A.out}/Q3_followups{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{OUT['preregistration_check']['total']}")
