#!/usr/bin/env python3
"""
rebuild_q5_histsic_baseline.py — Module Q5 (2026-12-30): is the smaller pre-formation onset gap on the pairs with historical Compustat
industry codes a sample effect or an industry-control effect? Pre-specified in prereg/PREREG_Q5_histsic_baseline_2026-12-30.md
(sha256 d493946d…) before the first run. Estimators copied from rebuild_q3_followups.py; historical-code construction copied from
rebuild_k_timing.py:676-691. Output: results_rebuild/Q5_histsic_baseline{suffix}.json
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

# ----------------------------------------------------------------------------------------------------------------------- known answers
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]; HS = KJ["common_shock_controls"]["historical_sic"]; EW = KJ["equal_window_3y"]
def pick(d): return {k: d[k] for k in ("pre_gap_pp", "se_pre_pp", "diff_in_gaps_pp", "se_pp", "t") if k in d}
k2 = did_fe(hb, "pre_onset_3y", "out_onset_3y", ("same_sic2_hist",)); k3 = did_fe(eq, "pre_onset_3y", "out_onset_3y")
KA = {"K1_n_hist_pairs": {"found": int(len(hb)), "stored": HS["n_rows_both_available"], "pass": bool(int(len(hb)) == HS["n_rows_both_available"])},
      "K2_hist_sameSIC_onset": {"found": pick(k2), "stored": pick(HS["did_onset_cohortFE_sameSIChist"]),
                                "pass": bool(abs(k2["pre_gap_pp"] - HS["did_onset_cohortFE_sameSIChist"]["pre_gap_pp"]) <= 0.005 and abs(k2["diff_in_gaps_pp"] - HS["did_onset_cohortFE_sameSIChist"]["diff_in_gaps_pp"]) <= 0.005)},
      "K3_all_pairs_fe_onset": {"found": pick(k3), "stored": pick(EW["did_onset_cohortFE"]), "pass": bool(abs(k3["pre_gap_pp"] - EW["did_onset_cohortFE"]["pre_gap_pp"]) <= 0.005)}}
log("known answers: " + json.dumps({k: v["pass"] for k, v in KA.items()}))
if not all(v["pass"] for v in KA.values()):
    json.dump({"known_answers": KA, "status": "STOPPED: known-answer control failed; no Q5 estimate is used"}, open(f"{A.out}/Q5_histsic_baseline{SFX}.json", "w"), indent=1); sys.exit(1)

# ----------------------------------------------------------------------------------------------------------------------- Q5 estimates
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "prereg": "prereg/PREREG_Q5_histsic_baseline_2026-12-30.md (sha256 d493946d…)",
       "known_answers": KA, "n_all": int(len(eq)), "n_hist": int(len(hb)), "n_overlap_current": int(len(ov))}
for exp in ("exposed", "exposed5y"):
    r = {}
    r["hist_unadjusted"] = pick(did(hb, "pre_onset_3y", "out_onset_3y", exp)) | {"se_pre_pp": None}
    r["hist_fe"] = pick(did_fe(hb, "pre_onset_3y", "out_onset_3y", (), exp))
    r["hist_fe_sameSIChist"] = pick(did_fe(hb, "pre_onset_3y", "out_onset_3y", ("same_sic2_hist",), exp))
    r["overlap_fe"] = pick(did_fe(ov, "pre_onset_3y", "out_onset_3y", (), exp))
    r["overlap_fe_sameSIChist"] = pick(did_fe(ov, "pre_onset_3y", "out_onset_3y", ("same_sic2_hist",), exp))
    r["overlap_fe_sameSICcurrent"] = pick(did_fe(ov, "pre_onset_3y", "out_onset_3y", ("same_sic2",), exp))
    r["all_fe"] = pick(did_fe(eq, "pre_onset_3y", "out_onset_3y", (), exp))
    r["all_fe_sameSICcurrent"] = pick(did_fe(eq, "pre_onset_3y", "out_onset_3y", ("same_sic2",), exp))
    for s_, lab in ((1, "same"), (0, "different")):   # Deviation 1 of PREREG_Q5: within-industry pre-formation gaps (second route)
        x_ = hb[hb.same_sic2_hist == s_]
        r[f"hist_{lab}_industry_pre_gap_fe"] = gap_yearfe(x_, "pre_onset_3y", exp) | {"n": int(len(x_)), "exposed_share": round(float(x_[exp].mean()), 4), "pre_onset_rate": round(float(x_["pre_onset_3y"].mean()), 4)}
        r[f"hist_{lab}_industry_pre_gap_raw"] = {k: v for k, v in gap(x_, "pre_onset_3y", exp).items() if k in ("diff_pp", "se_pp", "exposed_rate", "clean_rate", "n_rows")}
    r["sample_effect_pp"] = round(r["all_fe"]["pre_gap_pp"] - r["hist_fe"]["pre_gap_pp"], 3)
    r["industry_term_effect_pp"] = round(r["hist_fe"]["pre_gap_pp"] - r["hist_fe_sameSIChist"]["pre_gap_pp"], 3)
    OUT[exp] = r
    log(f"{exp}: all FE {r['all_fe']['pre_gap_pp']:+.3f}; hist FE {r['hist_fe']['pre_gap_pp']:+.3f} ({r['hist_fe']['se_pre_pp']:.3f}); hist FE+ind {r['hist_fe_sameSIChist']['pre_gap_pp']:+.3f}; sample {r['sample_effect_pp']:+.3f}, industry term {r['industry_term_effect_pp']:+.3f}")
a = OUT["exposed"]; cells = [v for e in ("exposed", "exposed5y") for k, v in OUT[e].items() if isinstance(v, dict) and "pre_gap_pp" in v]
items = {"Q51b_hist_fe_any_in_[0.6,1.6]": bool(0.6 <= a["hist_fe"]["pre_gap_pp"] <= 1.6),
         "Q53_industry_term_effect_any_in_[0.1,0.6]": bool(0.1 <= a["industry_term_effect_pp"] <= 0.6),
         "BUG_abs_pregap_le_6_and_se_in_[0.4,1.6]": bool(all(abs(v["pre_gap_pp"]) <= 6 and (v.get("se_pre_pp") is None or 0.4 <= v["se_pre_pp"] <= 1.6) for v in cells))}
OUT["preregistration_check"] = {"items": items, "passed": int(sum(items.values())), "total": len(items)}
if abs(a["hist_fe"]["pre_gap_pp"] - 0.471) <= 0.3: rule = 1
elif a["industry_term_effect_pp"] > 0.5: rule = 2
else: rule = 3
OUT["reading_rule_outcome"] = rule
json.dump(OUT, open(f"{A.out}/Q5_histsic_baseline{SFX}.json", "w"), indent=1)
log(f"prereg {OUT['preregistration_check']['passed']}/{OUT['preregistration_check']['total']}; reading rule {rule}; wrote Q5_histsic_baseline{SFX}.json")
