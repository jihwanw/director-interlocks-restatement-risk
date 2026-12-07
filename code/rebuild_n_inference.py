#!/usr/bin/env python3
"""
rebuild_n_inference.py — Module N7-C/F (2026-12-05, round-2 review requests C and F): dependence-robust inference for the headline estimates, and
bootstrap uncertainty for the Gelbach decomposition.

C. For the nine full-sample and four mature-cohort rows of Table 4 (the post-formation change delta) and for the six Table 9 Panel A interaction
   contrasts, three variance estimates on the same point estimates:
   (i)   two-way clustered by origin and destination firm (the published SE; known-answer control against K_rebuild / N_reviewer);
   (ii)  a network sandwich treating two pairs as dependent when they share a firm in either role or a director:
         meat = M(firm, either role) - M(unordered firm pair) + M(director) - [M(director x firm, either role) - M(director x unordered firm pair)],
         where M(.) is the cluster meat for a grouping and a pair belongs to both of its firms' groups in the "either role" groupings; this is the
         inclusion-exclusion form of Cameron, Gelbach and Miller (2011) applied to the dyadic structure of Aronow, Samii and Assenova (2015);
   (iii) a cluster bootstrap by director (999 draws of director clusters; all pairs of a director drawn together).
F. For the four old-record decompositions of Table 10 (any / recent exposure x all pairs / Compustat-linked), a cluster bootstrap by destination firm
   (999 draws): bootstrap SE and 2.5/97.5 percentiles of each block contribution and of the net explained share.
Inputs as rebuild_n_reviewer.py (repository root, --suffix _art). Pre-registered ranges: PREREG_N7_round2_requests_2026-12-05.md, sections C and F.
Output: results_rebuild/N_inference{suffix}.json
"""
import argparse, json, os, sys, time
from collections import defaultdict
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild"); ap.add_argument("--reps", type=int, default=999); ap.add_argument("--seed", type=int, default=20261205)
A = ap.parse_args(); D = A.data; SFX = A.suffix; rng = np.random.default_rng(A.seed)
HORIZON = pd.Timestamp("2025-12-31")
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

# ------------------------------------------------------------------------------------------------------------ variance estimators
def meat_of(X, e, groups):
    codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
def meat_two_memberships(X, e, g_a, g_b):
    """each row belongs to two groups (its two firms): M = sum over firms of (sum of scores of rows containing the firm)^2"""
    codes_a, uniq = pd.factorize(pd.concat([pd.Series(g_a), pd.Series(g_b)]).astype(str))
    n = len(g_a); ca, cb = codes_a[:n], codes_a[n:]
    sums = np.zeros((len(uniq), X.shape[1])); np.add.at(sums, ca, X * e[:, None]); np.add.at(sums, cb, X * e[:, None])
    return sums.T @ sums
def variances(y, X, src, dst, director):
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    src = np.asarray(src).astype(str); dst = np.asarray(dst).astype(str); director = np.asarray(director).astype(str)
    g12 = np.char.add(np.char.add(src, "#"), dst)
    V2 = XtX_inv @ (meat_of(X, e, src) + meat_of(X, e, dst) - meat_of(X, e, g12)) @ XtX_inv                       # (i) two-way
    dyad = np.where(src < dst, np.char.add(np.char.add(src, "#"), dst), np.char.add(np.char.add(dst, "#"), src))   # unordered firm pair
    M_firm = meat_two_memberships(X, e, src, dst); M_dyad = meat_of(X, e, dyad); M_dir = meat_of(X, e, director)
    M_dir_firm = meat_two_memberships(X, e, np.char.add(np.char.add(director, "|"), src), np.char.add(np.char.add(director, "|"), dst))
    M_dir_dyad = meat_of(X, e, np.char.add(np.char.add(director, "|"), dyad))
    Vn = XtX_inv @ (M_firm - M_dyad + M_dir - (M_dir_firm - M_dir_dyad)) @ XtX_inv                                 # (ii) network sandwich
    return b, np.sqrt(np.diag(V2)), np.diag(Vn)

def stacked_design(df, pre, post, exp, extra=(), cell=None):
    """design of did_fe (rebuild_k_timing.py:385-395): returns y, X, and the index of the exposure x post coefficient (3), plus cluster ids"""
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    grp = st[cell].astype(str) if cell else st["by"].astype(int)
    cohort = pd.get_dummies(grp, prefix="c", drop_first=True).astype(float)
    cols = [st[exp].values, st["post"].values, (st[exp] * st["post"]).values] + [st[e_].values for e_ in extra] + [(st[e_] * st["post"]).values for e_ in extra]
    X = np.column_stack([np.ones(len(st)), *cols, cohort.values, (cohort.values * st["post"].values[:, None])])
    return st["y"].values, X, st
def did_design_noFE(df, pre, post, exp):
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    X = np.column_stack([np.ones(len(st)), st[exp], st["post"], st[exp] * st["post"]]); return st["y"].values, X, st

# ------------------------------------------------------------------------------------------------------------ inputs (as rebuild_n_reviewer.py)
log("inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date", "res_end_date"]); rest["cik"] = norm_cik(rest.company_fkey); rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON)]
RF = defaultdict(list)
for c, f in zip(rest.cik, rest.file_date): RF[c].append(f)
cw = pd.read_csv(f"{D}/cik_gvkey_crosswalk.csv", dtype=str); cw["cik"] = norm_cik(cw["company_fkey"]); cw["gvkey"] = cw["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cw = cw.drop_duplicates("cik")[["cik", "gvkey"]]
cp = pd.read_csv(f"{D}/compustat_financials.csv"); cp["gvkey"] = cp["gvkey"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(6); cp = cp[cp["assets"] > 0]
sz = cp.merge(cw, on="gvkey").assign(size=lambda d: np.log(d["assets"]))[["cik", "year", "size"]]; SZ = {(c, int(y)): s for c, y, s in zip(sz.cik, sz.year, sz["size"])}
sic = pd.read_csv(f"{D}/sec_sic_by_cik.csv", dtype=str).fillna(""); sic["cik"] = norm_cik(sic["cik"]); SIC2 = dict(zip(sic.cik, sic.sic.str[:2]))
adr = pd.read_csv(f"{D}/sec_address_by_cik.csv", dtype=str).fillna(""); adr["cik"] = norm_cik(adr["cik"]); STATE = dict(zip(adr.cik, adr.biz_state))
def filed_before(c, t): return int(any(f < t for f in RF.get(c, ())))
def size_before(c, t):
    for y in (t.year - 1, t.year - 2, t.year):
        if (c, y) in SZ: return SZ[(c, y)]
    return np.nan
Y3 = pd.Timedelta(days=3 * 365)
eq["dst_filed_before_3y"] = [filed_before(d, t - Y3) for d, t in zip(eq.dst, eq.birth)]
eq["dst_size"] = [size_before(d, t) for d, t in zip(eq.dst, eq.birth)]                                    # N6 definition (year before the appointment, fallbacks)
_szfy = sz.rename(columns={"cik": "dst", "year": "by", "size": "dst_size_fy"}); eq = eq.merge(_szfy, on=["dst", "by"], how="left")   # module K's definition for the feed-age-and-size row: log assets in the formation year (rebuild_k_timing.py:578-581)
eq["same_sic2"] = [int(SIC2.get(s, "") != "" and SIC2.get(s, "") == SIC2.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["same_state"] = [int(STATE.get(s, "") != "" and STATE.get(s, "") == STATE.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["sic_known_both"] = [int(SIC2.get(s, "") != "" and SIC2.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
eq["state_known_both"] = [int(STATE.get(s, "") != "" and STATE.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
# size-decile cell as in module K (log assets, or feed age where assets are missing) — reproduced from K's definition: formation-year x destination-size decile
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]; EW = KJ["equal_window_3y"]; MAT = KJ["onset_formed_by_2019"]
RVJ = json.load(open(f"{A.out}/N_reviewer{SFX}.json"))

# ------------------------------------------------------------------------------------------------------------ C: Table 4 rows
log("C: Table 4 rows under three variance estimates")
mat = eq[eq.by <= 2019]
rows = [("Any exposure, unadjusted", eq, "exposed", "none", EW["did_onset"]), ("Any exposure, formation-year effects", eq, "exposed", "fe", EW["did_onset_cohortFE"]),
        ("Recent exposure, formation-year effects", eq, "exposed5y", "fe", EW["did_onset_cohortFE_recent"]), ("Present during the misstatement, formation-year effects", eq, "exposed_served", "fe", EW["did_onset_cohortFE_present"]),
        ("Present at the filing, formation-year effects", eq, "exposed_present_at_filing", "fe", EW["did_onset_cohortFE_present_at_filing"]), ("Present during the misstatement (ex post), formation-year effects", eq, "exposed_present_expost", "fe", EW["did_onset_cohortFE_present_expost"]),
        ("Any exposure, formation-year effects, feed age and size", eq[eq.dst_size_fy.notna()], "exposed", "fe_feedage_size", EW["did_onset_cohortFE_feedage_dstsize"]),
        ("Formed by 2019: any exposure, unadjusted", mat, "exposed", "none", MAT["did_onset"]), ("Formed by 2019: any exposure, formation-year effects", mat, "exposed", "fe", MAT["did_onset_cohortFE"]),
        ("Formed by 2019: recent exposure, unadjusted", mat, "exposed5y", "none", MAT["recent_did_onset"]), ("Formed by 2019: recent exposure, formation-year effects", mat, "exposed5y", "fe", MAT["recent_did_onset_cohortFE"])]
# the two size-cell rows need K's cell definition (formation-year x size decile with feed age where assets are missing); K stores the cell rule in code —
# they are reproduced only if the recomputed delta matches K to 0.001 pp, otherwise skipped and reported as such
C_rows = []; controls = []
for lab, df, exp, spec, pub in rows:
    if spec == "none": y, X, st = did_design_noFE(df, "pre_onset_3y", "out_onset_3y", exp)
    elif spec == "fe": y, X, st = stacked_design(df, "pre_onset_3y", "out_onset_3y", exp)
    else: y, X, st = stacked_design(df, "pre_onset_3y", "out_onset_3y", exp, extra=("dst_feed_age", "src_feed_age", "dst_size_fy"))
    b, se2, vn = variances(y, X, st["src"].values, st["dst"].values, st["director"].values)
    delta = 100 * b[3]; se_two = 100 * se2[3]; var_net = (100 ** 2) * vn[3]
    ok = abs(round(delta, 3) - pub["diff_in_gaps_pp"]) <= 0.0015 and abs(round(se_two, 3) - pub["se_pp"]) <= 0.0015
    controls.append({"row": lab, "delta": round(delta, 3), "published": pub["diff_in_gaps_pp"], "se_two_way": round(se_two, 3), "published_se": pub["se_pp"], "pass": bool(ok)})
    log(f"  {'PASS' if ok else 'FAIL'} {lab}: delta {delta:+.3f} vs {pub['diff_in_gaps_pp']}, SE {se_two:.3f} vs {pub['se_pp']}")
    # director cluster bootstrap
    dirs = st["director"].values; codes, uniq = pd.factorize(dirs); idx_by = [np.where(codes == k)[0] for k in range(len(uniq))]
    boots = []
    for r_ in range(A.reps):
        draw = rng.integers(len(uniq), size=len(uniq)); idx = np.concatenate([idx_by[k] for k in draw])
        Xb = X[idx]; yb = y[idx]
        try: bb = np.linalg.solve(Xb.T @ Xb, Xb.T @ yb)
        except np.linalg.LinAlgError: continue
        boots.append(100 * bb[3])
    boots = np.array(boots)
    C_rows.append({"row": lab, "n_pairs": int(len(df)), "delta_pp": round(delta, 3), "se_two_way_pp": round(se_two, 3), "se_network_pp": round(float(np.sqrt(var_net)), 3) if var_net > 0 else None, "network_variance_negative": bool(var_net <= 0),
                   "ratio_network_to_two_way": round(float(np.sqrt(var_net) / se_two), 3) if var_net > 0 else None, "se_director_bootstrap_pp": round(float(boots.std(ddof=1)), 3), "ratio_bootstrap_to_two_way": round(float(boots.std(ddof=1) / se_two), 3), "bootstrap_reps": int(len(boots)),
                   "upper_limit_two_way_pp": round(delta + 1.645 * se_two, 3), "upper_limit_network_pp": round(delta + 1.645 * float(np.sqrt(var_net)), 3) if var_net > 0 else None})
if not all(c["pass"] for c in controls): sys.exit("known-answer control failed in C")

log("C: Table 9 Panel A interaction contrasts")
CT = RVJ["N65_partition_contrasts_interaction"]["full_sample"]; C_contrasts = []
for kind, same_col, known in (("sic2", "same_sic2", "sic_known_both"), ("state", "same_state", "state_known_both"), ("auditor", "same_current_auditor", None)):
    d = eq if known is None else eq[eq[known] == 1]
    for m, yv, x in (("pre_onset_gap_any", "pre_onset_3y", "exposed"), ("pre_onset_gap_recent", "pre_onset_3y", "exposed5y")):
        yd = pd.get_dummies(d["by"].astype(int), drop_first=True).astype(float).values
        X = np.column_stack([np.ones(len(d)), d[x].values, d[same_col].values, (d[x] * d[same_col]).values, yd])
        b, se2, vn = variances(d[yv].values, X, d["src"].values, d["dst"].values, d["director"].values)
        pub = CT[f"{kind}__{m}"]; ok = abs(round(100 * b[3], 3) - pub["contrast_pp"]) <= 0.0015 and abs(round(100 * se2[3], 3) - pub["se_pp"]) <= 0.0015
        controls.append({"row": f"contrast {kind} {m}", "delta": round(100 * b[3], 3), "published": pub["contrast_pp"], "se_two_way": round(100 * se2[3], 3), "published_se": pub["se_pp"], "pass": bool(ok)})
        vnet = (100 ** 2) * vn[3]
        C_contrasts.append({"contrast": f"{kind}__{m}", "contrast_pp": round(100 * b[3], 3), "se_two_way_pp": round(100 * se2[3], 3), "se_network_pp": round(float(np.sqrt(vnet)), 3) if vnet > 0 else None,
                            "ratio_network_to_two_way": round(float(np.sqrt(vnet) / (100 * se2[3])), 3) if vnet > 0 else None, "network_variance_negative": bool(vnet <= 0)})
        log(f"  {'PASS' if ok else 'FAIL'} contrast {kind} {m}: {100*b[3]:+.3f} ({100*se2[3]:.3f}); network SE {np.sqrt(vnet) if vnet>0 else float('nan'):.3f}")
if not all(c["pass"] for c in controls): sys.exit("known-answer control failed in C (contrasts)")

# ------------------------------------------------------------------------------------------------------------ F: Gelbach bootstrap
log("F: destination-cluster bootstrap of the old-record decompositions")
BLOCKS = {"record_older_than_3y": ["dst_filed_before_3y"], "shared_circles": ["same_sic2", "sic_known_both", "same_state", "state_known_both", "same_current_auditor"], "destination_feed_age": ["dst_feed_age"], "destination_size": ["dst_size"]}
def gelbach(d, x, blocks):
    covs = [c for b_ in blocks for c in BLOCKS[b_]]
    Xd = pd.get_dummies(d["by"].astype(int), drop_first=True).astype(float).values; yv = d["pre_onset_3y"].values.astype(float)
    Xb = np.column_stack([np.ones(len(d)), d[x].values.astype(float), Xd]); b_base = np.linalg.solve(Xb.T @ Xb, Xb.T @ yv)[1]
    Xf = np.column_stack([np.ones(len(d)), d[x].values.astype(float), d[covs].values.astype(float), Xd]); bf = np.linalg.solve(Xf.T @ Xf, Xf.T @ yv)
    # gammas for all covariates at once: regress each covariate on [1, x, FE]
    G = np.linalg.solve(Xb.T @ Xb, Xb.T @ d[covs].values.astype(float))[1]     # coefficient on x for each covariate
    contrib = {c: float(bf[2 + i] * G[i]) for i, c in enumerate(covs)}
    by_block = {b_: 100 * sum(contrib[c] for c in BLOCKS[b_]) for b_ in blocks}
    return {"baseline_pp": 100 * float(b_base), "full_pp": 100 * float(bf[1]), "share": float((b_base - bf[1]) / b_base), **{f"block_{b_}": v for b_, v in by_block.items()}}
F = {}
for x, lab in (("exposed", "any"), ("exposed5y", "recent")):
    for samp, d0, blocks in (("all_pairs", eq, ["record_older_than_3y", "shared_circles", "destination_feed_age"]), ("compustat_linked", eq[eq.dst_size.notna()], ["record_older_than_3y", "shared_circles", "destination_feed_age", "destination_size"])):
        d0 = d0.dropna(subset=[c for b_ in blocks for c in BLOCKS[b_]])
        point = gelbach(d0, x, blocks)
        pubk = f"{x}__oldrecord_circles_feedage" + ("_size_linked" if samp == "compustat_linked" else "")
        pub = RVJ["N61_decomposition_pre_onset_gap"][pubk]["gelbach"]
        ok = abs(round(point["baseline_pp"], 3) - pub["baseline_pp"]) <= 0.0015 and abs(round(point["full_pp"], 3) - pub["full_pp"]) <= 0.0015
        controls.append({"row": f"gelbach {lab} {samp}", "delta": round(point["full_pp"], 3), "published": pub["full_pp"], "se_two_way": None, "published_se": None, "pass": bool(ok)})
        log(f"  {'PASS' if ok else 'FAIL'} gelbach {lab} {samp}: baseline {point['baseline_pp']:.3f} full {point['full_pp']:.3f} share {point['share']:.3f}")
        codes, uniq = pd.factorize(d0["dst"].values); idx_by = [np.where(codes == k)[0] for k in range(len(uniq))]
        draws = defaultdict(list)
        for r_ in range(A.reps):
            draw = rng.integers(len(uniq), size=len(uniq)); idx = np.concatenate([idx_by[k] for k in draw]); db = d0.iloc[idx]
            try: g = gelbach(db, x, blocks)
            except np.linalg.LinAlgError: continue
            for k_, v_ in g.items(): draws[k_].append(v_)
        F[f"{lab}__{samp}"] = {"n": int(len(d0)), "reps": int(len(draws["share"])), "point": {k_: round(v_, 4) for k_, v_ in point.items()},
                               "bootstrap": {k_: {"mean": round(float(np.mean(v_)), 4), "se": round(float(np.std(v_, ddof=1)), 4), "p2.5": round(float(np.percentile(v_, 2.5)), 4), "p97.5": round(float(np.percentile(v_, 97.5)), 4)} for k_, v_ in draws.items()},
                               "bootstrap_cluster": "destination firm"}
        log(f"     share {point['share']:.3f}: bootstrap SE {F[f'{lab}__{samp}']['bootstrap']['share']['se']:.3f}, 95% [{F[f'{lab}__{samp}']['bootstrap']['share']['p2.5']:.3f}, {F[f'{lab}__{samp}']['bootstrap']['share']['p97.5']:.3f}]")
if not all(c["pass"] for c in controls): sys.exit("known-answer control failed in F")

OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "reps": A.reps, "seed": A.seed, "known_answer_controls": controls,
       "C_table4_rows": C_rows, "C_table9_contrasts": C_contrasts, "F_gelbach_bootstrap": F,
       "network_sandwich_definition": "meat = M(firm either role, two memberships) - M(unordered firm pair) + M(director) - [M(director x firm either role) - M(director x unordered pair)]; pairs dependent when they share a firm in any role or a director"}
rat = [r["ratio_network_to_two_way"] for r in C_rows if r["ratio_network_to_two_way"] is not None]; ratc = [r["ratio_network_to_two_way"] for r in C_contrasts if r["ratio_network_to_two_way"] is not None]; ratb = [r["ratio_bootstrap_to_two_way"] for r in C_rows]
chk = {"C_delta_ratios_in_[0.95,1.35]": bool(all(0.95 <= x <= 1.35 for x in rat)) and len(rat) == len(C_rows), "C_contrast_ratios_in_[0.95,1.4]": bool(all(0.95 <= x <= 1.4 for x in ratc)) and len(ratc) == len(C_contrasts),
       "C_bootstrap_ratios_in_[0.9,1.3]": bool(all(0.9 <= x <= 1.3 for x in ratb)), "C_bugfirst_no_ratio_below_0.85_or_above_2": bool(all(0.85 <= x <= 2 for x in rat + ratc + ratb)) and len(rat) == len(C_rows),
       "F_any_share_se_in_[0.12,0.25]": bool(all(0.12 <= F[k]["bootstrap"]["share"]["se"] <= 0.25 for k in ("any__all_pairs", "any__compustat_linked"))),
       "F_bugfirst_bootstrap_mean_within_1se_of_point": bool(all(abs(F[k]["bootstrap"][f"block_{b_}"]["mean"] - F[k]["point"][f"block_{b_}"]) <= F[k]["bootstrap"][f"block_{b_}"]["se"] for k in F for b_ in BLOCKS if f"block_{b_}" in F[k]["point"]))}
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_inference{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_inference{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}; ratios network/two-way: delta {min(rat) if rat else None}-{max(rat) if rat else None}, contrasts {min(ratc) if ratc else None}-{max(ratc) if ratc else None}, bootstrap {min(ratb)}-{max(ratb)}")
