#!/usr/bin/env python3
"""make_tables_q2.py — Online Appendix table for module Q2 (formation dates read from proxy statements, 2026-12-25/26) from
results_rebuild/Q2_proxy_dates{PRIMARY}.json: tab_q2_dating.tex (Panel A: how many destination appointments the proxy reading dated, and the
share whose board service began at least a year before the feed's appointment date, by formation period; Panel B: the pre-formation onset gap
and its change in the samples S0-S3 and S2a/S2b of the pre-specification memo). Every number is read from the JSON; the sentence-level claims the
table note makes are asserted on the file before it is written. Run from github/: venv python code/make_tables_q2.py"""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
Q = json.load(open(HERE.parent / "results_rebuild" / f"Q2_proxy_dates{PRIMARY}.json"))
OUT = Path(os.environ["TABLES_OUT"]) if os.environ.get("TABLES_OUT") else HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
def w(name, s): (OUT / name).write_text(s); print("wrote", name)
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
C = Q["Q2_llm_counts"]; V = Q["Q2_llm_validation"]; KA = Q["Q2_known_answers"]; E = Q["Q2_estimates"]
assert Q["Q2_reading_rule_outcome"] == 1 and V["pass"] and KA["pass"]
rowsA = []
for k, lab in (("formed_2004_2007", "Formed 2004--2007"), ("formed_2008_2014", "Formed 2008--2014"), ("formed_2015_2022", "Formed 2015--2022"), ("read_all", "All appointments")):
    c = C[k]
    rowsA.append(f"{lab} & {c['n']:,} & {c['n_read']:,} & {c['n_earlier']:,} & {100*c['share_earlier']:.1f} [{100*c['wilson95'][0]:.1f}, {100*c['wilson95'][1]:.1f}] & {c['n_later']} \\\\")
assert all(C[k]["n_later"] == 0 for k in ("formed_2004_2007", "formed_2008_2014", "formed_2015_2022", "read_all"))
assert C["formed_2008_2014"]["share_earlier"] > max(C["formed_2004_2007"]["share_earlier"], C["formed_2015_2022"]["share_earlier"])
SAMP = (("S0_all", "S0: feed appointment dates, no pair removed"), ("S1_misdated_removed", "S1: misdated appointments removed (primary sample)"),
        ("S2_confirmed_only", "S2: proxy-confirmed appointments only"), ("S2a_confirmed_regex_parsed", "\\quad S2a: confirmed, also dated by the pattern-based reading"),
        ("S2b_confirmed_regex_not_parsed", "\\quad S2b: confirmed, dated only by the language-model reading"), ("S3_confirmed_2015_on", "S3: confirmed, formed from 2015"))
def cell(d): return f"${d['pre_gap_pp']:+.2f}$ ({d['se_pre_pp']:.2f}) & ${d['diff_in_gaps_pp']:+.2f}$ ({d['se_pp']:.2f}){st(d['diff_in_gaps_pp']/d['se_pp'])} & ${d['upper95_one_sided_pp']:+.2f}$"
rowsB = []
for per, title in (("full", "Formed 2004--2022 (S3: 2015--2022)"), ("formed_by_2019", "Formed by 2019 (S3: 2015--2019)")):
    rowsB.append(f"\\multicolumn{{8}}{{@{{}}l}}{{\\emph{{{title}}}}} \\\\")
    for s, lab in SAMP:
        a = E[f"{s}__{per}__exposed__fe"]; r = E[f"{s}__{per}__exposed5y__fe"]
        rowsB.append(f"{lab} & {a['n_pairs']:,} & {cell(a)} & ${r['diff_in_gaps_pp']:+.2f}$ ({r['se_pp']:.2f}){st(r['diff_in_gaps_pp']/r['se_pp'])} & ${r['upper95_one_sided_pp']:+.2f}$ \\\\")
    rowsB.append("\\addlinespace[2pt]")
for s in ("S1_misdated_removed", "S2_confirmed_only"):
    d = E[f"{s}__full__exposed__unadjusted"]; assert d["pre_lower95_one_sided_pp"] > 0, s   # reading rule 1 (memo)
X = Q["Q2_ext1_composition"]; assert not X["composition_flag"]
Q4 = json.load(open(HERE.parent / "results_rebuild" / f"Q4_flag_validation{PRIMARY}.json")); QA, QB, QC4 = Q4["A_earlier_proxy"], Q4["B_feed_record"], Q4["C_second_reader"]
def w95(x): return f"[{100*x[0]:.1f}, {100*x[1]:.1f}]"
rowsC = [f"Name in a DEF 14A filed before the feed date: supported / contradicted / undetermined & {QA['flagged']['supported']:,} / {QA['flagged']['contradicted']:,} / {QA['flagged']['undetermined']:,} & {QA['control']['supported']:,} / {QA['control']['contradicted']:,} / {QA['control']['undetermined']:,} \\\\",
         f"\\quad supported, \\% of determined [Wilson 95\\%] & {100*QA['flagged']['supported_share_of_determined']:.1f} {w95(QA['flagged']['wilson95'])} & {100*QA['control']['supported_share_of_determined']:.1f} {w95(QA['control']['wilson95'])} \\\\",
         f"Feed records an earlier event for the same name at the same firm, \\% & {100*QB['earlier_event']['flagged']:.1f} & {100*QB['earlier_event']['control']:.1f} \\\\",
         f"Feed's appointment event carries a chair or lead-director title, \\% & {100*QB['role_title']['flagged']:.1f} & {100*QB['role_title']['control']:.1f} \\\\",
         f"Second model (another provider) dates the start at least a year earlier, \\% & {100*QC4['flagged_also_earlier']:.1f} & {100*QC4['control_earlier']:.1f} \\\\"]
# sentence-level claims of Section 3.3 (sec:feeddating), asserted on the file
assert QA["flagged"]["wilson95"][0] >= 0.80, "Q4 reading rule 1: the name test's lower limit for the flags is at least 0.80"
assert abs(QB["role_title"]["difference"]) < 1.96 * QB["role_title"]["se"], "the chair or lead-director title rate does not distinguish flagged from confirmed appointments"
assert QB["earlier_event"]["difference"] > 1.96 * QB["earlier_event"]["se"], "an earlier feed event for the same name is more common among flagged appointments"
assert QC4["control_earlier"] < 0.01 and QC4["flagged_also_earlier"] > 0.98, "the second reader dates almost every flag earlier and no confirmed appointment"
assert all(E[f"{s}__{per}__exposed__fe"]["pre_gap_pp"] > 0 for s, _ in SAMP for per in ("full", "formed_by_2019")), "the pre-formation onset gap is positive in every dating sample"
assert all(abs(E[f"{s}__full__{x}__fe"]["diff_in_gaps_pp"]) < E[f"{s}__full__{x}__fe"]["se_pp"] for s, _ in SAMP if not s.startswith("S3") for x in ("exposed", "exposed5y")), "with formation-year effects the change is within one SE of zero in every sample spanning 2004-2022"
assert E["S3_confirmed_2015_on__full__exposed__fe"]["diff_in_gaps_pp"] < -1.96 * E["S3_confirmed_2015_on__full__exposed__fe"]["se_pp"], "the change is negative on confirmed appointments formed from 2015"
note = (r"\emph{Notes.} Panel A: the 22{,}041 distinct destination appointments behind the appointment-direction pairs formed 2004--2022 under the feed's dates. "
        r"``Read'': the appointing firm's DEF 14A proxy statement filed 90 to 1{,}095 days after the feed's appointment date was found on SEC EDGAR and states the year the director's current board service began, "
        r"with a verbatim supporting quote (language-model reading checked against the text). ``Earlier'': that year is at least one year before the year of the feed's appointment date; "
        r"``later'': at least two years after. Wilson 95 percent intervals in brackets. "
        f"Validation before use: on the {V['n_hand_ok']} hand-read cases in which the proxy text dates the director, the reading agrees with the hand label in {100*V['agreement_on_ok']:.1f} percent, "
        f"and it dates as earlier {V['misparse_classified_earlier']} of the {V['n_hand_misparse']} cases whose text does not date the director. "
        r"Panel B: pre-formation exposed--unexposed onset gap and its change (equation~\ref{eq:stacked}) with formation-year and formation-year $\times$ post effects; percentage points, two-way (origin, destination) clustered standard errors; "
        r"upper limit $=$ change $+1.645$ SE. Pairs inherit the status of their destination appointment; S1 drops pairs whose appointment is earlier, S2 keeps pairs whose appointment is confirmed. "
        f"Without formation-year effects the any-exposure change is {E['S0_all__full__exposed__unadjusted']['diff_in_gaps_pp']:+.2f} (SE {E['S0_all__full__exposed__unadjusted']['se_pp']:.2f}) on the feed's dates and {E['S1_misdated_removed__full__exposed__unadjusted']['diff_in_gaps_pp']:+.2f} (SE {E['S1_misdated_removed__full__exposed__unadjusted']['se_pp']:.2f}) without the misdated ties, and the pre-formation gap on confirmed appointments is {E['S2_confirmed_only__full__exposed__unadjusted']['pre_gap_pp']:+.2f} (SE {E['S2_confirmed_only__full__exposed__unadjusted']['se_pre_pp']:.2f}). "
        f"Without formation-year effects S2a and S2b differ in the recent-exposure change by {X['S2a_minus_S2b_recent_change_pp']:.2f} points (SE {X['se_of_difference_pp_independent']:.2f}, treating the two samples as independent); with them the cells above differ by {E['S2a_confirmed_regex_parsed__full__exposed5y__fe']['diff_in_gaps_pp'] - E['S2b_confirmed_regex_not_parsed__full__exposed5y__fe']['diff_in_gaps_pp']:+.2f}. "
        f"Panel C: every flagged appointment and a random 500 confirmed ones (seed fixed before the test). Name test: the director's first name (or initial) within 40 characters before the last name in a DEF 14A of the appointing firm filed between 1 January of the proxy-stated start year (for controls, of the year before the feed year) and the day before the feed's date; undetermined when no such filing has text. The second model, from another provider, reads the same passages with the same prompt and quote check; Cohen's kappa over all units {QC4['kappa']:.2f}. "
        r"*** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$.")
w("tab_q2_dating.tex", r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Formation dates read from the appointing firms' proxy statements: the share of feed appointment dates later than the start of board service the proxy gives, checks of these flags, and the before--after comparison by dating sample.}
\label{tab:q2_dating}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{6.4cm}rrrcr@{}}\toprule
\multicolumn{6}{@{}l}{\emph{Panel A. Destination appointments read against the proxy statement}} \\
 & Appointments & Read & Earlier & Earlier, \% of read & Later \\\midrule
""" + "\n".join(rowsA) + r"""
\bottomrule\end{tabular}}

\medskip
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{6.4cm}rccccc@{}}\toprule
\multicolumn{7}{@{}l}{\emph{Panel B. Pre-formation onset gap and its change, by dating sample}} \\
 & & \multicolumn{3}{c}{Any exposure} & \multicolumn{2}{c}{Recent exposure} \\
Sample & Pairs & Pre-gap (SE) & Change (SE) & Upper limit & Change (SE) & Upper limit \\\midrule
""" + "\n".join(rowsB).replace("\\multicolumn{8}", "\\multicolumn{7}") + r"""
\bottomrule\end{tabular}}

\medskip
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{9.5cm}cc@{}}\toprule
\multicolumn{3}{@{}l}{\emph{Panel C. Automated validation of the flags}} \\
 & Flagged (earlier) & Control: 500 confirmed \\\midrule
""" + "\n".join(rowsC) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize """ + note + r"""\end{minipage}\end{table}
""")
