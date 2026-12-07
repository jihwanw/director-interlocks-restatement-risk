#!/usr/bin/env python3
"""
rebuild_n_sorting.py — Module N (2026-12-01, after the BAR desk rejection YBARE-D-26-01428): the appointment as the place where
the interlock–restatement association is produced, and the bounds the pre/post design puts on transmission.

Inputs (same files and conventions as rebuild_k_timing.py / rebuild_m_icfr.py; run from the repository root with --suffix _art):
  data/pair_base_k{suffix}.csv          directional pair base (appointment direction = src_is_origin True), exposure and 3-year outcomes
  data/tenure_spells_k{suffix}.csv      board tenure spells (person, company, start, end, committee text at the start)
  data/restatements_with_dates.csv      Audit Analytics feed39: file_date, res_begin_date, res_end_date (company_fkey = CIK)
  data/sox404_icfr_wrds_2026-10-13.csv.gz  Audit Analytics feed11: ic_is_effective Y/N per opinion (fye_ic_op), file_date
  data/compustat_financials.csv + data/cik_gvkey_crosswalk.csv   destination log assets in the year before appointment
  data/sec_sic_by_cik.csv, data/sec_address_by_cik.csv           SIC (2-digit) and business state

Sample: appointment-direction pairs formed 2004–2022 (as `eq` in module K): the destination appointed the director while the director
already sat on the origin board.

N1  Appointment equation (B1 of the plan). Outcome: the appointee's origin had filed a restatement before the appointment (exposed),
    within the previous five years (exposed5y), or the director sat on the origin during a misstated period later restated
    (exposed_served). Regressors describe the DESTINATION's state at the appointment date, each measured from information dated
    before the appointment unless marked retrospective: filed a restatement in the previous 12 months; filed in months 13–36;
    any earlier filing (dst_prior_any); latest SOX 404 opinion before the appointment adverse (N) / no opinion; a misstated period
    begun before the appointment and first restated after it (RETROSPECTIVE: known only once filed); log assets in the year before
    appointment (Compustat-linked destinations); destination feed age. Formation-year fixed effects; two-way clustered SE (origin, destination).
N2  Where restatement-experienced directors go (B2). Unit: appointment (director × destination × date), collapsing the appointee's
    origins. Regressor: the appointee sat on a board that filed a restatement during his or her tenure before this appointment
    (experienced), with the recency of the latest such filing. Outcomes: the destination's state at appointment (filed in the previous
    12 months / 36 months / ever; adverse ICFR; undisclosed misstatement under way). Year FE, controls for the appointee's number of
    concurrent seats, two-way clustered SE (director, destination).
N3  Verdict-table cells (B3): the pre-formation onset gap within pairs that do NOT share a 2-digit SIC, a business state, or the
    current auditor (common shocks of those kinds cannot produce a gap there), with formation-year FE.
N4  Power and revelation lag (B4): (i) five-year pre/post windows for cohorts formed by 2020 (onset; and onset-or-newly-adverse-ICFR
    pooled); (ii) the distribution of the lag from a misstated period's begin date to its filing (share filed within 1, 2, 3, 5 years)
    and the implied share of post-window onsets observable by the data horizon for each formation cohort.

Pre-registered ranges (written 2026-12-01 13:1x KST before the first run; `plan/REVISION_PLAN_20261201.md` §B):
  N1: dst filed in the previous 12 months → recent exposure +3 to +8 pp (module K refresh test gave +3.43/+4.27 pp without the other
      regressors); adverse ICFR +2 to +8 pp; undisclosed misstatement +2 to +8 pp; log assets positive. Any coefficient < −1 or > +12 pp is
      treated as a bug first.
  N2: experienced appointees' destinations have a 12-month filing rate +2 to +6 pp higher (base ≈ 13%) and a 36-month rate +3 to +8 pp
      higher; adverse-ICFR share +1 to +5 pp; undisclosed misstatement +1 to +5 pp.
  N3: the pre-formation onset gap within different-industry pairs stays within 1.0–3.0 pp (full-sample 1.8); same for different state
      and different auditor; if any falls below 0.5 pp the common-shock reading of that kind gains ground and is reported as such.
  N4: five-year windows reduce the SE of the cohort-adjusted onset change by 15–35 percent relative to the three-year windows on the
      same cohorts; median begin-to-file lag 1.5–2.5 years (module K reported the median file-minus-begin lag in results); the share of
      onsets in a 2020–2022 post window observable by end-2025 is 60–90 percent.
Outputs: results_rebuild/N_sorting{suffix}.json (every estimate with SE, n, and the specification string).
Post-registration addition (2026-12-02): N3 same-minus-different contrasts (industry, state, auditor) with an independence SE, so that the
manuscript's statements about how precisely the partitions differ trace to this file. No pre-registered item was changed.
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

def reg(df, y, xs, g1, g2, fe="by"):
    """LPM of df[y] on df[xs] with fixed effects for df[fe] (dummies, first dropped); two-way clustered SE. Returns pp coefficients."""
    d = df.dropna(subset=[y] + xs).copy()
    Xd = pd.get_dummies(d[fe].astype(int), drop_first=True).astype(float).values
    X = np.column_stack([np.ones(len(d)), d[xs].values.astype(float), Xd])
    b, se = twoway_ols(d[y].values, X, d[g1].values, d[g2].values)
    out = {"n": int(len(d)), "mean_y": round(float(d[y].mean()), 4), "fe": fe, "clusters": [g1, g2], "coef_pp": {}, "se_pp": {}, "t": {}}
    for i, x in enumerate(xs, 1):
        out["coef_pp"][x] = round(100 * float(b[i]), 3); out["se_pp"][x] = round(100 * float(se[i]), 3); out["t"][x] = round(float(b[i] / se[i]), 2)
    return out

# ----------------------------------------------------------------------------------------------------------------------- inputs
log("read inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str})
pb["src"] = norm_cik(pb["src"]); pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()           # appointment direction, formed by 2022 (module K `eq`)
log(f"appointment-direction pairs formed by 2022: {len(eq):,} (module K reports 34,211 with an identifiable origin)")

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

# ----------------------------------------------------------------------------------------------------------------------- destination state at appointment
log("destination state at appointment")
def filed_in(c, lo, hi): return int(any(lo <= f <= hi for f in RF.get(c, ())))
def undisclosed_at(c, t):      # a misstated period that began before t and was first restated after t (retrospective)
    return int(any(b < t and f > t for b, e, f in RP.get(c, ())))
def latest_icfr_before(c, t):  # (has_opinion, adverse) for the latest opinion filed before t
    ops = [(f, a) for f, a in IC.get(c, ()) if f < t]
    return (1, ops[-1][1]) if ops else (0, 0)
def size_before(c, t):
    for y in (t.year - 1, t.year - 2, t.year):
        if (c, y) in SZ: return SZ[(c, y)]
    return np.nan
b = eq.birth
eq["dst_filed_12m"] = [filed_in(d, t - pd.Timedelta(days=365), t - pd.Timedelta(days=1)) for d, t in zip(eq.dst, b)]
eq["dst_filed_13_36m"] = [filed_in(d, t - pd.Timedelta(days=3 * 365), t - pd.Timedelta(days=366)) for d, t in zip(eq.dst, b)]
eq["dst_filed_ever_before"] = eq["dst_prior_any"].astype(int)
eq["dst_undisclosed_at_appt"] = [undisclosed_at(d, t) for d, t in zip(eq.dst, b)]
_ic = [latest_icfr_before(d, t) for d, t in zip(eq.dst, b)]
eq["dst_has_icfr"] = [h for h, a in _ic]; eq["dst_icfr_adverse"] = [a for h, a in _ic]
eq["dst_size"] = [size_before(d, t) for d, t in zip(eq.dst, b)]
eq["same_sic2"] = [int(SIC2.get(s, "") != "" and SIC2.get(s, "") == SIC2.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["same_state"] = [int(STATE.get(s, "") != "" and STATE.get(s, "") == STATE.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["sic_known_both"] = [int(SIC2.get(s, "") != "" and SIC2.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
eq["state_known_both"] = [int(STATE.get(s, "") != "" and STATE.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]

OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "sample": {"appointment_direction_pairs_formed_by_2022": int(len(eq)), "n_appointments": int(eq.groupby(["director", "dst", "birth"]).ngroups)},
       "destination_state_shares": {k: round(float(eq[k].mean()), 4) for k in ["dst_filed_12m", "dst_filed_13_36m", "dst_filed_ever_before", "dst_undisclosed_at_appt", "dst_has_icfr", "dst_icfr_adverse", "same_sic2", "same_state", "same_current_auditor"]},
       "share_with_size": round(float(eq.dst_size.notna().mean()), 4)}

# ----------------------------------------------------------------------------------------------------------------------- N1 appointment equation
log("N1 appointment equation")
N1 = {}
base_xs = ["dst_filed_12m", "dst_filed_13_36m", "dst_filed_ever_before", "dst_icfr_adverse", "dst_has_icfr", "dst_feed_age"]
for y in ["exposed", "exposed5y", "exposed_served"]:
    N1[f"{y}_on_public_state"] = reg(eq, y, base_xs, "src", "dst")
    N1[f"{y}_on_public_state_plus_undisclosed"] = reg(eq, y, base_xs + ["dst_undisclosed_at_appt"], "src", "dst")
    N1[f"{y}_on_public_state_plus_size"] = reg(eq, y, base_xs + ["dst_size"], "src", "dst")
    N1[f"{y}_univariate_filed_12m"] = reg(eq, y, ["dst_filed_12m"], "src", "dst")
    N1[f"{y}_univariate_icfr_adverse"] = reg(eq[eq.dst_has_icfr == 1], y, ["dst_icfr_adverse"], "src", "dst")
    N1[f"{y}_univariate_undisclosed"] = reg(eq, y, ["dst_undisclosed_at_appt"], "src", "dst")
# raw shares for the text
N1["raw_shares"] = {}
for cond, lab in [("dst_filed_12m", "filed_12m"), ("dst_icfr_adverse", "icfr_adverse"), ("dst_undisclosed_at_appt", "undisclosed")]:
    for y in ["exposed", "exposed5y"]:
        N1["raw_shares"][f"{y}_if_{lab}"] = round(float(eq.loc[eq[cond] == 1, y].mean()), 4); N1["raw_shares"][f"{y}_if_not_{lab}"] = round(float(eq.loc[eq[cond] == 0, y].mean()), 4)
OUT["N1_appointment_equation"] = N1

# ----------------------------------------------------------------------------------------------------------------------- N2 where experienced directors go (appointment level)
log("N2 appointment level: experienced appointee -> destination state")
appt = eq.groupby(["director", "dst", "birth"]).agg(by=("by", "first"), n_origins=("src", "nunique"),
    experienced_any=("exposed", "max"), experienced_recent=("exposed5y", "max"), experienced_served=("exposed_served", "max"),
    dst_filed_12m=("dst_filed_12m", "first"), dst_filed_13_36m=("dst_filed_13_36m", "first"), dst_filed_ever_before=("dst_filed_ever_before", "first"),
    dst_undisclosed_at_appt=("dst_undisclosed_at_appt", "first"), dst_icfr_adverse=("dst_icfr_adverse", "first"), dst_has_icfr=("dst_has_icfr", "first"),
    dst_size=("dst_size", "first"), dst_feed_age=("dst_feed_age", "first")).reset_index()
appt["dst_filed_36m"] = ((appt.dst_filed_12m == 1) | (appt.dst_filed_13_36m == 1)).astype(int)
appt["n_origins_log"] = np.log(appt.n_origins)
N2 = {"n_appointments": int(len(appt)), "share_experienced_any": round(float(appt.experienced_any.mean()), 4), "share_experienced_recent": round(float(appt.experienced_recent.mean()), 4), "share_experienced_served": round(float(appt.experienced_served.mean()), 4)}
for x in ["experienced_any", "experienced_recent", "experienced_served"]:
    for y in ["dst_filed_12m", "dst_filed_36m", "dst_filed_ever_before", "dst_undisclosed_at_appt"]:
        N2[f"{y}_on_{x}"] = reg(appt, y, [x, "n_origins_log", "dst_feed_age"], "director", "dst")
    N2[f"dst_icfr_adverse_on_{x}_with_opinion"] = reg(appt[appt.dst_has_icfr == 1], "dst_icfr_adverse", [x, "n_origins_log", "dst_feed_age"], "director", "dst")
    N2[f"dst_filed_36m_on_{x}_plus_size"] = reg(appt, "dst_filed_36m", [x, "n_origins_log", "dst_feed_age", "dst_size"], "director", "dst")
    # 2026-12-06 (module N8, round-5 MUST-FIX 8; PREREG_N8): the same ICFR regression with the destination's log assets, and without it on exactly the rows that have a size
    _ic_sz = appt[(appt.dst_has_icfr == 1) & appt.dst_size.notna()]
    N2[f"dst_icfr_adverse_on_{x}_with_opinion_plus_size"] = reg(_ic_sz, "dst_icfr_adverse", [x, "n_origins_log", "dst_feed_age", "dst_size"], "director", "dst")
    N2[f"dst_icfr_adverse_on_{x}_with_opinion_size_sample_no_size"] = reg(_ic_sz, "dst_icfr_adverse", [x, "n_origins_log", "dst_feed_age"], "director", "dst")
OUT["N2_where_experienced_directors_go"] = N2

# ----------------------------------------------------------------------------------------------------------------------- N3 verdict-table cells: pre-formation gap where common shocks of a given kind cannot act
log("N3 pre-formation onset gap in pairs that share no industry / state / auditor")
def gap_fe(df, y, x):
    r = reg(df, y, [x], "src", "dst"); return {"gap_pp": r["coef_pp"][x], "se_pp": r["se_pp"][x], "n": r["n"], "mean_y": r["mean_y"]}
N3 = {}
for lab, sub in [("different_sic2", eq[(eq.sic_known_both == 1) & (eq.same_sic2 == 0)]), ("same_sic2", eq[(eq.sic_known_both == 1) & (eq.same_sic2 == 1)]),
                 ("different_state", eq[(eq.state_known_both == 1) & (eq.same_state == 0)]), ("same_state", eq[(eq.state_known_both == 1) & (eq.same_state == 1)]),
                 ("different_auditor", eq[eq.same_current_auditor == 0]), ("same_auditor", eq[eq.same_current_auditor == 1]),
                 ("different_sic2_state_auditor", eq[(eq.sic_known_both == 1) & (eq.state_known_both == 1) & (eq.same_sic2 == 0) & (eq.same_state == 0) & (eq.same_current_auditor == 0)])]:
    N3[lab] = {"pre_onset_gap_any": gap_fe(sub, "pre_onset_3y", "exposed"), "pre_onset_gap_recent": gap_fe(sub, "pre_onset_3y", "exposed5y"),
               "post_onset_gap_any": gap_fe(sub, "out_onset_3y", "exposed"), "pre_file_gap_any": gap_fe(sub, "pre_file_3y", "exposed")}
N3["specification"] = "linear probability model of the window outcome on the exposure indicator with formation-year fixed effects (reg(..., fe='by')); two-way clustered SE by origin and destination; one regression per partition"   # 2026-12-07 (round-5 V-A6 / round-6 V-MF7): the specification string the generators assert against
# post-registration addition (2026-12-02): same-minus-different contrasts with the SE that treats the two disjoint partitions as independent
# (they share firms through the two-way clusters, so this SE is approximate; the manuscript says so)
N3["contrasts_same_minus_different"] = {}
for kind, same_k, diff_k in [("sic2", "same_sic2", "different_sic2"), ("state", "same_state", "different_state"), ("auditor", "same_auditor", "different_auditor")]:
    for m in ("pre_onset_gap_any", "pre_onset_gap_recent", "post_onset_gap_any"):
        a, b = N3[same_k][m], N3[diff_k][m]; d = a["gap_pp"] - b["gap_pp"]; se = (a["se_pp"] ** 2 + b["se_pp"] ** 2) ** 0.5
        N3["contrasts_same_minus_different"][f"{kind}__{m}"] = {"diff_pp": round(d, 3), "se_pp": round(se, 3), "t": round(d / se, 2)}
OUT["N3_common_shock_partitions"] = N3

# ----------------------------------------------------------------------------------------------------------------------- N4 power: five-year windows; revelation lag
log("N4 five-year windows and revelation lag")
def onset_in(c, lo, hi): return int(any(lo <= bgn < hi for bgn, e, f in RP.get(c, ())))
def adverse_new_in(c, lo, hi):  # newly adverse opinion filed in [lo, hi): adverse and the previous opinion effective (or none)
    ops = IC.get(c, ()); prev = 0
    for f, a in ops:
        if lo <= f < hi and a == 1 and prev == 0: return 1
        prev = a
    return 0
def stacked_did(df, pre_col, post_col, x, fe="by"):
    """stacked pre/post rows per pair; coefficient on x*post with formation-year FE and formation-year x post FE; two-way clustered SE"""
    d = df[[pre_col, post_col, x, fe, "src", "dst"]].copy()
    pre = d.rename(columns={pre_col: "y"}).assign(post=0).drop(columns=[post_col]); post = d.rename(columns={post_col: "y"}).assign(post=1).drop(columns=[pre_col])
    st = pd.concat([pre, post], ignore_index=True); st["xpost"] = st[x] * st["post"]
    fed = pd.get_dummies(st[fe].astype(int), drop_first=True).astype(float); fexp = fed.mul(st["post"].values, axis=0).add_suffix("_post")
    X = np.column_stack([np.ones(len(st)), st[x].values, st["post"].values, st["xpost"].values, fed.values, fexp.values])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"pre_gap_pp": round(100 * float(b[1]), 3), "diff_in_gaps_pp": round(100 * float(b[3]), 3), "se_pp": round(100 * float(se[3]), 3), "t": round(float(b[3] / se[3]), 2), "n_pairs": int(len(df))}
eq5 = eq[eq.by <= 2020].copy()   # five post-formation years observable by end-2025
yr = pd.Timedelta(days=365)
for k in (3, 5):
    eq5[f"pre_onset_{k}y"] = [onset_in(d, t - k * yr, t) for d, t in zip(eq5.dst, eq5.birth)]
    eq5[f"post_onset_{k}y"] = [onset_in(d, t, t + k * yr) for d, t in zip(eq5.dst, eq5.birth)]
    eq5[f"pre_pooled_{k}y"] = [int(o or adverse_new_in(d, t - k * yr, t)) for o, d, t in zip(eq5[f"pre_onset_{k}y"], eq5.dst, eq5.birth)]
    eq5[f"post_pooled_{k}y"] = [int(o or adverse_new_in(d, t, t + k * yr)) for o, d, t in zip(eq5[f"post_onset_{k}y"], eq5.dst, eq5.birth)]
N4 = {"cohorts_formed_by_2020_pairs": int(len(eq5)), "windows": {}}
for k in (3, 5):
    for x in ["exposed", "exposed5y"]:
        N4["windows"][f"onset_{k}y_{x}"] = stacked_did(eq5, f"pre_onset_{k}y", f"post_onset_{k}y", x)
        N4["windows"][f"pooled_onset_or_new_adverse_icfr_{k}y_{x}"] = stacked_did(eq5, f"pre_pooled_{k}y", f"post_pooled_{k}y", x)
for x in ["exposed", "exposed5y"]:
    s3 = N4["windows"][f"onset_3y_{x}"]["se_pp"]; s5 = N4["windows"][f"onset_5y_{x}"]["se_pp"]
    N4["windows"][f"se_reduction_5y_vs_3y_{x}_pct"] = round(100 * (1 - s5 / s3), 1)
# revelation lag: begin-to-file, over all misstated periods with a begin date
lag = ((rest.file_date - rest.res_begin_date).dt.days / 365.25).dropna(); lag = lag[lag >= 0]
N4["revelation_lag_years"] = {"n": int(len(lag)), "median": round(float(lag.median()), 2), "p75": round(float(lag.quantile(0.75)), 2), "p90": round(float(lag.quantile(0.9)), 2),
                              "share_filed_within": {f"{k}y": round(float((lag <= k).mean()), 3) for k in (1, 2, 3, 5)}}
# implied observability of a three-year post window's onsets by the horizon, per formation cohort (onset uniform in window; filing lag drawn from the empirical lag)
lag_vals = lag.values
obs = {}
for coh in range(2004, 2023):
    t0c = pd.Timestamp(f"{coh}-07-01"); onsets_days = np.linspace(0, 3 * 365, 37)
    share = np.mean([(np.mean((t0c + pd.Timedelta(days=float(o)) + pd.to_timedelta(lag_vals * 365.25, unit="D") <= HORIZON))) for o in onsets_days])
    obs[str(coh)] = round(float(share), 3)
N4["share_of_3y_post_window_onsets_filed_by_horizon_by_cohort"] = obs
OUT["N4_power_and_revelation_lag"] = N4

# ----------------------------------------------------------------------------------------------------------------------- pre-registration check
log("pre-registration check")
chk = {}
r = N1["exposed5y_on_public_state_plus_undisclosed"]
chk["N1_filed_12m_recent_in_[3,8]"] = bool(3 <= r["coef_pp"]["dst_filed_12m"] <= 8)
chk["N1_icfr_adverse_recent_in_[2,8]"] = bool(2 <= r["coef_pp"]["dst_icfr_adverse"] <= 8)
chk["N1_undisclosed_recent_in_[2,8]"] = bool(2 <= r["coef_pp"]["dst_undisclosed_at_appt"] <= 8)
chk["N1_size_positive"] = bool(N1["exposed5y_on_public_state_plus_size"]["coef_pp"]["dst_size"] > 0)
# 2026-12-06 (module N8, MF8; PREREG_N8): the director-level ICFR coefficient with size held fixed
_r8 = OUT["N2_where_experienced_directors_go"]["dst_icfr_adverse_on_experienced_any_with_opinion_plus_size"]
chk8 = {"N8_icfr_any_plus_size_in_[-2.5,0]": bool(-2.5 <= _r8["coef_pp"]["experienced_any"] <= 0), "N8_icfr_size_coef_negative": bool(_r8["coef_pp"]["dst_size"] < 0),
        "N8_bugfirst_icfr_any_plus_size_in_[-6.2,2]": bool(-6.2 <= _r8["coef_pp"]["experienced_any"] <= 2)}
OUT["preregistration_check_N8"] = {"passed": int(sum(chk8.values())), "total": len(chk8), "items": chk8}   # kept apart from the module's own 16 items (Appendix B counts them separately)
chk["N2_filed_12m_on_experienced_recent_in_[2,6]"] = bool(2 <= N2["dst_filed_12m_on_experienced_recent"]["coef_pp"]["experienced_recent"] <= 6)
chk["N2_filed_36m_on_experienced_recent_in_[3,8]"] = bool(3 <= N2["dst_filed_36m_on_experienced_recent"]["coef_pp"]["experienced_recent"] <= 8)
chk["N3_pre_gap_different_sic2_in_[1,3]"] = bool(1 <= N3["different_sic2"]["pre_onset_gap_any"]["gap_pp"] <= 3)
chk["N3_pre_gap_different_state_in_[1,3]"] = bool(1 <= N3["different_state"]["pre_onset_gap_any"]["gap_pp"] <= 3)
chk["N3_pre_gap_different_auditor_in_[1,3]"] = bool(1 <= N3["different_auditor"]["pre_onset_gap_any"]["gap_pp"] <= 3)
chk["N4_se_reduction_any_in_[15,35]"] = bool(15 <= N4["windows"]["se_reduction_5y_vs_3y_exposed_pct"] <= 35)
chk["N4_median_lag_in_[1.5,2.5]"] = bool(1.5 <= N4["revelation_lag_years"]["median"] <= 2.5)
chk["N4_2020_2022_observable_in_[0.6,0.9]"] = bool(all(0.6 <= obs[str(c)] <= 0.9 for c in (2020, 2021, 2022)))
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
os.makedirs(A.out, exist_ok=True)
json.dump(OUT, open(f"{A.out}/N_sorting{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_sorting{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
