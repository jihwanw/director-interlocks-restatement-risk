#!/usr/bin/env python3
"""make_tables_q10.py — Online Appendix table for module Q10 (2027-01-03) from results_rebuild/Q10_prefiled_onsets{PRIMARY}.json: tab_q10_prefiled.tex.
Pre-appointment onset gap split by whether the restatement had been filed before the appointment. Every number is read from the JSON;
the sentence-level claims the text makes are asserted here. Run from github/."""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent; PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
Q = json.load(open(HERE.parent / "results_rebuild" / f"Q10_prefiled_onsets{PRIMARY}.json")); Q11 = json.load(open(HERE.parent / "results_rebuild" / f"Q11_lifeoftie_yearfe{PRIMARY}.json")); OUT = HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
assert all(v["pass"] for v in Q["known_answers"].values()), "Q10 known-answer controls failed"
assert not Q["bug_boundary_flags"] and Q["reading_rule_outcome"] == 1, "Q10 reading rule 1"
E = Q["estimates"]
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def c(d): return f"${d['diff_pp']:+.2f}$ ({d['se_pp']:.2f}){st(d['t'])}"
fb, fa = E["exposed:pre_onset_filed_before"], E["exposed:pre_onset_filed_after"]
assert fb["unadjusted"]["t"] > 1.96 and fb["formation_year_fe"]["t"] > 1.96 and E["exposed5y:pre_onset_filed_before"]["unadjusted"]["t"] > 1.96, "filed-before gaps distinguishable from zero"
assert abs(fa["unadjusted"]["t"]) < 1.96, "filed-after gap (any exposure, unadjusted) not distinguishable from zero"
assert all(v["pass"] for v in Q11["known_answers"].values()) and not Q11["bug_boundary_flags"] and Q11["reading_rule_outcome"] == 2, "Q11 reading rule 2"
rows = [r"\multicolumn{5}{@{}l}{\emph{Panel A. Pre-appointment onset gap by when the restatement was filed}} \\"]
for ex, lab in (("exposed", "Any exposure"), ("exposed5y", "Recent exposure")):
    for o, ol in (("pre_onset_filed_before", "restatement filed before the appointment"), ("pre_onset_filed_after", "restatement filed on or after the appointment")):
        d = E[f"{ex}:{o}"]; u = d["unadjusted"]
        rows.append(f"{lab}, {ol} & {100*u['exposed_rate']:.1f} & {100*u['clean_rate']:.1f} & {c(u)} & {c(d['formation_year_fe'])} \\\\")
rows.append(r"\midrule\multicolumn{5}{@{}l}{\emph{Panel B. Life-of-tie onset gap (life of the tie plus a year), the reference levels of H2}} \\")
E11 = Q11["estimates"]
for smp, sl in (("all_pairs", f"all {Q11['n_pairs']:,} appointment-direction pairs"), ("formed_by_2019", "pairs formed by 2019")):
    for ex, lab in (("exposed", "Any exposure"), ("exposed5y", "Recent exposure")):
        d = E11[f"{smp}:{ex}"]; u = d["unadjusted"]
        rows.append(f"{lab}, {sl} & {100*u['exposed_rate']:.1f} & {100*u['clean_rate']:.1f} & {c(u)} & {c(d['formation_year_fe'])} \\\\")
_a, _r = E11["all_pairs:exposed"]["formation_year_fe"], E11["all_pairs:exposed5y"]["formation_year_fe"]
assert _r["diff_pp"] < 2.18 < 2.55 and _a["diff_pp"] > 2.30 > 1.98, "adjusted references: recent below the mature recent limits, any above the mature any limits"
tex = r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{4pt}
\caption{Pre-appointment onset gap by when the restatement was filed, and the life-of-tie reference gaps with formation-year effects.}
\label{tab:q10_prefiled}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{7.6cm}cccc@{}}\toprule
Outcome & Exposed (\%) & Unexposed (\%) & Gap, pp (SE) & Formation-year effects \\\midrule
""" + "\n".join(rows) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} """ + f"Panel A: $N={Q['n_pairs']:,}$" + r""" pairs formed 2004--2022; a pair can have onsets of both kinds. Two-way (origin, destination) clustered SE. *** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$.\end{minipage}\end{table}
"""
(OUT / "tab_q10_prefiled.tex").write_text(tex); print("wrote tab_q10_prefiled.tex")
