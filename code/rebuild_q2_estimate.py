#!/usr/bin/env python3
"""
rebuild_q2_estimate.py — Module Q2, second step (2026-12-25): validation and fixed re-estimation on the proxy-dated samples.
Pre-specified in PREREG_Q2_formation_date_rebuild_2026-12-25.md (sha256 b8b1610f...). Reads data/q2_proxy_parse.jsonl (from rebuild_q2_proxy_dates.py).
  --stage validate : prints 40 random 'earlier' and 20 random 'confirmed' snippets (seed 20261226) to results_rebuild/Q2_hand_reading_sheet.md and
                     checks the Q1 known answers; writes Q2_proxy_dates{suffix}.json (counts, rates by period).
  --stage estimate : applies the hand reading (results_rebuild/Q2_hand_reading.json, case -> status) and estimates S1, S2, S3.
"""
import argparse, json, os, sys, collections
import numpy as np, pandas as pd
from statsmodels.stats.proportion import proportion_confint
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
ap.add_argument("--stage", required=True, choices=["validate", "estimate"]); ap.add_argument("--status-file", default=""); A = ap.parse_args(); D = A.data; SFX = A.suffix
OUTF = f"{A.out}/Q2_proxy_dates{SFX}.json"; OUT = json.load(open(OUTF)) if os.path.exists(OUTF) else {}
OUT["prereg"] = "reviews/ten_round/PREREG_Q2_formation_date_rebuild_2026-12-25.md (sha256 b8b1610f...)"
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

rows = [json.loads(l) for l in open(f"{D}/q2_proxy_parse.jsonl")]
firms_done = {r["firm_done"] for r in rows if "firm_done" in r}
P = pd.DataFrame([r for r in rows if "status" in r]).drop_duplicates(["director", "dst", "birth"], keep="last")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str})
pb["src"] = norm_cik(pb["src"]); pb["dst"] = norm_cik(pb["dst"])
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
eq["bkey"] = eq.birth.dt.strftime("%Y-%m-%d")
assert len(P) == eq[["director", "dst", "bkey"]].drop_duplicates().shape[0], (len(P), "fetch incomplete")

def rate(sub):
    parsed = sub[sub.status.isin(["earlier", "confirmed", "later"])]; e = int((parsed.status == "earlier").sum()); n = len(parsed)
    lo, hi = proportion_confint(e, n, method="wilson") if n else (np.nan, np.nan)
    return {"n": int(len(sub)), "proxy_found": round(float((sub.get("reason") != "no_proxy").mean()), 4), "n_parsed": n,
            "parse_rate_given_proxy": round(n / max(1, int((sub.get("reason") != "no_proxy").sum())), 4),
            "n_earlier": e, "share_earlier": round(e / n, 4) if n else None, "wilson95": [round(lo, 4), round(hi, 4)] if n else None,
            "share_later": round(float((parsed.status == "later").mean()), 4) if n else None}

if A.stage == "validate":
    OUT["Q2_counts"] = {"firms_done": len(firms_done), "appointments": int(len(P)), "status": P.status.value_counts().to_dict(),
                        "reason": P.get("reason").fillna("parsed").value_counts().to_dict(),
                        "all": rate(P), "formed_2004_2007": rate(P[P.formation_year <= 2007]), "formed_2008_2014": rate(P[(P.formation_year >= 2008) & (P.formation_year <= 2014)]),
                        "formed_2015_2022": rate(P[P.formation_year >= 2015])}
    q1 = json.load(open(f"{A.out}/Q_feed_dating{SFX}.json"))["Q1b_dev1_hand"]["rows"]
    P["name"] = P.director.str.split("|").str[:2].str.join("|")
    ka = []
    for r in q1:
        if r["status_hand"] in ("earlier", "confirmed") and r["name"] != "peter|greenleaf" or r["name"] == "peter|greenleaf":
            m = P[(P.name == r["name"]) & (P.dst == str(r["dst"])) & (P.birth == r["birth"])]
            if r["status_hand"] == "earlier" or r["name"] == "peter|greenleaf":
                ka.append({"name": r["name"], "q1": r["status_hand"], "q2": m.status.iloc[0] if len(m) else "missing"})
    ok = sum(1 for k in ka if k["q1"] == "earlier" and k["q2"] == "earlier")
    OUT["Q2_known_answers"] = {"cases": ka, "earlier_reproduced": ok, "of": sum(k["q1"] == "earlier" for k in ka), "pass": ok >= 14}
    rng = np.random.default_rng(20261226)
    E = P[P.status == "earlier"]; C = P[P.status == "confirmed"]
    se = E.iloc[rng.choice(len(E), size=min(40, len(E)), replace=False)]; sc = C.iloc[rng.choice(len(C), size=min(20, len(C)), replace=False)]
    with open(f"{A.out}/Q2_hand_reading_sheet.md", "w") as f:
        f.write("# Q2 hand-reading sheet (seed 20261226)\n\nMark each case: ok (snippet concerns the sampled director and the year is that director's board start) or misparse.\n\n")
        for lab, S in (("earlier", se), ("confirmed", sc)):
            for r in S.itertuples():
                f.write(f"- [{lab}] `{r.director}` dst {r.dst} birth {r.birth} proxy {r.proxy_date} {r.kind}={r.value} -> {r.start_year}\n  > {str(r.snippet)[:380]}\n")
    OUT["Q2_hand_sheet"] = {"earlier_cases": [f"{r.director}#{r.dst}#{r.birth}" for r in se.itertuples()], "confirmed_cases": [f"{r.director}#{r.dst}#{r.birth}" for r in sc.itertuples()]}
    json.dump(OUT, open(OUTF, "w"), indent=1, default=str)
    print(json.dumps({k: OUT[k] for k in ("Q2_counts",)}, indent=1)); print("known answers:", OUT["Q2_known_answers"]["earlier_reproduced"], "/", OUT["Q2_known_answers"]["of"])

if A.stage == "estimate":
    from scipy.stats import norm as _norm
    Z95 = _norm.ppf(0.95)
    P["key"] = P.director + "#" + P.dst + "#" + P.birth
    if A.status_file:   # Deviation 1 (PREREG_Q2): statuses from the validated language-model reading (rebuild_q2_apply.py)
        assert OUT.get("Q2_llm_validation", {}).get("pass"), "language-model reading did not pass validation"
        P = P.drop(columns=["status"]).merge(pd.read_csv(A.status_file), on="key", how="left"); P["status"] = P.status.fillna("unknown")
    else:
        H = json.load(open(f"{A.out}/Q2_hand_reading.json"))
        mis = H["misparse_earlier"]; n_read = H["n_earlier_read"]
        if len(mis) / n_read > 0.25: sys.exit("misparse rate above 25 percent: stop for a decision (memo)")
        P.loc[P.key.isin(mis + H.get("misparse_confirmed", [])), "status"] = "unknown"
    eq["key"] = eq.director + "#" + eq.dst + "#" + eq.bkey
    eq = eq.merge(P[["key", "status"] + (["regex_parsed"] if "regex_parsed" in P.columns else [])], on="key", how="left"); assert eq.status.notna().all()
    def twoway_ols(y, X, g1, g2):                                                          # rebuild_n_iref.py lines 23-30
        X = np.asarray(X, float); y = np.asarray(y, float)
        XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
        def meat(groups):
            codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
        g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
        V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
        return b, np.sqrt(np.diag(V))
    def did(df, exp, fe):
        st = pd.concat([df.assign(y=df["pre_onset_3y"], post=0), df.assign(y=df["out_onset_3y"], post=1)], ignore_index=True)
        cols = [np.ones(len(st)), st[exp].values, st["post"].values, (st[exp] * st["post"]).values]
        if fe:
            coh = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float).values
            X = np.column_stack([*cols, coh, coh * st["post"].values[:, None]])
        else: X = np.column_stack(cols)
        b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
        return {"n_pairs": int(len(df)), "pre_gap_pp": round(100 * b[1], 3), "se_pre_pp": round(100 * se[1], 3), "pre_lower95_one_sided_pp": round(100 * (b[1] - Z95 * se[1]), 3),
                "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "upper95_one_sided_pp": round(100 * (b[3] + Z95 * se[3]), 3), "lower95_one_sided_pp": round(100 * (b[3] - Z95 * se[3]), 3)}
    KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["equal_window_3y"]
    ka = did(eq, "exposed", False)["diff_in_gaps_pp"]; assert abs(ka - KJ["did_onset"]["diff_in_gaps_pp"]) <= 0.0015, ka
    if "regex_parsed" not in eq.columns: eq["regex_parsed"] = 0
    S = {"S2a_confirmed_regex_parsed": eq[(eq.status == "confirmed") & (eq.regex_parsed == 1)], "S2b_confirmed_regex_not_parsed": eq[(eq.status == "confirmed") & (eq.regex_parsed == 0)],
         "S0_all": eq, "S1_misdated_removed": eq[eq.status != "earlier"], "S2_confirmed_only": eq[eq.status == "confirmed"], "S3_confirmed_2015_on": eq[(eq.status == "confirmed") & (eq.by >= 2015)]}
    R = {}
    for sname, df in S.items():
        for samp, d2 in (("full", df), ("formed_by_2019", df[df.by <= 2019])):
            for ex in ("exposed", "exposed5y"):
                for fe in (False, True):
                    R[f"{sname}__{samp}__{ex}__{'fe' if fe else 'unadjusted'}"] = did(d2, ex, fe)
    OUT["Q2_estimates"] = R
    s1 = R["S1_misdated_removed__full__exposed__unadjusted"]; s2 = R["S2_confirmed_only__full__exposed__unadjusted"]; s0 = R["S0_all__full__exposed__unadjusted"]
    OUT["Q2_checks"] = {"S1_pre_gap_in_[0.8,2.5]": bool(0.8 <= s1["pre_gap_pp"] <= 2.5), "S1_change_within_1.0": bool(abs(s1["diff_in_gaps_pp"] - s0["diff_in_gaps_pp"]) <= 1.0),
                        "BUG_no_shift_above_3": bool(all(abs(R[k]["diff_in_gaps_pp"] - R[k.replace(k.split("__")[0], "S0_all")]["diff_in_gaps_pp"]) <= 3 and abs(R[k]["pre_gap_pp"] - R[k.replace(k.split("__")[0], "S0_all")]["pre_gap_pp"]) <= 3 for k in R))}
    _a = R["S2a_confirmed_regex_parsed__full__exposed5y__unadjusted"]; _b = R["S2b_confirmed_regex_not_parsed__full__exposed5y__unadjusted"]
    _dd = _a["diff_in_gaps_pp"] - _b["diff_in_gaps_pp"]; _sd = (_a["se_pp"] ** 2 + _b["se_pp"] ** 2) ** 0.5
    OUT["Q2_ext1_composition"] = {"S2a_minus_S2b_recent_change_pp": round(_dd, 3), "se_of_difference_pp_independent": round(_sd, 3), "composition_flag": bool(abs(_dd) > 2 * _sd),
                                  "note": "SE of the difference treats the two samples as independent (they share firms), as the memo's rule is written"}
    rule = 1 if (s1["pre_lower95_one_sided_pp"] > 0 and s2["pre_lower95_one_sided_pp"] > 0) else (2 if (s1["pre_gap_pp"] > 0) else 3)
    OUT["Q2_reading_rule_outcome"] = rule
    json.dump(OUT, open(OUTF, "w"), indent=1, default=str)
    for k in ("S0_all", "S1_misdated_removed", "S2_confirmed_only", "S3_confirmed_2015_on"):
        r = R[f"{k}__full__exposed__unadjusted"]; print(k, r)
    print("reading rule outcome:", rule)
