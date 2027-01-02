"""Module Q9 (2026-12-31): every firm-year panel estimate on feed-covered firm-years, beside the full-panel estimate.
Pre-specified in prereg/PREREG_Q9_feed_coverage_all_panel_2026-12-31.md (sha256 recorded in the output) before the first run.
Reads the JSONs written by rebuild_k_timing.py, rebuild_l_identification.py and rebuild_m_icfr.py with and without
--panel-filter feed_covered --out-tag _fc, and Q8_feed_coverage_art.json. Run from the repository root:
    python code/rebuild_q9_feed_coverage_all.py
"""
import argparse, hashlib, json, re
from pathlib import Path
ap = argparse.ArgumentParser(); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args(); R = A.out
MEMO = "prereg/PREREG_Q9_feed_coverage_all_panel_2026-12-31.md"
_s = open(Path(__file__).resolve().parent.parent / MEMO, "rb").read(); _m = re.search(rb"\n## (Deviation|Outcome)", _s); MEMO_SHA = hashlib.sha256(_s[:_m.start() if _m else len(_s)]).hexdigest()
def J(f): return json.load(open(f"{R}/{f}"))
def strip(x, drop=()):
    if isinstance(x, dict): return {k: strip(v) for k, v in x.items() if k not in ("generated", "timestamp", "run_at", "elapsed", "elapsed_s") + tuple(drop)}
    if isinstance(x, list): return [strip(v) for v in x]
    return x

rows = []   # one row per printed-candidate estimate: module, sample, block, name, term, full, s1 (pp), kind
def add(module, sample, block, name, term, f, s, kind):
    rows.append({"module": module, "sample": sample, "block": block, "name": name, "term": term, "kind": kind, "full": f, "s1": s})
def pp_k(c): return {"coef_pp": round(100 * c["coef"], 4), "se_pp": round(100 * c["se"], 4), "t": c["t"]}   # 4 decimals: a 3-decimal store of 0.3146 prints as 0.32
KS = ["_art", "_full", "_le6", "_artns", "_art_name", "_art_noest"]
KA = {}
for sfx in KS:
    F, S = J(f"K_rebuild{sfx}.json")["K2_panel"], J(f"K_rebuild{sfx}_fc.json")["K2_panel"]
    for n, v in F["models"].items():
        add("K", sfx, "models", n, v["exposure"], pp_k(v["exposure_coef"]), pp_k(S["models"][n]["exposure_coef"]), "ties")
    for n, v in F["nickell_check"].items():
        add("K", sfx, "nickell_check", n, v["exposure"], pp_k(v["exposure_coef"]), pp_k(S["nickell_check"][n]["exposure_coef"]), "ties")
    for n, v in F["onset_rows_2005_2020"].items():
        add("K", sfx, "onset_rows_2005_2020", n, "exposure", pp_k(v["exposure_coef"]), pp_k(S["onset_rows_2005_2020"][n]["exposure_coef"]), "ties")
    for dep, blk in F["between_firm_screening"].items():
        for ex, v in blk.items():
            if isinstance(v, dict): add("K", sfx, "between_firm_screening", dep, ex, {"auc_gain": v["auc_gain"], "z": v["z"]}, {"auc_gain": S["between_firm_screening"][dep][ex]["auc_gain"], "z": S["between_firm_screening"][dep][ex]["z"]}, "auc")
    for dep, blk in F["between_firm_screening_out_of_sample"].items():
        if isinstance(blk, dict):
            for ex, v in blk.items():
                if isinstance(v, dict): add("K", sfx, "between_firm_screening_out_of_sample", dep, ex, {"auc_gain": v["auc_gain_test"]}, {"auc_gain": S["between_firm_screening_out_of_sample"][dep][ex]["auc_gain_test"]}, "auc")
    KA[f"K3_nonpanel_blocks_equal{sfx}"] = strip(J(f"K_rebuild{sfx}.json"), ("K2_panel", "K7_firm_counts")) == strip(J(f"K_rebuild{sfx}_fc.json"), ("K2_panel", "K7_firm_counts"))
    KA[f"firm_years{sfx}"] = {"full": F["estimation_sample"]["firm_years"], "S1": S["estimation_sample"]["firm_years"]}
for sfx in ("_art", "_le6"):
    F, S = J(f"L_identification{sfx}.json"), J(f"L_identification{sfx}_fc.json")
    for dep in ("restate_onset", "restate_file"):
        for term, v in F["B_falsification"]["two_step_placebo"][dep].items():
            if isinstance(v, dict): add("L", sfx, "two_step_placebo", dep, term, v, S["B_falsification"]["two_step_placebo"][dep][term], "ties" if term == "recent_exposed_ties_lag1" else "share")
    for n, v in F["D_bounds"]["cinelli_hazlett"].items():   # Deviation D1: also a firm-year block (same panel, rebuild_l_identification.py 534-555)
        if isinstance(v, dict) and "coef_pp" in v:
            w = S["D_bounds"]["cinelli_hazlett"][n]
            add("L", sfx, "cinelli_hazlett", n, "exposure", {"coef_pp": v["coef_pp"], "t": v["t"], "RV_q1": v.get("RV_q1")}, {"coef_pp": w["coef_pp"], "t": w["t"], "RV_q1": w.get("RV_q1")}, "ties_noSE")
    a, b = strip(F), strip(S)
    a["B_falsification"].pop("two_step_placebo"); b["B_falsification"].pop("two_step_placebo"); a["D_bounds"].pop("cinelli_hazlett"); b["D_bounds"].pop("cinelli_hazlett")
    KA[f"K3_nonpanel_blocks_equal_L{sfx}"] = a == b
F, S = J("M_icfr_art.json"), J("M_icfr_art_fc.json")
for n, v in F["M2_panel"]["models"].items(): add("M", "_art", "M2_panel", n, "exposure", v["exposure_coef"], S["M2_panel"]["models"][n]["exposure_coef"], "ties")
KA["K3_nonpanel_blocks_equal_M_art"] = strip(F, ("M2_panel",)) == strip(S, ("M2_panel",))

# K2: the three Q8 rows reproduce Q8 S1
Q8 = J("Q8_feed_coverage_art.json")["S1_from_first_event_year"]; KS1 = J("K_rebuild_art_fc.json")["K2_panel"]
k2 = {}
for q, m in (("row13_flow", "lag1_onset_exposed5y_plus_prior"), ("row14_stock", "boy_stock_onset_exposed5y_plus_prior"), ("row16_inbound", "lag1_onset_inbound_recent5y_plus_prior")):
    c = KS1["models"][m]["exposure_coef"]; k2[q] = {"q8_coef": Q8[q]["coef"], "q9_coef": c["coef"], "q8_se": Q8[q]["se"], "q9_se": c["se"],
                                                 "pass": abs(Q8[q]["coef"] - c["coef"]) < 1e-6 and abs(Q8[q]["se"] - c["se"]) < 1e-6}
k2["n_firm_years_91903"] = KS1["estimation_sample"]["firm_years"] == 91903
KA["K2_q8_rows_reproduced"] = k2

# ranges, bug boundary, reading-rule classification
checks, bugs = {}, []
for r in rows:
    f, s = r["full"], r["s1"]; key = f"{r['module']}{r['sample']}:{r['block']}:{r['name']}:{r['term']}"
    if r["kind"] == "auc":
        r["in_range"] = abs(s["auc_gain"] - f["auc_gain"]) <= 0.01; r["same_reading"] = (s["auc_gain"] > 0) == (f["auc_gain"] > 0)
    else:
        lo, hi = (-1.0, 0.5) if r["kind"] == "share" else (-0.40, 0.15)
        ratio = (s["se_pp"] / f["se_pp"] if f["se_pp"] else None) if "se_pp" in f else None
        r["se_ratio"] = round(ratio, 3) if ratio else None
        r["in_range"] = (f["coef_pp"] + lo <= s["coef_pp"] <= f["coef_pp"] + hi) and (r["kind"] != "ties" or (ratio is not None and 0.85 <= ratio <= 1.30))   # ties_noSE: coefficient range only
        r["sig_full"] = abs(f["t"]) >= 1.96; r["sig_s1"] = abs(s["t"]) >= 1.96
        r["same_reading"] = (r["sig_full"] == r["sig_s1"]) and ((f["coef_pp"] >= 0) == (s["coef_pp"] >= 0) or not (r["sig_full"] or r["sig_s1"]))
        bound = 6 if r["kind"] == "share" else 3
        if abs(s["coef_pp"]) > bound or (ratio is not None and not 0.5 <= ratio <= 2): bugs.append(key)
    checks[key] = bool(r["in_range"])
OUT = {"generated": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"), "prereg": f"{MEMO} (sha256 {MEMO_SHA[:8]}…)",
       "known_answers": KA, "rows": rows, "bug_boundary_flags": bugs,
       "expected_range_check": {"passed": int(sum(checks.values())), "total": len(checks), "outside": [k for k, v in checks.items() if not v], "items": checks},
       "reading_changes": [f"{r['module']}{r['sample']}:{r['block']}:{r['name']}:{r['term']}" for r in rows if not r["same_reading"]]}
json.dump(OUT, open(f"{R}/Q9_feed_coverage_all_art.json", "w"), indent=1)
print(json.dumps({k: OUT[k] for k in ("known_answers", "bug_boundary_flags", "expected_range_check")}, indent=1))
print("reading changes:", len(OUT["reading_changes"])); [print("  ", x) for x in OUT["reading_changes"]]
