#!/usr/bin/env python3
"""make_tables_q7.py — Online Appendix table for module Q7 (2026-12-30) from results_rebuild/Q7_round13_contrasts{PRIMARY}.json: tab_q7_contrasts.tex
(Panel A: industry location contrast on historical codes; Panel B: same-minus-different timing contrasts; Panel C: internal-control carrier contrast;
Panel D: audit-committee triple interaction in the primary sample with the six-board cap). Every number is read from the JSON; the sentence-level claims
the text makes about these panels are asserted here. Run from github/."""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent; PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
Q = json.load(open(HERE.parent / "results_rebuild" / f"Q7_round13_contrasts{PRIMARY}.json")); OUT = HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
assert all(v["pass"] for v in Q["known_answers"].values()), "Q7 known-answer controls failed"
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def c(est, se, t): return f"${est:+.2f}$ ({se:.2f}){st(t)}"
L = Q["Q71_industry_location"]; T = Q["Q72_timing_contrasts"]; I = Q["Q73_icfr_carrier_contrast"]; A = Q["Q74_audit_committee_triple_capped_primary"]
# sentence-level claims of Sections 4.2 and 5.1, asserted on the file
assert abs(L["exposed"]["historical_codes"]["t"]) < 1.96, "the industry location contrast on historical codes is not distinguishable from zero"
assert T["auditor"]["twelve_months"]["t"] > 1.96 and abs(T["industry"]["twelve_months"]["t"]) < 1.96 and T["industry"]["twelve_months"]["contrast_pp"] < 0, "H3b: auditor contrast distinguishable at twelve months, industry not and negative"
assert I["formation_year_fe"]["t"] > 1.96, "the internal-control carrier contrast is distinguishable from zero"
assert all(abs(A[ex]["t_triple"]) < 1.96 for ex in ("exposed", "exposed5y", "exposed_served")), "no capped-primary audit-committee triple is distinguishable from zero"
rows = [r"\multicolumn{3}{@{}l}{\emph{Panel A. Pre-formation onset gap, same minus different industry (formation-year effects)}} \\"]
for ex, lab in (("exposed", "Any exposure"), ("exposed5y", "Recent exposure")):
    for s, sl in (("historical_codes", f"historical Compustat codes ($N={L[ex]['historical_codes']['n_pairs']:,}$)"), ("current_codes_overlap", f"current EDGAR codes, same pairs with both ($N={L[ex]['current_codes_overlap']['n_pairs']:,}$)")):
        d = L[ex][s]; rows.append(f"{lab}, {sl} & {c(d['contrast_same_minus_different_pp'], d['se_pp'], d['t'])} & {c(d['gap_different_pp'], d['se_gap_different_pp'], d['gap_different_pp'] / d['se_gap_different_pp'])} \\\\")
rows += [r"\multicolumn{3}{@{}l}{\emph{Panel B. Excess co-timing over the industry-matched benchmark, same minus different (SE treats the groups as independent)}} \\"]
for car, cl in (("industry", "Industry"), ("auditor", "Auditor at the data extract")):
    for w, wl in (("twelve_months", "within twelve months"), ("same_day", "same day (exploratory)")):
        d = T[car][w]; rows.append(f"{cl}, {wl}: same {d['same_pp']:+.2f} ({d['se_same_pp']:.2f}), different {d['different_pp']:+.2f} ({d['se_different_pp']:.2f}) & ${d['contrast_pp']:+.2f}$ ({d['se_pp_independent_approx']:.2f}) & \\\\")   # 2027-01-03 (round 24): no stars, the SE ignores cross-group covariance
rows += [r"\multicolumn{3}{@{}l}{\emph{Panel C. Ineffective internal control: change for directors present during the origin's misstatement minus other exposed pairs}} \\"]
for k, kl in (("unadjusted", "Unadjusted"), ("formation_year_fe", "Formation-year effects")):
    d = I[k]; rows.append(f"{kl} ($N={d['n_pairs']:,}$; {d['n_carrier']:,} carrier, {d['n_noncarrier_exposed']:,} other exposed) & {c(d['contrast_carrier_minus_noncarrier_pp'], d['se_pp'], d['t'])} & {c(d['delta_noncarrier_exposed_pp'], d['se_noncarrier_pp'], d['delta_noncarrier_exposed_pp'] / d['se_noncarrier_pp'])} \\\\")
rows += [f"\\multicolumn{{3}}{{@{{}}l}}{{\\emph{{Panel D. Onsets: audit-committee appointment minus all other appointments, primary sample with the six-board cap ($N={A['n_pairs']:,}$)}}}} \\\\"]
for ex, lab in (("exposed", "Any exposure"), ("exposed5y", "Recent exposure"), ("exposed_served", "Director present during the misstatement")):
    d = A[ex]; rows.append(f"{lab} & {c(d['triple_pp'], d['se_triple_pp'], d['t_triple'])} & ${d['change_base_pp']:+.2f}$ \\\\")
tex = r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Further contrasts: industry location on historical codes, timing by shared attribute, the internal-control carrier contrast and the capped audit-committee contrast.}
\label{tab:q7_contrasts}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{10.5cm}cc@{}}\toprule
 & Contrast, pp (SE) & Reference cell, pp (SE) \\\midrule
""" + "\n".join(rows) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} Reference cell: Panels A and C, the gap or change in the comparison group; Panel D, the change among other appointments. Two-way (origin, destination) clustered SE except Panel B (destination-clustered group SEs; the contrast SE treats the groups as independent, so Panel B carries no stars). *** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$.\end{minipage}\end{table}
"""
(OUT / "tab_q7_contrasts.tex").write_text(tex); print("wrote tab_q7_contrasts.tex")
