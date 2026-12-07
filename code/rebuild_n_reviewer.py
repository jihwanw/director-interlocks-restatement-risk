#!/usr/bin/env python3
"""
rebuild_n_reviewer.py — Module N6 (2026-12-05): the estimations requested in round 1 of the Social Networks review series
(30_R0_SN_2026-12/reviews/sn_focus/FOCUS_REVIEW_r01_anthropic_claude-fable-5-1.md, "NEW ESTIMATION REQUESTED" 1, 3 and 4) that use the
pair base directly. Request 2 (co-timing benchmarks matched on the auditor) is in rebuild_n_cotiming.py.

Inputs (same files and conventions as rebuild_n_sorting.py; run from the repository root with --suffix _art):
  data/pair_base_k{suffix}.csv, data/restatements_with_dates.csv, data/compustat_financials.csv + data/cik_gvkey_crosswalk.csv,
  data/sec_sic_by_cik.csv, data/sec_address_by_cik.csv, data/sox404_icfr_wrds_2026-10-13.csv.gz
Sample: appointment-direction pairs formed 2004-2022 (module K `eq`; 34,211 rows).

N6.1  Decomposition of the pre-formation onset gap (request 1). Outcome pre_onset_3y (a destination misstated period begins in the three
      years before the appointment); exposure indicator with formation-year FE is the baseline (1.81 pp for any exposure). Covariate blocks:
      (a) the destination's filed record at the appointment (filed in the previous 12 months, in months 13-36, at any earlier date — the
      Table 7 regressors), (a') only filings made more than three years before the appointment (a filing that old corrects a period that
      began before the pre-window, so this block cannot contain the outcome; block (a) can: a pre-window onset filed before the appointment
      is part of the record), (b) shared circles (same 2-digit SIC, same business state, same current auditor, with both-known indicators),
      (c) destination feed age, (d) destination log assets (Compustat-linked rows). Reported: the exposure coefficient as blocks are added
      cumulatively, and the Gelbach (2016) decomposition of baseline minus full into block contributions (sum of beta_k^full x gamma_k,
      gamma_k the coefficient on exposure in the auxiliary regression of covariate k on exposure and the FE; order-invariant and exact).
      Also the residual exposure coefficient after all blocks inside the partitions of Table 9 Panel A.
N6.3  Appointment equation with the origin's feed age and size (request 3): the N1 specification plus src_feed_age; and, on pairs with both
      firms Compustat-linked, plus src_feed_age, dst_size and src_size.
N6.4  Mature cohorts (request 4): the Table 6 estimators (never-filed destinations, Panels A and B) and the N3 partition gaps and contrasts
      on pairs formed by 2019, whose three-year post windows are at least 94.5 percent observable; the full-sample versions are recomputed
      in the same run as a known-answer control against K_rebuild and N_sorting, and the two Table 6 Panel A cells the full sample lacked
      (year-adjusted change for the two director-presence rows) come from this run.

Estimator code is copied verbatim from rebuild_k_timing.py (gap, gap_yearfe, did, did_fe, twoway_ols) and rebuild_n_sorting.py (reg).
The script stops if any known-answer control differs from the published value by more than 0.0015 pp.
Pre-registered ranges: 30_R0_SN_2026-12/reviews/sn_focus/PREREG_N6_reviewer_requests_2026-12-05.md (written before the first run).
Outputs: results_rebuild/N_reviewer{suffix}.json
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

OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "sample": {"appointment_direction_pairs_formed_by_2022": int(len(eq)), "formed_by_2019": int((eq.by <= 2019).sum()),
       "share_dst_filed_before_3y": round(float(eq.dst_filed_before_3y.mean()), 4), "share_dst_filed_ever_before": round(float(eq.dst_filed_ever_before.mean()), 4),
       "share_both_sizes_known": round(float((eq.dst_size.notna() & eq.src_size.notna()).mean()), 4)}}

# ----------------------------------------------------------------------------------------------------------------------- known-answer controls
log("known-answer controls against the published K and N values")
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]; NJ = json.load(open(f"{A.out}/N_sorting{SFX}.json"))
nv_full = eq[eq.dst_prior_any == 0]
base_xs = ["dst_filed_12m", "dst_filed_13_36m", "dst_filed_ever_before", "dst_icfr_adverse", "dst_has_icfr", "dst_feed_age"]
n1 = reg(eq, "exposed5y", base_xs + ["dst_undisclosed_at_appt"], "src", "dst")
sn = eq[(eq.sic_known_both == 1) & (eq.state_known_both == 1) & (eq.same_sic2 == 0) & (eq.same_state == 0) & (eq.same_current_auditor == 0)]
n3 = reg(sn, "pre_onset_3y", ["exposed"], "src", "dst")
controls = [
    ("N1 recent exposure: dst_filed_ever_before", n1["coef_pp"]["dst_filed_ever_before"], NJ["N1_appointment_equation"]["exposed5y_on_public_state_plus_undisclosed"]["coef_pp"]["dst_filed_ever_before"]),
    ("N1 recent exposure: SE dst_filed_ever_before", n1["se_pp"]["dst_filed_ever_before"], NJ["N1_appointment_equation"]["exposed5y_on_public_state_plus_undisclosed"]["se_pp"]["dst_filed_ever_before"]),
    ("N3 share-none pre-onset gap", n3["coef_pp"]["exposed"], NJ["N3_common_shock_partitions"]["different_sic2_state_auditor"]["pre_onset_gap_any"]["gap_pp"]),
    ("K never-filed post onset gap", gap(nv_full, "out_onset_3y")["diff_pp"], KJ["never_restated_destinations"]["post_onset_3y"]["diff_pp"]),
    ("K never-filed pre onset gap", gap(nv_full, "pre_onset_3y")["diff_pp"], KJ["never_restated_destinations"]["pre_onset_3y"]["diff_pp"]),
    ("K never-filed did onset", did(nv_full, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["never_restated_destinations"]["did_onset"]["diff_in_gaps_pp"]),
    ("K never-filed did onset cohortFE", did_fe(nv_full, "pre_onset_3y", "out_onset_3y")["diff_in_gaps_pp"], KJ["never_restated_destinations"]["did_onset_cohortFE"]["diff_in_gaps_pp"]),
    ("K never-filed year-adjusted post onset gap", gap_yearfe(nv_full, "out_onset_3y", "exposed")["diff_pp"], KJ["never_restated_yearFE"]["post_onset_yearFE_exposed"]["diff_pp"]),
    ("K equal-window did_onset_cohortFE pre-gap", did_fe(eq, "pre_onset_3y", "out_onset_3y")["pre_gap_pp"], KJ["equal_window_3y"]["did_onset_cohortFE"]["pre_gap_pp"]),
]
OUT["known_answer_controls"] = [{"control": c, "recomputed": v, "published": p, "abs_diff": round(abs(v - p), 4), "pass": bool(abs(v - p) <= 0.0015)} for c, v, p in controls]
for c in OUT["known_answer_controls"]: log(f"  {'PASS' if c['pass'] else 'FAIL'} {c['control']}: {c['recomputed']} vs {c['published']}")
if not all(c["pass"] for c in OUT["known_answer_controls"]): sys.exit("known-answer control failed: estimator or sample differs from the published pipeline")

# ----------------------------------------------------------------------------------------------------------------------- N6.1 decomposition of the pre-formation onset gap
log("N6.1 decomposition")
BLOCKS = {"record_at_appointment": ["dst_filed_12m", "dst_filed_13_36m", "dst_filed_ever_before"],
          "record_older_than_3y": ["dst_filed_before_3y"],
          "shared_circles": ["same_sic2", "sic_known_both", "same_state", "state_known_both", "same_current_auditor"],
          "destination_feed_age": ["dst_feed_age"], "destination_size": ["dst_size"]}
def ols_b(y, X): return np.linalg.solve(X.T @ X, X.T @ y)
def decompose(df, y, x, block_names, fe="by"):
    """exposure coefficient with blocks added cumulatively (two-way clustered SE), and the Gelbach decomposition of baseline - full"""
    covs = [c for bn in block_names for c in BLOCKS[bn]]
    d = df.dropna(subset=[y, x] + covs).copy()
    Xd = pd.get_dummies(d[fe].astype(int), drop_first=True).astype(float).values
    steps = []; r = reg(d, y, [x], "src", "dst"); steps.append({"blocks": [], "coef_pp": r["coef_pp"][x], "se_pp": r["se_pp"][x]})
    added = []
    for bn in block_names:
        added = added + BLOCKS[bn]; r = reg(d, y, [x] + added, "src", "dst"); steps.append({"blocks": [b_ for b_ in block_names[:block_names.index(bn) + 1]], "coef_pp": r["coef_pp"][x], "se_pp": r["se_pp"][x]})
    full = r
    # Gelbach: base - full = sum_k beta_k^full * gamma_k, gamma_k = coefficient on x in cov_k ~ x + FE
    Xb = np.column_stack([np.ones(len(d)), d[x].values.astype(float), Xd]); yv = d[y].values.astype(float)
    b_base = ols_b(yv, Xb)[1]
    Xf = np.column_stack([np.ones(len(d)), d[x].values.astype(float), d[covs].values.astype(float), Xd]); bf = ols_b(yv, Xf); b_full = bf[1]
    contrib = {}
    for i, c in enumerate(covs):
        gamma = ols_b(d[c].values.astype(float), Xb)[1]; contrib[c] = {"beta_full_pp": round(100 * float(bf[2 + i]), 3), "gamma_on_exposure": round(float(gamma), 4), "contribution_pp": round(100 * float(bf[2 + i] * gamma), 3)}
    by_block = {bn: round(sum(contrib[c]["contribution_pp"] for c in BLOCKS[bn]), 3) for bn in block_names}
    total = round(100 * float(b_base - b_full), 3)
    return {"n": int(len(d)), "steps_cumulative": steps, "gelbach": {"baseline_pp": round(100 * float(b_base), 3), "full_pp": round(100 * float(b_full), 3), "explained_pp": total,
            "share_explained": round(float((b_base - b_full) / b_base), 3) if b_base else None, "by_block_pp": by_block, "by_block_share_of_baseline": {bn: round(v / (100 * float(b_base)), 3) for bn, v in by_block.items()},
            "by_covariate": contrib, "sum_check_abs_diff_pp": round(abs(sum(by_block.values()) - total), 4)}}
N61 = {"outcome": "pre_onset_3y", "fe": "formation year", "clusters": ["src", "dst"]}
for x in ("exposed", "exposed5y"):
    N61[f"{x}__record_circles_feedage"] = decompose(eq, "pre_onset_3y", x, ["record_at_appointment", "shared_circles", "destination_feed_age"])
    N61[f"{x}__oldrecord_circles_feedage"] = decompose(eq, "pre_onset_3y", x, ["record_older_than_3y", "shared_circles", "destination_feed_age"])
    N61[f"{x}__record_circles_feedage_size_linked"] = decompose(eq[eq.dst_size.notna()], "pre_onset_3y", x, ["record_at_appointment", "shared_circles", "destination_feed_age", "destination_size"])
    N61[f"{x}__oldrecord_circles_feedage_size_linked"] = decompose(eq[eq.dst_size.notna()], "pre_onset_3y", x, ["record_older_than_3y", "shared_circles", "destination_feed_age", "destination_size"])
# residual exposure coefficient (after record + feed age; and after old record + feed age) inside the partitions
def resid_in(sub, x, rec):
    r = reg(sub, "pre_onset_3y", [x] + BLOCKS[rec] + ["dst_feed_age"], "src", "dst"); r0 = reg(sub, "pre_onset_3y", [x], "src", "dst")
    return {"raw_pp": r0["coef_pp"][x], "raw_se_pp": r0["se_pp"][x], "residual_pp": r["coef_pp"][x], "residual_se_pp": r["se_pp"][x], "n": r["n"]}
parts = {"same_sic2": eq[(eq.sic_known_both == 1) & (eq.same_sic2 == 1)], "different_sic2": eq[(eq.sic_known_both == 1) & (eq.same_sic2 == 0)],
         "same_auditor": eq[eq.same_current_auditor == 1], "different_auditor": eq[eq.same_current_auditor == 0], "share_none": sn}
N61["residual_within_partitions"] = {f"{p}__{x}__{rec}": resid_in(sub, x, rec) for p, sub in parts.items() for x in ("exposed", "exposed5y") for rec in ("record_at_appointment", "record_older_than_3y")}
N61["residual_within_partitions"]["specification"] = "within each partition: linear probability model of the pre-formation onset on the exposure indicator with formation-year fixed effects (raw), then with the record block named in the key and the destination's feed age added (residual); two-way clustered SE by origin and destination"   # 2026-12-07 (round-6 technical MF9): the specification string the Table 10 Panel B header asserts against
# pre-onset rates by destination record, for the text; and the mechanical-overlap diagnostic for block (a) (2026-12-05, after the first run put the
# block-(a) share at 1.33 of the baseline, outside the pre-registered 0.30-0.70: a filing in the 36 months before the appointment corrects a period
# that began at most a few years earlier, so it is itself a pre-window onset in most cases — the rates below measure how often)
N61["pre_onset_rate_by_record"] = {"filed_ever_before_1": round(float(eq.loc[eq.dst_filed_ever_before == 1, "pre_onset_3y"].mean()), 4), "filed_ever_before_0": round(float(eq.loc[eq.dst_filed_ever_before == 0, "pre_onset_3y"].mean()), 4),
                                   "filed_before_3y_1": round(float(eq.loc[eq.dst_filed_before_3y == 1, "pre_onset_3y"].mean()), 4), "filed_before_3y_0": round(float(eq.loc[eq.dst_filed_before_3y == 0, "pre_onset_3y"].mean()), 4),
                                   "filed_12m_1": round(float(eq.loc[eq.dst_filed_12m == 1, "pre_onset_3y"].mean()), 4), "filed_13_36m_1": round(float(eq.loc[eq.dst_filed_13_36m == 1, "pre_onset_3y"].mean()), 4),
                                   "no_filing_in_36m": round(float(eq.loc[(eq.dst_filed_12m == 0) & (eq.dst_filed_13_36m == 0), "pre_onset_3y"].mean()), 4),
                                   "share_of_pre_onsets_already_filed_before_appointment": round(float(((eq.pre_onset_3y == 1) & ((eq.dst_filed_12m == 1) | (eq.dst_filed_13_36m == 1))).sum() / (eq.pre_onset_3y == 1).sum()), 4),
                                   "share_filed_ever_exposed": round(float(eq.loc[eq.exposed == 1, "dst_filed_ever_before"].mean()), 4), "share_filed_ever_clean": round(float(eq.loc[eq.exposed == 0, "dst_filed_ever_before"].mean()), 4),
                                   "share_filed_before_3y_exposed": round(float(eq.loc[eq.exposed == 1, "dst_filed_before_3y"].mean()), 4), "share_filed_before_3y_clean": round(float(eq.loc[eq.exposed == 0, "dst_filed_before_3y"].mean()), 4),
                                   "share_filed_in_36m_exposed": round(float(eq.loc[eq.exposed == 1, ["dst_filed_12m", "dst_filed_13_36m"]].max(axis=1).mean()), 4), "share_filed_in_36m_clean": round(float(eq.loc[eq.exposed == 0, ["dst_filed_12m", "dst_filed_13_36m"]].max(axis=1).mean()), 4)}
# second path for the headline decomposition: the Gelbach full coefficient must equal the last cumulative step (same regression, different code path)
for k, v in N61.items():
    if isinstance(v, dict) and "gelbach" in v:
        v["crosscheck"] = {"route_a_gelbach_full_pp": v["gelbach"]["full_pp"], "route_b_stepwise_last_pp": v["steps_cumulative"][-1]["coef_pp"], "abs_diff": round(abs(v["gelbach"]["full_pp"] - v["steps_cumulative"][-1]["coef_pp"]), 4)}
OUT["N61_decomposition_pre_onset_gap"] = N61

# ----------------------------------------------------------------------------------------------------------------------- N6.3 appointment equation with origin feed age and size
log("N6.3 appointment equation with the origin's feed age and size")
N63 = {}
lk = eq[eq.dst_size.notna() & eq.src_size.notna()]
for y in ("exposed", "exposed5y", "exposed_served"):
    N63[f"{y}_on_public_state_plus_undisclosed"] = reg(eq, y, base_xs + ["dst_undisclosed_at_appt"], "src", "dst")                       # = N1 (reference)
    N63[f"{y}_plus_src_feed_age"] = reg(eq, y, base_xs + ["dst_undisclosed_at_appt", "src_feed_age"], "src", "dst")
    N63[f"{y}_linked_plus_dst_size"] = reg(lk, y, base_xs + ["dst_undisclosed_at_appt", "dst_size"], "src", "dst")                        # same rows as the next two
    N63[f"{y}_linked_plus_src_feed_age_dst_size"] = reg(lk, y, base_xs + ["dst_undisclosed_at_appt", "src_feed_age", "dst_size"], "src", "dst")
    N63[f"{y}_linked_plus_src_feed_age_both_sizes"] = reg(lk, y, base_xs + ["dst_undisclosed_at_appt", "src_feed_age", "dst_size", "src_size"], "src", "dst")
N63["n_both_sizes"] = int(len(lk)); N63["mean_src_feed_age"] = round(float(eq.src_feed_age.mean()), 2); N63["mean_dst_feed_age"] = round(float(eq.dst_feed_age.mean()), 2)
N63["src_feed_age_exposed_minus_clean_years"] = round(float(eq.loc[eq.exposed == 1, "src_feed_age"].mean() - eq.loc[eq.exposed == 0, "src_feed_age"].mean()), 2)
OUT["N63_appointment_equation_origin_controls"] = N63

# ----------------------------------------------------------------------------------------------------------------------- N6.4 mature cohorts
log("N6.4 mature cohorts (formed by 2019): never-filed destinations and partitions")
EXPS = ("exposed", "exposed5y", "exposed_served", "exposed_present_at_filing")
def never_filed_block(df):
    nv = df[df.dst_prior_any == 0]; cl = df[(df.dst_prior_any == 0) & (df.pre_onset == 0)]
    out = {"panelA_n_rows": int(len(nv)), "panelA_share_of_rows": round(len(nv) / len(df), 4), "panelB_n_rows": int(len(cl)), "panelB_share_of_rows": round(len(cl) / len(df), 4), "panelA": {}, "panelB": {}}
    for ex in EXPS:
        out["panelA"][ex] = {"n_exposed": int(nv[ex].sum()), "post_file": gap(nv, "out_file_3y", ex), "post_onset": gap(nv, "out_onset_3y", ex), "post_onset_yearFE": gap_yearfe(nv, "out_onset_3y", ex),
                             "pre_onset": gap(nv, "pre_onset_3y", ex), "pre_onset_yearFE": gap_yearfe(nv, "pre_onset_3y", ex), "did_onset": did(nv, "pre_onset_3y", "out_onset_3y", ex), "did_onset_cohortFE": did_fe(nv, "pre_onset_3y", "out_onset_3y", exp=ex)}
        out["panelB"][ex] = {"n_exposed": int(cl[ex].sum()), "post_file": gap(cl, "out_file_3y", ex), "post_onset": gap(cl, "out_onset_3y", ex), "post_onset_yearFE": gap_yearfe(cl, "out_onset_3y", ex), "post_severe": gap(cl, "out_severe_3y", ex)}
    return out
def partitions_block(df):
    def gap_fe(sub, y, x):
        r = reg(sub, y, [x], "src", "dst"); return {"gap_pp": r["coef_pp"][x], "se_pp": r["se_pp"][x], "n": r["n"], "mean_y": r["mean_y"]}
    P = {}
    for lab, sub in [("different_sic2", df[(df.sic_known_both == 1) & (df.same_sic2 == 0)]), ("same_sic2", df[(df.sic_known_both == 1) & (df.same_sic2 == 1)]),
                     ("different_state", df[(df.state_known_both == 1) & (df.same_state == 0)]), ("same_state", df[(df.state_known_both == 1) & (df.same_state == 1)]),
                     ("different_auditor", df[df.same_current_auditor == 0]), ("same_auditor", df[df.same_current_auditor == 1]),
                     ("different_sic2_state_auditor", df[(df.sic_known_both == 1) & (df.state_known_both == 1) & (df.same_sic2 == 0) & (df.same_state == 0) & (df.same_current_auditor == 0)])]:
        P[lab] = {"pre_onset_gap_any": gap_fe(sub, "pre_onset_3y", "exposed"), "pre_onset_gap_recent": gap_fe(sub, "pre_onset_3y", "exposed5y"), "post_onset_gap_any": gap_fe(sub, "out_onset_3y", "exposed"), "pre_file_gap_any": gap_fe(sub, "pre_file_3y", "exposed")}
    P["contrasts_same_minus_different"] = {}
    for kind, sk, dk in [("sic2", "same_sic2", "different_sic2"), ("state", "same_state", "different_state"), ("auditor", "same_auditor", "different_auditor")]:
        for m in ("pre_onset_gap_any", "pre_onset_gap_recent", "post_onset_gap_any"):
            a, b_ = P[sk][m], P[dk][m]; dd = a["gap_pp"] - b_["gap_pp"]; se = (a["se_pp"] ** 2 + b_["se_pp"] ** 2) ** 0.5
            P["contrasts_same_minus_different"][f"{kind}__{m}"] = {"diff_pp": round(dd, 3), "se_pp": round(se, 3), "t": round(dd / se, 2)}
    return P
mat = eq[eq.by <= 2019]
N64 = {"n_rows_full": int(len(eq)), "n_rows_formed_by_2019": int(len(mat)), "share_rows_formed_by_2019": round(len(mat) / len(eq), 4),
       "never_filed_full_sample": never_filed_block(eq), "never_filed_formed_by_2019": never_filed_block(mat),
       "partitions_full_sample": partitions_block(eq), "partitions_formed_by_2019": partitions_block(mat)}
# control: the full-sample partitions must equal N3
pf = N64["partitions_full_sample"]; n3j = NJ["N3_common_shock_partitions"]
mism = [(k, m) for k in pf if k != "contrasts_same_minus_different" for m in pf[k] if abs(pf[k][m]["gap_pp"] - n3j[k][m]["gap_pp"]) > 0.0015]
OUT["known_answer_controls"].append({"control": "N3 all partition gaps (28 cells)", "recomputed": "see mismatches", "published": "N_sorting_art.json", "mismatches": mism, "pass": not mism})
log(f"  {'PASS' if not mism else 'FAIL'} N3 partitions reproduced ({len(mism)} mismatches)")
OUT["N64_mature_cohorts"] = N64

# ----------------------------------------------------------------------------------------------------------------------- N6.5 same-minus-different contrasts in one regression (2026-12-05, round-2 review: the independence SE of Table 9 Panel A is approximate)
log("N6.5 partition contrasts as exposure x same-circle interactions (two-way clustered SE)")
def contrast_reg(df, y, x, same_col, known_col=None):
    d = df if known_col is None else df[df[known_col] == 1]
    d = d.assign(inter=d[x] * d[same_col])
    r = reg(d, y, [x, same_col, "inter"], "src", "dst")
    return {"contrast_pp": r["coef_pp"]["inter"], "se_pp": r["se_pp"]["inter"], "t": r["t"]["inter"], "gap_different_pp": r["coef_pp"][x], "n": r["n"]}
N65 = {}
for samp, df_ in (("full_sample", eq), ("formed_by_2019", mat)):
    N65[samp] = {}
    for kind, same_col, known in (("sic2", "same_sic2", "sic_known_both"), ("state", "same_state", "state_known_both"), ("auditor", "same_current_auditor", None)):
        for m, y, x in (("pre_onset_gap_any", "pre_onset_3y", "exposed"), ("pre_onset_gap_recent", "pre_onset_3y", "exposed5y"), ("post_onset_gap_any", "out_onset_3y", "exposed")):
            N65[samp][f"{kind}__{m}"] = contrast_reg(df_, y, x, same_col, known)
OUT["N65_partition_contrasts_interaction"] = N65

# ----------------------------------------------------------------------------------------------------------------------- pre-registration check (PREREG_N6_reviewer_requests_2026-12-05.md)
log("pre-registration check")
chk = {}
g = N61["exposed__record_circles_feedage"]["gelbach"]; g2 = N61["exposed__oldrecord_circles_feedage"]["gelbach"]; gs = N61["exposed__record_circles_feedage_size_linked"]["gelbach"]
chk["R1_record_block_share_in_[0.30,0.70]"] = bool(0.30 <= g["by_block_share_of_baseline"]["record_at_appointment"] <= 0.70)
chk["R1_old_record_block_share_in_[0.10,0.40]"] = bool(0.10 <= g2["by_block_share_of_baseline"]["record_older_than_3y"] <= 0.40)
chk["R1_circles_share_in_[0,0.15]"] = bool(0 <= g["by_block_share_of_baseline"]["shared_circles"] <= 0.15)
chk["R1_feedage_plus_size_share_in_[0.05,0.25]"] = bool(0.05 <= gs["by_block_share_of_baseline"]["destination_feed_age"] + gs["by_block_share_of_baseline"]["destination_size"] <= 0.25)
chk["R1_residual_any_in_[0.3,1.2]"] = bool(0.3 <= g["full_pp"] <= 1.2)
chk["R1_residual_recent_in_[0.2,1.0]"] = bool(0.2 <= N61["exposed5y__record_circles_feedage"]["gelbach"]["full_pp"] <= 1.0)
chk["R1_gelbach_sums_within_0.01"] = bool(all(v["gelbach"]["sum_check_abs_diff_pp"] <= 0.01 for v in N61.values() if isinstance(v, dict) and "gelbach" in v))
r3 = N63["exposed5y_plus_src_feed_age"]; r3a = N63["exposed_plus_src_feed_age"]; r3s = N63["exposed5y_linked_plus_src_feed_age_both_sizes"]
chk["R3_src_feed_age_any_in_[1,4]"] = bool(1 <= r3a["coef_pp"]["src_feed_age"] <= 4)
chk["R3_src_feed_age_recent_in_[0.5,2.5]"] = bool(0.5 <= r3["coef_pp"]["src_feed_age"] <= 2.5)
chk["R3_dst_record_recent_in_[3,5]"] = bool(3 <= r3["coef_pp"]["dst_filed_ever_before"] <= 5)
chk["R3_dst_record_any_in_[4.5,7]"] = bool(4.5 <= r3a["coef_pp"]["dst_filed_ever_before"] <= 7)
chk["R3_src_size_in_[0.5,3]"] = bool(0.5 <= r3s["coef_pp"]["src_size"] <= 3)
mf, mm = N64["never_filed_full_sample"]["panelA"], N64["never_filed_formed_by_2019"]["panelA"]
chk["R4_never_filed_post_onset_within_[-0.5,+1.5]_of_full"] = bool(all(-0.5 <= mm[ex]["post_onset"]["diff_pp"] - mf[ex]["post_onset"]["diff_pp"] <= 1.5 for ex in EXPS))
chk["R4_never_filed_yearadj_within_[-0.5,+1.5]_of_full"] = bool(all(-0.5 <= mm[ex]["post_onset_yearFE"]["diff_pp"] - mf[ex]["post_onset_yearFE"]["diff_pp"] <= 1.5 for ex in EXPS))
chk["R4_se_larger_by_10_to_25pct"] = bool(all(1.10 <= mm[ex]["post_onset"]["se_pp"] / mf[ex]["post_onset"]["se_pp"] <= 1.25 for ex in EXPS))
pm = N64["partitions_formed_by_2019"]
chk["R4_ordering_auditor_gt_industry_gt_none"] = bool(pm["same_auditor"]["pre_onset_gap_any"]["gap_pp"] > pm["same_sic2"]["pre_onset_gap_any"]["gap_pp"] > pm["different_sic2_state_auditor"]["pre_onset_gap_any"]["gap_pp"])
chk["R4_share_none_pre_gap_in_[-0.5,1.5]"] = bool(-0.5 <= pm["different_sic2_state_auditor"]["pre_onset_gap_any"]["gap_pp"] <= 1.5)
chk["R4_share_none_se_in_[1.0,1.2]"] = bool(1.0 <= pm["different_sic2_state_auditor"]["pre_onset_gap_any"]["se_pp"] <= 1.2)
chk["R4_n_mature_share_in_[0.60,0.85]"] = bool(0.60 <= N64["share_rows_formed_by_2019"] <= 0.85)
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
os.makedirs(A.out, exist_ok=True)
json.dump(OUT, open(f"{A.out}/N_reviewer{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_reviewer{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
