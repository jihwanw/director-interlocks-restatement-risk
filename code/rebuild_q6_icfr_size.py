#!/usr/bin/env python3
"""rebuild_q6_icfr_size.py — Module Q6 (2026-12-30): the internal-control pre-formation gap with destination size held fixed.
Pre-specified in prereg/PREREG_Q6_icfr_size_2026-12-30.md (sha256 56c35407…) before the first run. Estimators and the internal-control
windows are copied verbatim from rebuild_m_icfr.py (lines 13-70); size_before from rebuild_q3_followups.py. Output: results_rebuild/Q6_icfr_size{suffix}.json
"""
import argparse, json, os, time
from collections import defaultdict
import numpy as np, pandas as pd
from linearmodels.panel import PanelOLS

ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); A = ap.parse_args(); SUFFIX = A.suffix
T0 = time.time()
def log(m): print(f"[{time.time()-T0:7.1f}s] {m}", flush=True)
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")
HORIZON = pd.Timestamp("2025-12-31"); D3 = pd.Timedelta(days=3 * 365); D5 = pd.Timedelta(days=5 * 365)

# ------------------------------------------------------------------ estimators (as in modules K/L)
def twoway_ols(y, X, g1, g2):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.pinv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.maximum(np.diag(V), 0))
def gap(df, out, exp, c1="src", c2="dst"):
    X = np.column_stack([np.ones(len(df)), df[exp].values]); b, se = twoway_ols(df[out].values, X, df[c1].values, df[c2].values)
    return {"exposed_rate": round(float(df.loc[df[exp] == 1, out].mean()), 4) if (df[exp] == 1).any() else None, "clean_rate": round(float(df.loc[df[exp] == 0, out].mean()), 4),
            "diff_pp": round(100 * b[1], 3), "se_pp": round(100 * se[1], 3), "t": round(float(b[1] / se[1]), 2) if se[1] > 0 else None, "n_rows": int(len(df)), "n_exposed_rows": int(df[exp].sum())}
def did(df, pre, post, exp, c1="src", c2="dst", yfe=False):
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    cols = [np.ones(len(st)), st[exp].values, st["post"].values, (st[exp] * st["post"]).values]
    if yfe:
        yd = pd.get_dummies(st["by"].astype(int), drop_first=True).astype(float).values; cols += [yd, yd * st["post"].values[:, None]]
    X = np.column_stack(cols); b, se = twoway_ols(st["y"].values, X, st[c1].values, st[c2].values)
    return {"pre_gap_pp": round(100 * b[1], 3), "se_pre_pp": round(100 * se[1], 3), "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2) if se[3] > 0 else None,
            "controls": ["formation-year FE + formation-year x post FE"] if yfe else []}

# ------------------------------------------------------------------ data
base = pd.read_csv(f"data/pair_base_k{SUFFIX}.csv", dtype={"src": str, "dst": str}, parse_dates=["birth", "death"])
eq = base[(base.src_is_origin.astype(str) == "True") & (base.by <= 2022)].copy(); log(f"pairs: appointment direction, formed <= 2022: {len(eq):,}")
ic = pd.read_csv("data/sox404_icfr_wrds_2026-10-13.csv.gz", parse_dates=["fye_ic_op", "file_date"], low_memory=False)
ic["cik"] = norm_cik(ic.company_fkey); ic = ic[ic.ic_is_effective.isin(["Y", "N"]) & ic.fye_ic_op.notna()]
fy = ic.groupby(["cik", "fye_ic_op"]).agg(adverse=("ic_is_effective", lambda s: int((s == "N").any())), fy=("fy_ic_op", "first")).reset_index().sort_values(["cik", "fye_ic_op"])
fy["prev_adverse"] = fy.groupby("cik")["adverse"].shift(1); fy["new_adverse"] = ((fy.adverse == 1) & (fy.prev_adverse == 0)).astype(int)
FYE = defaultdict(list)   # cik -> [(fye, adverse, new_adverse)]
for c_, d_, a_, n_ in zip(fy.cik, fy.fye_ic_op, fy.adverse, fy.new_adverse): FYE[c_].append((d_, int(a_), int(n_)))
log(f"ICFR firm-fiscal-years: {len(fy):,} ({fy.cik.nunique():,} firms); adverse share {fy.adverse.mean():.3f}; new-adverse share {fy.new_adverse.mean():.3f}")
def win(cik, lo, hi, kind):
    rows = [r for r in FYE.get(cik, ()) if lo <= r[0] < hi]
    if not rows: return None
    return int(any(r[1] for r in rows)) if kind == "adverse" else int(any(r[2] for r in rows))
def n_op(cik, lo, hi): return sum(1 for r in FYE.get(cik, ()) if lo <= r[0] < hi)
b_ = eq.birth
eq["pre_adv"] = [win(d, b - D3, b, "adverse") for d, b in zip(eq.dst, b_)]; eq["post_adv"] = [win(d, b, min(b + D3, HORIZON), "adverse") for d, b in zip(eq.dst, b_)]
eq["pre_new"] = [win(d, b - D3, b, "new") for d, b in zip(eq.dst, b_)]; eq["post_new"] = [win(d, b, min(b + D3, HORIZON), "new") for d, b in zip(eq.dst, b_)]
eq["n_pre_op"] = [n_op(d, b - D3, b) for d, b in zip(eq.dst, b_)]; eq["n_post_op"] = [n_op(d, b, min(b + D3, HORIZON)) for d, b in zip(eq.dst, b_)]
# origin ICFR exposure: adverse opinion at the origin before the tie / within five years before
def any_adv_before(cik, t, years=None):
    rows = [r for r in FYE.get(cik, ()) if r[0] < t and (years is None or r[0] >= t - pd.Timedelta(days=365 * years))]; return int(any(r[1] for r in rows))
eq["icfr_exposed"] = [any_adv_before(s, b) for s, b in zip(eq.src, b_)]; eq["icfr_exposed5y"] = [any_adv_before(s, b, 5) for s, b in zip(eq.src, b_)]
eq["src_has_icfr_before"] = [int(any(r[0] < b for r in FYE.get(s, ()))) for s, b in zip(eq.src, b_)]
cov = eq[(eq.n_pre_op > 0) & (eq.n_post_op > 0)].copy()

# ------------------------------------------------------------------ destination and origin size (as rebuild_q3_followups.py)
def did_x(df, pre, post, exp, xs):   # did with formation-year effects plus covariates and their interactions with post (same estimator)
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    yd = pd.get_dummies(st["by"].astype(int), drop_first=True).astype(float).values
    cols = [np.ones(len(st)), st[exp].values, st["post"].values, (st[exp] * st["post"]).values] + [st[x].values for x in xs] + [(st[x] * st["post"]).values for x in xs] + [yd, yd * st["post"].values[:, None]]
    X = np.column_stack(cols); b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"pre_gap_pp": round(100 * b[1], 3), "se_pre_pp": round(100 * se[1], 3), "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2) if se[3] > 0 else None,
            "ci95_pre_pp": [round(100 * (b[1] - 1.96 * se[1]), 2), round(100 * (b[1] + 1.96 * se[1]), 2)], "controls": ["formation-year FE + formation-year x post FE"] + [f"{x} (+ x post)" for x in xs], "n_rows": int(len(df))}
cw = pd.read_csv("data/cik_gvkey_crosswalk.csv", dtype=str); cw["cik"] = norm_cik(cw["company_fkey"]); cw["gvkey"] = cw["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cw = cw.drop_duplicates("cik")[["cik", "gvkey"]]
cp = pd.read_csv("data/compustat_financials.csv"); cp["gvkey"] = cp["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cp = cp[cp["assets"] > 0]
sz = cp.merge(cw, on="gvkey").assign(size=lambda d: np.log(d["assets"]))[["cik", "year", "size"]]
SZ = {(c, int(y)): s for c, y, s in zip(sz.cik, sz.year, sz["size"])}
def size_before(c, t):
    for y in (t.year - 1, t.year - 2, t.year):
        if (c, y) in SZ: return SZ[(c, y)]
    return np.nan
cov["dst_n"] = norm_cik(cov["dst"]).values; cov["src_n"] = norm_cik(cov["src"]).values
cov["dst_size"] = [size_before(d, t) for d, t in zip(cov.dst_n, cov.birth)]; cov["src_size"] = [size_before(s, t) for s, t in zip(cov.src_n, cov.birth)]

# ------------------------------------------------------------------ known answers
MJ = json.load(open(f"results_rebuild/M_icfr{SUFFIX}.json")); M1 = MJ["M1_pairs_covered"]["exposed"]["adverse"]
k2 = did(cov, "pre_adv", "post_adv", "exposed"); k3 = did(cov, "pre_adv", "post_adv", "exposed", yfe=True)
KA = {"K1_n_covered": {"found": int(len(cov)), "stored": MJ["coverage"]["pairs_with_opinion_in_both_windows"], "pass": bool(int(len(cov)) == MJ["coverage"]["pairs_with_opinion_in_both_windows"])},
      "K2_pre_gap_unadjusted": {"found": k2["pre_gap_pp"], "stored": M1["did"]["pre_gap_pp"], "pass": bool(abs(k2["pre_gap_pp"] - M1["did"]["pre_gap_pp"]) <= 0.005)},
      "K3_pre_gap_cohortFE": {"found": k3["pre_gap_pp"], "stored": M1["did_cohortFE"]["pre_gap_pp"], "pass": bool(abs(k3["pre_gap_pp"] - M1["did_cohortFE"]["pre_gap_pp"]) <= 0.005)}}
log("known answers: " + json.dumps({k: v["pass"] for k, v in KA.items()}))
OUTQ = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SUFFIX, "prereg": "prereg/PREREG_Q6_icfr_size_2026-12-30.md (sha256 56c35407…)", "known_answers": KA}
if not all(v["pass"] for v in KA.values()):
    OUTQ["status"] = "STOPPED: known-answer control failed"; json.dump(OUTQ, open(f"results_rebuild/Q6_icfr_size{SUFFIX}.json", "w"), indent=1); raise SystemExit(1)

# ------------------------------------------------------------------ Q6 estimates
s1 = cov[cov.dst_size.notna()].copy(); s2 = cov[cov.dst_size.notna() & cov.src_size.notna()].copy()
OUTQ.update({"n_covered": int(len(cov)), "n_dst_size": int(len(s1)), "n_both_sizes": int(len(s2)), "share_dst_size": round(len(s1) / len(cov), 4),
             "mean_dst_size": {"exposed": round(float(s1.loc[s1.exposed == 1, "dst_size"].mean()), 3), "unexposed": round(float(s1.loc[s1.exposed == 0, "dst_size"].mean()), 3)}})
for ex in ("exposed", "exposed5y"):
    OUTQ[ex] = {"size_sample_fe": did_x(s1, "pre_adv", "post_adv", ex, []), "size_sample_fe_dst_size": did_x(s1, "pre_adv", "post_adv", ex, ["dst_size"]),
                "both_sizes_fe": did_x(s2, "pre_adv", "post_adv", ex, []), "both_sizes_fe_both_sizes": did_x(s2, "pre_adv", "post_adv", ex, ["dst_size", "src_size"])}
    log(f"{ex}: size sample FE {OUTQ[ex]['size_sample_fe']['pre_gap_pp']:+.3f}; + dst size {OUTQ[ex]['size_sample_fe_dst_size']['pre_gap_pp']:+.3f} ({OUTQ[ex]['size_sample_fe_dst_size']['se_pre_pp']:.3f}); both sizes {OUTQ[ex]['both_sizes_fe_both_sizes']['pre_gap_pp']:+.3f}")
a = OUTQ["exposed"]; cells = [v for e in ("exposed", "exposed5y") for v in OUTQ[e].values()]
items = {"Q61a_any_in_[-7.5,-4.5]": bool(-7.5 <= a["size_sample_fe"]["pre_gap_pp"] <= -4.5), "Q61b_any_in_[-5.0,-1.0]": bool(-5.0 <= a["size_sample_fe_dst_size"]["pre_gap_pp"] <= -1.0),
         "BUG_abs_le_15_and_se_in_[0.5,2.5]": bool(all(abs(v["pre_gap_pp"]) <= 15 and 0.5 <= v["se_pre_pp"] <= 2.5 for v in cells))}
OUTQ["preregistration_check"] = {"items": items, "passed": int(sum(items.values())), "total": len(items)}
lo, hi = a["size_sample_fe_dst_size"]["ci95_pre_pp"]; OUTQ["reading_rule_outcome"] = 1 if lo <= 0 <= hi else 2
json.dump(OUTQ, open(f"results_rebuild/Q6_icfr_size{SUFFIX}.json", "w"), indent=1)
log(f"prereg {OUTQ['preregistration_check']['passed']}/{OUTQ['preregistration_check']['total']}; reading rule {OUTQ['reading_rule_outcome']}")
