#!/usr/bin/env python3
"""
rebuild_n_observability.py — Module N7-E (2026-12-05, round-2 review request E): the share of a three-year post-formation window's misstatement onsets
that had been filed by the data horizon, computed with a lag distribution corrected for right truncation.

The lag L = filing date - misstated-period begin date is observed only for restatements that were filed by the horizon (2025-12-31): an onset at date b
is in the feed only if b + L <= H. Unfiled restatements are absent (right truncation), so the empirical lag distribution of filed restatements
under-represents long lags for recent onsets, and the observability share computed from it (module N4: 0.945 for the 2019 cohort) errs on the high side.
Estimator: the reverse-time product-limit estimator for right-truncated data (Lagakos, Barraj and De Gruttola 1988, Biometrika 75:515-523):
with truncation time T_i = H - b_i and observed lags L_i <= T_i, G(l) = prod_{l_j > l} (1 - d_j / n_j), d_j = number of observed lags equal to l_j,
n_j = #{i : L_i <= l_j <= T_i}; G estimates P(L <= l | L <= tau) with tau the largest truncation time, on a monthly grid.
Known-answer control: the empirical quantities must reproduce N_sorting N4 (median 1.62; shares 0.271/0.592/0.788/0.945; 2019 observability 0.945).
Pre-registered ranges: 30_R0_SN_2026-12/reviews/sn_focus/PREREG_N7_round2_requests_2026-12-05.md, section E.
Output: results_rebuild/N_observability{suffix}.json
Post-registration addition (2026-12-06, module N8-N2; round-5 review request N2; pre-registered in PREREG_N8_round5_requests_2026-12-06.md section N2):
the same lag distribution and the truncation-corrected cohort observability computed separately for the post-window onsets of EXPOSED and CLEAN destinations
(any and recent exposure) and by destination size tercile, and the mature-cohort (formed by 2019) pre/post comparison re-estimated with each pair's window
onset indicator divided by its group's corrected cohort observability (known-answer controls: the recomputed post-window onset indicator equals
pair_base out_onset_3y / pre_onset_3y for every pair; with all observabilities set to one the stacked estimate equals K_rebuild onset_formed_by_2019.did_onset).
"""
import argparse, json, os, sys, time
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
A = ap.parse_args(); D = A.data; SFX = A.suffix
HORIZON = pd.Timestamp("2025-12-31")

rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"])
rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON)]
lag = ((rest.file_date - rest.res_begin_date).dt.days / 365.25).dropna(); keep = lag >= 0           # as rebuild_n_sorting.py N4
L = lag[keep].values; B = rest.loc[lag.index[keep], "res_begin_date"].values
T = (HORIZON.to_datetime64() - B).astype("timedelta64[D]").astype(float) / 365.25                  # truncation time in years
assert (L <= T + 1e-9).all()
log(f"misstated periods with begin and filing dates: {len(L):,}; empirical median lag {np.median(L):.2f}")

# ---- empirical (known-answer control against N4)
NJ = json.load(open(f"{A.out}/N_sorting{SFX}.json"))["N4_power_and_revelation_lag"]
emp = {"n": int(len(L)), "median": round(float(np.median(L)), 2), "share_filed_within": {f"{k}y": round(float((L <= k).mean()), 3) for k in (1, 2, 3, 5)}}
ctrl = [("n", emp["n"], NJ["revelation_lag_years"]["n"]), ("median", emp["median"], NJ["revelation_lag_years"]["median"])] + [(f"share {k}y", emp["share_filed_within"][f"{k}y"], NJ["revelation_lag_years"]["share_filed_within"][f"{k}y"]) for k in (1, 2, 3, 5)]
for c, v, p in ctrl: log(f"  {'PASS' if abs(v - p) <= 0.0015 else 'FAIL'} {c}: {v} vs {p}")
assert all(abs(v - p) <= 0.0015 for c, v, p in ctrl), "empirical lag quantities do not reproduce N4"

# ---- reverse-time product-limit estimator on a monthly grid
grid = np.arange(0, np.ceil(T.max() * 12) + 1) / 12.0                                              # months, in years
Lm = np.ceil(L * 12) / 12.0; Tm = np.floor(T * 12) / 12.0                                           # observed lag rounded up to the month, truncation time down
Lm = np.minimum(Lm, Tm)                                                                             # a lag rounded past its own truncation time stays observable
G = np.ones(len(grid))                                                                              # G(l) = P(L <= l | L <= tau)
# work from the top of the grid downwards: G(l) = prod_{l_j > l} (1 - d_j / n_j)
order = np.argsort(Lm); Ls = Lm[order]; Ts = Tm[order]
uniq = np.unique(Ls)
prod = 1.0; Gvals = {}
for lj in uniq[::-1]:
    dj = int((Ls == lj).sum()); nj = int(((Ls <= lj) & (Ts >= lj)).sum())
    Gvals[lj] = prod                                                                                # G just below the mass points above lj ... computed as running product
    prod *= (1 - dj / nj) if nj > 0 else 1.0
# G(l) for grid l: product over mass points lj > l
def Gfun(l):
    mask = uniq > l + 1e-12
    if not mask.any(): return 1.0
    val = 1.0
    for lj in uniq[mask]:
        dj = int((Ls == lj).sum()); nj = int(((Ls <= lj) & (Ts >= lj)).sum()); val *= (1 - dj / nj)
    return val
# vectorised: cumulative product from the top
dj_all = np.array([int((Ls == lj).sum()) for lj in uniq]); nj_all = np.array([int(((Ls <= lj) & (Ts >= lj)).sum()) for lj in uniq])
fac = 1 - dj_all / np.maximum(nj_all, 1)
cum_from_top = np.cumprod(fac[::-1])[::-1]                                                          # cum_from_top[k] = prod_{j >= k} fac_j
def Gvec(l):
    k = np.searchsorted(uniq, l + 1e-12, side="right")                                             # first mass point > l
    return cum_from_top[k] if k < len(uniq) else 1.0
Gg = np.array([Gvec(l) for l in grid])
emp_cdf = np.array([(L <= l).mean() for l in grid])
corr = {"method": "reverse-time product-limit estimator for right-truncated lags (Lagakos, Barraj and De Gruttola 1988), monthly grid; estimates P(L <= l | L <= max truncation time)",
        "max_truncation_years": round(float(T.max()), 2),
        "median": round(float(grid[np.argmax(Gg >= 0.5)]), 2), "p75": round(float(grid[np.argmax(Gg >= 0.75)]), 2), "p90": round(float(grid[np.argmax(Gg >= 0.9)]), 2),
        "share_filed_within": {f"{k}y": round(float(Gg[np.argmin(np.abs(grid - k))]), 3) for k in (1, 2, 3, 5)}}
log(f"corrected median {corr['median']}, shares {corr['share_filed_within']}")
for k in (1, 2, 3, 5):
    assert corr["share_filed_within"][f"{k}y"] <= emp["share_filed_within"][f"{k}y"] + 1e-9, "a corrected share exceeds the empirical one (bug-first boundary)"

# ---- observability of a three-year post window's onsets, per formation cohort, under both distributions (as N4: onsets uniform over the window)
def observability(cdf_fun, coh):
    t0c = pd.Timestamp(f"{coh}-07-01"); onsets = [t0c + pd.Timedelta(days=float(o)) for o in np.linspace(0, 3 * 365, 37)]
    avail = [(HORIZON - o).days / 365.25 for o in onsets]
    return float(np.mean([cdf_fun(a) for a in avail]))
emp_fun = lambda a: float((L <= a).mean()); cor_fun = lambda a: float(Gvec(a)) if a < grid[-1] else 1.0
obs_emp = {str(c): round(observability(emp_fun, c), 3) for c in range(2004, 2023)}
obs_cor = {str(c): round(observability(cor_fun, c), 3) for c in range(2004, 2023)}
for c in (2019, 2020, 2021, 2022):
    assert abs(obs_emp[str(c)] - NJ["share_of_3y_post_window_onsets_filed_by_horizon_by_cohort"][str(c)]) <= 0.0015, ("N4 observability not reproduced", c)
log(f"observability 2019: empirical {obs_emp['2019']}, corrected {obs_cor['2019']}; 2020-2022 corrected {obs_cor['2020']}, {obs_cor['2021']}, {obs_cor['2022']}")
latest_ge_85 = max(int(c) for c, v in obs_cor.items() if v >= 0.85)
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "empirical": emp, "truncation_corrected": corr,
       "observability_by_cohort_empirical": obs_emp, "observability_by_cohort_corrected": obs_cor, "latest_cohort_with_corrected_observability_ge_0.85": latest_ge_85,
       "known_answer_controls": [{"control": c, "recomputed": v, "published": p, "pass": True} for c, v, p in ctrl]}
chk = {"E_corrected_median_in_[1.7,2.1]": bool(1.7 <= corr["median"] <= 2.1), "E_share_5y_in_[0.88,0.93]": bool(0.88 <= corr["share_filed_within"]["5y"] <= 0.93),
       "E_obs_2019_in_[0.86,0.93]": bool(0.86 <= obs_cor["2019"] <= 0.93), "E_obs_2020_2022_in_[0.45,0.85]": bool(all(0.45 <= obs_cor[str(c)] <= 0.85 for c in (2020, 2021, 2022))),
       "E_bugfirst_obs_2019_in_[0.75,empirical]": bool(0.75 <= obs_cor["2019"] <= obs_emp["2019"])}
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
# ============================================================================================================== module N8-N2 (2026-12-06): by exposure group
log("N8-N2: lag distribution and observability by exposure group")
from collections import defaultdict
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy().reset_index(drop=True)
rest2 = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"]); rest2["cik"] = norm_cik(rest2.company_fkey)
rest2 = rest2[rest2.file_date.notna() & (rest2.file_date <= HORIZON) & rest2.res_begin_date.notna()]
RO = defaultdict(list)
for c, b_, f_ in zip(rest2.cik, rest2.res_begin_date, rest2.file_date): RO[c].append((b_, f_))
W3 = pd.Timedelta(days=3 * 365)
post_rows, pre_rows = [], []
post_any, pre_any = np.zeros(len(eq), int), np.zeros(len(eq), int)
for i, (d_, t_) in enumerate(zip(eq.dst, eq.birth)):
    hi = min(t_ + W3, HORIZON)
    for b_, f_ in RO.get(d_, ()):
        if t_ <= b_ <= hi: post_rows.append((i, b_, f_)); post_any[i] = 1
        if t_ - W3 <= b_ < t_: pre_rows.append((i, b_, f_)); pre_any[i] = 1
assert (post_any == eq.out_onset_3y.astype(int).values).all() and (pre_any == eq.pre_onset_3y.astype(int).values).all(), "recomputed window onset indicators must equal pair_base out_onset_3y / pre_onset_3y (module K definition: begin in [t, min(t+3y, horizon)] / [t-3y, t))"
log(f"  known-answer control: window onset indicators reproduce pair_base for all {len(eq):,} pairs; post-window onsets {len(post_rows):,}, pre-window {len(pre_rows):,}")
# destination size as rebuild_n_sorting.py:101-120 (log assets in the latest of t-1, t-2, t with assets > 0)
cw = pd.read_csv(f"{D}/cik_gvkey_crosswalk.csv", dtype=str); cw["cik"] = norm_cik(cw["company_fkey"]); cw["gvkey"] = cw["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cw = cw.drop_duplicates("cik")[["cik", "gvkey"]]
cpf = pd.read_csv(f"{D}/compustat_financials.csv"); cpf["gvkey"] = cpf["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cpf = cpf[cpf["assets"] > 0]
sz = cpf.merge(cw, on="gvkey").assign(size=lambda d: np.log(d["assets"]))[["cik", "year", "size"]]; SZ = {(c, int(y)): s for c, y, s in zip(sz.cik, sz.year, sz["size"])}
def size_before(c, t_):
    for y in (t_.year - 1, t_.year - 2, t_.year):
        if (c, y) in SZ: return SZ[(c, y)]
    return np.nan
eq["dst_size"] = [size_before(d_, t_) for d_, t_ in zip(eq.dst, eq.birth)]
on = pd.DataFrame(post_rows, columns=["i", "begin", "file"]); on["L"] = (on.file - on.begin).dt.days / 365.25; on["T"] = (HORIZON - on.begin).dt.days / 365.25
on = on[on.L >= 0]; on["exposed"] = eq.exposed.values[on.i].astype(int); on["exposed5y"] = eq.exposed5y.values[on.i].astype(int); on["dst_size"] = eq.dst_size.values[on.i]
linked = on.dst_size.notna(); q1, q2 = on.loc[linked, "dst_size"].quantile([1 / 3, 2 / 3]).values
on["size_tercile"] = np.where(~linked, 0, np.where(on.dst_size <= q1, 1, np.where(on.dst_size <= q2, 2, 3)))
def pl_fit(Lv, Tv):
    """reverse-time product-limit estimator (as above) on a monthly grid; returns (cdf function on years, median, shares)"""
    Lm_ = np.minimum(np.ceil(Lv * 12) / 12.0, np.floor(Tv * 12) / 12.0); u = np.unique(Lm_)
    dj = np.array([int((Lm_ == lj).sum()) for lj in u]); nj = np.array([int(((Lm_ <= lj) & (np.floor(Tv * 12) / 12.0 >= lj)).sum()) for lj in u])
    cum = np.cumprod((1 - dj / np.maximum(nj, 1))[::-1])[::-1]
    def G(l):
        k = np.searchsorted(u, l + 1e-12, side="right"); return float(cum[k]) if k < len(u) else 1.0
    gr = np.arange(0, np.ceil(Tv.max() * 12) + 1) / 12.0; Gg_ = np.array([G(l) for l in gr])
    return G, {"median": round(float(gr[np.argmax(Gg_ >= 0.5)]), 2), "share_filed_within": {f"{k}y": round(G(float(k)), 3) for k in (1, 2, 3, 5)}}
def group_stats(sub):
    Lv, Tv = sub.L.values, sub["T"].values
    G, cor_ = pl_fit(Lv, Tv)
    obs_c = {str(c): round(observability(lambda a: G(a), c), 3) for c in range(2004, 2023)}
    return {"n_onsets": int(len(sub)), "n_pairs": int(sub.i.nunique()), "empirical": {"median": round(float(np.median(Lv)), 2), "share_filed_within": {f"{k}y": round(float((Lv <= k).mean()), 3) for k in (1, 2, 3, 5)}},
            "truncation_corrected": cor_, "observability_by_cohort_corrected": obs_c}, G
GRP = {}; GF = {}
GRP["pooled_post_window_onsets"], GF["pooled"] = group_stats(on)
# Amendment N2' (2026-12-06): the feed-wide lag distribution restricted to onsets from 2004 on — the onset era of the paper's cohorts. The first control
# (pooled post-window value within 0.02 of the all-onset feed-wide 0.937) failed at 0.984; the lag has fallen across onset eras (median 3.2 years for onsets
# before 2000, 1.3 for 2012-2019) and 23.5 percent of the feed's lag observations begin before 2004, so the all-onset distribution understates the
# observability of post-2004 cohorts. Both versions are stored; the all-onset figures above stay as published.
B_all = pd.to_datetime(B); m04 = B_all >= pd.Timestamp("2004-01-01")
G04, cor04 = pl_fit(L[m04], T[m04]); obs04 = {str(c): round(observability(G04, c), 3) for c in range(2004, 2023)}
emp04 = {"n": int(m04.sum()), "median": round(float(np.median(L[m04])), 2), "share_filed_within": {f"{k}y": round(float((L[m04] <= k).mean()), 3) for k in (1, 2, 3, 5)}}
for k in (1, 2, 3, 5): assert cor04["share_filed_within"][f"{k}y"] <= emp04["share_filed_within"][f"{k}y"] + 1e-9, "bug-first: a corrected share above the empirical one (onsets from 2004 on)"
assert obs04["2019"] >= obs_cor["2019"], "bug-first: the 2004-on observability should not be below the all-onset one"
dst_set = set(eq.dst); m04d = m04 & np.array([c in dst_set for c in rest.loc[lag.index[keep], "company_fkey"].pipe(norm_cik)])
G04d, cor04d = pl_fit(L[m04d], T[m04d]); obs04d = {str(c): round(observability(G04d, c), 3) for c in (2019, 2020, 2021, 2022)}
OUT["onsets_from_2004_on"] = {"why": "the onset era of the paper's cohorts; the all-onset distribution includes pre-2004 misstated periods with much longer lags (Amendment N2', 2026-12-06)",
                              "lag_by_onset_era_median_years_all_feed": {k_: round(float(np.median(L[(B_all >= pd.Timestamp(f"{a_}-01-01")) & (B_all < pd.Timestamp(f"{b_}-01-01"))])), 2) for k_, a_, b_ in (("before_2000", 1900, 2000), ("2000_2003", 2000, 2004), ("2004_2011", 2004, 2012), ("2012_2019", 2012, 2020), ("2020_2025", 2020, 2026))},
                              "share_of_feed_lag_observations_before_2004": round(float((~m04).mean()), 4),
                              "empirical": emp04, "truncation_corrected": cor04, "observability_by_cohort_corrected": obs04,
                              "destination_firms_only": {"n": int(m04d.sum()), "truncation_corrected": cor04d, "observability_by_cohort_corrected": obs04d},
                              "latest_cohort_with_corrected_observability_ge_0.85": max(int(c) for c, v in obs04.items() if v >= 0.85)}
log(f"  onsets from 2004 on: n {emp04['n']:,}; corrected median {cor04['median']}; observability 2019 {obs04['2019']}, 2020 {obs04['2020']}, 2021 {obs04['2021']}, 2022 {obs04['2022']} (destination firms: 2019 {obs04d['2019']})")
assert abs(GRP["pooled_post_window_onsets"]["observability_by_cohort_corrected"]["2019"] - obs04d["2019"]) <= 0.02, ("pooled post-window onsets' corrected 2019 observability should be within 0.02 of the feed-wide 2004-on value for destination firms", GRP["pooled_post_window_onsets"]["observability_by_cohort_corrected"]["2019"], obs04d["2019"])
for lab, col in (("any", "exposed"), ("recent", "exposed5y")):
    for v, nm in ((1, "exposed"), (0, "clean")):
        GRP[f"{lab}__{nm}"], GF[f"{lab}__{nm}"] = group_stats(on[on[col] == v])
for k_ in (1, 2, 3):
    GRP[f"size_tercile_{k_}"], GF[f"size_tercile_{k_}"] = group_stats(on[on.size_tercile == k_])
GRP["size_tercile_cuts_log_assets"] = [round(float(q1), 3), round(float(q2), 3)]; GRP["share_of_post_onsets_with_size"] = round(float(linked.mean()), 4)
for lab in ("any", "recent"):
    e_, c_ = GRP[f"{lab}__exposed"], GRP[f"{lab}__clean"]
    GRP[f"{lab}__exposed_minus_clean"] = {"corrected_median_years": round(e_["truncation_corrected"]["median"] - c_["truncation_corrected"]["median"], 2),
                                         "corrected_observability_2019": round(e_["observability_by_cohort_corrected"]["2019"] - c_["observability_by_cohort_corrected"]["2019"], 3)}
log("  " + "; ".join(f"{g}: n {GRP[g]['n_onsets']}, corrected median {GRP[g]['truncation_corrected']['median']}, obs2019 {GRP[g]['observability_by_cohort_corrected']['2019']}" for g in GRP if isinstance(GRP[g], dict) and "n_onsets" in GRP[g]))
# ---- reweighted mature-cohort comparison (cohorts formed by 2019): each window indicator divided by its group's corrected observability for that cohort and window
def twoway_ols(y, X, g1, g2):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))
def did_w(df, pre, post, exp, w_pre, w_post):
    st = pd.concat([df.assign(y=df[pre] * w_pre, post=0), df.assign(y=df[post] * w_post, post=1)], ignore_index=True)
    X = np.column_stack([np.ones(len(st)), st[exp], st["post"], st[exp] * st["post"]]); b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"pre_gap_pp": round(100 * b[1], 3), "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "upper_limit_pp": round(100 * (b[3] + 1.645 * se[3]), 3)}
def pre_observability(G, coh):   # onsets spread evenly over the three-year PRE window ending 1 July of the cohort year
    t0c = pd.Timestamp(f"{coh}-07-01"); onsets = [t0c - pd.Timedelta(days=float(o)) for o in np.linspace(1, 3 * 365, 37)]
    return float(np.mean([G((HORIZON - o).days / 365.25) for o in onsets]))
mat = eq[eq.by <= 2019].copy(); KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["onset_formed_by_2019"]
RW = {"n_pairs": int(len(mat))}
for lab, col, kkey in (("any", "exposed", "did_onset"), ("recent", "exposed5y", "recent_did_onset")):
    ones = np.ones(len(mat))
    ctrl = did_w(mat, "pre_onset_3y", "out_onset_3y", col, ones, ones)
    assert abs(ctrl["diff_in_gaps_pp"] - KJ[kkey]["diff_in_gaps_pp"]) < 0.0015 and abs(ctrl["pre_gap_pp"] - KJ[kkey]["pre_gap_pp"]) < 0.0015 and abs(ctrl["se_pp"] - KJ[kkey]["se_pp"]) < 0.0015, ("known-answer control: unweighted stacked estimate must equal K_rebuild", lab, ctrl, KJ[kkey])
    Ge, Gc = GF[f"{lab}__exposed"], GF[f"{lab}__clean"]
    o_post = np.array([(observability(Ge, by_) if x_ == 1 else observability(Gc, by_)) for by_, x_ in zip(mat.by, mat[col])])
    o_pre = np.array([(pre_observability(Ge, by_) if x_ == 1 else pre_observability(Gc, by_)) for by_, x_ in zip(mat.by, mat[col])])
    o_post_pooled = np.array([observability(GF["pooled"], by_) for by_ in mat.by]); o_pre_pooled = np.array([pre_observability(GF["pooled"], by_) for by_ in mat.by])
    grp = did_w(mat, "pre_onset_3y", "out_onset_3y", col, 1 / o_pre, 1 / o_post); pooled = did_w(mat, "pre_onset_3y", "out_onset_3y", col, 1 / o_pre_pooled, 1 / o_post_pooled)
    RW[lab] = {"unweighted_control": ctrl, "published": {k: KJ[kkey][k] for k in ("pre_gap_pp", "diff_in_gaps_pp", "se_pp")},
               "reweighted_group_observability": grp, "reweighted_pooled_observability": pooled,
               "shift_of_change_group_vs_unweighted_pp": round(grp["diff_in_gaps_pp"] - ctrl["diff_in_gaps_pp"], 3), "shift_of_change_group_vs_pooled_pp": round(grp["diff_in_gaps_pp"] - pooled["diff_in_gaps_pp"], 3),
               "shift_of_upper_limit_group_vs_unweighted_pp": round(grp["upper_limit_pp"] - (ctrl["diff_in_gaps_pp"] + 1.645 * ctrl["se_pp"]), 3),
               "mean_post_observability_exposed_clean": [round(float(o_post[mat[col].values == 1].mean()), 4), round(float(o_post[mat[col].values == 0].mean()), 4)],
               "mean_pre_observability_exposed_clean": [round(float(o_pre[mat[col].values == 1].mean()), 4), round(float(o_pre[mat[col].values == 0].mean()), 4)]}
    log(f"  reweighted mature comparison ({lab}): change {ctrl['diff_in_gaps_pp']:+.3f} -> group-observability {grp['diff_in_gaps_pp']:+.3f} (SE {grp['se_pp']:.3f}; pooled-observability {pooled['diff_in_gaps_pp']:+.3f}); upper limit shift {RW[lab]['shift_of_upper_limit_group_vs_unweighted_pp']:+.3f}")
OUT["by_group_N8"] = {"units": "destination misstated-period onsets in the three-year post window of appointment-direction pairs formed 2004-2022 (one row per pair x onset); lag = filing minus begin, years; truncation time = horizon minus begin", "groups": GRP, "reweighted_mature_cohorts_formed_by_2019": RW}
md_any = GRP["any__exposed_minus_clean"]["corrected_median_years"]; md_rec = GRP["recent__exposed_minus_clean"]["corrected_median_years"]
meds = [GRP[g]["truncation_corrected"]["median"] for g in GRP if isinstance(GRP[g], dict) and "n_onsets" in GRP[g]]
obs19 = [GRP[g]["observability_by_cohort_corrected"]["2019"] for g in GRP if isinstance(GRP[g], dict) and "n_onsets" in GRP[g]]
emp19 = [GRP[g]["empirical"] for g in GRP if isinstance(GRP[g], dict) and "n_onsets" in GRP[g]]
ter = [GRP[f"size_tercile_{k_}"]["truncation_corrected"]["median"] for k_ in (1, 2, 3)]
chk8 = {"N2_exposed_minus_clean_median_within_0.3y_any": bool(abs(md_any) < 0.3), "N2_exposed_minus_clean_median_within_0.3y_recent": bool(abs(md_rec) < 0.3),
        "N2_group_obs_2019_in_[0.90,0.96]": bool(all(0.90 <= v <= 0.96 for v in obs19)),
        "N2_shift_below_0.3pp_any": bool(abs(RW["any"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.3), "N2_shift_below_0.3pp_recent": bool(abs(RW["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.3),
        "N2_size_tercile_medians_within_0.4y": bool(max(ter) - min(ter) <= 0.4),
        "N2_bugfirst_group_medians_in_[1.0,3.0]": bool(all(1.0 <= m <= 3.0 for m in meds)), "N2_bugfirst_group_obs_2019_in_[0.80,1.00]": bool(all(0.80 <= v <= 1.0 for v in obs19)),
        "N2_bugfirst_shift_below_1pp": bool(all(abs(RW[l_]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 1.0 for l_ in ("any", "recent"))),
        # Amendment N2' (written before the amended run; the 2019 value was seen in the diagnostic and is not checked)
        "N2p_obs_2020_from_2004_in_[0.90,0.96]": bool(0.90 <= obs04["2020"] <= 0.96), "N2p_obs_2021_from_2004_in_[0.80,0.90]": bool(0.80 <= obs04["2021"] <= 0.90),
        "N2p_obs_2022_from_2004_in_[0.60,0.80]": bool(0.60 <= obs04["2022"] <= 0.80), "N2p_corrected_median_from_2004_in_[1.3,1.5]": bool(1.3 <= cor04["median"] <= 1.5)}
OUT["preregistration_check_N8"] = {"passed": int(sum(chk8.values())), "total": len(chk8), "items": chk8}
log(f"N8-N2 pre-registration {OUT['preregistration_check_N8']['passed']}/{len(chk8)}: " + ", ".join(k for k, v in chk8.items() if not v))
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_observability{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_observability{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}; latest cohort with corrected observability >= 0.85: {latest_ge_85}")
