#!/usr/bin/env python3
"""make_tables_iref.py — Online Appendix tables for module N10 (IREF series, 2026-12-24) from results_rebuild/N_iref{PRIMARY}.json:
tab_iref_partitions.tex (change in the gap by shared attribute, with contrasts), tab_iref_carrier.tex (carrier rows and the carrier
contrast), tab_iref_appointment.tex (appointment equation with shared-circle terms). Every number is read from the JSON.
Run from github/: venv python code/make_tables_iref.py"""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
O = json.load(open(HERE.parent / "results_rebuild" / f"N_iref{PRIMARY}.json"))
OUT = Path(os.environ["TABLES_OUT"]) if os.environ.get("TABLES_OUT") else HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
def w(name, s): (OUT / name).write_text(s); print("wrote", name)
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def ds(d): return f"${d['diff_in_gaps_pp']:+.2f}$ ({d['se_pp']:.2f}){st(d['t'])}"
def lim(d): return f"[${d['lower95_one_sided_pp']:+.2f}$, ${d['upper95_one_sided_pp']:+.2f}$]"
LAB = {"same_sic2": "Same two-digit industry", "different_sic2": "Different industry", "same_state": "Same headquarters state", "different_state": "Different state",
       "same_auditor": "Same auditor at the extract", "different_auditor": "Different auditor", "share_none": "None of industry, state or auditor shared"}

# ---------------------------------------------------------------- partitions
P = O["N101_delta_by_partition"]
body = []
for samp, title in (("full_sample", "Panel A. Interlocks formed 2004--2022"), ("formed_by_2019", "Panel B. Interlocks formed by 2019")):
    body.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{title}}}}} \\\\")
    for k, lab in LAB.items():
        v = P[samp]["partitions"][k]
        body.append(f"{lab} & {v['n_pairs']:,} & {ds(v['exposed']['did'])} & {ds(v['exposed']['did_fe'])} & ${v['exposed']['did_fe']['upper95_one_sided_pp']:+.2f}$ & {ds(v['exposed5y']['did_fe'])} \\\\")
    body.append("\\addlinespace[2pt]")
cbody = []
for samp, title in (("full_sample", "2004--2022"), ("formed_by_2019", "formed by 2019")):
    for kind, lab in (("sic2", "industry"), ("state", "state"), ("auditor", "auditor")):
        a = P[samp]["contrasts"][f"{kind}__exposed__fe"]; r = P[samp]["contrasts"][f"{kind}__exposed5y__fe"]
        cbody.append(f"Same minus different {lab}, {title} & & ${a['contrast_delta_same_minus_different_pp']:+.2f}$ ({a['se_pp']:.2f}){st(a['t'])} & & & ${r['contrast_delta_same_minus_different_pp']:+.2f}$ ({r['se_pp']:.2f}){st(r['t'])} \\\\")
maxt = max(abs(c["t"]) for s in P for c in P[s]["contrasts"].values())
assert maxt < 1.96, "table note says no contrast in the change is significant at the 5 percent level"
w("tab_iref_partitions.tex", r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{The change in the exposed--unexposed onset gap by what the two firms share.}
\label{tab:iref_partitions}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{5.4cm}rccccc@{}}\toprule
 & & \multicolumn{3}{c}{Any exposure} & Recent exposure \\
Pairs & $N$ & Change (SE) & Change, year-adjusted (SE) & Upper limit & Change, year-adjusted (SE) \\\midrule
""" + "\n".join(body) + r"""
\multicolumn{6}{@{}l}{\emph{Panel C. Contrast in the year-adjusted change, same minus different (exposure $\times$ post $\times$ same, one regression)}} \\
""" + "\n".join(cbody) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} Percentage points. Change $=$ the post-minus-pre difference in the exposed--unexposed gap in misstated-period onsets over three-year windows (equation~\ref{eq:stacked}); year-adjusted adds formation-year and formation-year $\times$ post effects, estimated within each partition in Panels A and B and common to the two partitions in the Panel C contrasts, so a year-adjusted contrast need not equal the difference between its two cells (without these effects it does); upper limit is one-sided 95 percent. Industry and state partitions use pairs with both values known; auditor is the one recorded at the data extract. Two-way (origin, destination) clustered standard errors; *** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$. No contrast in Panel C reaches $|t| = 1.96$.\end{minipage}
\end{table}
""")

# ---------------------------------------------------------------- carrier
C = O["N102_carrier"]; CL = {"present_during_misstatement": "Director present during the origin's misstatement", "present_at_filing": "Director present when the origin filed", "present_expost": "Present during the misstatement (ex post)"}
rows = []
for samp, key, title in (("full", "full_sample_rows", "2004--2022"), ("mature", "formed_by_2019_rows", "formed by 2019")):
    for k, lab in CL.items():
        v = C[key][k]; rows.append(f"{lab}, {title} & {v['n_exposed']:,} & {ds(v['did'])} & {ds(v['did_fe'])} & {lim(v['did_fe'])} \\\\")
crow = []
for samp, title in (("full_sample", "2004--2022"), ("formed_by_2019", "formed by 2019")):
    for k in ("present_during_misstatement", "present_at_filing"):
        u = C["contrast"][f"{samp}__{k}__unadjusted"]; f = C["contrast"][f"{samp}__{k}__fe"]
        crow.append(f"{CL[k]} minus other exposed pairs, {title} & {f['n_carrier']:,} & ${u['contrast_carrier_minus_noncarrier_pp']:+.2f}$ ({u['se_pp']:.2f}){st(u['t'])} & ${f['contrast_carrier_minus_noncarrier_pp']:+.2f}$ ({f['se_pp']:.2f}){st(f['t'])} & \\\\")
assert all(c["t"] < 1.645 for k, c in C["contrast"].items() if "present_during" in k), "text: the carrier contrast is not positive at the 10 percent level"
w("tab_iref_carrier.tex", r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Carrier exposures: the change in the onset gap, and the carrier minus non-carrier contrast.}
\label{tab:iref_carrier}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{7.4cm}rccc@{}}\toprule
 & Exposed & Change (SE) & Change, year- & One-sided 95\% \\
 & pairs & & adjusted (SE) & limits, year-adjusted \\\midrule
\multicolumn{5}{@{}l}{\emph{Panel A. Change in the exposed--unexposed onset gap}} \\
""" + "\n".join(rows) + r"""
\multicolumn{5}{@{}l}{\emph{Panel B. Contrast in the change: carrier pairs minus other exposed pairs (both against unexposed pairs)}} \\
""" + "\n".join(crow) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} Percentage points; definitions in Table~\ref{tab:definitions_full}. Panel B estimates one stacked model with any exposure, the carrier indicator (a subset of any exposure), post, and their interactions with post; the entry is the carrier $\times$ post coefficient. Two-way (origin, destination) clustered standard errors; stars as in Table~\ref{tab:iref_partitions}.\end{minipage}
\end{table}
""")

# ---------------------------------------------------------------- appointment equation
A = O["N103_appointment_equation_shared_circles"]; DL = {"exposed": "Any exposure", "exposed5y": "Recent exposure", "exposed_served": "Director present during the misstatement"}
def c(r, k): return f"${r['coef_pp'][k]:+.2f}$ ({r['se_pp'][k]:.2f}){st(r['t'][k])}"
lines = []
for y, lab in DL.items():
    v = A[y]; b, s, i = v["base"], v["plus_shared"], v["plus_shared_and_interactions"]
    lines.append(f"\\multicolumn{{4}}{{@{{}}l}}{{\\emph{{Dependent variable: {lab} (mean {b['mean_y']:.3f})}}}} \\\\")
    lines.append(f"Appointing board filed a restatement at any earlier date & {c(b, 'dst_filed_ever_before')} & {c(s, 'dst_filed_ever_before')} & {c(i, 'dst_filed_ever_before')} \\\\")
    lines.append(f"Same two-digit industry & & {c(s, 'same_sic2')} & {c(i, 'same_sic2')} \\\\")
    lines.append(f"Same headquarters state & & {c(s, 'same_state')} & {c(i, 'same_state')} \\\\")
    lines.append(f"Same auditor at the extract & & {c(s, 'same_current_auditor')} & {c(i, 'same_current_auditor')} \\\\")
    lines.append(f"Earlier filing $\\times$ same industry & & & {c(i, 'same_sic2_x_filed')} \\\\")
    lines.append(f"Earlier filing $\\times$ same state & & & {c(i, 'same_state_x_filed')} \\\\")
    lines.append(f"Earlier filing $\\times$ same auditor & & & {c(i, 'same_auditor_x_filed')} \\\\")
    lines.append(f"Share of the earlier-filing coefficient kept with the shared terms & & {v['filed_ever_before_retained_share']:.2f} & \\\\ \\addlinespace[2pt]")
assert all(A[y]["filed_ever_before_retained_share"] >= 2 / 3 for y in ("exposed", "exposed5y")), "text: the record coefficient keeps at least two thirds of its size"
w("tab_iref_appointment.tex", r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{The appointment equation with the industry, state and auditor the two firms share.}
\label{tab:iref_appointment}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{7.4cm}ccc@{}}\toprule
 & As Table~\ref{tab:sorting} & Plus shared terms & Plus interactions \\\midrule
""" + "\n".join(lines) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize \emph{Notes.} Linear probability models of the exposure indicator on the appointing board's state at the appointment (the Table~\ref{tab:sorting} regressors, including the filing in the previous twelve months and in months 13 to 36, the internal-control opinion, years in the feed and an error begun before the appointment but not yet disclosed), formation-year effects; industry and state terms come with indicators that both values are known. Percentage points; two-way (origin, destination) clustered standard errors; stars as in Table~\ref{tab:iref_partitions}.\end{minipage}
\end{table}
""")

# ---------------------------------------------------------------- N10b: late cohorts, the 2020 cut and the relative scale in mature cohorts (2026-12-24)
B = json.load(open(HERE.parent / "results_rebuild" / f"N_iref_b{PRIMARY}.json"))
def row(lab, d): return f"{lab} & {ds(d)} & {lim(d)} \\\\"
L, T = B["late_cohorts_2020_2022"], B["formed_by_2020"]; R = B["formed_by_2019_relative"]
assert L["recent__fe"]["t"] < -1.96 and L["any__fe"]["diff_in_gaps_pp"] < 0, "text: the late cohorts narrow"
assert sum(T[k]["upper95_one_sided_pp"] < 2.27 for k in ("any__unadjusted", "any__fe", "recent__unadjusted", "recent__fe")) == 3, "text: three of the four by-2020 upper limits are below 2.27"
rb = [f"\\multicolumn{{3}}{{@{{}}l}}{{\\emph{{Panel A. Interlocks formed 2020--2022 ($N={L['n_pairs']:,}$)}}}} \\\\"]
rb += [row(l, L[k]) for l, k in (("Any exposure, unadjusted", "any__unadjusted"), ("Any exposure, year-adjusted", "any__fe"), ("Recent exposure, unadjusted", "recent__unadjusted"), ("Recent exposure, year-adjusted", "recent__fe"))]
rb += [f"\\multicolumn{{3}}{{@{{}}l}}{{\\emph{{Panel B. Interlocks formed by 2020 ($N={T['n_pairs']:,}$)}}}} \\\\"]
rb += [row(l, T[k]) for l, k in (("Any exposure, unadjusted", "any__unadjusted"), ("Any exposure, year-adjusted", "any__fe"), ("Recent exposure, unadjusted", "recent__unadjusted"), ("Recent exposure, year-adjusted", "recent__fe"))]
rc = []
for lab, k in (("Any exposure, unadjusted", "any__nofe"), ("Any exposure, year-adjusted", "any__fe"), ("Recent exposure, unadjusted", "recent__nofe"), ("Recent exposure, year-adjusted", "recent__fe")):
    lg, po = R[k]["logit"], R[k]["poisson_log_rr"]
    rc.append(f"{lab} & ${lg['change']:+.3f}$ ({lg['se']:.3f}) & ${po['change']:+.3f}$ ({po['se']:.3f}) & {100*po['relative_widening_not_excluded']:.1f} \\\\")
w("tab_iref_cohorts.tex", r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{The change in the onset gap in the latest cohorts, with the cohort cut at 2020, and on the relative scale in cohorts formed by 2019.}
\label{tab:iref_cohorts}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{6.2cm}cc@{}}\toprule
 & Change, pp (SE) & One-sided 95\% limits \\\midrule
""" + "\n".join(rb) + r"""
\bottomrule\end{tabular}}\par\vspace{6pt}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}p{6.2cm}ccc@{}}\toprule
\multicolumn{4}{@{}l}{\emph{Panel C. Interlocks formed by 2019: change in the log odds ratio and in the log relative risk}} \\
 & Logit (SE) & Poisson (SE) & Increase in relative risk not excluded, \% \\\midrule
""" + "\n".join(rc) + f"""
\\multicolumn{{4}}{{@{{}}p{{12cm}}@{{}}}}{{Change in pp that proportional risk would imply: ${R['any__rates']['pp_change_implied_by_proportional_risk']:+.2f}$ (any), ${R['recent__rates']['pp_change_implied_by_proportional_risk']:+.2f}$ (recent); unexposed onset rate {100*R['any__rates']['clean_rate_pre']:.1f} to {100*R['any__rates']['clean_rate_post']:.1f} percent.}} \\\\
\\bottomrule\\end{{tabular}}}}\\par\\vspace{{3pt}}
\\begin{{minipage}}{{\\textwidth}}\\footnotesize \\emph{{Notes.}} Outcomes and windows as in Table~\\ref{{tab:exclusion}} (the post-formation window closes at 1,095 days). Year-adjusted adds formation-year and formation-year $\\times$ post effects. Two-way (origin, destination) clustered standard errors; stars as in Table~\\ref{{tab:iref_partitions}}.\\end{{minipage}}
\\end{{table}}
""")
