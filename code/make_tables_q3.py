#!/usr/bin/env python3
"""make_tables_q3.py — Online Appendix table for module Q3 (2026-12-26) from results_rebuild/Q3_followups{PRIMARY}.json: tab_q3_followups.tex
(Panel A: sensitivity ranges for any exposure; Panel B: the change by formation-year group; Panel C: 2008-2014 against 2015-2019 on proxy-confirmed
appointments; Panel D: partition contrasts with partition-specific formation-year effects; the legacy share of post-appointment filings in the note).
Every number is read from the JSON; the sentence-level claims the text makes about these panels are asserted here. Run from github/."""
import json, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
Q = json.load(open(HERE.parent / "results_rebuild" / f"Q3_followups{PRIMARY}.json"))
OUT = Path(os.environ["TABLES_OUT"]) if os.environ.get("TABLES_OUT") else HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"
Z = 1.6448536269514722
def st(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def ds(d): return f"${d['diff_in_gaps_pp']:+.2f}$ ({d['se_pp']:.2f}){st(d['diff_in_gaps_pp'] / d['se_pp'])}"
assert all(c["pass"] for c in Q["known_answer_controls"])
A = Q["Q31_drift_any_exposure"]; B = Q["Q32_by_cohort"]; C = B["confirmed_2008_2014_vs_2015_2019"]; P = Q["Q33_partition_specific_contrasts"]; L = Q["Q34_legacy_share"]
rA = []
for M in ("0.0", "0.5", "1.0", "2.0"):
    ca = [A["grid_a"][f"M={M},jump={b}"] for b in ("0.0", "0.5", "1.0")]; cb = A["grid_b"][f"M={M},jump=0.0"]
    rA.append(f"$M={M}$ & " + " & ".join(f"[${c['point_range_pp'][0]:+.2f}$, ${c['point_range_pp'][1]:+.2f}$]" for c in ca) + f" & [${cb['point_range_pp'][0]:+.2f}$, ${cb['point_range_pp'][1]:+.2f}$] & [${cb['ci95_range_pp'][0]:+.2f}$, ${cb['ci95_range_pp'][1]:+.2f}$] \\\\")
LAB = {"2004_2007": "2004--2007", "2008_2012": "2008--2012", "2013_2017": "2013--2017", "2018_2019": "2018--2019", "2020_2022": "2020--2022"}
rB = [f"{LAB[g]} & {v['n_pairs']:,} & {ds(v['exposed']['did'])} & {ds(v['exposed']['did_fe'])} & {ds(v['exposed5y']['did'])} & {ds(v['exposed5y']['did_fe'])} \\\\" for g, v in B["groups"].items()]
rC = []
for ex, lab in (("exposed", "Any exposure"), ("exposed5y", "Recent exposure")):
    v = C[ex]; c = v["contrast"]; e1 = v["change_2008_2014_fe"]
    rC.append(f"{lab} & {ds(e1)} & ${e1['diff_in_gaps_pp'] + Z * e1['se_pp']:+.2f}$ & {ds(v['change_2015_2019_fe'])} & ${c['later_minus_earlier_pp']:+.2f}$ ({c['se_pp']:.2f}){st(c['t'])} \\\\")
rD = []
for s, lab in (("full_sample", "2004--2022"), ("formed_by_2019", "formed by 2019")):
    for k, kl in (("sic2", "industry"), ("state", "state"), ("auditor", "auditor at the extract")):
        a = P[s][f"{k}__exposed"]; r = P[s][f"{k}__exposed5y"]
        rD.append(f"Same minus different {kl}, {lab} & ${a['contrast_pp']:+.2f}$ ({a['se_pp']:.2f}){st(a['t'])} & ${r['contrast_pp']:+.2f}$ ({r['se_pp']:.2f}){st(r['t'])} \\\\")
# claims the text makes, asserted on the file
g = [B["groups"][k]["exposed"]["did_fe"]["diff_in_gaps_pp"] for k in ("2004_2007", "2008_2012", "2013_2017", "2018_2019", "2020_2022")]
assert g == sorted(g, reverse=True), "Panel B: the year-adjusted any-exposure change falls monotonically across the five formation-year groups"
assert all(abs(C[e]["contrast"]["t"]) > 1.96 and C[e]["contrast"]["later_minus_earlier_pp"] < 0 for e in C), "Panel C: 2015-2019 below 2008-2014 by more than 1.96 SE for both exposures (reading rule of PREREG_Q3)"
_ul_rec = C["exposed5y"]["change_2008_2014_fe"]["diff_in_gaps_pp"] + Z * C["exposed5y"]["change_2008_2014_fe"]["se_pp"]
assert _ul_rec > 5.64 and C["exposed5y"]["change_2008_2014_fe"]["diff_in_gaps_pp"] > 1.96 * C["exposed5y"]["change_2008_2014_fe"]["se_pp"], "Panel C: recent exposure 2008-2014 widens and its limit exceeds S_recent"
_big = [(s, k) for s in P for k, v in P[s].items() if abs(v["t"]) >= 1.96]
assert _big == [("full_sample", "auditor__exposed5y")], f"Panel D: only the full-sample recent-exposure auditor contrast reaches |t| 1.96: {_big}"
assert A["grid_a"]["M=1.0,jump=0.0"]["point_range_pp"][1] < 1.92 and A["grid_b"]["M=1.0,jump=0.0"]["point_range_pp"][1] < 1.92, "Panel A: M = 1 point ranges stay below S_any"
assert L["share_legacy"] > 0.5
note = (r"\emph{Notes.} Percentage points; two-way (origin, destination) clustered standard errors; primary sample (misdated appointments removed), appointment-direction pairs formed 2004--2022. "
        f"Panel A: ranges for the year-adjusted any-exposure change ({A['center_change_pp']:+.2f}, SE {A['center_se_pp']:.2f}) under an assumed differential drift of $M$ times a calibration plus an appointment-date jump $b$, as Appendix Table~\\ref{{tab:bounds}} does for recent exposure; calibration (a) is the largest year-to-year movement of the cohort-adjusted any-exposure pre-period gap ({A['calibration_a_largest_yearly_movement_pp']:.2f}), calibration (b) the movement of the any-exposure gap between the two three-year pre-formation windows with formation-year effects ({A['calibration_b_between_window_movement_pp']:.2f}); the last column widens the (b), $b=0$ range by $\\pm 1.96$ SE. "
        r"Panel B: change in the onset gap within formation-year groups, unadjusted and with formation-year and formation-year $\times$ post effects. "
        f"Panel C: pairs whose destination appointment the proxy statement confirms (Appendix Table~\\ref{{tab:q2_dating}}), formed 2008--2014 ({C['exposed']['n_2008_2014']:,} pairs) and 2015--2019 ({C['exposed']['n_2015_2019']:,}); changes with formation-year effects; upper limit $=$ change $+1.645$ SE; the difference is the exposure $\\times$ post $\\times$ later-group coefficient of one stacked regression. "
        r"Panel D: exposure $\times$ post $\times$ same coefficient with formation-year, formation-year $\times$ post, formation-year $\times$ same and formation-year $\times$ same $\times$ post effects, so each partition has its own cohort effects (Appendix Table~\ref{tab:iref_partitions} reports the contrasts with common cohort effects). "
        f"Of the {L['pair_filings_in_post_window_with_begin_date']:,} destination filings (counted once per pair) dated in the three years after formation with a recorded misstated-period start, {100*L['share_legacy']:.1f} percent correct a period that began before the appointment ({100*L['share_legacy_exposed']:.1f} percent for exposed and {100*L['share_legacy_clean']:.1f} for unexposed pairs); a further {100*L['share_without_begin_date_of_all']:.1f} percent of the post-window filings have no recorded start. "
        r"*** $|t|>2.58$, ** $|t|>1.96$, * $|t|>1.645$.")
tex = (r"""\begin{table}[htbp]\centering\def\baselinestretch{1}\footnotesize\setlength{\tabcolsep}{3pt}
\caption{Sensitivity ranges for any exposure, the change by formation cohort and on proxy-confirmed dates, and partition contrasts with partition-specific cohort effects.}
\label{tab:q3_followups}
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}lccccc@{}}\toprule
\multicolumn{6}{@{}l}{\emph{Panel A. Ranges for the year-adjusted any-exposure change}} \\
 & (a), $b=0$ & (a), $b=0.5$ & (a), $b=1$ & (b), $b=0$ & (b), $b=0$, $\pm 1.96$ SE \\\midrule
""" + "\n".join(rA) + r"""
\midrule
\multicolumn{6}{@{}l}{\emph{Panel B. Change in the onset gap by formation-year group}} \\
Formed & Pairs & Any, unadjusted & Any, year-adjusted & Recent, unadjusted & Recent, year-adjusted \\\midrule
""" + "\n".join(rB) + r"""
\bottomrule\end{tabular}}

\medskip
\adjustbox{max width=\textwidth}{\begin{tabular}{@{}lcccc@{}}\toprule
\multicolumn{5}{@{}l}{\emph{Panel C. Proxy-confirmed appointments: ties formed 2008--2014 against 2015--2019}} \\
 & 2008--2014 & Upper limit & 2015--2019 & 2015--2019 minus 2008--2014 \\\midrule
""" + "\n".join(rC) + r"""
\midrule
\multicolumn{5}{@{}l}{\emph{Panel D. Contrast in the change with partition-specific cohort effects}} \\
 & Any exposure & Recent exposure & & \\\midrule
""" + "\n".join(r.replace(r" \\", r" & & \\") for r in rD) + r"""
\bottomrule\end{tabular}}\par\vspace{3pt}
\begin{minipage}{\textwidth}\footnotesize """ + note + r"""\end{minipage}\end{table}
""")
(OUT / "tab_q3_followups.tex").write_text(tex); print("wrote tab_q3_followups.tex")
