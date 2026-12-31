#!/usr/bin/env python3
"""make_tables_q9.py — Online Appendix table for module Q9 (2026-12-31) from results_rebuild/Q9_feed_coverage_all{PRIMARY}.json: tab_q9_coverage.tex.
Every firm-year estimate the text or the Online Appendix prints, on all firm-years and on feed-covered firm-years (Q8/Q9 sample S1).
Every number is read from the JSON; the sentence-level claims the text makes about the comparison are asserted here. Run from github/."""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent; PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
Q = json.load(open(HERE.parent / "results_rebuild" / f"Q9_feed_coverage_all{PRIMARY}.json")); OUT = HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
KA = Q["known_answers"]
assert all(v for k, v in KA.items() if k.startswith("K3_")), "Q9 K3: non-panel blocks differ"
assert all(v["pass"] for k, v in KA["K2_q8_rows_reproduced"].items() if isinstance(v, dict)) and KA["K2_q8_rows_reproduced"]["n_firm_years_91903"], "Q9 K2 failed"
assert not Q["bug_boundary_flags"], "Q9 coding-error boundary crossed"
R = {(r["module"], r["sample"], r["block"], r["name"], r["term"]): r for r in Q["rows"]}
def g(block, name, term, module="K", sample=PRIMARY): return R[(module, sample, block, name, term)]
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def c(d): return f"${d['coef_pp']:+.2f}$ ({d['se_pp']:.2f}){st(d['t'])}" if "se_pp" in d else f"${d['coef_pp']:+.2f}$ ($t={d['t']:.2f}$){st(d['t'])}"
SPEC = [("Panel A. Within-firm onset rows (firm and year effects)", [
            ("models", "lag1_onset_exposed5y_plus_prior", "nexp5_lag1", "New recently exposed ties, own history held fixed"),
            ("models", "boy_stock_onset_exposed5y_plus_prior", "nexp5_boy", "Stock of recently exposed ties at the start of the year"),
            ("models", "lag1_onset_inbound_recent5y_plus_prior", "nexp5_in_lag1", "Inbound recently exposed ties"),
            ("models", "lag1_onset_exposed5y_no_prior_control", "nexp5_lag1", "New recently exposed ties, without own history"),
            ("models", "lag1_onset_plus_prior", "nexp_lag1", "New ties to firms with any prior restatement")]),
        ("Panel B. Filing rows and the turnover control", [
            ("models", "contemporaneous_file_no_turnover (old timing, old controls)", "nexp_t", "Contemporaneous timing, no turnover control"),
            ("models", "lag1_file_no_turnover_control", "nexp_lag1", "Lagged timing, no turnover control"),
            ("models", "contemporaneous_file (old timing)", "nexp_t", "Contemporaneous timing, turnover held fixed"),
            ("models", "lag1_file", "nexp_lag1", "Lagged timing, turnover held fixed")]),
        ("Panel C. Alternatives to the own-history control and right truncation (recent exposure, onsets)", [
            ("nickell_check", "lag1_onset_exposed5y_plus_prior_yearFE_only", "nexp5_lag1", "Year effects only"),
            ("nickell_check", "lag1_onset_exposed5y_plus_pre2005_history_yearFE_only", "nexp5_lag1", "Year effects only, history measured before 2005"),
            ("onset_rows_2005_2020", "lag1_onset_exposed5y_plus_prior", "exposure", "Firm and year effects, 2005--2020"),
            ("onset_rows_2005_2020", "lag1_onset_inbound_recent5y_plus_prior", "exposure", "Inbound ties, 2005--2020")])]
rows = []
for title, items in SPEC:
    rows.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{{title}}}}} \\\\")
    for b, n, t, lab in items:
        r = g(b, n, t); rows.append(f"{lab} & {c(r['full'])} & {c(r['s1'])} & {'same' if r['same_reading'] else 'changes'} \\\\")
rows.append(r"\multicolumn{4}{@{}l}{\emph{Panel D. Two-step neighbours, internal-control opinions and the robustness value (onsets unless stated)}} \\")
for b, n, t, lab, m in (("two_step_placebo", "restate_onset", "recent_exposed_ties_lag1", "Recently exposed new ties (two-step regression)", "L"),
                        ("two_step_placebo", "restate_onset", "twostep_recent_share_lag1", "Two-step neighbours' recent-restatement share", "L"),
                        ("two_step_placebo", "restate_onset", "direct_recent_share_lag1_alt", "Direct neighbours' share (second regression)", "L"),
                        ("two_step_placebo", "restate_onset", "twostep_recent_share_lag1_alt", "Two-step share (second regression)", "L"),
                        ("M2_panel", "adverse_recent_exposed_lag1", "exposure", "Adverse internal-control opinion, new recently exposed ties", "M"),
                        ("M2_panel", "adverse_recent_stock_boy", "exposure", "Adverse internal-control opinion, stock of such ties", "M")):
    r = g(b, n, t, m); rows.append(f"{lab} & {c(r['full'])} & {c(r['s1'])} & {'same' if r['same_reading'] else 'changes'} \\\\")
ch = g("cinelli_hazlett", "row13_recent_onset_plus_prior", "exposure", "L")
rows.append(f"Robustness value $\\mathrm{{RV}}_1$ of the first row & {ch['full']['RV_q1']:.4f} & {ch['s1']['RV_q1']:.4f} & \\\\")
# Panel E: screening
scr = {}
for dep in ("restate_file", "restate_onset"):
    for b in ("between_firm_screening", "between_firm_screening_out_of_sample"):
        h = [r for r in Q["rows"] if r["sample"] == PRIMARY and r["block"] == b and r["name"] == dep]
        scr[(dep, b)] = (max(r["full"]["auc_gain"] for r in h), max(r["s1"]["auc_gain"] for r in h))
rows.append(r"\multicolumn{4}{@{}l}{\emph{Panel E. Largest gain in the area under the curve from adding a tie count to the screening logit}} \\")
for dep, dl in (("restate_file", "Filings"), ("restate_onset", "Onsets")):
    for b, bl in (("between_firm_screening", "in sample"), ("between_firm_screening_out_of_sample", "2017--2023 out of sample")):
        f, s = scr[(dep, b)]; rows.append(f"{dl}, {bl} & {f:.4f} & {s:.4f} & \\\\")
# Panel F: variant samples
VAR = [("_full", "All directors"), ("_le6", "Six-board cap"), ("_artns", "Common surnames kept"), ("_art_name", "Name key without middle initial"), ("_art_noest", "Estimated dates dropped")]
rows.append(r"\multicolumn{4}{@{}l}{\emph{Panel F. Variant samples: first row of Panel A, and estimates whose 5 percent reading changes}} \\")
NV = {}
for sfx, lab in VAR:
    r = g("models", "lag1_onset_exposed5y_plus_prior", "nexp5_lag1", "K", sfx)
    vk = [x for x in Q["rows"] if x["sample"] == sfx and x["module"] == "K" and x["kind"] != "auc"]; nch = sum(1 for x in vk if not x["same_reading"]); NV[sfx] = (nch, len(vk))
    rows.append(f"{lab} ({nch} of {len(vk)} change) & {c(r['full'])} & {c(r['s1'])} & {'same' if r['same_reading'] else 'changes'} \\\\")

# sentence-level claims (Section 4.6, Section 5.1, Online Appendix residual section), asserted on the file
A1 = g("models", "lag1_onset_exposed5y_plus_prior", "nexp5_lag1"); A2 = g("models", "boy_stock_onset_exposed5y_plus_prior", "nexp5_boy"); A3 = g("models", "lag1_onset_inbound_recent5y_plus_prior", "nexp5_in_lag1")
assert all(abs(x["s1"]["t"]) < 1.96 for x in (A1, A2, A3)), "no feed-covered within-firm onset row is distinguishable from zero"
N1, N2 = g("nickell_check", "lag1_onset_exposed5y_plus_prior_yearFE_only", "nexp5_lag1"), g("nickell_check", "lag1_onset_exposed5y_plus_pre2005_history_yearFE_only", "nexp5_lag1")
assert N1["full"]["t"] > 1.96 and N2["full"]["t"] > 1.96 and N1["s1"]["t"] < 1.96 and N2["s1"]["t"] < 1.96, "both year-effects-only rows lose significance on feed-covered firm-years"
T2 = g("two_step_placebo", "restate_onset", "twostep_recent_share_lag1", "L")
assert T2["full"]["t"] > 1.96 and abs(T2["s1"]["t"]) < 1.96, "the two-step share is distinguishable on all firm-years only"
B0, B1 = g("models", "contemporaneous_file_no_turnover (old timing, old controls)", "nexp_t"), g("models", "lag1_file_no_turnover_control", "nexp_lag1")
assert B0["full"]["t"] > 1.96 and B0["s1"]["t"] < 1.96 and B1["s1"]["t"] > 1.96, "without the turnover control: contemporaneous loses significance, lagged keeps it"
assert all(x["same_reading"] for x in (g("onset_rows_2005_2020", "lag1_onset_exposed5y_plus_prior", "exposure"), g("onset_rows_2005_2020", "lag1_onset_inbound_recent5y_plus_prior", "exposure"), ch)), "2005-2020 rows and the robustness-value row keep their reading"
assert max(v[1] for k, v in scr.items() if k[1] == "between_firm_screening") < 0.001 and max(v[1] for k, v in scr.items() if k[1] != "between_firm_screening") < 0.005, "screening gains stay below a thousandth in sample and five thousandths out of sample"
assert all(x["same_reading"] for x in Q["rows"] if x["sample"] == PRIMARY and x["module"] == "M"), "internal-control opinion rows keep their reading"
assert len(VAR) == 5 and len(Q["expected_range_check"]["outside"]) == 4, "Appendix D: five variant samples; four range misses"
tex = r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Firm-year estimates on all firm-years and on firm-years the director feed covers.}
\label{tab:q9_coverage}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{8.6cm}ccc@{}}\toprule
 & All firm-years & Feed-covered firm-years & 5 percent reading \\\midrule
""" + "\n".join(rows) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} Percentage points per tie or per unit share, firm-clustered SE in parentheses; the first two rows of Panel C omit firm effects. Feed-covered firm-years run from the registrant's first event in the director feed onward (""" + f"{KA['firm_years' + PRIMARY]['S1']:,} of {KA['firm_years' + PRIMARY]['full']:,}" + r""" in the primary sample). *** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$.\end{minipage}\end{table}
"""
(OUT / "tab_q9_coverage.tex").write_text(tex); print("wrote tab_q9_coverage.tex")
