#!/usr/bin/env python3
"""rebuild_q7_round13_contrasts.py — Module Q7 (2026-12-30): contrasts requested in review round 13. Pre-specified in
prereg/PREREG_Q7_round13_contrasts_2026-12-30.md (sha256 3391ba6a…) before the first run. Code copied verbatim from rebuild_q5_histsic_baseline.py
(estimators, historical codes), rebuild_m_icfr.py lines 46-70 (internal-control windows), rebuild_n_iref.py (carrier_contrast, outcome as argument)
and rebuild_k_timing.py (did_fe_triple). Output: results_rebuild/Q7_round13_contrasts{suffix}.json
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

# ----------------------------------------------------------------------------------------------------------------------- inputs
log("read inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str})
pb["src"] = norm_cik(pb["src"]); pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
log(f"appointment-direction pairs formed by 2022: {len(eq):,}")
sic = pd.read_csv(f"{D}/sec_sic_by_cik.csv", dtype=str).fillna(""); sic["cik"] = norm_cik(sic["cik"]); SIC2 = dict(zip(sic.cik, sic.sic.str[:2]))
eq["sic2_src"] = [SIC2.get(s, "") for s in eq.src]; eq["sic2_dst"] = [SIC2.get(d, "") for d in eq.dst]
eq["same_sic2"] = [int(a != "" and a == b_) for a, b_ in zip(eq.sic2_src, eq.sic2_dst)]
# historical industry: copied from rebuild_k_timing.py:676-687
_fs = pd.read_csv(f"{D}/comp_funda_sich_2004_2024.csv", dtype={"gvkey": str}); _fs = _fs.dropna(subset=["sich", "fyear"]); _fs["gvkey"] = _fs["gvkey"].str.zfill(6); _fs["fyear"] = _fs["fyear"].astype(int)
_cwh = pd.read_csv(f"{D}/cik_gvkey_crosswalk.csv", dtype=str); _cwh["cik"] = norm_cik(_cwh["company_fkey"]); _cwh["gvkey"] = _cwh["gvkey"].astype(str).str.zfill(6); _g2c = _cwh.drop_duplicates("cik").set_index("cik")["gvkey"].to_dict()
_sich = {(g_, y_): int(s_) // 100 for g_, y_, s_ in zip(_fs.gvkey, _fs.fyear, _fs.sich)}
def hist_sic2(cik, year):
    g_ = _g2c.get(cik)
    if g_ is None: return ""
    for y_ in (year, year - 1, year - 2, year - 3, year + 1):
        v = _sich.get((g_, y_))
        if v is not None: return f"{v:02d}"
    return ""
eq["hsic2_src"] = [hist_sic2(c_, int(y_)) for c_, y_ in zip(eq.src, eq.by)]; eq["hsic2_dst"] = [hist_sic2(c_, int(y_)) for c_, y_ in zip(eq.dst, eq.by)]
hb = eq[(eq.hsic2_src != "") & (eq.hsic2_dst != "")].copy(); hb["same_sic2_hist"] = (hb.hsic2_src == hb.hsic2_dst).astype(int)
ov = hb[hb.sic2_dst != ""].copy()


# ----------------------------------------------------------------------------------------------------------------------- Q7.1 industry location contrast (pre-window regression)
def pre_contrast(df, same_col, exp):
    yd = pd.get_dummies(df["by"].astype(int), drop_first=True).astype(float).values
    E, S = df[exp].values.astype(float), df[same_col].values.astype(float)
    X = np.column_stack([np.ones(len(df)), E, S, E * S, yd]); b, se = twoway_ols(df["pre_onset_3y"].values, X, df["src"].values, df["dst"].values)
    return {"gap_different_pp": round(100 * b[1], 3), "se_gap_different_pp": round(100 * se[1], 3), "contrast_same_minus_different_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2), "n_pairs": int(len(df))}
KA = {"K1_n_hist": {"found": int(len(hb)), "stored": 20057, "pass": bool(len(hb) == 20057)}}
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "prereg": "prereg/PREREG_Q7_round13_contrasts_2026-12-30.md (sha256 3391ba6a…)"}
OUT["Q71_industry_location"] = {ex: {"historical_codes": pre_contrast(hb, "same_sic2_hist", ex), "current_codes_overlap": pre_contrast(ov, "same_sic2", ex)} for ex in ("exposed", "exposed5y")}
log("Q7.1 " + json.dumps({ex: OUT["Q71_industry_location"][ex]["historical_codes"]["contrast_same_minus_different_pp"] for ex in ("exposed", "exposed5y")}))

# ----------------------------------------------------------------------------------------------------------------------- Q7.2 timing contrasts from the stored group excesses
CJ = json.load(open(f"{A.out}/N_cotiming{SFX}.json")); Q72 = {}
KA["K2_stored_excess_read"] = {"pass": True, "groups": {}}
for carrier, (s_, d_) in (("industry", ("same_sic2", "different_sic2")), ("auditor", ("same_auditor", "different_auditor"))):
    Q72[carrier] = {}
    for win, key in (("twelve_months", "excess_vs_matched_sync12"), ("same_day", "excess_same_day")):
        a_, b_ = CJ[s_][key], CJ[d_][key]
        KA["K2_stored_excess_read"]["groups"][f"{carrier}_{win}"] = {"same_n": a_["n"], "different_n": b_["n"]}
        diff = a_["mean"] - b_["mean"]; se = (a_["se"] ** 2 + b_["se"] ** 2) ** 0.5
        Q72[carrier][win] = {"same_pp": round(100 * a_["mean"], 2), "se_same_pp": round(100 * a_["se"], 2), "different_pp": round(100 * b_["mean"], 2), "se_different_pp": round(100 * b_["se"], 2),
                             "contrast_pp": round(100 * diff, 2), "se_pp_independent_approx": round(100 * se, 2), "t": round(diff / se, 2), "n_same": a_["n"], "n_different": b_["n"]}
OUT["Q72_timing_contrasts"] = Q72; log("Q7.2 " + json.dumps({c: {w: Q72[c][w]["contrast_pp"] for w in Q72[c]} for c in Q72}))

# ----------------------------------------------------------------------------------------------------------------------- Q7.3 carrier contrast on the internal-control outcome
SUFFIX = SFX; D3 = pd.Timedelta(days=3 * 365); D5 = pd.Timedelta(days=5 * 365)
_eq_main = eq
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
def carrier_contrast(df, carrier_col, fe, pre="pre_onset_3y", post="out_onset_3y"):   # copied from rebuild_n_iref.py; outcome as an argument
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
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

NIJ = json.load(open(f"{A.out}/N_iref{SFX}.json"))["N102_carrier"]["contrast"]["full_sample__present_during_misstatement__fe"]
_eqo = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str}); _eqo = _eqo[(_eqo.src_is_origin.astype(str) == "True") & (_eqo.by <= 2022)].copy()
k3 = carrier_contrast(_eqo, "exposed_served", True)
KA["K3_onset_carrier_contrast"] = {"found": k3["contrast_carrier_minus_noncarrier_pp"], "stored": NIJ["contrast_carrier_minus_noncarrier_pp"], "pass": bool(abs(k3["contrast_carrier_minus_noncarrier_pp"] - NIJ["contrast_carrier_minus_noncarrier_pp"]) <= 0.005)}
OUT["Q73_icfr_carrier_contrast"] = {"unadjusted": carrier_contrast(cov, "exposed_served", False, "pre_adv", "post_adv"), "formation_year_fe": carrier_contrast(cov, "exposed_served", True, "pre_adv", "post_adv"), "n_covered": int(len(cov))}
log("Q7.3 " + json.dumps({k: v["contrast_carrier_minus_noncarrier_pp"] for k, v in OUT["Q73_icfr_carrier_contrast"].items() if isinstance(v, dict)}))

# ----------------------------------------------------------------------------------------------------------------------- Q7.4 audit-committee triple with the six-board cap on the primary sample
def did_fe_triple(df, pre, post, exp, mod):
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    cohort = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float)
    e_, p_, m_ = st[exp].values.astype(float), st["post"].values.astype(float), st[mod].values.astype(float)
    X = np.column_stack([np.ones(len(st)), e_, p_, e_ * p_, m_, m_ * p_, e_ * m_, e_ * m_ * p_, cohort.values, cohort.values * p_[:, None]])
    b_, se_ = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    return {"change_base_pp": round(100 * b_[3], 3), "se_base_pp": round(100 * se_[3], 3), "triple_pp": round(100 * b_[7], 3), "se_triple_pp": round(100 * se_[7], 3), "t_triple": round(float(b_[7] / se_[7]), 2) if se_[7] > 0 else None,
            "change_in_modifier_group_pp": round(100 * (b_[3] + b_[7]), 3), "n_rows": int(len(df)), "n_modifier_rows": int(df[mod].sum())}
el = pd.read_csv(f"{D}/edge_lifecycles_k{SFX}.csv", dtype={"company_a": str, "company_b": str})
_seats = pd.concat([el[["director", "company_a"]].rename(columns={"company_a": "c"}), el[["director", "company_b"]].rename(columns={"company_b": "c"})]).drop_duplicates()
_kf = _seats.groupby("director")["c"].nunique()
eqa = _eqo.copy(); eqa["director_firms_primary"] = eqa["director"].map(_kf)
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["audit_committee_split"]["triple_exposed5y_onset_vs_all_other"]
_e3 = eqa.copy(); _e3["ac1"] = (_e3.dst_ac == 1).astype(int)
k4 = did_fe_triple(_e3, "pre_onset_3y", "out_onset_3y", "exposed5y", "ac1")
KA["K4_uncapped_triple"] = {"found": [k4["triple_pp"], k4["se_triple_pp"], k4["n_rows"]], "stored": [KJ["triple_pp"], KJ["se_triple_pp"], KJ["n_rows"]], "pass": bool(abs(k4["triple_pp"] - KJ["triple_pp"]) <= 0.005 and k4["n_rows"] == KJ["n_rows"])}
capd = _e3[_e3.director_firms_primary <= 6].copy()
OUT["Q74_audit_committee_triple_capped_primary"] = {"n_pairs": int(len(capd)), "share_of_primary": round(len(capd) / len(_e3), 4), "director_firm_count_missing": int(_e3.director_firms_primary.isna().sum()),
    **{ex: did_fe_triple(capd, "pre_onset_3y", "out_onset_3y", ex, "ac1") for ex in ("exposed", "exposed5y", "exposed_served")}}
log("Q7.4 " + json.dumps({ex: OUT["Q74_audit_committee_triple_capped_primary"][ex]["triple_pp"] for ex in ("exposed", "exposed5y", "exposed_served")}))

# ----------------------------------------------------------------------------------------------------------------------- checks and output
OUT["known_answers"] = KA; log("known answers: " + json.dumps({k: v["pass"] for k, v in KA.items()}))
if not all(v["pass"] for v in KA.values()):
    OUT["status"] = "STOPPED: known-answer control failed"; json.dump(OUT, open(f"{A.out}/Q7_round13_contrasts{SFX}.json", "w"), indent=1); sys.exit(1)
h = OUT["Q71_industry_location"]["exposed"]["historical_codes"]; ic = OUT["Q73_icfr_carrier_contrast"]["formation_year_fe"]; tr = OUT["Q74_audit_committee_triple_capped_primary"]["exposed5y"]
ests = [h["contrast_same_minus_different_pp"], Q72["industry"]["twelve_months"]["contrast_pp"], Q72["auditor"]["twelve_months"]["contrast_pp"], ic["contrast_carrier_minus_noncarrier_pp"], tr["triple_pp"]]
ses = [h["se_pp"], Q72["industry"]["twelve_months"]["se_pp_independent_approx"], Q72["auditor"]["twelve_months"]["se_pp_independent_approx"], ic["se_pp"], tr["se_triple_pp"]]
items = {"Q71_any_in_[1.0,4.5]": bool(1.0 <= h["contrast_same_minus_different_pp"] <= 4.5), "Q71_se_in_[1.2,2.2]": bool(1.2 <= h["se_pp"] <= 2.2),
         "Q72_industry_12m_in_[-6,-1]": bool(-6 <= Q72["industry"]["twelve_months"]["contrast_pp"] <= -1), "Q72_auditor_12m_in_[0,8]": bool(0 <= Q72["auditor"]["twelve_months"]["contrast_pp"] <= 8),
         "Q73_in_[-1,3]": bool(-1 <= ic["contrast_carrier_minus_noncarrier_pp"] <= 3), "Q74_recent_in_[0,4]": bool(0 <= tr["triple_pp"] <= 4),
         "BUG_abs_le_10_and_se_in_[0.3,5]": bool(all(abs(e) <= 10 for e in ests) and all(0.3 <= s <= 5 for s in ses))}
OUT["preregistration_check"] = {"items": items, "passed": int(sum(items.values())), "total": len(items)}
json.dump(OUT, open(f"{A.out}/Q7_round13_contrasts{SFX}.json", "w"), indent=1)
log(f"prereg {OUT['preregistration_check']['passed']}/{OUT['preregistration_check']['total']}; wrote Q7_round13_contrasts{SFX}.json")
