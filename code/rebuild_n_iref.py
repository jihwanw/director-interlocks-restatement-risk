#!/usr/bin/env python3
"""
rebuild_n_iref.py — Module N10 (2026-12-24): estimations requested in the IREF ten-round review series (rounds 1-3), pre-specified in
20_IREF_2026-12-20/reviews/ten_round/PREREG_N10_estimations_2026-12-24.md before the first run.
  N10.1  change in the exposed-clean onset gap (delta) by shared industry, state, auditor and none-shared partitions, with the contrast in
         delta as the exposure x post x same coefficient of one stacked regression (two-way clustered);
  N10.2  carrier exposures: rows for cohorts formed by 2019, and the carrier-minus-non-carrier contrast in delta;
  N10.3  appointment equation with shared-circle terms and their interactions with the destination's earlier filing.
Inputs, sample and estimator code: copied verbatim from rebuild_n_reviewer.py (lines up to the destination/origin state block).
Run from the repository root: python code/rebuild_n_iref.py --suffix _art. Output: results_rebuild/N_iref{suffix}.json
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


# ======================================================================================================================= module N10 (IREF series)
from scipy.stats import norm as _norm
Z95 = _norm.ppf(0.95)
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "prereg": "reviews/ten_round/PREREG_N10_estimations_2026-12-24.md (sha256 24bec326…)",
       "sample": {"appointment_direction_pairs_formed_by_2022": int(len(eq)), "formed_by_2019": int((eq.by <= 2019).sum())}}
mat = eq[eq.by <= 2019]
assert ((eq.exposed_served == 1) <= (eq.exposed == 1)).all(), "carrier (present during the misstatement) must be a subset of any exposure"
assert ((eq.exposed5y == 1) <= (eq.exposed == 1)).all(), "recent exposure must be a subset of any exposure"

def lim(d):
    est, se = d["diff_in_gaps_pp"], d["se_pp"]; d = dict(d); d["upper95_one_sided_pp"] = round(est + Z95 * se, 3); d["lower95_one_sided_pp"] = round(est - Z95 * se, 3); return d

# ----------------------------------------------------------------------------------------------------------------------- known-answer controls
log("known-answer controls")
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]; NJ = json.load(open(f"{A.out}/N_sorting{SFX}.json")); RJ = json.load(open(f"{A.out}/N_reviewer{SFX}.json"))
base_xs = ["dst_filed_12m", "dst_filed_13_36m", "dst_filed_ever_before", "dst_icfr_adverse", "dst_has_icfr", "dst_feed_age"]
sn_m = mat[(mat.sic_known_both == 1) & (mat.state_known_both == 1) & (mat.same_sic2 == 0) & (mat.same_state == 0) & (mat.same_current_auditor == 0)]
controls = [
    ("K1 did any unadjusted full", did(eq, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["equal_window_3y"]["did_onset"]["diff_in_gaps_pp"]),
    ("K2 did any FE full", did_fe(eq, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["equal_window_3y"]["did_onset_cohortFE"]["diff_in_gaps_pp"]),
    ("K3 did any unadjusted formed by 2019", did(mat, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["onset_formed_by_2019"]["did_onset"]["diff_in_gaps_pp"]),
    ("K4 did present FE full", did_fe(eq, "pre_onset_3y", "out_onset_3y", exp="exposed_served")["diff_in_gaps_pp"], KJ["equal_window_3y"]["did_onset_cohortFE_present"]["diff_in_gaps_pp"]),
    ("K5 share-none pre-gap formed by 2019", reg(sn_m, "pre_onset_3y", ["exposed"], "src", "dst")["coef_pp"]["exposed"], RJ["N64_mature_cohorts"]["partitions_formed_by_2019"]["different_sic2_state_auditor"]["pre_onset_gap_any"]["gap_pp"]),
    ("K6 N1 recent: dst_filed_ever_before", reg(eq, "exposed5y", base_xs + ["dst_undisclosed_at_appt"], "src", "dst")["coef_pp"]["dst_filed_ever_before"], NJ["N1_appointment_equation"]["exposed5y_on_public_state_plus_undisclosed"]["coef_pp"]["dst_filed_ever_before"]),
]
OUT["known_answer_controls"] = [{"control": c, "recomputed": v, "published": p, "abs_diff": round(abs(v - p), 4), "pass": bool(abs(v - p) <= 0.0015)} for c, v, p in controls]
for c in OUT["known_answer_controls"]: log(f"  {'PASS' if c['pass'] else 'FAIL'} {c['control']}: {c['recomputed']} vs {c['published']}")
if not all(c["pass"] for c in OUT["known_answer_controls"]): sys.exit("known-answer control failed")

# ----------------------------------------------------------------------------------------------------------------------- N10.1 delta by partition and triple-difference contrasts
log("N10.1 change in the gap by partition")
def triple(df, same_col, known_col, exp, fe):
    d = df if known_col is None else df[df[known_col] == 1]
    st = pd.concat([d.assign(y=d["pre_onset_3y"], post=0), d.assign(y=d["out_onset_3y"], post=1)], ignore_index=True)
    E, P, S = st[exp].values.astype(float), st["post"].values.astype(float), st[same_col].values.astype(float)
    cols = [E, P, S, E * P, E * S, S * P, E * S * P]
    if fe:
        coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
        X = np.column_stack([np.ones(len(st)), *cols, coh, coh * P[:, None]])
    else:
        X = np.column_stack([np.ones(len(st)), *cols])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"delta_different_pp": round(100 * b[4], 3), "se_delta_different_pp": round(100 * se[4], 3),
            "contrast_delta_same_minus_different_pp": round(100 * b[7], 3), "se_pp": round(100 * se[7], 3), "t": round(float(b[7] / se[7]), 2), "n_pairs": int(len(d))}
PARTS = lambda df: [("same_sic2", df[(df.sic_known_both == 1) & (df.same_sic2 == 1)]), ("different_sic2", df[(df.sic_known_both == 1) & (df.same_sic2 == 0)]),
                    ("same_state", df[(df.state_known_both == 1) & (df.same_state == 1)]), ("different_state", df[(df.state_known_both == 1) & (df.same_state == 0)]),
                    ("same_auditor", df[df.same_current_auditor == 1]), ("different_auditor", df[df.same_current_auditor == 0]),
                    ("share_none", df[(df.sic_known_both == 1) & (df.state_known_both == 1) & (df.same_sic2 == 0) & (df.same_state == 0) & (df.same_current_auditor == 0)])]
N101 = {}
for samp, df_ in (("full_sample", eq), ("formed_by_2019", mat)):
    N101[samp] = {"partitions": {}, "contrasts": {}}
    for lab, sub in PARTS(df_):
        N101[samp]["partitions"][lab] = {"n_pairs": int(len(sub))}
        for ex in ("exposed", "exposed5y"):
            N101[samp]["partitions"][lab][ex] = {"did": lim(did(sub, "pre_onset_3y", "out_onset_3y", ex)), "did_fe": lim(did_fe(sub, "pre_onset_3y", "out_onset_3y", exp=ex))}
    for kind, same_col, known in (("sic2", "same_sic2", "sic_known_both"), ("state", "same_state", "state_known_both"), ("auditor", "same_current_auditor", None)):
        for ex in ("exposed", "exposed5y"):
            for fe in (False, True):
                N101[samp]["contrasts"][f"{kind}__{ex}__{'fe' if fe else 'unadjusted'}"] = triple(df_, same_col, known, ex, fe)
# second route: the triple-difference 'different' delta must equal the partition delta (unadjusted) up to rounding
for samp in N101:
    for kind, dk in (("sic2", "different_sic2"), ("state", "different_state"), ("auditor", "different_auditor")):
        for ex in ("exposed", "exposed5y"):
            a = N101[samp]["contrasts"][f"{kind}__{ex}__unadjusted"]["delta_different_pp"]; b_ = N101[samp]["partitions"][dk][ex]["did"]["diff_in_gaps_pp"]
            assert abs(a - b_) <= 0.002, (samp, kind, ex, a, b_)
OUT["N101_delta_by_partition"] = N101

# ----------------------------------------------------------------------------------------------------------------------- N10.2 carrier condition
log("N10.2 carrier rows formed by 2019 and carrier-minus-non-carrier contrast")
CARRIERS = (("present_during_misstatement", "exposed_served"), ("present_at_filing", "exposed_present_at_filing"), ("present_expost", "exposed_present_expost"))
N102 = {"formed_by_2019_rows": {}, "full_sample_rows": {}, "contrast": {}}
for tag, col in CARRIERS:
    N102["formed_by_2019_rows"][tag] = {"n_exposed": int(mat[col].sum()), "did": lim(did(mat, "pre_onset_3y", "out_onset_3y", col)), "did_fe": lim(did_fe(mat, "pre_onset_3y", "out_onset_3y", exp=col))}
    N102["full_sample_rows"][tag] = {"n_exposed": int(eq[col].sum()), "did": lim(did(eq, "pre_onset_3y", "out_onset_3y", col)), "did_fe": lim(did_fe(eq, "pre_onset_3y", "out_onset_3y", exp=col))}
assert abs(N102["full_sample_rows"]["present_during_misstatement"]["did_fe"]["diff_in_gaps_pp"] - KJ["equal_window_3y"]["did_onset_cohortFE_present"]["diff_in_gaps_pp"]) <= 0.0015
def carrier_contrast(df, carrier_col, fe):
    st = pd.concat([df.assign(y=df["pre_onset_3y"], post=0), df.assign(y=df["out_onset_3y"], post=1)], ignore_index=True)
    E, C, P = st["exposed"].values.astype(float), st[carrier_col].values.astype(float), st["post"].values.astype(float)
    cols = [E, C, P, E * P, C * P]
    if fe:
        coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
        X = np.column_stack([np.ones(len(st)), *cols, coh, coh * P[:, None]])
    else:
        X = np.column_stack([np.ones(len(st)), *cols])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"delta_noncarrier_exposed_pp": round(100 * b[4], 3), "se_noncarrier_pp": round(100 * se[4], 3),
            "contrast_carrier_minus_noncarrier_pp": round(100 * b[5], 3), "se_pp": round(100 * se[5], 3), "t": round(float(b[5] / se[5]), 2),
            "n_pairs": int(len(df)), "n_carrier": int(df[carrier_col].sum()), "n_noncarrier_exposed": int(((df.exposed == 1) & (df[carrier_col] == 0)).sum())}
for samp, df_ in (("full_sample", eq), ("formed_by_2019", mat)):
    for tag, col in CARRIERS:
        if not ((df_[col] == 1) <= (df_.exposed == 1)).all(): continue
        for fe in (False, True):
            N102["contrast"][f"{samp}__{tag}__{'fe' if fe else 'unadjusted'}"] = carrier_contrast(df_, col, fe)
OUT["N102_carrier"] = N102

# ----------------------------------------------------------------------------------------------------------------------- N10.3 appointment equation with shared circles
log("N10.3 appointment equation with shared-circle terms")
eq["same_sic2_x_filed"] = eq.same_sic2 * eq.dst_filed_ever_before
eq["same_state_x_filed"] = eq.same_state * eq.dst_filed_ever_before
eq["same_auditor_x_filed"] = eq.same_current_auditor * eq.dst_filed_ever_before
SH = ["same_sic2", "sic_known_both", "same_state", "state_known_both", "same_current_auditor"]
IN = ["same_sic2_x_filed", "same_state_x_filed", "same_auditor_x_filed"]
N103 = {}
for y in ("exposed", "exposed5y", "exposed_served"):
    base = reg(eq, y, base_xs + ["dst_undisclosed_at_appt"], "src", "dst")
    sh = reg(eq, y, base_xs + ["dst_undisclosed_at_appt"] + SH, "src", "dst")
    shi = reg(eq, y, base_xs + ["dst_undisclosed_at_appt"] + SH + IN, "src", "dst")
    N103[y] = {"base": base, "plus_shared": sh, "plus_shared_and_interactions": shi,
               "filed_ever_before_retained_share": round(sh["coef_pp"]["dst_filed_ever_before"] / base["coef_pp"]["dst_filed_ever_before"], 3)}
OUT["N103_appointment_equation_shared_circles"] = N103

# ----------------------------------------------------------------------------------------------------------------------- pre-registration check
log("pre-registration check")
chk = {}
allp = [v[ex][k] for s in N101 for v in N101[s]["partitions"].values() for ex in ("exposed", "exposed5y") for k in ("did", "did_fe")]
chk["N101_partition_delta_in_[-3,4]"] = bool(all(-3 <= d["diff_in_gaps_pp"] <= 4 for d in allp))
chk["N101_partition_se_in_[1.0,2.5]"] = bool(all(1.0 <= d["se_pp"] <= 2.5 for d in allp))
allc = [c for s in N101 for c in N101[s]["contrasts"].values()]
chk["N101_contrast_in_[-4,4]"] = bool(all(-4 <= c["contrast_delta_same_minus_different_pp"] <= 4 for c in allc))
chk["N101_contrast_se_in_[1.4,3.0]"] = bool(all(1.4 <= c["se_pp"] <= 3.0 for c in allc))
chk["N101_no_contrast_abs_t_ge_2"] = bool(all(abs(c["t"]) < 2 for c in allc))
sn19 = N101["formed_by_2019"]["partitions"]["share_none"]["exposed"]["did"]["diff_in_gaps_pp"]
chk["N101_share_none_mature_delta_in_[-1,3]"] = bool(-1 <= sn19 <= 3)
bug = [d for d in allp if abs(d["diff_in_gaps_pp"]) > 6 or d["se_pp"] < 0.5 or d["se_pp"] > 5]
chk["BUG_none_partition_out_of_bounds"] = not bug
r19 = [v[k] for v in N102["formed_by_2019_rows"].values() for k in ("did", "did_fe")]
chk["N102_mature_rows_in_[-2.5,3]"] = bool(all(-2.5 <= d["diff_in_gaps_pp"] <= 3 for d in r19))
chk["N102_mature_rows_se_in_[0.9,1.5]"] = bool(all(0.9 <= d["se_pp"] <= 1.5 for d in r19))
cc = [v for k, v in N102["contrast"].items() if "present_during_misstatement" in k]
chk["N102_contrast_in_[-3,2]"] = bool(all(-3 <= c["contrast_carrier_minus_noncarrier_pp"] <= 2 for c in cc))
chk["N102_contrast_se_in_[0.9,2.0]"] = bool(all(0.9 <= c["se_pp"] <= 2.0 for c in cc))
chk["N102_contrast_abs_t_lt_2"] = bool(all(abs(c["t"]) < 2 for c in cc))
chk["BUG_none_carrier_contrast"] = bool(all(c["se_pp"] >= 0.6 and abs(c["contrast_carrier_minus_noncarrier_pp"]) <= 5 for c in cc))
chk["N103_recent_filed_with_shared_in_[3,5]"] = bool(3 <= N103["exposed5y"]["plus_shared"]["coef_pp"]["dst_filed_ever_before"] <= 5)
chk["N103_any_filed_with_shared_in_[4,7]"] = bool(4 <= N103["exposed"]["plus_shared"]["coef_pp"]["dst_filed_ever_before"] <= 7)
chk["N103_interactions_in_[-5,5]"] = bool(all(-5 <= N103[y]["plus_shared_and_interactions"]["coef_pp"][i] <= 5 for y in N103 for i in IN))
chk["N103_interaction_se_in_[1.5,4]"] = bool(all(1.5 <= N103[y]["plus_shared_and_interactions"]["se_pp"][i] <= 4 for y in N103 for i in IN))
chk["N103_same_sic2_negative_for_any"] = bool(N103["exposed"]["plus_shared"]["coef_pp"]["same_sic2"] < 0)
chk["BUG_none_filed_sign_change"] = bool(all(N103[y]["plus_shared"]["coef_pp"]["dst_filed_ever_before"] * N103[y]["base"]["coef_pp"]["dst_filed_ever_before"] > 0 for y in N103))
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk, "bug_rows": bug}
os.makedirs(A.out, exist_ok=True)
def _fin(o):
    if isinstance(o, dict): return {k: _fin(v) for k, v in o.items()}
    if isinstance(o, list): return [_fin(v) for v in o]
    if isinstance(o, float): assert np.isfinite(o), "non-finite value"; return o
    return o
json.dump(_fin(OUT), open(f"{A.out}/N_iref{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_iref{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
