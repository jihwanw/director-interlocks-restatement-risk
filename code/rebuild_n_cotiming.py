#!/usr/bin/env python3
"""
rebuild_n_cotiming.py — Module N5 (2026-12-01): are the misstatement onsets of connected firms synchronised, and does the tie add to industry?

Question. Module N3 found that the pre-formation onset gap between exposed and clean destinations exists only within pairs that share an
industry or an auditor. Two accounts remain: (a) a common shock — connected same-industry firms misstate at the same time because the same
accounting problem hits both; (b) homophily on a persistent trait — the firms are alike in reporting risk but their misstatements are not
timed together. A shared director could also synchronise onsets (a co-restatement channel). The two accounts differ in TIMING, which the
restatement feed observes (res_begin_date).

Design. Appointment-direction pairs formed 2004–2022 (module K `eq`) in which BOTH firms have a misstated-period onset within ±3 years of the
appointment date (3,843 pairs). For each pair, Δt = the smallest |destination onset − origin onset| over all onset pairs in the window, and
SYNC_k = 1 if Δt ≤ k months (k = 6, 12). Benchmarks: for each connected pair, 20 pseudo-pairs replace the origin by a firm that (i) never
shared a director with the destination (no edge in the lifecycle file in either direction), (ii) has an onset within ±3 years of the same
appointment date, and (iii) — in the matched benchmark — has the origin's 2-digit SIC; the unmatched benchmark drops (iii). The pseudo-origin's
onsets are measured on the same calendar window, so the benchmark SYNC shares embed the calendar clustering of restatement waves.
Statistics: SYNC shares for connected pairs, split by same/different industry and same/different current auditor; benchmark shares; the
paired difference (connected pair's SYNC minus the mean SYNC of its 20 pseudo-pairs), with destination-clustered SE; the sign of Δt
(destination after origin) and whether the destination onset falls after the appointment.

Pre-registered expectations (written 2026-12-01 14:0x before the run):
  E1 Same-industry connected pairs are more synchronised than different-industry connected pairs: SYNC_12 higher by 5–15 pp.
  E2 Connected pairs vs matched (same-SIC2, unconnected) benchmark: excess SYNC_12 of 0–5 pp — i.e. once industry and calendar time are
     held, the director tie adds little synchronisation (the common-shock reading); an excess above 8 pp would favour a tie-borne
     co-restatement channel and is treated as a bug first (check the benchmark's calendar alignment).
  E3 Connected pairs vs unmatched benchmark: excess SYNC_12 of 3–10 pp (industry alignment is what the tie carries).
  E4 Δt is roughly symmetric around zero (share destination-after-origin 0.40–0.60); a share above 0.65 would indicate directed timing.
Outputs: results_rebuild/N_cotiming{suffix}.json

Post-registration additions (2026-12-02, after the 2026-12-01 check `20_R1_after_BAR_desk_reject_2026-12-01/analysis/check_cotiming_direction.py`
reproduced this module and showed that E4 was mis-specified): the matched benchmark is NOT symmetric in the sign of Δt (same-day onsets,
dt == 0, are 14 percent of benchmark pairs and 18 percent of connected pairs, and the benchmark leans origin-after-destination), so the share
dst-after-origin alone cannot show symmetry. Each block now also reports the share origin-after-destination, the share same-day, the paired
excess of each share over the matched benchmark, the (after − before) asymmetry for connected pairs, the benchmark, and their paired difference,
all with destination-clustered SEs; and a block for pairs sharing none of 2-digit SIC, business state and current auditor (the module-N3
partition) is added. The pre-registered items E1–E4 are left as written and evaluated as before.
Post-registration additions (2026-12-05, round-1 review of the Social Networks draft, request 2; pre-registered ranges in
30_R0_SN_2026-12/reviews/sn_focus/PREREG_N6_reviewer_requests_2026-12-05.md): three further benchmarks per connected pair — pseudo-origins
sharing the destination's current auditor (B2), sharing it and the origin's 2-digit SIC (B3), and SIC-matched pseudo-origins with the
origin's prior-filing status (B4) — each from its own random stream, so that every value computed on 2026-12-02 reproduces exactly (the
script checks this against the previous output file and records the result under `reproduction_of_previous_file`).
Post-registration additions (2026-12-05, round-2 review request B; pre-registered in PREREG_N7_round2_requests_2026-12-05.md section B): two benchmarks
matched on the destination's fiscal-year end — the modal month-day of the registrant's SOX 404 `fye_ic_op` dates (data/sox404_icfr_wrds_2026-10-13.csv.gz;
registrants without an opinion have no fiscal-year end here and no benchmark of this kind): (B5) same fiscal-year end and the origin's 2-digit SIC;
(B6) same fiscal-year end and the destination's current auditor. Separate random streams (seed + 4, + 5); every earlier value reproduces.
Amendment B' (2026-12-05 22:3x, PREREG_N7 Amendment B', written before the run): B5/B6 give every pseudo-origin the destination's fiscal-year end
although the actual origin shares it only in part of the connected pairs, so they over-correct (same-day excess turns negative). (B7) origin's SIC and
the pseudo-origin shares the destination's fiscal-year end if and only if the origin does; (B8) destination's current auditor under the same status
condition; pairs with either fiscal-year end unknown have no B7/B8 benchmark. Streams seed + 6, + 7. Also recorded: the share of connected pairs whose
two firms share a fiscal-year end.
Post-registration additions (2026-12-06, module N8; round-5 review requests N1 and N4; pre-registered in PREREG_N8_round5_requests_2026-12-06.md): (B9) pseudo-origins
from the origin's 2-digit SIC pool with the SAME NUMBER OF ONSETS in the +-3-year window as the origin (exactly 1, exactly 2, or 3 or more), stream seed + 8; a
single-onset block (origins with exactly one onset in the window); the distribution of onset counts for origins and for the industry-matched pseudo-origins; draw-level
records of the pseudo-origin firm for every benchmark, from which the paired excesses get a two-way (destination x origin-side firm) standard error beside the
destination-clustered one (known-answer control: the destination-only version of the new code equals the published SE); and the industry-matched benchmark redrawn
with 100 draws per pair on stream seed + 9. No existing random stream is touched; the reproduction check on the 48 published cells must still report 0 mismatches.
"""
import argparse, json, os, sys, time
from collections import defaultdict
import numpy as np, pandas as pd

t0 = time.time()
def log(m): print(f"[{time.time()-t0:6.0f}s] {m}"); sys.stdout.flush()
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--data", default="data"); ap.add_argument("--out", default="results_rebuild"); ap.add_argument("--draws", type=int, default=20); ap.add_argument("--seed", type=int, default=20261201)
A = ap.parse_args(); D = A.data; SFX = A.suffix; rng = np.random.default_rng(A.seed)
HORIZON = pd.Timestamp("2025-12-31"); W = pd.Timedelta(days=3 * 365)
def norm_cik(s): return pd.Series(s).astype(str).str.replace(r"\.0$", "", regex=True).str.lstrip("0")

log("inputs")
pb = pd.read_csv(f"{D}/pair_base_k{SFX}.csv", parse_dates=["birth"], dtype={"src": str, "dst": str}); pb["src"] = norm_cik(pb.src); pb["dst"] = norm_cik(pb.dst)
eq = pb[(pb.src_is_origin.astype(str) == "True") & (pb.by <= 2022)].copy()
rest = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date", "res_begin_date"]); rest["cik"] = norm_cik(rest.company_fkey)
rest = rest[rest.file_date.notna() & (rest.file_date <= HORIZON) & rest.res_begin_date.notna()]
RO = defaultdict(list)
for c, b in zip(rest.cik, rest.res_begin_date): RO[c].append(b)
for c in RO: RO[c] = np.array(sorted(RO[c]), dtype="datetime64[ns]")
el = pd.read_csv(f"{D}/edge_lifecycles_k{SFX}.csv", dtype={"company_a": str, "company_b": str}); el["company_a"] = norm_cik(el.company_a); el["company_b"] = norm_cik(el.company_b)
CONNECTED = set(zip(el.company_a, el.company_b)) | set(zip(el.company_b, el.company_a))
sic = pd.read_csv(f"{D}/sec_sic_by_cik.csv", dtype=str).fillna(""); sic["cik"] = norm_cik(sic.cik); SIC2 = dict(zip(sic.cik, sic.sic.str[:2]))
eq["same_sic2"] = [int(SIC2.get(s, "") != "" and SIC2.get(s, "") == SIC2.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["sic_known_both"] = [int(SIC2.get(s, "") != "" and SIC2.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]
adr = pd.read_csv(f"{D}/sec_address_by_cik.csv", dtype=str).fillna(""); adr["cik"] = norm_cik(adr["cik"]); STATE = dict(zip(adr.cik, adr.biz_state))   # business state, as in rebuild_n_sorting.py
eq["same_state"] = [int(STATE.get(s, "") != "" and STATE.get(s, "") == STATE.get(d, "")) for s, d in zip(eq.src, eq.dst)]
eq["state_known_both"] = [int(STATE.get(s, "") != "" and STATE.get(d, "") != "") for s, d in zip(eq.src, eq.dst)]

def onsets_in_window(c, t):
    a = RO.get(c); 
    if a is None: return np.array([], dtype="datetime64[ns]")
    t64 = np.datetime64(t); return a[(a >= t64 - np.timedelta64(W)) & (a <= t64 + np.timedelta64(W))]
def min_abs_dt_months(a, b):
    d = (a[:, None] - b[None, :]).astype("timedelta64[D]").astype(float) / 30.4375   # destination minus origin, months
    i = np.unravel_index(np.argmin(np.abs(d)), d.shape); return float(d[i])

log("connected pairs with onsets at both firms")
rows = []
for s, d, t, same, known, aud, sst, stk in zip(eq.src, eq.dst, eq.birth, eq.same_sic2, eq.sic_known_both, eq.same_current_auditor, eq.same_state, eq.state_known_both):
    so = onsets_in_window(s, t); do = onsets_in_window(d, t)
    if len(so) and len(do):
        dt = min_abs_dt_months(do, so)
        rows.append({"src": s, "dst": d, "birth": t, "same_sic2": same, "sic_known_both": known, "same_auditor": int(aud), "dt_months": dt, "sync6": int(abs(dt) <= 6), "sync12": int(abs(dt) <= 12),
                     "dst_after_origin": int(dt > 0), "origin_after_dst": int(dt < 0), "same_day": int(dt == 0), "same_state": sst, "state_known_both": stk, "dst_onset_after_appt": int((do > np.datetime64(t)).any()), "src_sic2": SIC2.get(s, "")})
cp = pd.DataFrame(rows); log(f"connected pairs with both onsets: {len(cp):,}")

# benchmark pools: firms with any onset, by SIC2
firms_with_onsets = np.array(list(RO.keys())); firm_sic = np.array([SIC2.get(c, "") for c in firms_with_onsets])
pool_by_sic = {s: firms_with_onsets[firm_sic == s] for s in set(firm_sic) if s}
log("benchmarks")
DRAWS = defaultdict(list)   # 2026-12-06 (module N8): DRAWS[tag] = per-pair list of (pseudo-origin firm, sync6, sync12, after, before, same) in pair order; recording does not touch any random stream
def draw_bench(dst, t, src_sic, matched, rec=None):
    """mean sync6/sync12 and share dst-after over up to A.draws pseudo-origins with an onset in the window, unconnected to dst"""
    pool = pool_by_sic.get(src_sic, firms_with_onsets) if matched else firms_with_onsets
    if rec is not None: rec.append([])
    if len(pool) < 5: return (np.nan, np.nan, np.nan, 0, np.nan, np.nan)
    got6 = []; got12 = []; after = []; before = []; same = []; tries = 0
    do = onsets_in_window(dst, t)
    while len(got12) < A.draws and tries < 400:
        tries += 1; c = pool[rng.integers(len(pool))]
        if c == dst or (c, dst) in CONNECTED: continue
        oo = onsets_in_window(c, t)
        if not len(oo): continue
        dt = min_abs_dt_months(do, oo); got6.append(int(abs(dt) <= 6)); got12.append(int(abs(dt) <= 12)); after.append(int(dt > 0)); before.append(int(dt < 0)); same.append(int(dt == 0))
        if rec is not None: rec[-1].append((c, got6[-1], got12[-1], after[-1], before[-1], same[-1]))
    if not got12: return (np.nan, np.nan, np.nan, 0, np.nan, np.nan)
    return (float(np.mean(got6)), float(np.mean(got12)), float(np.mean(after)), len(got12), float(np.mean(before)), float(np.mean(same)))
bm = [draw_bench(d, t, s2, True, DRAWS["bm"]) for d, t, s2 in zip(cp.dst, cp.birth, cp.src_sic2)]
bu = [draw_bench(d, t, s2, False, DRAWS["bu"]) for d, t, s2 in zip(cp.dst, cp.birth, cp.src_sic2)]
cp["bm_sync6"], cp["bm_sync12"], cp["bm_after"], cp["bm_n"], cp["bm_before"], cp["bm_same"] = zip(*bm); cp["bu_sync6"], cp["bu_sync12"], cp["bu_after"], cp["bu_n"], cp["bu_before"], cp["bu_same"] = zip(*bu)

# ----------------------------------------------------------------------------------------------------------------------------------------------------
# Post-registration additions (2026-12-05; round-1 review request 2, pre-registered in 30_R0_SN_2026-12/reviews/sn_focus/PREREG_N6_reviewer_requests_2026-12-05.md):
# benchmarks matched on the DESTINATION's current auditor (B2), on the destination's auditor and the origin's 2-digit SIC (B3), and SIC-matched
# pseudo-origins that, like the origin, had or had not filed a restatement before the appointment (B4). Each variant draws from its own random
# stream (seed + 1, + 2, + 3), so the SIC-matched and unmatched draws above are unchanged. Auditor = data/auditor_company.csv = audit.feed07_current_auditor
# (one row per registrant, the auditor current at the 2026-06 extract; FIELD_DEFINITIONS_2026-10-15.md), the same source as same_current_auditor.
log("post-registration benchmarks: auditor-matched, SIC-and-auditor-matched, SIC-and-prior-filing-matched")
aud = pd.read_csv(f"{D}/auditor_company.csv", usecols=["company_fkey", "auditor_key"]); aud["c"] = norm_cik(aud.company_fkey)
AUD = dict(zip(aud.c, aud.auditor_key))                                        # one auditor key per registrant (71,979 rows, 71,979 unique ciks, checked 2026-12-05)
assert aud.c.is_unique, "auditor file is expected to carry one row per registrant"
rest_all = pd.read_csv(f"{D}/restatements_with_dates.csv", parse_dates=["file_date"]); rest_all["cik"] = norm_cik(rest_all.company_fkey)
rest_all = rest_all[rest_all.file_date.notna() & (rest_all.file_date <= HORIZON)]
RFD = defaultdict(list)
for c, f in zip(rest_all.cik, rest_all.file_date): RFD[c].append(f)
for c in RFD: RFD[c] = np.array(sorted(RFD[c]), dtype="datetime64[ns]")
def filed_before(c, t):
    a = RFD.get(c); return int(a is not None and bool((a < np.datetime64(t)).any()))
firm_aud = np.array([AUD.get(c, np.nan) for c in firms_with_onsets], dtype=float)
pool_by_aud = {a: firms_with_onsets[firm_aud == a] for a in set(firm_aud[~np.isnan(firm_aud)])}
pool_by_sic_aud = {(s, a): firms_with_onsets[(firm_sic == s) & (firm_aud == a)] for s in set(firm_sic) if s for a in set(firm_aud[(firm_sic == s) & ~np.isnan(firm_aud)])}
cp["dst_aud"] = [AUD.get(d, np.nan) for d in cp.dst]
cp["origin_filed_before"] = [filed_before(s, t) for s, t in zip(cp.src, cp.birth)]
def count_bin(k): return 3 if k >= 3 else int(k)   # 2026-12-06 (N8, B9): onset-count classes 1, 2, 3-or-more
def draw_from(pool, dst, t, rng_, prior=None, fye_same=None, dst_fye=None, rec=None, n_onsets=None, draws=None):
    """as draw_bench, from an explicit pool and random stream; `prior` (0/1) requires the pseudo-origin to match the origin's prior-filing status;
    `fye_same` (0/1) requires the pseudo-origin to share the destination's fiscal-year end `dst_fye` if and only if the origin does (firms without a
    fiscal-year end are skipped under that condition) — Amendment B', 2026-12-05; `n_onsets` (1, 2 or 3 = three or more) requires the pseudo-origin to
    have that number of onsets in the window — module N8 B9, 2026-12-06; `rec` collects (firm, sync6, sync12, after, before, same) per accepted draw;
    `draws` overrides A.draws (the 100-draw benchmark of N8)"""
    if rec is not None: rec.append([])
    if pool is None or len(pool) < 5: return (np.nan, np.nan, np.nan, 0, np.nan, np.nan)
    got6 = []; got12 = []; after = []; before = []; same = []; tries = 0; ndraw = A.draws if draws is None else draws
    do = onsets_in_window(dst, t)
    while len(got12) < ndraw and tries < (400 if draws is None else 20 * ndraw):
        tries += 1; c = pool[rng_.integers(len(pool))]
        if c == dst or (c, dst) in CONNECTED: continue
        if prior is not None and filed_before(c, t) != prior: continue
        if fye_same is not None:
            cf = FYE.get(c, "")
            if not cf or int(cf == dst_fye) != fye_same: continue
        oo = onsets_in_window(c, t)
        if not len(oo): continue
        if n_onsets is not None and count_bin(len(oo)) != n_onsets: continue
        dt = min_abs_dt_months(do, oo); got6.append(int(abs(dt) <= 6)); got12.append(int(abs(dt) <= 12)); after.append(int(dt > 0)); before.append(int(dt < 0)); same.append(int(dt == 0))
        if rec is not None: rec[-1].append((c, got6[-1], got12[-1], after[-1], before[-1], same[-1]))
    if not got12: return (np.nan, np.nan, np.nan, 0, np.nan, np.nan)
    return (float(np.mean(got6)), float(np.mean(got12)), float(np.mean(after)), len(got12), float(np.mean(before)), float(np.mean(same)))
rng2, rng3, rng4 = np.random.default_rng(A.seed + 1), np.random.default_rng(A.seed + 2), np.random.default_rng(A.seed + 3)
ba = [draw_from(pool_by_aud.get(a) if not np.isnan(a) else None, d, t, rng2, rec=DRAWS["ba"]) for d, t, a in zip(cp.dst, cp.birth, cp.dst_aud)]
bsa = [draw_from(pool_by_sic_aud.get((s2, a)) if (not np.isnan(a) and s2) else None, d, t, rng3, rec=DRAWS["bsa"]) for d, t, a, s2 in zip(cp.dst, cp.birth, cp.dst_aud, cp.src_sic2)]
bsp = [draw_from(pool_by_sic.get(s2, firms_with_onsets), d, t, rng4, prior=p, rec=DRAWS["bsp"]) for d, t, s2, p in zip(cp.dst, cp.birth, cp.src_sic2, cp.origin_filed_before)]
ic_ = pd.read_csv(f"{D}/sox404_icfr_wrds_2026-10-13.csv.gz", usecols=["company_fkey", "fye_ic_op"], parse_dates=["fye_ic_op"], low_memory=False).dropna()
ic_["c"] = norm_cik(ic_.company_fkey); ic_["md"] = ic_.fye_ic_op.dt.strftime("%m-%d")
FYE = ic_.groupby("c")["md"].agg(lambda s_: s_.value_counts().index[0]).to_dict()      # modal fiscal-year-end month-day per registrant (20,231 registrants)
firm_fye = np.array([FYE.get(c, "") for c in firms_with_onsets])
pool_by_fye_sic = {(f_, s_): firms_with_onsets[(firm_fye == f_) & (firm_sic == s_)] for f_ in set(firm_fye) if f_ for s_ in set(firm_sic[firm_fye == f_]) if s_}
pool_by_fye_aud = {(f_, a_): firms_with_onsets[(firm_fye == f_) & (firm_aud == a_)] for f_ in set(firm_fye) if f_ for a_ in set(firm_aud[(firm_fye == f_) & ~np.isnan(firm_aud)])}
cp["dst_fye"] = [FYE.get(d, "") for d in cp.dst]
rng5, rng6 = np.random.default_rng(A.seed + 4), np.random.default_rng(A.seed + 5)
bfs = [draw_from(pool_by_fye_sic.get((f_, s2)) if (f_ and s2) else None, d, t, rng5) for d, t, f_, s2 in zip(cp.dst, cp.birth, cp.dst_fye, cp.src_sic2)]
bfa = [draw_from(pool_by_fye_aud.get((f_, a)) if (f_ and not np.isnan(a)) else None, d, t, rng6) for d, t, f_, a in zip(cp.dst, cp.birth, cp.dst_fye, cp.dst_aud)]
# Amendment B' (2026-12-05 22:3x): fiscal-year-end STATUS matched — the pseudo-origin shares the destination's fiscal-year end iff the origin does
cp["src_fye"] = [FYE.get(o, "") for o in cp.src]
cp["fye_both_known"] = ((cp.dst_fye != "") & (cp.src_fye != "")).astype(int); cp["same_fye"] = ((cp.fye_both_known == 1) & (cp.dst_fye == cp.src_fye)).astype(int)
rng7, rng8 = np.random.default_rng(A.seed + 6), np.random.default_rng(A.seed + 7)
bfs2 = [draw_from(pool_by_sic.get(s2, firms_with_onsets), d, t, rng7, fye_same=int(sf), dst_fye=f_, rec=DRAWS["bfs2"]) if kb else (DRAWS["bfs2"].append([]) or (np.nan, np.nan, np.nan, 0, np.nan, np.nan)) for d, t, f_, s2, kb, sf in zip(cp.dst, cp.birth, cp.dst_fye, cp.src_sic2, cp.fye_both_known, cp.same_fye)]
bfa2 = [draw_from(pool_by_aud.get(a) if not np.isnan(a) else None, d, t, rng8, fye_same=int(sf), dst_fye=f_, rec=DRAWS["bfa2"]) if kb else (DRAWS["bfa2"].append([]) or (np.nan, np.nan, np.nan, 0, np.nan, np.nan)) for d, t, f_, a, kb, sf in zip(cp.dst, cp.birth, cp.dst_fye, cp.dst_aud, cp.fye_both_known, cp.same_fye)]
# ---- module N8 (2026-12-06; PREREG_N8 N1): B9 onset-count-matched pseudo-origins (origin's 2-digit SIC; same onset-count class 1 / 2 / 3+), stream seed + 8;
#      N4: industry-matched benchmark with 100 draws per pair, stream seed + 9. The origin's onset count in the window is the quantity the benchmark matches.
cp["src_n_onsets"] = [len(onsets_in_window(s, t)) for s, t in zip(cp.src, cp.birth)]
cp["dst_n_onsets"] = [len(onsets_in_window(d, t)) for d, t in zip(cp.dst, cp.birth)]
assert (cp.src_n_onsets >= 1).all() and (cp.dst_n_onsets >= 1).all(), "every connected pair in this sample has an onset at both firms by construction"
cp["src_count_bin"] = [count_bin(k) for k in cp.src_n_onsets]
rng9, rng10 = np.random.default_rng(A.seed + 8), np.random.default_rng(A.seed + 9)
bcnt = [draw_from(pool_by_sic.get(s2, firms_with_onsets), d, t, rng9, n_onsets=int(kb), rec=DRAWS["bcnt"]) for d, t, s2, kb in zip(cp.dst, cp.birth, cp.src_sic2, cp.src_count_bin)]
b100 = [draw_from(pool_by_sic.get(s2, firms_with_onsets), d, t, rng10, rec=DRAWS["b100"], draws=100) for d, t, s2 in zip(cp.dst, cp.birth, cp.src_sic2)]
# Amendment N1' (2026-12-06 18:5x, PREREG_N8): B11 = the destination's current auditor's clients with the origin's onset-count class, stream seed + 10
rng11 = np.random.default_rng(A.seed + 10)
bacnt = [draw_from(pool_by_aud.get(a) if not np.isnan(a) else None, d, t, rng11, n_onsets=int(kb), rec=DRAWS["bacnt"]) for d, t, a, kb in zip(cp.dst, cp.birth, cp.dst_aud, cp.src_count_bin)]
for tag, arr in (("ba", ba), ("bsa", bsa), ("bsp", bsp), ("bfs", bfs), ("bfa", bfa), ("bfs2", bfs2), ("bfa2", bfa2), ("bcnt", bcnt), ("b100", b100), ("bacnt", bacnt)):
    cp[f"{tag}_sync6"], cp[f"{tag}_sync12"], cp[f"{tag}_after"], cp[f"{tag}_n"], cp[f"{tag}_before"], cp[f"{tag}_same"] = zip(*arr)
# the industry-matched pseudo-origins' onset counts (the multiplicity the B9 benchmark removes), from the draw records
cp["bm_mean_n_onsets"] = [float(np.mean([len(onsets_in_window(c, t)) for c, *_ in recs])) if recs else np.nan for recs, t in zip(DRAWS["bm"], cp.birth)]
log(f"N8: origins' onsets in window mean {cp.src_n_onsets.mean():.3f} (shares 1/2/3+: {(cp.src_count_bin == 1).mean():.3f}/{(cp.src_count_bin == 2).mean():.3f}/{(cp.src_count_bin == 3).mean():.3f}); industry-matched pseudo-origins mean {cp.bm_mean_n_onsets.mean():.3f}; pairs with a count-matched benchmark {(cp.bcnt_n > 0).sum():,} of {len(cp):,}; 100-draw benchmark pairs {(cp.b100_n > 0).sum():,}, mean draws {cp.b100_n[cp.b100_n > 0].mean():.1f}")
assert len(DRAWS["bm"]) == len(cp) and len(DRAWS["bcnt"]) == len(cp) and len(DRAWS["ba"]) == len(cp) and len(DRAWS["bfs2"]) == len(cp), "one draw record per pair per benchmark"
assert all(len(r) == n for r, n in zip(DRAWS["bm"], cp.bm_n)) and all(len(r) == n for r, n in zip(DRAWS["bcnt"], cp.bcnt_n)), "draw records match the accepted-draw counts"
log(f"pairs with a fiscal-year-end benchmark: FYE+SIC {(cp.bfs_n > 0).sum():,}; FYE+auditor {(cp.bfa_n > 0).sum():,} of {len(cp):,}; destinations with a fiscal-year end {(cp.dst_fye != '').mean():.3f}")
log(f"status-matched: FYE-status+SIC {(cp.bfs2_n > 0).sum():,}; FYE-status+auditor {(cp.bfa2_n > 0).sum():,}; pairs with both fiscal-year ends known {cp.fye_both_known.sum():,}, sharing one {cp.same_fye.sum():,} ({cp.same_fye.sum()/max(cp.fye_both_known.sum(),1):.3f})")
log(f"pairs with a benchmark: auditor-matched {(cp.ba_n > 0).sum():,}; SIC-and-auditor-matched {(cp.bsa_n > 0).sum():,}; SIC-and-prior-filing-matched {(cp.bsp_n > 0).sum():,} of {len(cp):,}")

def mean_se_cluster(x, g):
    x = np.asarray(x, float); ok = ~np.isnan(x); x = x[ok]; g = np.asarray(g)[ok]
    m = x.mean(); r = x - m; codes = pd.factorize(g)[0]; s = np.bincount(codes, weights=r); se = np.sqrt((s ** 2).sum()) / len(x)
    return {"mean": round(float(m), 4), "se": round(float(se), 4), "n": int(len(x))}
def block(df):
    out = {"n_pairs": int(len(df)), "sync6": mean_se_cluster(df.sync6, df.dst), "sync12": mean_se_cluster(df.sync12, df.dst),
           "bench_matched_sync12": mean_se_cluster(df.bm_sync12, df.dst), "bench_unmatched_sync12": mean_se_cluster(df.bu_sync12, df.dst),
           "excess_vs_matched_sync12": mean_se_cluster(df.sync12 - df.bm_sync12, df.dst), "excess_vs_unmatched_sync12": mean_se_cluster(df.sync12 - df.bu_sync12, df.dst),
           "excess_vs_matched_sync6": mean_se_cluster(df.sync6 - df.bm_sync6, df.dst),
           "share_dst_after_origin": mean_se_cluster(df.dst_after_origin, df.dst), "bench_matched_share_dst_after": mean_se_cluster(df.bm_after, df.dst),
           # post-registration additions (2026-12-02): sign decomposition of dt and paired excesses over the matched benchmark
           "share_origin_after_dst": mean_se_cluster(df.origin_after_dst, df.dst), "bench_matched_share_origin_after": mean_se_cluster(df.bm_before, df.dst),
           "share_same_day": mean_se_cluster(df.same_day, df.dst), "bench_matched_share_same_day": mean_se_cluster(df.bm_same, df.dst),
           "excess_dst_after_origin": mean_se_cluster(df.dst_after_origin - df.bm_after, df.dst),
           "excess_origin_after_dst": mean_se_cluster(df.origin_after_dst - df.bm_before, df.dst),
           "excess_same_day": mean_se_cluster(df.same_day - df.bm_same, df.dst),
           "asymmetry_after_minus_before": {"connected": mean_se_cluster(df.dst_after_origin - df.origin_after_dst, df.dst),
                                            "benchmark": mean_se_cluster(df.bm_after - df.bm_before, df.dst),
                                            "excess": mean_se_cluster((df.dst_after_origin - df.origin_after_dst) - (df.bm_after - df.bm_before), df.dst)},
           "share_dst_onset_after_appointment": round(float(df.dst_onset_after_appt.mean()), 4),
           "fiscal_year_end": {"pairs_both_known": int(df.fye_both_known.sum()), "share_sharing_fye_among_known": round(float(df.same_fye.sum() / max(df.fye_both_known.sum(), 1)), 4)},   # Amendment B'
           "dt_months_quantiles": {q: round(float(df.dt_months.quantile(q)), 1) for q in (0.1, 0.25, 0.5, 0.75, 0.9)}}
    # post-registration additions (2026-12-05): benchmarks matched on the destination's current auditor (B2), on auditor and the origin's SIC (B3),
    # and SIC-matched pseudo-origins with the origin's prior-filing status (B4); excesses are paired differences over pairs that have that benchmark
    out["onset_counts"] = {"origin_mean": round(float(df.src_n_onsets.mean()), 3), "origin_share_1_2_3plus": [round(float((df.src_count_bin == k).mean()), 4) for k in (1, 2, 3)],
                           "destination_mean": round(float(df.dst_n_onsets.mean()), 3), "industry_matched_pseudo_origin_mean": round(float(df.bm_mean_n_onsets.mean()), 3),
                           "origin_minus_pseudo_origin_mean": mean_se_cluster(df.src_n_onsets - df.bm_mean_n_onsets, df.dst)}   # 2026-12-06 (N8)
    for tag, name in (("ba", "auditor_matched"), ("bsa", "sic_and_auditor_matched"), ("bsp", "sic_and_prior_filing_matched"), ("bfs", "fye_and_sic_matched"), ("bfa", "fye_and_auditor_matched"), ("bfs2", "fye_status_and_sic_matched"), ("bfa2", "fye_status_and_auditor_matched"), ("bcnt", "sic_and_onset_count_matched"), ("b100", "sic_matched_100_draws"), ("bacnt", "auditor_and_onset_count_matched")):
        # 2026-12-05 (round-2 review): common support — pairs that have BOTH this benchmark and the SIC-matched one, so that "the same pairs" is exact
        # and the attenuation (SIC-matched excess minus this excess) carries a paired, destination-clustered SE
        has = df[(df[f"{tag}_n"] > 0) & (df["bm_n"] > 0)]
        out[f"bench_{name}"] = {"n_pairs_with_benchmark": int(len(has)), "n_pairs_with_this_benchmark_any": int((df[f"{tag}_n"] > 0).sum()),
                               "sync12": mean_se_cluster(has[f"{tag}_sync12"], has.dst) if len(has) else None,
                               "sync12_connected_same_pairs": mean_se_cluster(has.sync12, has.dst) if len(has) else None,
                               "excess_sync12": mean_se_cluster(has.sync12 - has[f"{tag}_sync12"], has.dst) if len(has) else None,
                               "excess_sync6": mean_se_cluster(has.sync6 - has[f"{tag}_sync6"], has.dst) if len(has) else None,
                               "excess_vs_sic_matched_same_pairs": mean_se_cluster(has.sync12 - has.bm_sync12, has.dst) if len(has) else None,
                               "attenuation_sic_matched_minus_this_sync12": mean_se_cluster(has[f"{tag}_sync12"] - has.bm_sync12, has.dst) if len(has) else None,
                               "excess_dst_after_origin": mean_se_cluster(has.dst_after_origin - has[f"{tag}_after"], has.dst) if len(has) else None,
                               "excess_dst_after_origin_sic_matched_same_pairs": mean_se_cluster(has.dst_after_origin - has.bm_after, has.dst) if len(has) else None,
                               "reversal_difference_dst_after": mean_se_cluster(has[f"{tag}_after"] - has.bm_after, has.dst) if len(has) else None,
                               "same_day_share_benchmark": mean_se_cluster(has[f"{tag}_same"], has.dst) if len(has) else None,
                               "excess_same_day": mean_se_cluster(has.same_day - has[f"{tag}_same"], has.dst) if len(has) else None,
                               "excess_same_day_sic_matched_same_pairs": mean_se_cluster(has.same_day - has.bm_same, has.dst) if len(has) else None}
    return out
OUT = {"generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"), "suffix": SFX, "draws_per_pair": A.draws, "seed": A.seed,
       "definitions": {"window": "onsets within ±3 years of the appointment date at both firms", "dt": "destination onset minus origin onset, months, closest pair",
                       "benchmark_matched": "pseudo-origin with an onset in the same window, never connected to the destination, same 2-digit SIC as the origin",
                       "benchmark_unmatched": "same without the SIC condition"},
       "all": block(cp), "same_sic2": block(cp[(cp.sic_known_both == 1) & (cp.same_sic2 == 1)]), "different_sic2": block(cp[(cp.sic_known_both == 1) & (cp.same_sic2 == 0)]),
       "same_auditor": block(cp[cp.same_auditor == 1]), "different_auditor": block(cp[cp.same_auditor == 0]),
       "share_none_of_sic2_state_auditor": block(cp[(cp.sic_known_both == 1) & (cp.state_known_both == 1) & (cp.same_sic2 == 0) & (cp.same_state == 0) & (cp.same_auditor == 0)])}
# ---- module N8 (2026-12-06; PREREG_N8 N4): two-way (destination x origin-side firm) standard errors of the paired excesses from the draw-level records.
# The paired excess is the weighted sum sum_i (1/N)[y_i - (1/n_i) sum_j y_ij]; each observation's influence term is w (y - mean of its type), with the type
# means mu_c = mean_i y_i (connected) and mu_b = mean_i bm_i (benchmark); summed within a pair this equals (x_i - mean x)/N, so the destination-clustered
# variance sum_dst (sum e)^2 reproduces mean_se_cluster exactly (known-answer control below). Origin-side firm = the actual origin for the connected
# observation, the pseudo-origin firm for each pseudo observation. Two-way = destination + origin-side - (destination x origin-side).
def excess_se_twoway(df, tag, stat):
    """stat in {'sync12','sync6','same_day','dst_after_origin'}; returns dict with excess, se_dst (control), se_origin_side, se_twoway, ratio"""
    col = {"sync12": 2, "sync6": 1, "dst_after_origin": 3, "same_day": 5}[stat]; ycol = {"sync12": "sync12", "sync6": "sync6", "dst_after_origin": "dst_after_origin", "same_day": "same_day"}[stat]
    bcol = {"sync12": f"{tag}_sync12", "sync6": f"{tag}_sync6", "dst_after_origin": f"{tag}_after", "same_day": f"{tag}_same"}[stat]
    idx = df.index[(df[f"{tag}_n"] > 0) & (df["bm_n"] > 0)]; N = len(idx)   # 2026-12-07 (round 6, cold M10): the common support with the industry-matched benchmark, the pairs on which every published excess is computed
    if N == 0: return None
    y = df.loc[idx, ycol].values.astype(float); b = df.loc[idx, bcol].values.astype(float); mu_c, mu_b = y.mean(), b.mean()
    e_terms = []; dst_ids = []; org_ids = []; pseudo_firms = set()
    for i, (pos, dst_i, src_i) in enumerate(zip(idx, df.loc[idx, "dst"], df.loc[idx, "src"])):
        recs = DRAWS[tag][pos]; n_i = len(recs); assert n_i == df.at[pos, f"{tag}_n"]
        e_terms.append((y[i] - mu_c) / N); dst_ids.append(dst_i); org_ids.append(src_i)
        for r_ in recs:
            e_terms.append(-(r_[col] - mu_b) / (n_i * N)); dst_ids.append(dst_i); org_ids.append(r_[0]); pseudo_firms.add(r_[0])
    e = np.array(e_terms); dst_ids = np.array(dst_ids); org_ids = np.array(org_ids)
    def V(groups):
        codes = pd.factorize(groups)[0]; s = np.bincount(codes, weights=e); return float((s ** 2).sum())
    v_d = V(dst_ids); v_o = V(org_ids); v_do = V(pd.Series(dst_ids).astype(str) + "#" + pd.Series(org_ids).astype(str))
    v_two = v_d + v_o - v_do
    ref = mean_se_cluster(df.loc[idx, ycol] - df.loc[idx, bcol], df.loc[idx, "dst"])
    assert abs(np.sqrt(v_d) - ref["se"]) < 1e-3, ("destination-only SE from the draw records must reproduce the published SE", np.sqrt(v_d), ref["se"])
    return {"excess": ref["mean"], "n_pairs": int(N), "se_destination": round(float(np.sqrt(v_d)), 4), "se_origin_side": round(float(np.sqrt(v_o)), 4), "se_two_way": round(float(np.sqrt(max(v_two, 0))), 4),
            "ratio_two_way_to_destination": round(float(np.sqrt(max(v_two, 0)) / ref["se"]), 3) if ref["se"] > 0 else None, "two_way_variance_negative": bool(v_two <= 0),
            "n_distinct_pseudo_origin_firms": int(len(pseudo_firms)), "n_pseudo_observations": int(len(e_terms) - N)}
blocks_n8 = {"all": cp, "same_sic2": cp[(cp.sic_known_both == 1) & (cp.same_sic2 == 1)], "different_sic2": cp[(cp.sic_known_both == 1) & (cp.same_sic2 == 0)], "same_auditor": cp[cp.same_auditor == 1], "different_auditor": cp[cp.same_auditor == 0],
             "share_none_of_sic2_state_auditor": cp[(cp.sic_known_both == 1) & (cp.state_known_both == 1) & (cp.same_sic2 == 0) & (cp.same_state == 0) & (cp.same_auditor == 0)]}
TW = {}
for g, df_ in blocks_n8.items():
    TW[g] = {"industry_matched": {s_: excess_se_twoway(df_, "bm", s_) for s_ in ("sync12", "sync6", "same_day", "dst_after_origin")},
             "onset_count_matched": {s_: excess_se_twoway(df_, "bcnt", s_) for s_ in ("sync12", "same_day", "dst_after_origin")}}
    if g in ("same_auditor", "different_auditor", "all"):
        TW[g]["auditor_matched"] = {s_: excess_se_twoway(df_, "ba", s_) for s_ in ("sync12", "same_day", "dst_after_origin")}
        TW[g]["auditor_and_onset_count_matched"] = {s_: excess_se_twoway(df_, "bacnt", s_) for s_ in ("sync12", "same_day", "dst_after_origin")}
OUT["two_way_se_of_excesses"] = TW
# single-onset block (PREREG_N8 N1): origins with exactly one onset in the window, against the count-matched benchmark (single-onset pseudo-origins)
OUT["single_onset_origins"] = block(cp[cp.src_count_bin == 1]); OUT["single_onset_origins"]["share_of_pairs"] = round(float((cp.src_count_bin == 1).mean()), 4)
OUT["two_or_more_onset_origins"] = block(cp[cp.src_count_bin >= 2])
OUT["definitions"]["benchmark_sic_and_onset_count_matched"] = "pseudo-origin from the origin's 2-digit SIC pool with the same number of onsets in the window as the origin (classes: exactly 1, exactly 2, 3 or more), never connected to the destination; 20 draws on its own stream (module N8, 2026-12-06)"
OUT["definitions"]["benchmark_auditor_and_onset_count_matched"] = "pseudo-origin from the destination's current auditor's clients with the origin's onset-count class (1 / 2 / 3 or more), never connected to the destination; 20 draws on its own stream (Amendment N1', 2026-12-06)"
OUT["definitions"]["benchmark_sic_matched_100_draws"] = "the industry-matched benchmark redrawn with up to 100 pseudo-origins per pair on its own stream (module N8, 2026-12-06)"
ratios_all = [TW[g][b_][s_]["ratio_two_way_to_destination"] for g in TW for b_ in TW[g] for s_ in TW[g][b_] if TW[g][b_][s_] is not None and TW[g][b_][s_]["ratio_two_way_to_destination"] is not None]
log(f"N8 two-way SE ratios: {min(ratios_all):.3f} to {max(ratios_all):.3f} over {len(ratios_all)} excesses; all-pairs sync12 excess vs count-matched {100*OUT['all']['bench_sic_and_onset_count_matched']['excess_sync12']['mean']:+.2f} ({100*OUT['all']['bench_sic_and_onset_count_matched']['excess_sync12']['se']:.2f}) on {OUT['all']['bench_sic_and_onset_count_matched']['n_pairs_with_benchmark']:,} pairs; 100-draw excess {100*OUT['all']['bench_sic_matched_100_draws']['excess_sync12']['mean']:+.2f} ({100*OUT['all']['bench_sic_matched_100_draws']['excess_sync12']['se']:.2f})")
d12 = OUT["same_sic2"]["sync12"]["mean"] - OUT["different_sic2"]["sync12"]["mean"]
chk = {"E1_same_minus_different_sic2_sync12_in_[5,15]pp": bool(5 <= 100 * d12 <= 15),
       "E2_excess_vs_matched_sync12_in_[0,5]pp": bool(0 <= 100 * OUT["all"]["excess_vs_matched_sync12"]["mean"] <= 5),
       "E3_excess_vs_unmatched_sync12_in_[3,10]pp": bool(3 <= 100 * OUT["all"]["excess_vs_unmatched_sync12"]["mean"] <= 10),
       "E4_share_dst_after_origin_in_[0.40,0.60]": bool(0.40 <= OUT["all"]["share_dst_after_origin"]["mean"] <= 0.60)}
OUT["preregistration_check"] = {"passed": int(sum(chk.values())), "total": len(chk), "items": chk, "E1_value_pp": round(100 * d12, 2)}
# 2026-12-05 pre-registration (PREREG_N6_reviewer_requests_2026-12-05.md, request 2) and the reproduction check of the 2026-12-02 values
def exc(k, name): return 100 * OUT[k][f"bench_{name}"]["excess_sync12"]["mean"]
chk2 = {"R2_same_auditor_excess_vs_auditor_matched_in_[2,6]pp": bool(2 <= exc("same_auditor", "auditor_matched") <= 6),
        "R2_different_auditor_excess_vs_auditor_matched_in_[2,5]pp": bool(2 <= exc("different_auditor", "auditor_matched") <= 5),
        "R2_all_excess_vs_auditor_matched_in_[2,5]pp": bool(2 <= exc("all", "auditor_matched") <= 5),
        "R2_all_excess_vs_sic_prior_matched_within_1.5pp_of_sic_matched": bool(abs(exc("all", "sic_and_prior_filing_matched") - 100 * OUT["all"]["excess_vs_matched_sync12"]["mean"]) <= 1.5),
        "R2_same_auditor_pairs_with_auditor_benchmark_ge_300": bool(OUT["same_auditor"]["bench_auditor_matched"]["n_pairs_with_benchmark"] >= 300),
        "R2_bugfirst_same_auditor_benchmark_not_below_sic_matched_by_3pp": bool(OUT["same_auditor"]["bench_auditor_matched"]["sync12"]["mean"] >= OUT["same_auditor"]["bench_matched_sync12"]["mean"] - 0.03)}
OUT["preregistration_check_2026_12_05"] = {"passed": int(sum(chk2.values())), "total": len(chk2), "items": chk2}
def exs(k, name): return 100 * OUT[k][f"bench_{name}"]["excess_same_day"]["mean"]
chk3 = {"B_all_same_day_excess_vs_fye_sic_in_[0,2]pp": bool(0 <= exs("all", "fye_and_sic_matched") <= 2),
        "B_same_auditor_same_day_excess_vs_fye_aud_in_[0,5]pp": bool(0 <= exs("same_auditor", "fye_and_auditor_matched") <= 5),
        "B_all_sync12_excess_vs_fye_sic_in_[2,4]pp": bool(2 <= exc("all", "fye_and_sic_matched") <= 4),
        "B_same_auditor_sync12_excess_vs_fye_aud_in_[1.5,5]pp": bool(1.5 <= exc("same_auditor", "fye_and_auditor_matched") <= 5),
        "B_bugfirst_fye_benchmark_same_day_share_not_below_sic_matched": bool(OUT["all"]["bench_fye_and_sic_matched"]["same_day_share_benchmark"]["mean"] >= OUT["all"]["bench_matched_share_same_day"]["mean"]),
        "B_bugfirst_at_least_60pct_pairs_with_fye_benchmark": bool(OUT["all"]["bench_fye_and_sic_matched"]["n_pairs_with_benchmark"] >= 0.6 * OUT["all"]["n_pairs"])}
OUT["preregistration_check_B_2026_12_05"] = {"passed": int(sum(chk3.values())), "total": len(chk3), "items": chk3}
def between(v, a, b): return bool(min(a, b) - 1e-9 <= v <= max(a, b) + 1e-9)
A7, S8 = OUT["all"]["bench_fye_status_and_sic_matched"], OUT["same_auditor"]["bench_fye_status_and_auditor_matched"]
chk4 = {"Bp_share_sharing_fye_in_[0.60,0.80]": bool(0.60 <= OUT["all"]["fiscal_year_end"]["share_sharing_fye_among_known"] <= 0.80),
        "Bp_all_sync12_excess_vs_fye_status_sic_in_[2.8,4.0]": bool(2.8 <= exc("all", "fye_status_and_sic_matched") <= 4.0),
        "Bp_all_same_day_excess_vs_fye_status_sic_in_[0,3]": bool(0 <= exs("all", "fye_status_and_sic_matched") <= 3),
        "Bp_same_auditor_sync12_excess_vs_fye_status_aud_in_[3,5]": bool(3 <= exc("same_auditor", "fye_status_and_auditor_matched") <= 5),
        "Bp_same_auditor_same_day_excess_vs_fye_status_aud_in_[3,9]": bool(3 <= exs("same_auditor", "fye_status_and_auditor_matched") <= 9),
        "Bp_bugfirst_all_status_excess_between_fully_matched_and_sic_matched": between(100 * A7["excess_sync12"]["mean"], exc("all", "fye_and_sic_matched"), 100 * A7["excess_vs_sic_matched_same_pairs"]["mean"]),
        "Bp_bugfirst_same_auditor_status_excess_between_fully_matched_and_sic_matched": between(100 * S8["excess_sync12"]["mean"], exc("same_auditor", "fye_and_auditor_matched"), 100 * S8["excess_vs_sic_matched_same_pairs"]["mean"]),
        "Bp_bugfirst_at_least_60pct_pairs_with_fye_status_benchmark": bool(A7["n_pairs_with_benchmark"] >= 0.6 * OUT["all"]["n_pairs"]),
        "Bp_bugfirst_share_sharing_fye_in_[0.4,0.95]": bool(0.4 <= OUT["all"]["fiscal_year_end"]["share_sharing_fye_among_known"] <= 0.95)}
OUT["preregistration_check_Bprime_2026_12_05"] = {"passed": int(sum(chk4.values())), "total": len(chk4), "items": chk4}
B9 = OUT["all"]["bench_sic_and_onset_count_matched"]; B9a = OUT["same_auditor"]["bench_sic_and_onset_count_matched"]; B1 = OUT["single_onset_origins"]; H100 = OUT["all"]["bench_sic_matched_100_draws"]
chk5 = {"N1_origin_mean_onsets_in_[1.4,1.9]": bool(1.4 <= OUT["all"]["onset_counts"]["origin_mean"] <= 1.9),
        "N1_pseudo_origin_mean_onsets_in_[1.2,1.5]": bool(1.2 <= OUT["all"]["onset_counts"]["industry_matched_pseudo_origin_mean"] <= 1.5),
        "N1_all_sync12_excess_vs_count_matched_in_[2.0,3.5]": bool(2.0 <= 100 * B9["excess_sync12"]["mean"] <= 3.5),
        "N1_attenuation_in_[1.0,2.5]": bool(1.0 <= 100 * B9["attenuation_sic_matched_minus_this_sync12"]["mean"] <= 2.5),
        "N1_dst_after_excess_vs_count_matched_in_[-2.5,1.5]": bool(-2.5 <= 100 * B9["excess_dst_after_origin"]["mean"] <= 1.5),
        "N1_same_day_excess_vs_count_matched_in_[2.0,3.5]": bool(2.0 <= 100 * B9["excess_same_day"]["mean"] <= 3.5),
        "N1_same_auditor_sync12_excess_vs_count_matched_in_[5,8]": bool(5 <= 100 * B9a["excess_sync12"]["mean"] <= 8),
        "N1_single_onset_share_in_[0.55,0.80]": bool(0.55 <= B1["share_of_pairs"] <= 0.80),
        "N1_single_onset_excess_vs_count_matched_in_[2.0,4.0]": bool(2.0 <= 100 * B1["bench_sic_and_onset_count_matched"]["excess_sync12"]["mean"] <= 4.0),
        "N1_bugfirst_excess_in_[-2,6]": bool(-2 <= 100 * B9["excess_sync12"]["mean"] <= 6),
        "N1_bugfirst_at_least_60pct_pairs_with_count_benchmark": bool(B9["n_pairs_with_benchmark"] >= 0.6 * OUT["all"]["n_pairs"]),
        "N1_bugfirst_count_benchmark_share_within_[-3,+8]pp_of_sic_matched": bool(-3 <= 100 * B9["attenuation_sic_matched_minus_this_sync12"]["mean"] <= 8),
        "N1_bugfirst_origins_have_more_onsets_than_pseudo_origins": bool(OUT["all"]["onset_counts"]["origin_mean"] > OUT["all"]["onset_counts"]["industry_matched_pseudo_origin_mean"]),
        "N4_two_way_ratios_in_[1.00,1.30]": bool(all(1.00 - 1e-9 <= r <= 1.30 for r in ratios_all)),
        "N4_100_draw_excess_within_0.3pp_of_20_draw": bool(abs(100 * H100["excess_sync12"]["mean"] - 100 * H100["excess_vs_sic_matched_same_pairs"]["mean"]) <= 0.3),
        "N4_100_draw_se_smaller_by_0_to_5pct": bool(0.95 <= H100["excess_sync12"]["se"] / H100["excess_vs_sic_matched_same_pairs"]["se"] <= 1.0 + 1e-9),
        "N4_bugfirst_ratios_in_[0.95,2]": bool(all(0.95 <= r <= 2 for r in ratios_all)),
        "N4_bugfirst_100_draw_excess_within_1pp": bool(abs(100 * H100["excess_sync12"]["mean"] - 100 * H100["excess_vs_sic_matched_same_pairs"]["mean"]) <= 1.0),
        # Amendment N1' (written before the amended run)
        "N1p_same_auditor_sync12_excess_vs_auditor_count_matched_in_[1,4]": bool(1.0 <= 100 * OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["excess_sync12"]["mean"] <= 4.0),
        "N1p_same_auditor_same_day_excess_vs_auditor_count_matched_in_[4,8]": bool(4.0 <= 100 * OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["excess_same_day"]["mean"] <= 8.0),
        "N1p_support_at_least_60pct_of_same_auditor_pairs": bool(OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["n_pairs_with_benchmark"] >= 0.6 * OUT["same_auditor"]["n_pairs"]),
        "N1p_bugfirst_excess_in_[-3,6]": bool(-3 <= 100 * OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["excess_sync12"]["mean"] <= 6),
        "N1p_bugfirst_support_at_least_50pct": bool(OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["n_pairs_with_benchmark"] >= 0.5 * OUT["same_auditor"]["n_pairs"]),
        "N1p_bugfirst_benchmark_share_not_below_auditor_matched_by_3pp": bool(OUT["same_auditor"]["bench_auditor_and_onset_count_matched"]["sync12"]["mean"] >= OUT["same_auditor"]["bench_auditor_matched"]["sync12"]["mean"] - 0.03)}
OUT["preregistration_check_N8_2026_12_06"] = {"passed": int(sum(chk5.values())), "total": len(chk5), "items": chk5}
log(f"N8 pre-registration {OUT['preregistration_check_N8_2026_12_06']['passed']}/{len(chk5)}: " + ", ".join(k for k, v in chk5.items() if not v))
prev_path = f"{A.out}/N_cotiming{SFX}.json"
if os.path.exists(prev_path):
    prev = json.load(open(prev_path)); keys = ["sync12", "bench_matched_sync12", "bench_unmatched_sync12", "excess_vs_matched_sync12", "excess_vs_matched_sync6", "share_dst_after_origin", "excess_dst_after_origin", "excess_same_day"]
    diffs = [(g, k) for g in ("all", "same_sic2", "different_sic2", "same_auditor", "different_auditor", "share_none_of_sic2_state_auditor") for k in keys if g in prev and abs(prev[g][k]["mean"] - OUT[g][k]["mean"]) > 1e-9]
    OUT["reproduction_of_previous_file"] = {"previous_generated": prev.get("generated"), "cells_compared": 48, "mismatches": diffs}
    log(f"reproduction of the previous file: {len(diffs)} mismatches in 48 cells")
os.makedirs(A.out, exist_ok=True); json.dump(OUT, open(f"{A.out}/N_cotiming{SFX}.json", "w"), indent=1)
log(f"wrote {A.out}/N_cotiming{SFX}.json; pre-registration {OUT['preregistration_check']['passed']}/{len(chk)}")
