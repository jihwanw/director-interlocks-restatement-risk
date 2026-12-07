#!/usr/bin/env python3
"""
rebuild_n_contamination.py — Module N7-A (2026-12-05, round-2 review request A): is the pre/post comparison of Table 5 / Table 4 an artefact of the
"clean" destinations being exposed through OTHER interlocks? The exposure indicator of equation 2 is defined by the focal tie alone, and 68.5 percent
of pairs have an earlier exposed tie at the same destination (Table A.7), so the published δ compares boards exposed through this tie with boards
exposed, on average, through others.

Inputs (repository root, --suffix _art): data/pair_base_k{suffix}.csv, data/edge_lifecycles_k{suffix}.csv, data/restatements_with_dates.csv.
Sample: appointment-direction pairs formed 2004-2022 (module K `eq`, 34,211 rows).

For each pair (destination d, formation t) the destination's OTHER lifecycles (same firm, different lifecycle) are classified as exposed in two senses:
  inbound  — d is that lifecycle's destination (its origin is the other firm) and the other firm filed a restatement before that lifecycle formed
             (the paper's directional definition applied to the other tie);
  any-role — the other firm filed a restatement before that lifecycle formed, whichever role d plays (the undirected literature's exposure).
Counts: alive at any time in the pre window [t-3y, t), alive in the post window [t, t+3y], formed in the post window; "alive" = [edge_birth, edge_death]
overlaps the window (edge_death = horizon for ongoing lifecycles).
Design change after the first run (2026-12-05 17:2x; see the comment at the restriction): the pre-registered restricted sample ("no other exposed
lifecycle alive OR FORMED in either window") conditions on post-window formations, which are post-treatment; the headline restricted sample is the
pre-determined one (no other inbound-exposed lifecycle alive in [t-3y, t]). The pre-registered version is kept in the output under its original key.
Estimates (onset outcome, any and recent exposure, formation-year FE and FE x post, two-way clustered SE; the did_fe estimator of rebuild_k_timing.py):
  (1) baseline on all pairs (known-answer control against K_rebuild equal_window_3y.did_onset_cohortFE / _recent);
  (2) restricted sample: destination has no other inbound-exposed lifecycle alive or formed in either window;
  (3) restricted sample, any-role sense;
  (4) all pairs with the window-specific stock of other inbound-exposed lifecycles entered as a covariate (and x post), i.e. the stock enters eq. 4;
  (5) as (4) with the any-role stock.
Pre-registered ranges: 30_R0_SN_2026-12/reviews/sn_focus/PREREG_N7_round2_requests_2026-12-05.md, section A.
Output: results_rebuild/N_contamination{suffix}.json
"""
import argparse, json, os, sys, time
from collections import defaultdict
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild")
A = ap.parse_args(); D = A.data; SFX = A.suffix
HORIZON = pd.Timestamp("2025-12-31"); Y3 = pd.Timedelta(days=3 * 365)
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

def twoway_ols(y, X, g1, g2):                                                                   # rebuild_k_timing.py:336-343
    X = np.asarray(X, float); y = np.asarray(y, float)
    XtX_inv = np.linalg.inv(X.T @ X); b = XtX_inv @ X.T @ y; e = y - X @ b
    def meat(groups):
        codes = pd.factorize(groups)[0]; sums = np.zeros((codes.max() + 1, X.shape[1])); np.add.at(sums, codes, X * e[:, None]); return sums.T @ sums
    g12 = pd.factorize(pd.Series(g1).astype(str) + "#" + pd.Series(g2).astype(str))[0]
    V = XtX_inv @ (meat(g1) + meat(g2) - meat(g12)) @ XtX_inv
    return b, np.sqrt(np.diag(V))
def did_fe(df, pre, post, extra=(), exp="exposed", window_vars=None):
    """rebuild_k_timing.py:385-395, plus `window_vars`: (pre_col, post_col) covariates that take their window-specific value in the stacked data (+ x post)"""
    st = pd.concat([df.assign(y=df[pre], post=0), df.assign(y=df[post], post=1)], ignore_index=True)
    cohort = pd.get_dummies(st["by"].astype(int), prefix="c", drop_first=True).astype(float)
    cols = [st[exp].values, st["post"].values, (st[exp] * st["post"]).values] + [st[e_].values for e_ in extra] + [(st[e_] * st["post"]).values for e_ in extra]
    names = [exp, "post", f"{exp}_x_post"] + list(extra) + [f"{e_}_x_post" for e_ in extra]
    if window_vars:
        for pre_c, post_c, nm in window_vars:
            wv = np.where(st["post"].values == 1, st[post_c].values, st[pre_c].values).astype(float)
            cols += [wv, wv * st["post"].values]; names += [nm, f"{nm}_x_post"]
    X = np.column_stack([np.ones(len(st)), *cols, cohort.values, (cohort.values * st["post"].values[:, None])])
    b, se = twoway_ols(st["y"].values, X, st["src"].values, st["dst"].values)
    out = {"pre_gap_pp": round(100 * b[1], 3), "se_pre_pp": round(100 * se[1], 3), "diff_in_gaps_pp": round(100 * b[3], 3), "se_pp": round(100 * se[3], 3), "t": round(float(b[3] / se[3]), 2),
           "n_pairs": int(len(df)), "n_exposed": int(df[exp].sum()), "upper_limit_pp": round(100 * (b[3] + 1.645 * se[3]), 3)}
    for i, nm in enumerate(names[3:], 4):
        if nm not in (exp, "post"): out[f"coef_{nm}_pp"] = round(100 * b[i], 3); out[f"se_{nm}_pp"] = round(100 * se[i], 3)
    return out

log("inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth", "death"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
el = pd.read_csv(f"{D}/edge_lifecycles_k{SFX}.csv", parse_dates=["edge_birth", "edge_death"], dtype={"company_a": str, "company_b": str, "origin": str})
for c in ("company_a", "company_b"): el[c] = norm_cik(el[c])
el["origin"] = el["origin"].where(el["origin"].notna(), None); el.loc[el["origin"].notna(), "origin"] = norm_cik(el.loc[el["origin"].notna(), "origin"]).values
el["edge_death"] = el["edge_death"].fillna(HORIZON); el["lid"] = np.arange(len(el))
rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date"]); rest["cik"] = norm_cik(rest.company_fkey); rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON)]
RF = defaultdict(list)
for c, f in zip(rest.cik, rest.file_date): RF[c].append(f)
for c in RF: RF[c] = np.array(sorted(RF[c]), dtype="datetime64[ns]")
def filed_before(c, t):
    a = RF.get(c); return bool(a is not None and (a < np.datetime64(t)).any())

# lifecycles by firm, with the "other firm", role of the firm and exposure of the lifecycle in both senses
log("classify every lifecycle from each firm's side")
rows = []
for r in el.itertuples(index=False):
    for firm, other in ((r.company_a, r.company_b), (r.company_b, r.company_a)):
        role = "destination" if (r.origin is not None and r.origin == other) else ("origin" if (r.origin is not None and r.origin == firm) else "undirected")
        other_filed_before_formation = filed_before(other, r.edge_birth)
        rows.append((firm, r.lid, r.edge_birth, r.edge_death, role, other_filed_before_formation))
LF = pd.DataFrame(rows, columns=["firm", "lid", "birth", "death", "role", "other_prior"])
LF["inbound_exposed"] = (LF.role == "destination") & LF.other_prior
LF["anyrole_exposed"] = LF.other_prior
BYF = {f: g for f, g in LF.groupby("firm")}

# the focal pair's own lifecycle id: match on the unordered firm pair and the director and the formation date
el_key = {(min(a, b), max(a, b), d, pd.Timestamp(t)): i for a, b, d, t, i in zip(el.company_a, el.company_b, el.director, el.edge_birth, el.lid)}
eq["lid"] = [el_key.get((min(s, d), max(s, d), dr, pd.Timestamp(t)), -1) for s, d, dr, t in zip(eq.src, eq.dst, eq.director, eq.birth)]
log(f"focal lifecycle identified for {(eq.lid >= 0).mean():.4f} of pairs")
assert (eq.lid >= 0).mean() > 0.999, "focal lifecycle not found for some pairs"

log("other exposed lifecycles of the destination in the pre and post windows")
def counts(d, t, lid):
    g = BYF.get(d)
    if g is None: return (0, 0, 0, 0, 0, 0)
    g = g[g.lid != lid]
    pre_lo, pre_hi, post_hi = t - Y3, t, t + Y3
    alive_pre = (g.birth < pre_hi) & (g.death >= pre_lo); alive_post = (g.birth <= post_hi) & (g.death >= t); formed_post = (g.birth >= t) & (g.birth <= post_hi)
    return (int((alive_pre & g.inbound_exposed).sum()), int((alive_post & g.inbound_exposed).sum()), int((formed_post & g.inbound_exposed).sum()),
            int((alive_pre & g.anyrole_exposed).sum()), int((alive_post & g.anyrole_exposed).sum()), int((formed_post & g.anyrole_exposed).sum()))
cc = np.array([counts(d, t, l) for d, t, l in zip(eq.dst, eq.birth, eq.lid)])
eq["in_pre"], eq["in_post"], eq["in_formed_post"], eq["any_pre"], eq["any_post"], eq["any_formed_post"] = cc.T
eq["no_other_inbound"] = ((eq.in_pre == 0) & (eq.in_post == 0)).astype(int)
eq["no_other_anyrole"] = ((eq.any_pre == 0) & (eq.any_post == 0)).astype(int)
# Post-registration addition (2026-12-05 17:2x, after the first run): the pre-registered restriction (2)/(3) conditions on lifecycles FORMED in the
# post window, which is post-treatment — boards that restate after t recruit from restating boards (Table 7), so excluding destinations with a
# post-window exposed tie removes post-window onsets selectively and manufactures a narrowing (first run: pre-gap +5.4, delta -4.2 on 5,551 pairs).
# The restriction determined by information up to t: no other inbound-exposed lifecycle alive at any time in [t-3y, t]; post-window exposure
# through ties formed after t is then handled by the window-specific stock covariate of specification (4), not by sample selection.
def alive_pre_incl_t(d, t, lid):
    g = BYF.get(d)
    if g is None: return (0, 0)
    g = g[g.lid != lid]; m = (g.birth <= t) & (g.death >= t - Y3)
    return (int((m & g.inbound_exposed).sum()), int((m & g.anyrole_exposed).sum()))
_pt = np.array([alive_pre_incl_t(d, t, l) for d, t, l in zip(eq.dst, eq.birth, eq.lid)])
eq["in_pre_incl_t"], eq["any_pre_incl_t"] = _pt.T
eq["no_other_inbound_pre"] = (eq.in_pre_incl_t == 0).astype(int)
eq["no_other_anyrole_pre"] = (eq.any_pre_incl_t == 0).astype(int)
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "n_pairs": int(len(eq)),
       "shares": {"destination_has_other_inbound_exposed_alive_in_either_window": round(float(1 - eq.no_other_inbound.mean()), 4),
                  "destination_has_other_anyrole_exposed_alive_in_either_window": round(float(1 - eq.no_other_anyrole.mean()), 4),
                  "mean_other_inbound_exposed_alive_pre": round(float(eq.in_pre.mean()), 3), "mean_other_inbound_exposed_alive_post": round(float(eq.in_post.mean()), 3),
                  "mean_other_anyrole_exposed_alive_pre": round(float(eq.any_pre.mean()), 3), "mean_other_anyrole_exposed_alive_post": round(float(eq.any_post.mean()), 3),
                  "clean_pairs_with_other_inbound_exposed_in_either_window": round(float((eq.loc[eq.exposed == 0, "no_other_inbound"] == 0).mean()), 4),
                  "clean_pairs_with_other_anyrole_exposed_in_either_window": round(float((eq.loc[eq.exposed == 0, "no_other_anyrole"] == 0).mean()), 4),
                  "exposed_pairs_with_other_inbound_exposed_in_either_window": round(float((eq.loc[eq.exposed == 1, "no_other_inbound"] == 0).mean()), 4)}}

log("known-answer controls")
KJ = json.load(open(f"{A.out}/K_rebuild{SFX}.json"))["K1_pairs"]["equal_window_3y"]
base_any = did_fe(eq, "pre_onset_3y", "out_onset_3y"); base_rec = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp="exposed5y")
ctrl = [("did_onset_cohortFE", base_any["diff_in_gaps_pp"], KJ["did_onset_cohortFE"]["diff_in_gaps_pp"]), ("did_onset_cohortFE pre", base_any["pre_gap_pp"], KJ["did_onset_cohortFE"]["pre_gap_pp"]),
        ("did_onset_cohortFE_recent", base_rec["diff_in_gaps_pp"], KJ["did_onset_cohortFE_recent"]["diff_in_gaps_pp"])]
OUT["known_answer_controls"] = [{"control": c, "recomputed": v, "published": p, "pass": bool(abs(v - p) <= 0.0015)} for c, v, p in ctrl]
for c in OUT["known_answer_controls"]: log(f"  {'PASS' if c['pass'] else 'FAIL'} {c['control']}: {c['recomputed']} vs {c['published']}")
if not all(c["pass"] for c in OUT["known_answer_controls"]): sys.exit("known-answer control failed")

log("estimates")
R = {}
for x, lab in (("exposed", "any"), ("exposed5y", "recent")):
    R[f"{lab}__baseline"] = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp=x)
    R[f"{lab}__no_other_inbound_exposed"] = did_fe(eq[eq.no_other_inbound == 1], "pre_onset_3y", "out_onset_3y", exp=x)
    R[f"{lab}__no_other_anyrole_exposed"] = did_fe(eq[eq.no_other_anyrole == 1], "pre_onset_3y", "out_onset_3y", exp=x)
    R[f"{lab}__no_other_inbound_exposed_pre_determined"] = did_fe(eq[eq.no_other_inbound_pre == 1], "pre_onset_3y", "out_onset_3y", exp=x)
    R[f"{lab}__no_other_anyrole_exposed_pre_determined"] = did_fe(eq[eq.no_other_anyrole_pre == 1], "pre_onset_3y", "out_onset_3y", exp=x)
    R[f"{lab}__no_other_inbound_exposed_pre_determined_with_post_stock"] = did_fe(eq[eq.no_other_inbound_pre == 1], "pre_onset_3y", "out_onset_3y", exp=x, extra=("in_post",))   # in_pre is zero by construction here, so the post-window stock enters as a pair covariate (+ x post)
    R[f"{lab}__stock_inbound_by_window"] = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp=x, window_vars=[("in_pre", "in_post", "stock_inbound")])
    R[f"{lab}__stock_anyrole_by_window"] = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp=x, window_vars=[("any_pre", "any_post", "stock_anyrole")])
    R[f"{lab}__stock_inbound_by_window_and_formed_post"] = did_fe(eq, "pre_onset_3y", "out_onset_3y", exp=x, window_vars=[("in_pre", "in_post", "stock_inbound")], extra=("in_formed_post",))
    # filing outcome for completeness
    R[f"{lab}__file_no_other_inbound_exposed"] = did_fe(eq[eq.no_other_inbound == 1], "pre_file_3y", "out_file_3y", exp=x)
OUT["estimates"] = R
OUT["restricted_sample"] = {"no_other_inbound": int(eq.no_other_inbound.sum()), "no_other_anyrole": int(eq.no_other_anyrole.sum()), "share_no_other_inbound": round(float(eq.no_other_inbound.mean()), 4), "share_no_other_anyrole": round(float(eq.no_other_anyrole.mean()), 4),
                            "exposed_share_in_no_other_inbound": round(float(eq.loc[eq.no_other_inbound == 1, "exposed"].mean()), 4), "exposed_share_all": round(float(eq.exposed.mean()), 4),
                            "no_other_inbound_pre_determined": int(eq.no_other_inbound_pre.sum()), "share_no_other_inbound_pre_determined": round(float(eq.no_other_inbound_pre.mean()), 4),
                            "no_other_anyrole_pre_determined": int(eq.no_other_anyrole_pre.sum()), "share_no_other_anyrole_pre_determined": round(float(eq.no_other_anyrole_pre.mean()), 4),
                            "exposed_share_in_no_other_inbound_pre_determined": round(float(eq.loc[eq.no_other_inbound_pre == 1, "exposed"].mean()), 4),
                            "post_window_onset_rate_all": round(float(eq.out_onset_3y.mean()), 4), "post_window_onset_rate_no_other_inbound": round(float(eq.loc[eq.no_other_inbound == 1, "out_onset_3y"].mean()), 4),
                            "post_window_onset_rate_no_other_inbound_pre_determined": round(float(eq.loc[eq.no_other_inbound_pre == 1, "out_onset_3y"].mean()), 4),
                            "share_with_post_window_exposed_tie_formed_by_post_onset": {"onset": round(float((eq.loc[eq.out_onset_3y == 1, "in_formed_post"] > 0).mean()), 4), "no_onset": round(float((eq.loc[eq.out_onset_3y == 0, "in_formed_post"] > 0).mean()), 4)}}
# pre-registration check (PREREG_N7 section A)
chk = {}
for lab in ("any", "recent"):
    r2 = R[f"{lab}__no_other_inbound_exposed"]; r4 = R[f"{lab}__stock_inbound_by_window"]; b = R[f"{lab}__baseline"]
    chk[f"A_{lab}_restricted_delta_in_[-1.5,1.5]"] = bool(-1.5 <= r2["diff_in_gaps_pp"] <= 1.5)
    chk[f"A_{lab}_restricted_pregap_in_[1,3]"] = bool(1.0 <= r2["pre_gap_pp"] <= 3.0)
    chk[f"A_{lab}_stock_coef_in_[0,1]"] = bool(0 <= r4["coef_stock_inbound_pp"] <= 1.0)
    chk[f"A_{lab}_delta_with_stock_within_0.5_of_baseline"] = bool(abs(r4["diff_in_gaps_pp"] - b["diff_in_gaps_pp"]) <= 0.5)
chk["A_restricted_share_in_[0.20,0.45]"] = bool(0.20 <= OUT["restricted_sample"]["share_no_other_inbound"] <= 0.45)
for lab in ("any", "recent"):   # post-registration: the pre-determined restriction evaluated against the same bands
    r = R[f"{lab}__no_other_inbound_exposed_pre_determined"]
    chk[f"A_post_registration_{lab}_pre_determined_delta_in_[-1.5,1.5]"] = bool(-1.5 <= r["diff_in_gaps_pp"] <= 1.5)
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk}
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_contamination{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_contamination{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
for k, v in R.items(): log(f"  {k}: n {v['n_pairs']:,} pre {v['pre_gap_pp']:+.2f} ({v['se_pre_pp']:.2f}) delta {v['diff_in_gaps_pp']:+.2f} ({v['se_pp']:.2f}) upper {v['upper_limit_pp']:+.2f}" + (f" stock {v.get('coef_stock_inbound_pp', v.get('coef_stock_anyrole_pp'))} ({v.get('se_stock_inbound_pp', v.get('se_stock_anyrole_pp'))})" if 'coef_stock_inbound_pp' in v or 'coef_stock_anyrole_pp' in v else ""))
