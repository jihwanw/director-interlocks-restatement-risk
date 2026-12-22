#!/usr/bin/env python3
"""
make_tables_n.py — exhibits added for the Social Networks version (2026-12): exclusion bounds on the post-formation change,
the appointment as sorting (module N1/N2), where the onset gap lives and whether onsets are timed together (N3/N5), and the
verdict table over the alternative accounts. Every cell is read from results_rebuild/{K_rebuild_art,N_sorting_art,N_cotiming_art,
L_identification_art}.json. Writes ../../3rd_revision/source/tables_auto/*.tex (same layout convention as make_tables_k.py).
Run from github/:  python code/make_tables_n.py
"""
import json, os
from pathlib import Path
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
PRIMARY = os.environ.get("PRIMARY_SUFFIX", "_art")
R = HERE.parent / "results_rebuild"
K = json.load(open(R / f"K_rebuild{PRIMARY}.json")); N = json.load(open(R / f"N_sorting{PRIMARY}.json")); C = json.load(open(R / f"N_cotiming{PRIMARY}.json")); L = json.load(open(R / f"L_identification{PRIMARY}.json"))
OUT = Path(os.environ["TABLES_OUT"]) if os.environ.get("TABLES_OUT") else HERE.parent.parent / "3rd_revision" / "source" / "tables_auto"; OUT.mkdir(parents=True, exist_ok=True)
def w(name, s):
    s = s.replace("\\begin{table}[htbp]\\centering", "\\begin{table}[htbp]\\centering\\def\\baselinestretch{1}")
    (OUT / name).write_text(s); print("wrote", name)
def star(t): return "***" if abs(t) > 2.576 else "**" if abs(t) > 1.96 else "*" if abs(t) > 1.645 else ""
def f2(x): return f"{x:+.2f}"
z95, z975, z80 = norm.ppf(0.95), norm.ppf(0.975), norm.ppf(0.80)
# 2026-12-05 22:3x (module N7, round-2 requests C, E, F): loaded here because the Table 4, Table 9 and Table 10 notes below cite them
INF0 = json.load(open(R / f"N_inference{PRIMARY}.json")); OB0 = json.load(open(R / f"N_observability{PRIMARY}.json"))
OBS2019_CORR = OB0["observability_by_cohort_corrected"]["2019"]; OBS2019_EMP = OB0["observability_by_cohort_empirical"]["2019"]
assert OBS2019_CORR >= 0.85 and OBS2019_CORR <= OBS2019_EMP, "the mature-cohort cut (formed by 2019) rests on corrected observability >= 0.85"   # PREREG_N7 reading rule (E)
OBS2019_04 = OB0["onsets_from_2004_on"]["observability_by_cohort_corrected"]["2019"]   # 2026-12-06 (module N8-N2'): the lag distribution of onsets from 2004 on, the era of the cohorts
assert OBS2019_04 >= OBS2019_CORR, "the 2004-on observability is not below the all-onset one"
MATURE_OBS = f"about {100*OBS2019_CORR:.0f} percent observable by the data horizon ({100*OBS2019_CORR:.1f} percent with the filing-lag distribution of every onset in the feed corrected for truncation, {100*OBS2019_EMP:.1f} uncorrected, and {100*OBS2019_04:.1f} with the corrected distribution of onsets from 2004 on, the era of the cohorts"
NS_RATIOS = [r["ratio_network_to_two_way"] for r in INF0["C_table4_rows"]]

# ------------------------------------------------------------------------------------------------ Table: exclusion bounds
K1 = K["K1_pairs"]; EW = K1["equal_window_3y"]; MAT = K1["onset_formed_by_2019"]
assert K1["outcome_onset_in_window"]["n_rows"] == 36303 and K1["outcome_onset_in_window_exposed5y"]["n_rows"] == 36303, "Table 4 note: the life-of-tie comparison is over the 36,303 appointment-direction pairs"   # 2026-12-06 round 3 (technical MF3)
S_ANY = K1["outcome_onset_in_window"]["diff_pp"]; S_REC = K1["outcome_onset_in_window_exposed5y"]["diff_pp"]
REL0 = json.load(open(R / f"N_relative{PRIMARY}.json")); _rel_any, _rel_rec = REL0["cells"]["any__fe"]["poisson_log_rr"], REL0["cells"]["recent__fe"]["poisson_log_rr"]; _rg_any = REL0["relative_gaps"]["any"]   # 2026-12-07 (module N9)
# 2026-12-06 (round 5 borrowed MF4): the life-plus-one-year window's length differs by exposure; the Table 4 note states the direction (claim C64 in check_claims_n6.py)
K5 = K["K5_survival"]; HR_ANY = K5["prior_any"]["cox_any_dissolution"]["hr"]; HR_REC = K5["prior_5y"]["cox_any_dissolution"]["hr"]
MED_ANY = (K5["prior_any"]["km_prior"]["median"], K5["prior_any"]["km_clean"]["median"]); MED_REC = (K5["prior_5y"]["km_prior"]["median"], K5["prior_5y"]["km_clean"]["median"])
assert K5["prior_any"]["cox_any_dissolution"]["ci95"][1] < 1 < K5["prior_5y"]["cox_any_dissolution"]["ci95"][0] and MED_ANY[0] > MED_ANY[1] and MED_REC[0] < MED_REC[1], "Table 4 note: exposed interlocks last longer under any exposure and end sooner under recent exposure"
rows = [("Any exposure, unadjusted", EW["did_onset"]), ("Any exposure, formation-year effects", EW["did_onset_cohortFE"]),
        ("Recent (5-year) exposure, formation-year effects", EW["did_onset_cohortFE_recent"]), ("Director present during the misstatement, formation-year effects", EW["did_onset_cohortFE_present"]),
        ("Director present at the filing, formation-year effects", EW["did_onset_cohortFE_present_at_filing"]), ("Present during the misstatement (ex post), formation-year effects", EW["did_onset_cohortFE_present_expost"]),
        ("Any exposure, formation-year $\\times$ size-decile cells", EW["did_onset_cellFE_any"]), ("Recent exposure, cells", EW["did_onset_cellFE_recent"]), ("Any exposure, formation-year effects, feed age and size (destinations with Compustat assets)", EW["did_onset_cohortFE_feedage_dstsize"]),
        ("\\emph{Formed by 2019:} any exposure, unadjusted", MAT["did_onset"]), ("\\emph{Formed by 2019:} any exposure, formation-year effects", MAT["did_onset_cohortFE"]),
        ("\\emph{Formed by 2019:} recent exposure, unadjusted", MAT["recent_did_onset"]), ("\\emph{Formed by 2019:} recent exposure, formation-year effects", MAT["recent_did_onset_cohortFE"])]
body = []
for lab, d in rows:
    est, se, pre = d["diff_in_gaps_pp"], d["se_pp"], d["pre_gap_pp"]
    up = est + z95 * se; mde = (z975 + z80) * se; dstar = max(up, -(est - z95 * se))
    def flag(up_, S_):   # 2026-12-02: a difference under 0.01 pp is a knife edge, not an exclusion
        return "margin" if abs(up_ - S_) < 0.01 else ("yes" if up_ < S_ else "no")
    eq_any = flag(up, S_ANY); eq_rec = flag(up, S_REC)
    p1 = 1 - norm.cdf(1.0, est, se); ppre = 1 - norm.cdf(pre, est, se)
    lo = est - z95 * se   # 2026-12-06 (round 5 borrowed MF2): the one-sided lower limit the learning row of Table 13 cites is printed here
    body.append(f"{lab} & {pre:.2f} & ${est:+.2f}$ ({se:.2f}) & [{est - z975*se:+.2f}, {est + z975*se:+.2f}] & ${lo:+.2f}$ & ${up:+.2f}$ & {mde:.2f} & {dstar:.2f} & {eq_any} & {eq_rec} & {p1:.2f} & {ppre:.2f} \\\\")
w("tab_exclusion.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{What the pre/post design excludes: bounds on the post-formation change in the exposed--clean onset gap.}}
\label{{tab:exclusion}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{6.4cm}}rrcrrrrccrr@{{}}}}\toprule
 & Pre-gap & Change (SE) & 95\% CI & Lower bound & Upper bound & MDE & $\Delta^{{*}}$ & Excludes $S_{{\mathrm{{any}}}}$ & Excludes $S_{{\mathrm{{recent}}}}$ & $P(>1)$ & $P(>\text{{pre-gap}})$ \\\midrule
{chr(10).join(body)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points. Each row is the change in the exposed--clean gap in destination misstatement onsets between the three years before and the three years after formation, with the adjustment named in the row label (none, formation-year effects, or cells) (primary sample, appointment direction; two-way clustered SE by origin and destination). \emph{{Lower bound}} and \emph{{upper bound}}: one-sided 95 percent limits ($\hat\delta \mp 1.645\,\mathrm{{SE}}$); a narrowing beyond the lower limit or a widening beyond the upper limit is excluded at the one-sided 5 percent level. \emph{{MDE}}: the two-sided change detectable with 80 percent power at the 5 percent level ($(z_{{0.975}} + z_{{0.80}})\,\mathrm{{SE}} \approx 2.80\,\mathrm{{SE}}$, computed from the unrounded SE). $\Delta^{{*}}$: the smallest equivalence margin at which two one-sided tests at the 5 percent level place the change inside $\pm\Delta$ (the larger of the one-sided upper limit and the absolute one-sided lower limit). $S_{{\mathrm{{any}}}} = {S_ANY:.2f}$ and $S_{{\mathrm{{recent}}}} = {S_REC:.2f}$ are the life-plus-one-year onset gaps that a life-of-tie comparison of the 36,303 appointment-direction pairs (the post-only reading a static design makes) attributes to any and to recent exposure (Appendix Table~\ref{{tab:cluster}}); ``excludes'' means the upper bound lies below that value; ``margin'' means the two differ by less than 0.01 points. The length of the life-plus-one-year window is correlated with exposure (Appendix Tables~\ref{{tab:survival}} and \ref{{tab:survival2}}): exposed interlocks last longer than clean ones under any exposure (any-cause dissolution hazard ratio {HR_ANY:.2f}; Kaplan--Meier medians {MED_ANY[0]:.1f} against {MED_ANY[1]:.1f} years) and end sooner under recent exposure ({HR_REC:.2f}; {MED_REC[0]:.1f} against {MED_REC[1]:.1f}), so $S_{{\mathrm{{any}}}}$ accumulates over more time for exposed pairs and is if anything overstated as a level gap and $S_{{\mathrm{{recent}}}}$ understated; the equal windows of the rows remove this difference. The changes are in percentage points over windows in which the clean group's onset rate falls from {100*_rg_any['clean_rate_pre']:.1f} to {100*_rg_any['clean_rate_post']:.1f} percent, so an unchanged difference is a relative widening; as a change in the log relative risk (Appendix Table~\ref{{tab:relative}}) the formation-year-adjusted change is ${_rel_any['change']:+.3f}$ (SE {_rel_any['se']:.3f}) for any exposure and ${_rel_rec['change']:+.3f}$ ({_rel_rec['se']:.3f}) for recent exposure, with one-sided upper limits that leave a relative widening of at most {100*_rel_any['relative_widening_not_excluded']:.1f} and {100*_rel_rec['relative_widening_not_excluded']:.1f} percent of the clean rate open. $P(>c)$: $1 - \Phi\big((c - \hat\delta)/\mathrm{{SE}}\big)$, the posterior probability under a flat prior and a normal likelihood that the widening exceeds $c$, which equals the one-sided $p$-value for the null hypothesis that the widening is at least $c$; computed for $c$ equal to one point and to the specification's own estimated pre-formation gap (the latter treats that gap as fixed). Rows marked \emph{{formed by 2019}} use the cohorts whose three-year post-formation windows are {MATURE_OBS}; Table~\ref{{tab:partitions}}, Panel~C). ``Ex post'' is the retrospective classification of Table~\ref{{tab:prepost}}, Panel~C$'$: the director sat through an origin misstatement that was restated at any time, including after the tie. Standard errors that also allow dependence between pairs sharing a firm in either role or a director lie within {100*max(abs(1-r) for r in NS_RATIOS):.0f} percent of the two-way clustered ones (ratios {min(NS_RATIOS):.2f} to {max(NS_RATIOS):.2f}) and move no upper bound by as much as 0.1 points (Appendix Table~\ref{{tab:inference}}).
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Table: the appointment as sorting (N1, N2)
N1 = N["N1_appointment_equation"]; N2 = N["N2_where_experienced_directors_go"]
def cell(r, x): return f"${r['coef_pp'][x]:+.2f}$ ({r['se_pp'][x]:.2f}){star(r['t'][x])}"
specA = {y: N1[f"{y}_on_public_state_plus_undisclosed"] for y in ("exposed", "exposed5y", "exposed_served")}
specS = {y: N1[f"{y}_on_public_state_plus_size"] for y in ("exposed", "exposed5y", "exposed_served")}
labA = [("dst_filed_12m", "Appointing board filed a restatement in the previous 12 months"), ("dst_filed_13_36m", "\\quad filed in months 13--36 before"), ("dst_filed_ever_before", "\\quad filed at any earlier date"),
        ("dst_icfr_adverse", "Latest internal-control opinion before appointment adverse"), ("dst_has_icfr", "Has an internal-control opinion before appointment"), ("dst_feed_age", "Years in the feed at appointment"),
        ("dst_undisclosed_at_appt", "Misstating at appointment, not yet disclosed (retrospective)")]
pa = [f"{lab} & {cell(specA['exposed'], x)} & {cell(specA['exposed5y'], x)} & {cell(specA['exposed_served'], x)} \\\\" for x, lab in labA]
pa.append(f"Log assets, year before appointment (Compustat-linked rows) & {cell(specS['exposed'], 'dst_size')} & {cell(specS['exposed5y'], 'dst_size')} & {cell(specS['exposed_served'], 'dst_size')} \\\\")
pa.append(f"\\quad adverse opinion, with log assets held fixed & {cell(specS['exposed'], 'dst_icfr_adverse')} & {cell(specS['exposed5y'], 'dst_icfr_adverse')} & {cell(specS['exposed_served'], 'dst_icfr_adverse')} \\\\")
pa.append(f"Mean of the outcome & {specA['exposed']['mean_y']:.3f} & {specA['exposed5y']['mean_y']:.3f} & {specA['exposed_served']['mean_y']:.3f} \\\\")
pa.append(f"Pairs (rows with log assets) & {specA['exposed']['n']:,} ({specS['exposed']['n']:,}) & {specA['exposed5y']['n']:,} ({specS['exposed5y']['n']:,}) & {specA['exposed_served']['n']:,} ({specS['exposed_served']['n']:,}) \\\\")
def c2(key, x):
    r = N2[key]; return f"${r['coef_pp'][x]:+.2f}$ ({r['se_pp'][x]:.2f}){star(r['t'][x])}"
labB = [("dst_filed_12m", "filed a restatement in the previous 12 months", N2["dst_filed_12m_on_experienced_any"]["mean_y"]), ("dst_filed_36m", "filed in the previous 36 months", N2["dst_filed_36m_on_experienced_any"]["mean_y"]),
        ("dst_filed_ever_before", "filed at any earlier date", N2["dst_filed_ever_before_on_experienced_any"]["mean_y"]), ("dst_undisclosed_at_appt", "misstating at appointment, not yet disclosed (retrospective)", N2["dst_undisclosed_at_appt_on_experienced_any"]["mean_y"])]
pb = [f"Board joined {('was ' if lab.startswith('misstating') else 'had ')}{lab} ({m:.3f}) & {c2(f'{y}_on_experienced_any', 'experienced_any')} & {c2(f'{y}_on_experienced_recent', 'experienced_recent')} & {c2(f'{y}_on_experienced_served', 'experienced_served')} \\\\" for y, lab, m in labB]   # 2026-12-06: "was misstating", not "had misstating" (round-3 grammar item)
pb.append(f"Latest internal-control opinion adverse, boards with an opinion ({N2['dst_icfr_adverse_on_experienced_any_with_opinion']['mean_y']:.3f}) & {c2('dst_icfr_adverse_on_experienced_any_with_opinion', 'experienced_any')} & {c2('dst_icfr_adverse_on_experienced_recent_with_opinion', 'experienced_recent')} & {c2('dst_icfr_adverse_on_experienced_served_with_opinion', 'experienced_served')} \\\\")
pb.append(f"Filed in the previous 36 months, log assets held fixed & {c2('dst_filed_36m_on_experienced_any_plus_size', 'experienced_any')} & {c2('dst_filed_36m_on_experienced_recent_plus_size', 'experienced_recent')} & {c2('dst_filed_36m_on_experienced_served_plus_size', 'experienced_served')} \\\\")
# 2026-12-06 (module N8, round-5 MUST-FIX 8): the adverse-opinion regression on the appointments with Compustat assets, without and with log assets
pb.append(f"Latest opinion adverse, appointments with Compustat assets ({N2['dst_icfr_adverse_on_experienced_any_with_opinion_size_sample_no_size']['n']:,}) & {c2('dst_icfr_adverse_on_experienced_any_with_opinion_size_sample_no_size', 'experienced_any')} & {c2('dst_icfr_adverse_on_experienced_recent_with_opinion_size_sample_no_size', 'experienced_recent')} & {c2('dst_icfr_adverse_on_experienced_served_with_opinion_size_sample_no_size', 'experienced_served')} \\\\")
pb.append(f"\\quad the same, log assets held fixed & {c2('dst_icfr_adverse_on_experienced_any_with_opinion_plus_size', 'experienced_any')} & {c2('dst_icfr_adverse_on_experienced_recent_with_opinion_plus_size', 'experienced_recent')} & {c2('dst_icfr_adverse_on_experienced_served_with_opinion_plus_size', 'experienced_served')} \\\\")
assert abs(N2['dst_icfr_adverse_on_experienced_any_with_opinion_plus_size']['t']['experienced_any']) < 1.645 and N2['dst_icfr_adverse_on_experienced_any_with_opinion_plus_size']['coef_pp']['dst_size'] < 0, "prose: the director-level adverse-opinion coefficient is the size pattern (claim C76)"
pb.append(f"Appointments (share with the experience) & {N2['n_appointments']:,} ({N2['share_experienced_any']:.3f}) & {N2['n_appointments']:,} ({N2['share_experienced_recent']:.3f}) & {N2['n_appointments']:,} ({N2['share_experienced_served']:.3f}) \\\\")
w("tab_sorting.tex", rf"""\begin{{table}}[htbp]\centering\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{The appointment as sorting: who appoints from restating boards, and where restatement-experienced directors go.}}
\label{{tab:sorting}}
\adjustbox{{max width=\textwidth}}{{\begin{{tabular}}{{@{{}}p{{7.0cm}}ccc@{{}}}}\toprule
\multicolumn{{4}}{{@{{}}l}}{{\emph{{Panel A. Appointment equation (pairs): the appointee's origin board had restated \ldots}}}} \\
 & \ldots at any earlier date & \ldots within five years & \ldots while the director sat on it (misstated period overlapping the seat) \\\midrule
{chr(10).join(pa)}
\midrule
\multicolumn{{4}}{{@{{}}l}}{{\emph{{Panel B. Where experienced directors go (appointments): coefficient on the appointee having sat on a board that restated \ldots}}}} \\
 & \ldots at any earlier date & \ldots within five years & \ldots while the director sat on it (misstated period overlapping the seat) \\\midrule
{chr(10).join(pb)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points; linear probability models with formation-year fixed effects. Panel A: one row per appointment-direction pair formed 2004--2022 (primary sample); the dependent variable is the exposure indicator; two-way clustered SE by origin and destination; the first six regressors and the retrospective undisclosed-misstatement indicator enter one specification; the first six regressors and log assets enter a second, estimated on the Compustat-linked rows (the adverse-opinion coefficient from that second specification is reported beneath it). Panel B: one row per appointment (director $\times$ appointing board $\times$ date), collapsing the appointee's existing seats; the regressor is the appointee's experience across those seats; controls for the log number of existing seats and the appointing board's years in the feed; two-way clustered SE by director and appointing board; means of the outcome in parentheses after the row label; the internal-control row uses the appointments whose board has an opinion before the appointment and the size row the appointments with Compustat assets, so their denominators are {N2['dst_icfr_adverse_on_experienced_any_with_opinion']['n']:,} and {N2['dst_filed_36m_on_experienced_any_plus_size']['n']:,} appointments rather than the {N2['n_appointments']:,} of the other rows, and the two adverse-opinion rows on appointments with Compustat assets have {N2['dst_icfr_adverse_on_experienced_any_with_opinion_plus_size']['n']:,}. ``Misstating at appointment, not yet disclosed'' is known only once the misstatement is filed and is reported as a retrospective partition. Internal-control opinions: Audit Analytics SOX~404 (ineffective = adverse). $^{{*}}p<0.10$, $^{{**}}p<0.05$, $^{{***}}p<0.01$.
\end{{minipage}}\end{{table}}
""")

# ------------------------------------------------------------------------------------------------ Table: where the gap lives; co-timing; observability
N3 = N["N3_common_shock_partitions"]; N4 = N["N4_power_and_revelation_lag"]
def g3(d): return f"${d['gap_pp']:+.2f}$ ({d['se_pp']:.2f})"
parts = [("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share a business state", "same_state"), ("Different states", "different_state"),
         ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "different_sic2_state_auditor")]
assert N3.get("specification", "").startswith("linear probability model of the window outcome on the exposure indicator with formation-year fixed effects"), "Table 9 Panel A header '(formation-year effects)' must match the specification recorded in N_sorting N3"   # 2026-12-07 (V-MF7)
pA = [f"{lab} & {N3[k]['pre_onset_gap_any']['n']:,} & {g3(N3[k]['pre_onset_gap_any'])} & {g3(N3[k]['pre_onset_gap_recent'])} & {g3(N3[k]['post_onset_gap_any'])} & {g3(N3[k]['pre_file_gap_any'])} & \\\\" for lab, k in parts]
RVN = json.load(open(R / f"N_reviewer{PRIMARY}.json")); CT = RVN["N65_partition_contrasts_interaction"]["full_sample"]   # 2026-12-05: exposure x shared-circle interaction, two-way clustered SE
def gct(kind, m): d = CT[f"{kind}__{m}"]; return f"${d['contrast_pp']:+.2f}$ ({d['se_pp']:.2f})"
pA += [f"\\emph{{Same minus different}}: {lab} & & {gct(kind, 'pre_onset_gap_any')} & {gct(kind, 'pre_onset_gap_recent')} & {gct(kind, 'post_onset_gap_any')} & & \\\\" for lab, kind in [("industry", "sic2"), ("state", "state"), ("auditor", "auditor")]]
def cc(b):
    asym = b["asymmetry_after_minus_before"]
    return (f"{b['sync12']['mean']:.3f} & {b['bench_matched_sync12']['mean']:.3f} & ${100*b['excess_vs_matched_sync12']['mean']:+.1f}$ ({100*b['excess_vs_matched_sync12']['se']:.1f}); ${100*b['excess_vs_matched_sync6']['mean']:+.1f}$ "
            f"& {100*b['share_dst_after_origin']['mean']:.1f} / {100*b['share_origin_after_dst']['mean']:.1f} / {100*b['share_same_day']['mean']:.1f} ({100*b['bench_matched_share_dst_after']['mean']:.1f} / {100*b['bench_matched_share_origin_after']['mean']:.1f} / {100*b['bench_matched_share_same_day']['mean']:.1f}) "
            f"& ${100*b['excess_dst_after_origin']['mean']:+.1f}$ ({100*b['excess_dst_after_origin']['se']:.1f}); ${100*asym['excess']['mean']:+.1f}$ ({100*asym['excess']['se']:.1f}); ${100*b['excess_same_day']['mean']:+.1f}$ ({100*b['excess_same_day']['se']:.1f})")
pB = [f"{lab} & {C[k]['excess_vs_matched_sync12']['n']:,} & {cc(C[k])} \\\\" for lab, k in [("All connected pairs", "all"), ("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "share_none_of_sic2_state_auditor")]]
# 2026-12-05 (round-1 request 2): the same connected pairs against benchmarks matched on the destination's current auditor, on auditor and the
# origin's industry, and on the origin's industry and prior-filing status
def ab(b):
    def e(name, key): v = b[f"bench_{name}"][key]; return f"${100*v['mean']:+.1f}$ ({100*v['se']:.1f})"
    def n_(name): return f"{b[f'bench_{name}']['n_pairs_with_benchmark']:,}"
    return (f"{n_('auditor_matched')} / {n_('sic_and_auditor_matched')} / {n_('sic_and_prior_filing_matched')} & {e('auditor_matched', 'excess_vs_sic_matched_same_pairs')} & {e('auditor_matched', 'excess_sync12')}; {e('auditor_matched', 'excess_sync6')}; attenuation {e('auditor_matched', 'attenuation_sic_matched_minus_this_sync12')} & {e('sic_and_auditor_matched', 'excess_vs_sic_matched_same_pairs')} $\\to$ {e('sic_and_auditor_matched', 'excess_sync12')} "
            f"& {e('sic_and_prior_filing_matched', 'excess_vs_sic_matched_same_pairs')} $\\to$ {e('sic_and_prior_filing_matched', 'excess_sync12')}; {e('sic_and_prior_filing_matched', 'excess_sync6')} & {e('sic_and_prior_filing_matched', 'excess_dst_after_origin_sic_matched_same_pairs')} $\\to$ {e('sic_and_prior_filing_matched', 'excess_dst_after_origin')}; difference {e('sic_and_prior_filing_matched', 'reversal_difference_dst_after')}")
pB2 = [f"{lab} & {ab(C[k])} \\\\" for lab, k in [("All connected pairs", "all"), ("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "share_none_of_sic2_state_auditor")]]
# 2026-12-05 22:3x (round-2 request B) and Amendment B' (22:4x): benchmarks matched on the fiscal-year end. Headline = STATUS-matched (the pseudo-origin
# shares the destination's fiscal-year end iff the origin does; B7 with the origin's industry, B8 with the destination's auditor); the fully matched
# B5/B6 pools (every pseudo-origin shares the destination's fiscal-year end) over-correct and are printed as the bound they are. Common support throughout.
def fb(b):
    s7, a8, fs, fa = b["bench_fye_status_and_sic_matched"], b["bench_fye_status_and_auditor_matched"], b["bench_fye_and_sic_matched"], b["bench_fye_and_auditor_matched"]
    def e(d, key): v = d[key]; return f"${100*v['mean']:+.1f}$ ({100*v['se']:.1f})"
    return (f"{s7['n_pairs_with_benchmark']:,} / {a8['n_pairs_with_benchmark']:,} ({100*b['fiscal_year_end']['share_sharing_fye_among_known']:.0f}\\%) & {e(s7, 'excess_vs_sic_matched_same_pairs')} $\\to$ {e(s7, 'excess_sync12')}; attenuation {e(s7, 'attenuation_sic_matched_minus_this_sync12')} & {e(s7, 'excess_same_day_sic_matched_same_pairs')} $\\to$ {e(s7, 'excess_same_day')} "
            f"& {e(a8, 'excess_vs_sic_matched_same_pairs')} $\\to$ {e(a8, 'excess_sync12')}; attenuation {e(a8, 'attenuation_sic_matched_minus_this_sync12')} & {e(a8, 'excess_same_day_sic_matched_same_pairs')} $\\to$ {e(a8, 'excess_same_day')} & {e(fs, 'excess_sync12')} / {e(fa, 'excess_sync12')}; same day {e(fs, 'excess_same_day')} / {e(fa, 'excess_same_day')}")
pB3 = [f"{lab} & {fb(C[k])} \\\\" for lab, k in [("All connected pairs", "all"), ("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "share_none_of_sic2_state_auditor")]]
_s7a = C["all"]["bench_fye_status_and_sic_matched"]; _a8s = C["same_auditor"]["bench_fye_status_and_auditor_matched"]; _fsa = C["all"]["bench_fye_and_sic_matched"]; _faa = C["same_auditor"]["bench_fye_and_auditor_matched"]
# 2026-12-06 (module N8): two-way SE ratios over every recomputed excess, and the 100-draw benchmark (claims C70, C71)
_TW = C["two_way_se_of_excesses"]; _twr = [_TW[g][b][s]["ratio_two_way_to_destination"] for g in _TW for b in _TW[g] for s in _TW[g][b] if _TW[g][b][s] and _TW[g][b][s]["ratio_two_way_to_destination"] is not None]
TWR = (min(_twr), max(_twr)); _h100 = C["all"]["bench_sic_matched_100_draws"]
assert TWR[0] > 0.95 and TWR[1] < 1.3 and abs(_h100["excess_sync12"]["mean"] - _h100["excess_vs_sic_matched_same_pairs"]["mean"]) < 0.003, "Table 9 note: two-way SE ratios within 0.95-1.3; 100 draws reproduce the 20-draw excess"
_att = _s7a["attenuation_sic_matched_minus_this_sync12"]
assert abs(_att["mean"]) < _att["se"], "prose: the status-matched fiscal-year-end benchmark leaves the all-pairs within-12-months excess unchanged (attenuation within one SE of zero)"   # claim C40
assert _s7a["excess_same_day"]["mean"] > 1.645 * _s7a["excess_same_day"]["se"] and _s7a["excess_same_day"]["mean"] > 0.6 * _s7a["excess_same_day_sic_matched_same_pairs"]["mean"], "prose: most of the all-pairs same-day excess remains under the status-matched benchmark"   # claim C40b
assert _fsa["excess_same_day"]["mean"] < 0 and _fsa["same_day_share_benchmark"]["mean"] > C["all"]["bench_matched_share_same_day"]["mean"], "notes: the fully matched fiscal-year-end benchmark over-corrects (negative same-day excess; higher same-day share than the industry benchmark)"
assert _a8s["excess_sync12"]["mean"] > 0.02 and _a8s["excess_sync12"]["mean"] / _a8s["excess_sync12"]["se"] > 1.5, "verdict row: the same-auditor within-12-months excess stays above 2 points with |t| > 1.5 against clients of the same auditor with the fiscal-year end matched as the pair shares it (Amendment B' reading rule)"   # claim C41
assert _a8s["excess_same_day"]["mean"] > 1.96 * _a8s["excess_same_day"]["se"], "prose: the same-auditor same-day excess survives the status-matched benchmark"
lagd = N4["revelation_lag_years"]; obs = N4["share_of_3y_post_window_onsets_filed_by_horizon_by_cohort"]
TC = OB0["truncation_corrected"]; OBC = OB0["observability_by_cohort_corrected"]
ERA = OB0["onsets_from_2004_on"]["lag_by_onset_era_median_years_all_feed"]; O04C = OB0["onsets_from_2004_on"]["observability_by_cohort_corrected"]   # 2026-12-06 (N8-N2')
assert ERA["before_2000"] > ERA["2000_2003"] > ERA["2004_2011"] > ERA["2012_2019"], "Panel C: the lag falls across onset eras"
assert all(abs(OB0["observability_by_cohort_empirical"][y] - obs[y]) < 0.0005 for y in obs) and abs(OB0["empirical"]["median"] - lagd["median"]) < 0.005, "Panel C: module E's empirical quantities must equal N4's"
pC = (f"Median begin-to-filing lag {lagd['median']:.2f} years (75th percentile {lagd['p75']:.2f}, 90th {lagd['p90']:.2f}); share of misstated periods filed within one, two, three and five years of their start: {lagd['share_filed_within']['1y']:.3f}, {lagd['share_filed_within']['2y']:.3f}, {lagd['share_filed_within']['3y']:.3f}, {lagd['share_filed_within']['5y']:.3f} ($n$ = {lagd['n']:,}). "
      f"Corrected for right truncation (reverse-time product-limit estimator; see notes): median {TC['median']:.2f} (75th percentile {TC['p75']:.2f}, 90th {TC['p90']:.2f}); shares {TC['share_filed_within']['1y']:.3f}, {TC['share_filed_within']['2y']:.3f}, {TC['share_filed_within']['3y']:.3f}, {TC['share_filed_within']['5y']:.3f}. "
      f"Share of a three-year post-formation window's onsets filed by the data horizon, by formation year, empirical (corrected): " + "; ".join(f"{y}: {obs[y]:.3f} ({OBC[y]:.3f})" for y in ("2016", "2017", "2018", "2019", "2020", "2021", "2022")) + ". "
      f"The lag has fallen across onset eras (median {ERA['before_2000']:.1f} years for misstated periods beginning before 2000, {ERA['2000_2003']:.1f} for 2000--2003, {ERA['2004_2011']:.1f} for 2004--2011, {ERA['2012_2019']:.1f} for 2012--2019); with the corrected distribution of onsets from 2004 on, the era of the cohorts, the observability is {O04C['2019']:.3f} for 2019 and {O04C['2020']:.3f}, {O04C['2021']:.3f}, {O04C['2022']:.3f} for 2020--2022, and it does not differ between exposed and clean destinations (Appendix Table~\\ref{{tab:cotiming_count2}}, Panel~B).")
w("tab_partitions.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Where the onset gap lives, whether connected firms' onsets are timed together, and how much of the post-formation window is observable.}}
\label{{tab:partitions}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{4.6cm}}r>{{\centering\arraybackslash}}p{{3.3cm}}>{{\centering\arraybackslash}}p{{3.3cm}}>{{\centering\arraybackslash}}p{{3.6cm}}>{{\centering\arraybackslash}}p{{3.6cm}}>{{\centering\arraybackslash}}p{{4.2cm}}@{{}}}}\toprule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel A. Exposed--clean gap in destination onsets by what the two firms share (formation-year effects)}}}} \\
Pairs that \ldots & $N$ & Pre-formation, any exposure & Pre-formation, recent exposure & Post-formation, any exposure & Pre-formation filings, any exposure & \\\midrule
{chr(10).join(pA)}
\midrule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel B. Co-timing of onsets within connected pairs (both firms with an onset within $\pm$3 years of the appointment)}}}} \\
 & $N$ & Within 12 months: connected & \ldots matched unconnected & Excess within 12 months (SE); within 6 & Destination after / origin after / same day, percent (benchmark) & Paired excess over the benchmark (SE): destination after; after $-$ before; same day \\\midrule
{chr(10).join(pB)}
\midrule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel B$'$. The same pairs against other benchmarks: paired excess (SE) over pseudo-origins matched on the destination's current auditor; on that auditor and the origin's industry; on the origin's industry and prior-filing status}}}} \\
 & Pairs with both benchmarks (auditor; auditor and industry; industry and prior filing) & Industry-matched excess on the auditor-matched support & Auditor-matched: within 12 months; within 6; attenuation (SE) & Auditor- and industry-matched: industry-matched $\to$ this benchmark, within 12 months & Industry- and prior-filing-matched: industry-matched $\to$ this benchmark, within 12 months; within 6 & Destination-after excess: industry-matched $\to$ prior-filing-matched; difference (SE) \\\midrule
{chr(10).join(pB2)}
\midrule
\multicolumn{{7}}{{@{{}}p{{21cm}}}}{{\emph{{Panel C. Revelation lag and observability.}} {pC}}} \\
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Panel A: percentage points, two-way clustered SE; the same-minus-different rows are the coefficient on exposure $\times$ shared-circle in one regression of the outcome on exposure, the shared-circle indicator, their interaction and formation-year effects over the pairs with both codes known, with two-way clustered SE; industry and state from the SEC's current registrant records (the historical same-industry indicator built from Compustat SIC codes agrees with the current one for 93 percent of pairs; Appendix Table~\ref{{tab:prepost_robust2}}), auditor from the current Audit Analytics auditor record (not the auditor at the appointment date). Panel B: the destination's and origin's closest onsets; $N$ counts the connected pairs that have an industry-matched benchmark ({C['all']['excess_vs_matched_sync12']['n']:,} of the {C['all']['n_pairs']:,} pairs with both onsets; the others have fewer than five eligible firms in the origin's industry); the connected pairs' own synchronisation shares (third column) and the sign split are over all pairs with both onsets, while the benchmark shares and every paired excess are over the $N$ pairs with a benchmark; ``matched unconnected'' replaces the origin by 20 draws of a firm never sharing a director with the destination, with an onset in the same calendar window and the origin's 2-digit SIC; excess is the paired difference (connected pair minus the mean of its benchmark pairs), SE clustered by destination; the sign of the onset difference is split into destination after origin, origin after destination and same day (identical onset dates, usually a fiscal-year start), for connected pairs and, in parentheses, the benchmark; the last column gives the paired excess over the benchmark of the destination-after share, of (after $-$ before) and of the same-day share. Panel B$'$: the pseudo-origins are drawn, with the same rules, from firms with the destination's current auditor; from firms with that auditor and the origin's 2-digit SIC; and from firms with the origin's 2-digit SIC that, like the origin, had or had not filed a restatement before the appointment; pairs whose pool holds fewer than five eligible firms have no benchmark of that kind, and every comparison in this panel is made over the pairs that have both the benchmark named and the industry-matched one (the first column gives the three supports), and the industry-matched excess on exactly those pairs is printed beside each alternative (second column for the auditor-matched support; before the arrow for the other two); ``attenuation'' is the paired difference between the two benchmarks' synchronisation shares (the alternative benchmark's share minus the industry-matched benchmark's, the amount by which the connected pairs' excess falls when the benchmark changes), and the last column gives the destination-after excess over the industry-matched and over the prior-filing-matched benchmark on the same pairs, with the paired difference between the two benchmark shares. Panel B$'$, the fiscal-year-end benchmarks of Appendix Table~\ref{{tab:cotiming_fye}} and the onset-count benchmarks of Appendix Table~\ref{{tab:cotiming_count}} were added after the design was fixed, in the first, second and fifth rounds of internal review before submission; each was run against an expected range written down beforehand (\ref{{app:prereg}}). Standard errors that also cluster on the origin-side firm (the origin, or the pseudo-origin firm, which is reused across destinations) lie within {TWR[0]:.3f} to {TWR[1]:.3f} of the destination-clustered ones for the excesses over the industry-, auditor-, onset-count- and auditor-and-count-matched benchmarks ({len(_twr)} cells; the auditor-and-industry and prior-filing-matched excesses were not recomputed; Appendix Table~\ref{{tab:cotiming_count2}}, Panel~A), and redrawing the industry-matched benchmark with 100 pseudo-origins per pair leaves the all-pairs excess at ${100*_h100['excess_sync12']['mean']:+.1f}$ ({100*_h100['excess_sync12']['se']:.2f}). Panel C: from the restatement feed's misstated-period begin and filing dates; the observability share assumes onsets spread evenly over the window and draws the filing lag from the empirical distribution or, in parentheses, from the distribution corrected for right truncation (lags are observed only when the filing precedes the data horizon) with the reverse-time product-limit estimator of \citet{{lagakos1988}} on a monthly grid.
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Appendix table: co-timing against fiscal-year-end benchmarks (B, B'; 2026-12-05 22:4x, moved out of Table 9 for width)
w("tab_cotiming_fye.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Co-timing of connected firms' onsets against benchmarks matched on the fiscal-year end: the pseudo-origin shares the destination's fiscal-year end if and only if the origin does.}}
\label{{tab:cotiming_fye}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{4.2cm}}p{{2.6cm}}p{{4.4cm}}p{{2.6cm}}p{{4.4cm}}p{{2.6cm}}p{{4.6cm}}@{{}}}}\toprule
 & Pairs with both benchmarks (share of pairs whose two firms share a fiscal-year end) & Fiscal-year-end status and origin's industry: within 12 months, industry-matched $\to$ status-matched; attenuation (SE) & \ldots same day & Fiscal-year-end status and destination's auditor: within 12 months; attenuation (SE) & \ldots same day & Every pseudo-origin given the destination's fiscal-year end (over-matched bound): within 12 months, industry / auditor pool; same day \\\midrule
{chr(10).join(pB3)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points; the connected pairs of Table~\ref{{tab:partitions}}, Panel~B (both firms with an onset within $\pm$3 years of the appointment), against pseudo-origins drawn with that panel's rules (20 draws, never connected to the destination, an onset in the same window) from the pools named in the column heads; paired excesses (connected pair minus the mean of its benchmark pairs) with SE clustered by destination, over the pairs that have both the benchmark named and the industry-matched one, so that the industry-matched excess printed first in each cell is on exactly the same pairs; ``attenuation'' is the paired difference between the two benchmarks' synchronisation shares. Fiscal-year ends are the modal month and day of the fiscal-year-end dates recorded on the registrant's SOX~404 opinions, so a pair with a registrant that has no opinion has no benchmark of this kind. In the status-matched benchmarks the pseudo-origin, drawn from the origin's 2-digit SIC or from the destination's current auditor's clients, shares the destination's fiscal-year end exactly when the origin does, so the benchmark is as calendar-aligned as the connected pair it is compared with; because same-day onsets are mostly fiscal-year starts, this is the benchmark that tests whether the same-day and within-12-months excesses of Table~\ref{{tab:partitions}} are calendar coincidences. The last column reports the version we pre-registered, in which every pseudo-origin was given the destination's fiscal-year end whether or not the origin shares it; that benchmark is more calendar-aligned than the pairs themselves (on the common-support pairs its same-day share exceeds the industry benchmark's by {100*(_fsa['excess_same_day_sic_matched_same_pairs']['mean'] - _fsa['excess_same_day']['mean']):.1f} points for all pairs) and its negative same-day excesses are the over-correction, so it is printed as a bound. The auditor is the one in the current feed. These benchmarks were added after the design was fixed, in the second round of internal review before submission; the fully matched version was the one specified before the run, and the status-matched version replaced it after that run (\ref{{app:prereg}}).
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Table: verdicts over the alternative accounts
A = L["A_latent_exposure"]; AC = K1["audit_committee_split"]
RVg = json.load(open(R / f"N_reviewer{PRIMARY}.json"))["N61_decomposition_pre_onset_gap"]["exposed__oldrecord_circles_feedage"]["gelbach"]   # 2026-12-05
_sa = C["same_auditor"]; _removed = _sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]["mean"] / _sa["bench_auditor_matched"]["excess_vs_sic_matched_same_pairs"]["mean"]
assert 0.28 <= _removed <= 0.42, f"verdict row says 'a third lower' but the auditor-matched benchmark removes {_removed:.3f} of the same-auditor excess"   # 2026-12-05, claim C20
assert C["all"]["excess_dst_after_origin"]["mean"] > 0 > C["all"]["bench_sic_and_prior_filing_matched"]["excess_dst_after_origin"]["mean"], "verdict row says the destination-after lean reverses"   # claim C4
_b9 = C["all"]["bench_sic_and_onset_count_matched"]; _b9a = C["same_auditor"]["bench_sic_and_onset_count_matched"]; _b11a = C["same_auditor"]["bench_auditor_and_onset_count_matched"]; _oca = C["same_auditor"]["onset_counts"]   # 2026-12-06 (module N8)
assert _b9["excess_dst_after_origin"]["mean"] > 2.576 * _b9["excess_dst_after_origin"]["se"], "verdict row: the destination-after lean survives onset-count matching (claim C69)"
assert _b11a["excess_sync12"]["mean"] < 1.645 * _b11a["excess_sync12"]["se"] and _b11a["excess_same_day"]["mean"] > 2.576 * _b11a["excess_same_day"]["se"] and _b9a["excess_same_day"]["mean"] > 2.576 * _b9a["excess_same_day"]["se"], "verdict row: same-auditor within-12-months excess not distinguishable from zero against the auditor's clients with the origin's onset count, same-day excess remains (claim C68)"
def val(path, *ks):
    o = path
    for k in ks: o = o[k]
    return o
# 2026-12-06 (round 5 borrowed MF3): the anticipation row reports the undisclosed-misstatement trace for all three exposure definitions (claim C65 in check_claims_n6.py)
_uS = N1["exposed_served_on_public_state_plus_undisclosed"]; _dA = N2["dst_undisclosed_at_appt_on_experienced_any"]; _dR = N2["dst_undisclosed_at_appt_on_experienced_recent"]
assert abs(specA["exposed"]["t"]["dst_undisclosed_at_appt"]) > 1.96 and abs(_uS["t"]["dst_undisclosed_at_appt"]) > 2.576 and abs(specA["exposed5y"]["t"]["dst_undisclosed_at_appt"]) < 1 and abs(N2["dst_undisclosed_at_appt_on_experienced_served"]["t"]["experienced_served"]) > 2.576 and abs(_dR["t"]["experienced_recent"]) < 1 and 1.645 < abs(_dA["t"]["experienced_any"]) < 1.96, "anticipation verdict: trace for any exposure and present-during-misstatement directors, absent for recent exposure"
# 2026-12-06 (round 5 borrowed MF10): the shared-circles block of the decomposition is a composition adjustment (exposed pairs are less often same-industry, and same-industry destinations begin fewer misstated periods)
_gam_sic = RVg["by_covariate"]["same_sic2"]["gamma_on_exposure"]; _beta_sic = RVg["by_covariate"]["same_sic2"]["beta_full_pp"]
assert _gam_sic < 0 and _beta_sic < 0 and RVg["by_block_pp"]["shared_circles"] > 0, "homophily verdict: the circles contribution is positive because both the exposure gap in same-industry status and the same-industry coefficient are negative"
_MI5 = json.load(open(R / f"M_icfr{PRIMARY}.json"))["M1_pairs_covered"]["exposed5y"]["adverse"]   # 2026-12-22 (IREF review): learning row reports the internal-control narrowing
assert _MI5['did']['diff_in_gaps_pp'] < 0 and _MI5['did_cohortFE']['diff_in_gaps_pp'] < 0, "learning row: internal control narrows for recent exposure"
rows_v = [
 ("Transmission through the director", "Exposed--clean onset gap widens after formation; destination onsets follow origin onsets",
  f"Change bounded above at ${min(r[1]['diff_in_gaps_pp']+z95*r[1]['se_pp'] for r in rows[:9]):+.2f}$ to ${max(r[1]['diff_in_gaps_pp']+z95*r[1]['se_pp'] for r in rows[:9]):+.2f}$ (full sample) and ${min(r[1]['diff_in_gaps_pp']+z95*r[1]['se_pp'] for r in rows[9:]):+.2f}$ to ${max(r[1]['diff_in_gaps_pp']+z95*r[1]['se_pp'] for r in rows[9:]):+.2f}$ (cohorts formed by 2019); destination after origin {100*C['all']['share_dst_after_origin']['mean']:.1f} vs origin after destination {100*C['all']['share_origin_after_dst']['mean']:.1f} percent, excess (after $-$ before) over the benchmark ${100*C['all']['asymmetry_after_minus_before']['excess']['mean']:+.1f}$ ({100*C['all']['asymmetry_after_minus_before']['excess']['se']:.1f})",
  f"Bounded under parallel drift (Section~\\ref{{sec:sensitivity}}): widening of the size a life-of-tie comparison of the appointment-direction pairs reports ({S_ANY:.1f}, {S_REC:.1f}) excluded in the full sample, whose latest cohorts are incompletely observed; a widening the size of the pre-gap not excluded in mature cohorts; the destination-after lean reverses to ${100*C['all']['bench_sic_and_prior_filing_matched']['excess_dst_after_origin']['mean']:+.1f}$ ({100*C['all']['bench_sic_and_prior_filing_matched']['excess_dst_after_origin']['se']:.1f}) once the benchmark firm shares the origin's prior-filing status, and stays at ${100*_b9['excess_dst_after_origin']['mean']:+.1f}$ ({100*_b9['excess_dst_after_origin']['se']:.1f}) once it has the origin's number of onsets, so the ordering statistic reflects the exposure condition's timing rather than onset multiplicity and does not discriminate transmission from that condition; on a relative scale (the clean rate falls between the windows) the adjusted change in the log relative risk is ${_rel_any['change']:+.2f}$ ({_rel_any['se']:.2f}), a relative widening of more than {100*_rel_any['relative_widening_not_excluded']:.1f} percent excluded (Appendix Table~\\ref{{tab:relative}})"),
 ("Learning from failure (vigilance)", "Gap narrows after formation; faster discovery of the destination's undisclosed error", f"Changes of ${EW['did_onset_cohortFE_present']['diff_in_gaps_pp']:+.2f}$ ({EW['did_onset_cohortFE_present']['se_pp']:.2f}) for directors present during the misstatement; no faster discovery of the destination's undisclosed error (Section~\\ref{{sec:residual}}; Appendix Table~\\ref{{tab:falsification}}); ineffective internal control narrows for recent exposure, ${_MI5['did']['diff_in_gaps_pp']:+.2f}$ ({_MI5['did']['se_pp']:.2f}), ${_MI5['did_cohortFE']['diff_in_gaps_pp']:+.2f}$ ({_MI5['did_cohortFE']['se_pp']:.2f}) cohort-adjusted (Appendix Table~\\ref{{tab:icfr}})", f"Bounded: a narrowing larger than {abs(max(r[1]['diff_in_gaps_pp']-z95*r[1]['se_pp'] for r in rows[:9])):.2f} to {abs(min(r[1]['diff_in_gaps_pp']-z95*r[1]['se_pp'] for r in rows[:9])):.2f} points is excluded in the full sample (one-sided 95 percent lower limits ${min(r[1]['diff_in_gaps_pp']-z95*r[1]['se_pp'] for r in rows[:9]):+.2f}$ to ${max(r[1]['diff_in_gaps_pp']-z95*r[1]['se_pp'] for r in rows[:9]):+.2f}$, Table~\\ref{{tab:exclusion}})"),
 ("Homophily: boards alike in reporting history", "Gap present before formation; appointing boards with filed records recruit from restating boards; experienced directors land on such boards",
  f"Pre-gap {EW['did_onset_cohortFE']['pre_gap_pp']:.2f} ({EW['did_onset_cohortFE']['se_pre_pp']:.2f}); appointing board filed at any earlier date ${specA['exposed5y']['coef_pp']['dst_filed_ever_before']:+.2f}$ ({specA['exposed5y']['se_pp']['dst_filed_ever_before']:.2f}); experienced appointee $\\to$ board filed within 36 months ${N2['dst_filed_36m_on_experienced_any']['coef_pp']['experienced_any']:+.2f}$ ({N2['dst_filed_36m_on_experienced_any']['se_pp']['experienced_any']:.2f}), ${N2['dst_filed_36m_on_experienced_any_plus_size']['coef_pp']['experienced_any']:+.2f}$ with size",
  f"Supported: matching on the filed record at the appointment; filings older than three years account for ${RVg['by_block_pp']['record_older_than_3y']:+.2f}$ of the {RVg['baseline_pp']:.2f}-point pre-gap and shared circles for ${RVg['by_block_pp']['shared_circles']:+.2f}$, the latter a composition adjustment rather than recruitment within circles (exposed pairs are {100*abs(_gam_sic):.1f} points less often in the same industry, and same-industry destinations begin fewer misstated periods, ${_beta_sic:+.1f}$); the destination's feed age ${RVg['by_block_pp']['destination_feed_age']:+.2f}$, a residual of {RVg['full_pp']:.2f} (Table~\\ref{{tab:decomposition}})"),
 ("Post-restatement board refresh", "Boards that have just restated recruit from restating boards", f"Filed in previous 12 months ${N1['exposed5y_univariate_filed_12m']['coef_pp']['dst_filed_12m']:+.2f}$ ({N1['exposed5y_univariate_filed_12m']['se_pp']['dst_filed_12m']:.2f}) alone; ${specA['exposed5y']['coef_pp']['dst_filed_12m']:+.2f}$ ({specA['exposed5y']['se_pp']['dst_filed_12m']:.2f}) given the older record", "Weakly supported; recency adds little to the record"),
 ("Anticipation / private information", "Boards misstating without having disclosed it recruit experienced directors; carrier directors go to such boards",
  f"Appointment equation: ${specA['exposed']['coef_pp']['dst_undisclosed_at_appt']:+.2f}$ ({specA['exposed']['se_pp']['dst_undisclosed_at_appt']:.2f}) for any exposure, ${specA['exposed5y']['coef_pp']['dst_undisclosed_at_appt']:+.2f}$ ({specA['exposed5y']['se_pp']['dst_undisclosed_at_appt']:.2f}) for recent, ${_uS['coef_pp']['dst_undisclosed_at_appt']:+.2f}$ ({_uS['se_pp']['dst_undisclosed_at_appt']:.2f}) for a director present during the origin's misstatement; director level $\\to$ undisclosed destination: ${_dA['coef_pp']['experienced_any']:+.2f}$ ({_dA['se_pp']['experienced_any']:.2f}) any experience, ${_dR['coef_pp']['experienced_recent']:+.2f}$ ({_dR['se_pp']['experienced_recent']:.2f}) recent, ${N2['dst_undisclosed_at_appt_on_experienced_served']['coef_pp']['experienced_served']:+.2f}$ ({N2['dst_undisclosed_at_appt_on_experienced_served']['se_pp']['experienced_served']:.2f}) present during the misstatement; unrevealed-source class: {A['n_by_class']['latent']:,} pairs, a quarter of destinations misstating undisclosed",
  "A small trace for any exposure and for directors present during the misstatement, absent for recent exposure; it does not distinguish private knowledge from sorting on an unobserved trait"),
 ("Common shock: shared industry", "Gap confined to same-industry pairs AND their onsets timed together", f"Pre-gap same industry {N3['same_sic2']['pre_onset_gap_any']['gap_pp']:+.2f} ({N3['same_sic2']['pre_onset_gap_any']['se_pp']:.2f}) vs different {N3['different_sic2']['pre_onset_gap_any']['gap_pp']:+.2f} ({N3['different_sic2']['pre_onset_gap_any']['se_pp']:.2f}); co-timing excess same industry ${100*C['same_sic2']['excess_vs_matched_sync12']['mean']:+.1f}$ ({100*C['same_sic2']['excess_vs_matched_sync12']['se']:.1f}) vs different ${100*C['different_sic2']['excess_vs_matched_sync12']['mean']:+.1f}$",
  f"Consistent with a level difference within industries, with a shared shock neither shown nor excluded: the co-timing excess there is ${100*C['same_sic2']['excess_vs_matched_sync12']['mean']:+.1f}$ ({100*C['same_sic2']['excess_vs_matched_sync12']['se']:.1f}), upper limit ${100*(C['same_sic2']['excess_vs_matched_sync12']['mean'] + 1.645*C['same_sic2']['excess_vs_matched_sync12']['se']):.1f}$, which neither shows synchronisation nor excludes one as large as the all-pairs excess (the same-vs-different contrast has a $t$ of about {abs(CT['sic2__pre_onset_gap_any']['t']):.1f} for any exposure and {abs(CT['sic2__pre_onset_gap_recent']['t']):.1f} for recent)"),
 ("Common shock: shared auditor", "Gap confined to same-auditor pairs AND their onsets timed together", f"Pre-gap same auditor {N3['same_auditor']['pre_onset_gap_any']['gap_pp']:+.2f} ({N3['same_auditor']['pre_onset_gap_any']['se_pp']:.2f}) vs different {N3['different_auditor']['pre_onset_gap_any']['gap_pp']:+.2f} ({N3['different_auditor']['pre_onset_gap_any']['se_pp']:.2f}); co-timing excess ${100*C['same_auditor']['excess_vs_matched_sync12']['mean']:+.1f}$ ({100*C['same_auditor']['excess_vs_matched_sync12']['se']:.1f}), within six months ${100*C['same_auditor']['excess_vs_matched_sync6']['mean']:+.1f}$",
  f"Supported in part for shared auditors: against a benchmark of the destination's own auditor's clients the same-auditor excess is ${100*C['same_auditor']['bench_auditor_matched']['excess_sync12']['mean']:+.1f}$ ({100*C['same_auditor']['bench_auditor_matched']['excess_sync12']['se']:.1f}) on the same pairs, a third lower (attenuation ${100*C['same_auditor']['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']['mean']:+.1f}$, SE {100*C['same_auditor']['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']['se']:.1f}), so part of the co-timing is shared with the auditor's other clients and part remains (current auditor; see notes); with the fiscal-year end matched as the pair shares it, ${100*_a8s['excess_sync12']['mean']:+.1f}$ ({100*_a8s['excess_sync12']['se']:.1f}) within twelve months and ${100*_a8s['excess_same_day']['mean']:+.1f}$ ({100*_a8s['excess_same_day']['se']:.1f}) on the same day remain (Appendix Table~\\ref{{tab:cotiming_fye}}), so the calendar does not account for the same-day coincidence; same-auditor origins have more onsets in the window than the pseudo-origins ({_oca['origin_mean']:.1f} against {_oca['industry_matched_pseudo_origin_mean']:.1f}), and matching the number lowers the within-twelve-months excess to ${100*_b9a['excess_sync12']['mean']:+.1f}$ ({100*_b9a['excess_sync12']['se']:.1f}) against industry-matched and ${100*_b11a['excess_sync12']['mean']:+.1f}$ ({100*_b11a['excess_sync12']['se']:.1f}; upper limit {100*(_b11a['excess_sync12']['mean'] + 1.645*_b11a['excess_sync12']['se']):.1f}) against the auditor's clients, while the same-day excess stays at ${100*_b9a['excess_same_day']['mean']:+.1f}$ ({100*_b9a['excess_same_day']['se']:.1f}) and ${100*_b11a['excess_same_day']['mean']:+.1f}$ ({100*_b11a['excess_same_day']['se']:.1f}) (Appendix Table~\\ref{{tab:cotiming_count}}), so the within-twelve-months part is for the most part onset multiplicity and the same-day coincidence is not; a residual co-timing excess of ${100*C['share_none_of_sic2_state_auditor']['excess_vs_matched_sync12']['mean']:+.1f}$ ({100*C['share_none_of_sic2_state_auditor']['excess_vs_matched_sync12']['se']:.1f}) remains in pairs sharing none of industry, state and auditor, whose carrier the data do not identify"),
 ("Latent governance", "Observable governance proxies carry the gap; within-firm association survives firm effects", f"Adverse internal-control opinion ${specA['exposed5y']['coef_pp']['dst_icfr_adverse']:+.2f}$ ({specA['exposed5y']['se_pp']['dst_icfr_adverse']:.2f}) without size held fixed, ${specS['exposed5y']['coef_pp']['dst_icfr_adverse']:+.2f}$ ({specS['exposed5y']['se_pp']['dst_icfr_adverse']:.2f}) with size; log assets ${specS['exposed5y']['coef_pp']['dst_size']:+.2f}$ ({specS['exposed5y']['se_pp']['dst_size']:.2f}); within-firm panel coefficient reaches two-step neighbours (Table~\\ref{{tab:residual}})",
  "The opinion is a size proxy; what remains is community-level correlation, not a measured governance trait"),
]
pv = [f"{a} & {b} & {c} & {d} \\\\[2pt]" for a, b, c, d in rows_v]
w("tab_verdict.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\scriptsize\renewcommand{{\arraystretch}}{{1.05}}
\caption{{Verdicts over the accounts of restatement clustering in the interlock network.}}
\label{{tab:verdict}}
\begin{{tabular}}{{@{{}}p{{2.5cm}}p{{3.8cm}}p{{7.4cm}}p{{7.2cm}}@{{}}}}\toprule
Account & Distinguishing prediction (pure form; overlaps as in Table~\ref{{tab:predictions}}) & Estimate (percentage points; SE) & Verdict \\\midrule
{chr(10).join(pv)}
\bottomrule\end{{tabular}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\scriptsize \emph{{Notes.}} The estimates appear in Tables~\ref{{tab:exclusion}}, \ref{{tab:sorting}}, \ref{{tab:refresh}}, \ref{{tab:partitions}} and \ref{{tab:decomposition}}, in Appendix Tables~\ref{{tab:cotiming_fye}} and \ref{{tab:falsification}}, or in the residual-association and latent-exposure sections; the learning row's lower limits are the \emph{{lower bound}} column of Table~\ref{{tab:exclusion}}. The predictions are the pure forms of Section~\ref{{sec:theory}}; where accounts share a prediction (recruitment of restatement experience is predicted by sorting and by learning from failure alike), the row's verdict rests on the prediction that differs. ``Excluded'' and ``bounded'' refer to one-sided 95 percent upper limits (lower limits in the learning row). The auditor partition uses the auditor in the current feed, not the auditor at the appointment date, and the industry partition the current EDGAR SIC code.
\end{{minipage}}\end{{sidewaystable}}
""")
print("done")

# ------------------------------------------------------------------------------------------------ Appendix table: onset-count benchmarks, two-way SEs, 100 draws, lags by group (module N8, 2026-12-06)
_g6 = [("All connected pairs", "all"), ("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "share_none_of_sic2_state_auditor"), ("\\emph{Origin with one onset in the window}", "single_onset_origins"), ("\\emph{Origin with two or more onsets}", "two_or_more_onset_origins")]
def ncb(b):
    b9, b11, oc_ = b["bench_sic_and_onset_count_matched"], b.get("bench_auditor_and_onset_count_matched"), b["onset_counts"]
    def e(d, key): v = d[key]; return f"${100*v['mean']:+.1f}$ ({100*v['se']:.1f})"
    aud = f"{e(b11, 'excess_vs_sic_matched_same_pairs')} $\\to$ {e(b11, 'excess_sync12')}; same day {e(b11, 'excess_same_day_sic_matched_same_pairs')} $\\to$ {e(b11, 'excess_same_day')} ({b11['n_pairs_with_benchmark']:,} pairs)" if b11 and b11.get("excess_sync12") else "---"
    return (f"{b9['n_pairs_with_benchmark']:,} & {oc_['origin_mean']:.2f} vs {oc_['industry_matched_pseudo_origin_mean']:.2f}; {100*oc_['origin_share_1_2_3plus'][0]:.0f} / {100*oc_['origin_share_1_2_3plus'][1]:.0f} / {100*oc_['origin_share_1_2_3plus'][2]:.0f} & {e(b9, 'excess_vs_sic_matched_same_pairs')} $\\to$ {e(b9, 'excess_sync12')}; attenuation {e(b9, 'attenuation_sic_matched_minus_this_sync12')} "
            f"& {e(b9, 'excess_same_day_sic_matched_same_pairs')} $\\to$ {e(b9, 'excess_same_day')} & {e(b9, 'excess_dst_after_origin_sic_matched_same_pairs')} $\\to$ {e(b9, 'excess_dst_after_origin')}; difference {e(b9, 'reversal_difference_dst_after')} & {aud}")
pN1 = [f"{lab} & {ncb(C[k])} \\\\" for lab, k in _g6]
_tw = C["two_way_se_of_excesses"]
def twrow(lab, g, b, s):
    r_ = _tw[g][b][s]; return f"{lab} & {r_['n_pairs']:,} & ${100*r_['excess']:+.2f}$ & {100*r_['se_destination']:.2f} & {100*r_['se_origin_side']:.2f} & {100*r_['se_two_way']:.2f} & {r_['ratio_two_way_to_destination']:.2f} \\\\"
pN2 = [twrow("All pairs, within 12 months, industry-matched", "all", "industry_matched", "sync12"), twrow("\\quad same day", "all", "industry_matched", "same_day"), twrow("\\quad destination after origin", "all", "industry_matched", "dst_after_origin"),
       twrow("All pairs, within 12 months, onset-count-matched", "all", "onset_count_matched", "sync12"), twrow("\\quad destination after origin", "all", "onset_count_matched", "dst_after_origin"),
       twrow("Same auditor, within 12 months, industry-matched", "same_auditor", "industry_matched", "sync12"), twrow("\\quad same day", "same_auditor", "industry_matched", "same_day"),
       twrow("Same auditor, within 12 months, auditor-matched", "same_auditor", "auditor_matched", "sync12"), twrow("Same auditor, within 12 months, auditor- and count-matched", "same_auditor", "auditor_and_onset_count_matched", "sync12"), twrow("\\quad same day", "same_auditor", "auditor_and_onset_count_matched", "same_day"),
       twrow("Same industry, within 12 months, industry-matched", "same_sic2", "industry_matched", "sync12"), twrow("Share none of industry, state, auditor, within 12 months, industry-matched", "share_none_of_sic2_state_auditor", "industry_matched", "sync12")]
def h100row(lab, g):
    h = C[g]["bench_sic_matched_100_draws"]
    return f"{lab} & {h['n_pairs_with_benchmark']:,} & ${100*h['excess_vs_sic_matched_same_pairs']['mean']:+.2f}$ ({100*h['excess_vs_sic_matched_same_pairs']['se']:.2f}) & ${100*h['excess_sync12']['mean']:+.2f}$ ({100*h['excess_sync12']['se']:.2f}) & ${100*h['excess_same_day_sic_matched_same_pairs']['mean']:+.2f}$ ({100*h['excess_same_day_sic_matched_same_pairs']['se']:.2f}) & ${100*h['excess_same_day']['mean']:+.2f}$ ({100*h['excess_same_day']['se']:.2f}) & \\\\"
pN3 = [h100row("All connected pairs", "all"), h100row("Share the current auditor", "same_auditor")]
_G8 = OB0["by_group_N8"]["groups"]; _RW8 = OB0["by_group_N8"]["reweighted_mature_cohorts_formed_by_2019"]
def lagrow(lab, g):
    x = _G8[g]; o = x["observability_by_cohort_corrected"]
    return f"{lab} & {x['n_onsets']:,} ({x['n_pairs']:,}) & {x['empirical']['median']:.2f} & {x['truncation_corrected']['median']:.2f} & {x['truncation_corrected']['share_filed_within']['3y']:.3f} / {x['truncation_corrected']['share_filed_within']['5y']:.3f} & {o['2019']:.3f} / {o['2020']:.3f} / {o['2022']:.3f} & \\\\"
pN4 = [lagrow("All post-window onsets of the pairs", "pooled_post_window_onsets"), lagrow("Exposed destinations (any exposure)", "any__exposed"), lagrow("Clean destinations (any exposure)", "any__clean"), lagrow("Exposed destinations (recent exposure)", "recent__exposed"), lagrow("Clean destinations (recent exposure)", "recent__clean"),
       lagrow("Destination log assets, bottom tercile", "size_tercile_1"), lagrow("\\quad middle tercile", "size_tercile_2"), lagrow("\\quad top tercile", "size_tercile_3")]
_o04 = OB0["onsets_from_2004_on"]
assert abs(_RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02 and abs(_RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02, "Panel D note: reweighting moves the mature upper limits by less than 0.02 points (claim C73)"
w("tab_cotiming_count.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Co-timing against benchmarks matched on the origin's number of onsets in the window, and the industry-matched benchmark redrawn with 100 pseudo-origins.}}
\label{{tab:cotiming_count}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{4.4cm}}>{{\raggedright\arraybackslash}}p{{1.6cm}}>{{\centering\arraybackslash}}p{{2.9cm}}>{{\centering\arraybackslash}}p{{3.9cm}}>{{\centering\arraybackslash}}p{{3.0cm}}>{{\centering\arraybackslash}}p{{3.6cm}}>{{\centering\arraybackslash}}p{{4.6cm}}@{{}}}}\toprule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel A. Pseudo-origins from the origin's industry with the origin's number of onsets in the window (classes 1, 2, 3 or more); paired excess (SE), industry-matched $\to$ count-matched on the same pairs}}}} \\
 & Pairs & Origin's onsets in the window, mean, origins vs industry-matched pseudo-origins; share with 1 / 2 / 3+, percent & Within 12 months; attenuation & Same day & Destination after origin; benchmark difference & The auditor's clients with the origin's number of onsets: within 12 months; same day \\\midrule
{chr(10).join(pN1)}
\midrule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel B. Industry-matched benchmark with 20 draws (as reported) and with 100 draws per pair, separate random stream}}}} \\
 & Pairs & Within 12 months, 20 draws & \ldots 100 draws & Same day, 20 draws & \ldots 100 draws & \\\midrule
{chr(10).join(pN3)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points unless stated; the connected pairs of Table~\ref{{tab:partitions}}, Panel~B. Panel A: pseudo-origins drawn with that panel's rules (20 draws, never connected to the destination, an onset in the same window, the origin's 2-digit SIC) and, in addition, the origin's number of onsets in the $\pm$3-year window (exactly one, exactly two, or three or more); the last column draws instead from the destination's current auditor's clients with that number of onsets; every comparison is over the pairs that have both the benchmark named and the industry-matched one, so the industry-matched excess printed before the arrow is on exactly those pairs; ``attenuation'' is the paired difference between the two benchmarks' synchronisation shares; the last two rows split the pairs by the origin's onset count, so the industry-matched excess there is computed against pseudo-origins whose counts are not matched (which is why it is negative for single-onset origins and large for the others). Panel B: a separate random stream, so the 20-draw column reproduces Table~\ref{{tab:partitions}} exactly. Standard errors clustered by destination throughout; Appendix Table~\ref{{tab:cotiming_count2}} gives the two-way ones.
\end{{minipage}}\end{{sidewaystable}}
""")
w("tab_cotiming_count2.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Standard errors of the co-timing excesses that also cluster on the origin-side firm, and the revelation lag of the destinations' post-window onsets by exposure group and size.}}
\label{{tab:cotiming_count2}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{6.2cm}}>{{\raggedright\arraybackslash}}p{{2.0cm}}>{{\centering\arraybackslash}}p{{2.4cm}}>{{\centering\arraybackslash}}p{{2.6cm}}>{{\centering\arraybackslash}}p{{3.2cm}}>{{\centering\arraybackslash}}p{{3.6cm}}>{{\centering\arraybackslash}}p{{2.8cm}}@{{}}}}\toprule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel A. Standard errors of the paired excesses (percentage points): clustered by destination (as reported), by origin-side firm, and two-way}}}} \\
 & Pairs & Excess & Destination SE & Origin-side SE & Two-way SE & Ratio two-way / destination \\\midrule
{chr(10).join(pN2)}
\midrule
\multicolumn{{7}}{{@{{}}l}}{{\emph{{Panel B. Revelation lag of the destinations' post-window onsets by exposure group and size, and observability of the three-year post window}}}} \\
 & Onsets (pairs) & Median lag, years & Corrected median & Corrected share within 3 / 5 years & Corrected observability, cohorts 2019 / 2020 / 2022 & \\\midrule
{chr(10).join(pN4)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Panel A: the paired excess written as a weighted sum over connected and pseudo observations; its variance clustered by destination (reproducing the standard errors of Table~\ref{{tab:partitions}}), by origin-side firm (the origin for the connected observation, the pseudo-origin firm for each pseudo observation, so a firm reused across destinations forms one cluster) and two-way by inclusion--exclusion; {len(_twr)} excesses were recomputed and their ratios run from {TWR[0]:.3f} to {TWR[1]:.3f}. Panel B: one row per pair $\times$ onset; the lag is the filing date minus the misstated period's beginning; ``corrected'' uses the reverse-time product-limit estimator of Table~\ref{{tab:partitions}}, Panel~C, on the group's own onsets; observability as in that panel. Re-estimating the mature-cohort comparison of Table~\ref{{tab:exclusion}} with each pair's window indicators divided by its group's corrected cohort observability moves the one-sided upper limits by ${_RW8['any']['shift_of_upper_limit_group_vs_unweighted_pp']:+.3f}$ (any exposure) and ${_RW8['recent']['shift_of_upper_limit_group_vs_unweighted_pp']:+.3f}$ points (recent). The all-onset lag distribution of Table~\ref{{tab:partitions}}, Panel~C, includes misstated periods beginning before 2004 ({100*_o04['share_of_feed_lag_observations_before_2004']:.0f} percent of the feed's lag observations), whose lags are much longer; with onsets from 2004 on the corrected median is {_o04['truncation_corrected']['median']:.2f} years and the observability of the 2019 cohort {_o04['observability_by_cohort_corrected']['2019']:.3f}.
\end{{minipage}}\end{{sidewaystable}}
""")


# ------------------------------------------------------------------------------------------------ Appendix table: the pre/post comparison on a relative scale (module N9, 2026-12-07; round-6 venue NE1)
REL = json.load(open(R / f"N_relative{PRIMARY}.json")); RC, RG = REL["cells"], REL["relative_gaps"]
assert all(k["pass"] for k in REL["known_answer_controls"]), "N9: the LPM control must reproduce the published pp changes"
def relrow(lab, key):
    c = RC[key]
    return (f"{lab} & ${c['lpm']['change_pp']:+.2f}$ ({c['lpm']['se_pp']:.2f}) & ${c['logit']['change']:+.3f}$ ({c['logit']['se']:.3f}) & ${c['logit']['upper_limit']:+.3f}$; {100*c['logit']['relative_widening_not_excluded']:.1f}\\% "
            f"& ${c['poisson_log_rr']['change']:+.3f}$ ({c['poisson_log_rr']['se']:.3f}) & ${c['poisson_log_rr']['upper_limit']:+.3f}$; {100*c['poisson_log_rr']['relative_widening_not_excluded']:.1f}\\% \\\\")
pR = [relrow("Any exposure, no fixed effects", "any__nofe"), relrow("Any exposure, formation-year $\\times$ post effects", "any__fe"), relrow("Recent exposure, no fixed effects", "recent__nofe"), relrow("Recent exposure, formation-year $\\times$ post effects", "recent__fe")]
def rgrow(lab, key):
    g = RG[key]
    return (f"{lab} & {100*g['clean_rate_pre']:.1f} $\\to$ {100*g['clean_rate_post']:.1f} & {100*g['exposed_rate_pre']:.1f} $\\to$ {100*g['exposed_rate_post']:.1f} & {g['gap_pp_pre']:.2f} $\\to$ {g['gap_pp_post']:.2f} & {100*g['relative_gap_pre']:.1f} $\\to$ {100*g['relative_gap_post']:.1f} & ${g['pp_change_implied_by_proportional_risk']:+.2f}$ & ${g['pp_change_observed_unadjusted']:+.2f}$ \\\\")
pG = [rgrow("Any exposure", "any"), rgrow("Recent exposure", "recent")]
_afe, _rfe = RC["any__fe"]["poisson_log_rr"], RC["recent__fe"]["poisson_log_rr"]
assert abs(_afe["z"]) < 1.96 and abs(_rfe["z"]) < 1.96 and RC["recent__nofe"]["poisson_log_rr"]["z"] > 2.576, "N9 reading rule: with formation-year x post effects the relative change is not distinguishable from zero; without them the recent-exposure relative widening is (claim C82)"
REL_WIDEN_ANY = 100 * _afe["relative_widening_not_excluded"]; REL_WIDEN_ANY_LOGIT = 100 * RC["any__fe"]["logit"]["relative_widening_not_excluded"]
def _h(t, w="2.25cm"): return rf"\multicolumn{{1}}{{>{{\centering\arraybackslash}}p{{{w}}}}}{{{t}}}"
w("tab_relative.tex", rf"""\begin{{table}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize
\caption{{The pre/post comparison on a relative scale: the change in the exposed--clean difference as a change in the log odds ratio and in the log relative risk, and the base-rate fall between the windows.}}
\label{{tab:relative}}
\adjustbox{{max width=\textwidth}}{{\begin{{tabular}}{{@{{}}p{{4.6cm}}ccccc@{{}}}}\toprule
\multicolumn{{6}}{{@{{}}p{{16cm}}@{{}}}}{{\emph{{Panel A. Coefficient on exposure $\times$ post in the stacked model (two-way clustered SE); one-sided 95 percent upper limit and the relative widening it leaves open}}}} \\
 & {_h(r"LPM, pp (SE)")} & {_h(r"Logit: change in log odds (SE)")} & {_h(r"Logit: upper limit; widening not excluded")} & {_h(r"Poisson: change in log relative risk (SE)")} & {_h(r"Poisson: upper limit; widening not excluded")} \\\midrule
{chr(10).join(pR)}
\bottomrule\end{{tabular}}}}
\par\vspace{{4pt}}
\adjustbox{{max width=\textwidth}}{{\begin{{tabular}}{{@{{}}p{{2.8cm}}cccccc@{{}}}}\toprule
\multicolumn{{7}}{{@{{}}p{{16cm}}@{{}}}}{{\emph{{Panel B. Window onset rates (percent) and the pp change that proportional risk would imply}}}} \\
 & {_h(r"Clean rate, pre $\to$ post", "2.1cm")} & {_h(r"Exposed rate, pre $\to$ post", "2.1cm")} & {_h(r"Gap, pp, pre $\to$ post", "2.1cm")} & {_h(r"Gap relative to the clean rate, percent, pre $\to$ post", "2.5cm")} & {_h(r"pp change implied by proportional risk", "2.1cm")} & {_h(r"pp change observed (unadjusted)", "2.1cm")} \\\midrule
{chr(10).join(pG)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} The stacked model of equation~\ref{{eq:stacked}} (pairs $\times$ windows) re-estimated as a logit, whose exposure $\times$ post coefficient is the change in the log odds ratio between windows, and as a Poisson model with robust standard errors, whose coefficient is the change in the log relative risk (the usual substitute for a log-binomial model). The LPM column's first, second and fourth rows reproduce Table~\ref{{tab:exclusion}}, rows 1 to 3; the recent-exposure row without fixed effects is not in that table. Standard errors two-way clustered by origin and destination, by inclusion--exclusion of one-way cluster-robust covariances. ``Widening not excluded'' is $\exp(\text{{upper limit}}) - 1$, the largest proportional increase in the exposed--clean ratio that the one-sided 95 percent limit leaves open. Panel B: the clean group's onset rate falls between the windows, so an unchanged difference in percentage points is a relative widening; the implied change is the pre-formation gap times the proportional fall of the clean rate (pre-gap $\times$ (clean post / clean pre $-$ 1)), the pp change that sorting on a persistent trait with proportional risk would produce. Added after the design was fixed, in the sixth round of internal review before submission, against expected ranges written beforehand (\ref{{app:prereg}}).
\end{{minipage}}\end{{table}}
""")
# ================================================================================================ 2026-12-05: round-1 reviewer requests (module N6)
RV = json.load(open(R / f"N_reviewer{PRIMARY}.json"))
N61 = RV["N61_decomposition_pre_onset_gap"]; N63 = RV["N63_appointment_equation_origin_controls"]; N64 = RV["N64_mature_cohorts"]

# ------------------------------------------------------------------------------------------------ Table: decomposition of the pre-formation gap; origin controls
def gpp(c, s): return f"${c:+.2f}$ ({s:.2f})"
def step_cells(dec):
    st = dec["steps_cumulative"]; return [gpp(s["coef_pp"], s["se_pp"]) for s in st]
def share_cells(dec, blocks):
    g = dec["gelbach"]; return [f"${g['by_block_pp'][b_]:+.2f}$ (${100*g['by_block_share_of_baseline'][b_]:.0f}\\%$)" if b_ in g["by_block_pp"] else "" for b_ in blocks]
rowsD = []
GB = INF0["F_gelbach_bootstrap"]   # 2026-12-05 22:3x (round-2 request F): cluster-bootstrap percentile intervals of the old-record decomposition
def boot_cells(dec, gkey, blocks):
    g = GB[gkey]; assert abs(g["point"]["share"] - dec["gelbach"]["share_explained"]) < 0.002, f"{gkey}: bootstrap point share {g['point']['share']} differs from the decomposition's {dec['gelbach']['share_explained']}"
    assert all(abs(g["point"][f"block_{b_}"] - dec["gelbach"]["by_block_pp"][b_]) < 0.002 for b_ in blocks if f"block_{b_}" in g["point"]), f"{gkey}: bootstrap block points differ from the decomposition"
    cells = [f"[{g['bootstrap'][f'block_{b_}']['p2.5']:+.2f}, {g['bootstrap'][f'block_{b_}']['p97.5']:+.2f}]" if f"block_{b_}" in g["bootstrap"] else "---" for b_ in blocks]
    return f"share [{g['bootstrap']['share']['p2.5']:.2f}, {g['bootstrap']['share']['p97.5']:.2f}]", cells
for x, xl in (("exposed", "Any exposure"), ("exposed5y", "Recent (5-year) exposure")):
    for rec, rl in (("record_at_appointment", "filed record at the appointment (filed in previous 12 months, months 13--36, any earlier date)"), ("record_older_than_3y", "filings made more than three years before the appointment")):
        d_full = N61[f"{x}__{rec.replace('record_at_appointment', 'record').replace('record_older_than_3y', 'oldrecord')}_circles_feedage"]
        d_lk = N61[f"{x}__{rec.replace('record_at_appointment', 'record').replace('record_older_than_3y', 'oldrecord')}_circles_feedage_size_linked"]
        s = step_cells(d_full); sl = step_cells(d_lk)
        rowsD.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{{xl}; record block = {rl}}}}} \\\\")
        rowsD.append(f"All pairs ($N$ = {d_full['n']:,}): coefficient as blocks are added & {s[0]} & {s[1]} & {s[2]} & {s[3]} & --- \\\\")
        rowsD.append(f"\\quad Gelbach contribution of each block, pp (share of baseline) & & {share_cells(d_full, [rec])[0]} & {share_cells(d_full, ['shared_circles'])[0]} & {share_cells(d_full, ['destination_feed_age'])[0]} & --- \\\\")
        if rec == "record_older_than_3y":
            sh_, bc_ = boot_cells(d_full, f"{'any' if x == 'exposed' else 'recent'}__all_pairs", ["record_older_than_3y", "shared_circles", "destination_feed_age"])
            rowsD.append(f"\\quad bootstrap 95 percent interval of each contribution; of the net share & {sh_} & {bc_[0]} & {bc_[1]} & {bc_[2]} & --- \\\\")
        rowsD.append(f"Pairs whose destination has Compustat assets ($N$ = {d_lk['n']:,}): coefficient as blocks are added & {sl[0]} & {sl[1]} & {sl[2]} & {sl[3]} & {sl[4]} \\\\")
        rowsD.append(f"\\quad Gelbach contribution of each block, pp (share of baseline) & & {share_cells(d_lk, [rec])[0]} & {share_cells(d_lk, ['shared_circles'])[0]} & {share_cells(d_lk, ['destination_feed_age'])[0]} & {share_cells(d_lk, ['destination_size'])[0]} \\\\")
        if rec == "record_older_than_3y":
            sh_, bc_ = boot_cells(d_lk, f"{'any' if x == 'exposed' else 'recent'}__compustat_linked", ["record_older_than_3y", "shared_circles", "destination_feed_age", "destination_size"])
            rowsD.append(f"\\quad bootstrap 95 percent interval of each contribution; of the net share & {sh_} & {bc_[0]} & {bc_[1]} & {bc_[2]} & {bc_[3]} \\\\")
_gaa = GB["any__all_pairs"]["bootstrap"]["share"]; _gal = GB["any__compustat_linked"]["bootstrap"]["share"]; _gra = GB["recent__all_pairs"]["bootstrap"]["share"]
assert _gaa["p2.5"] > 0 and _gra["p2.5"] > 0, "prose: the all-pairs share intervals exclude zero"   # claim C42
assert _gal["p2.5"] < 0 and _gal["p97.5"] > 1, "prose: the Compustat-linked share interval is uninformative (spans zero and one)"   # claim C43
assert GB["any__compustat_linked"]["bootstrap"]["baseline_pp"]["p2.5"] < 0, "prose: the linked-sample baseline gap's interval includes zero"
RW = N61["residual_within_partitions"]
assert "feed age added (residual)" in RW.get("specification", "") and "formation-year fixed effects" in RW.get("specification", ""), "Table 10 Panel B header must match the specification recorded in N_reviewer N61.residual_within_partitions"   # 2026-12-07 (round-6 technical MF9)
def rw(p, x, rec): d = RW[f"{p}__{x}__{rec}"]; return f"{gpp(d['raw_pp'], d['raw_se_pp'])} $\\to$ {gpp(d['residual_pp'], d['residual_se_pp'])}"
rowsR = [f"{lab} & {rw(p, 'exposed', 'record_older_than_3y')} & {rw(p, 'exposed5y', 'record_older_than_3y')} & {rw(p, 'exposed', 'record_at_appointment')} & {RW[f'{p}__exposed__record_at_appointment']['n']:,} \\\\"
         for lab, p in (("Share a 2-digit SIC industry (current)", "same_sic2"), ("Different industries", "different_sic2"), ("Share the current auditor", "same_auditor"), ("Different auditors", "different_auditor"), ("Share none of industry, state, auditor", "share_none"))]
def oc(k, x): r = N63[k]; return f"${r['coef_pp'][x]:+.2f}$ ({r['se_pp'][x]:.2f}){star(r['t'][x])}" if x in r["coef_pp"] else "---"
specs = [("Public state and undisclosed misstatement (Table~\\ref{tab:sorting}, Panel A)", "on_public_state_plus_undisclosed"), ("\\quad plus the origin's years in the feed", "plus_src_feed_age"),
         ("Both firms Compustat-linked: plus the appointing board's log assets", "linked_plus_dst_size"), ("\\quad plus the origin's years in the feed", "linked_plus_src_feed_age_dst_size"), ("\\quad plus the origin's log assets", "linked_plus_src_feed_age_both_sizes")]
rowsO = []
for y, yl in (("exposed", "Origin restated at any earlier date"), ("exposed5y", "Origin restated within five years")):
    rowsO.append(f"\\multicolumn{{6}}{{@{{}}l}}{{\\emph{{Outcome: {yl.lower()}}}}} \\\\")
    for lab, sp in specs:
        k = f"{y}_{sp}"; rowsO.append(f"{lab} ($N$ = {N63[k]['n']:,}) & {oc(k, 'dst_filed_ever_before')} & {oc(k, 'dst_filed_12m')} & {oc(k, 'src_feed_age')} & {oc(k, 'dst_size')} & {oc(k, 'src_size')} \\\\")
w("tab_decomposition.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{How much of the pre-formation onset gap the observed sorting covariates account for, and the appointment equation with the origin's age and size.}}
\label{{tab:decomposition}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{7.6cm}}ccccc@{{}}}}\toprule
\multicolumn{{6}}{{@{{}}l}}{{\emph{{Panel A. Exposed--clean gap in destination onsets in the three years before the appointment (formation-year effects), as covariate blocks are added}}}} \\
 & Baseline & + record block & + shared circles & + destination feed age & + destination log assets \\\midrule
{chr(10).join(rowsD)}
\midrule
\multicolumn{{6}}{{@{{}}l}}{{\emph{{Panel B. The gap inside the partitions of Table~\ref{{tab:partitions}}, before $\to$ after the record block and feed age are held fixed}}}} \\
Pairs that \ldots & Any exposure, old record & Recent exposure, old record & Any exposure, record at appointment & $N$ & \\\midrule
{chr(10).join(rowsR)}
\midrule
\multicolumn{{6}}{{@{{}}l}}{{\emph{{Panel C. Appointment equation with the origin's feed age and size: coefficients on the appointing board's record and on the added controls (pairs)}}}} \\
 & Board filed at any earlier date & Board filed in previous 12 months & Origin's years in the feed & Board's log assets & Origin's log assets \\\midrule
{chr(10).join(rowsO)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points; two-way clustered SE (origin, destination) in parentheses. Panel A: the coefficient on the exposure indicator in a linear probability model of the pre-formation onset with formation-year effects, re-estimated as each block is added (cumulative, left to right); beneath it the Gelbach (2016) decomposition, which attributes baseline minus full to each block as the sum over its covariates of the covariate's full-model coefficient times its coefficient on exposure (order-invariant; the contributions sum to the total change). The record block comes in two versions: the three Table~\ref{{tab:sorting}} regressors, which overlap the outcome (a filing in the 36 months before the appointment is in most cases the restatement of a pre-window onset: {100*N61['pre_onset_rate_by_record']['filed_12m_1']:.0f} and {100*N61['pre_onset_rate_by_record']['filed_13_36m_1']:.0f} percent of destinations that filed in the previous 12 months and in months 13--36 have one, and {100*N61['pre_onset_rate_by_record']['share_of_pre_onsets_already_filed_before_appointment']:.0f} percent of all pre-window onsets were filed before the appointment), and filings made more than three years before the appointment, which cannot contain a pre-window onset. Shared circles: same 2-digit SIC, same business state, same current auditor, with indicators for both codes known. The bootstrap rows give 2.5th and 97.5th percentiles over {INF0['reps']} draws of destination-firm clusters (all regressions re-estimated in each draw) for the old-record decomposition; the net share is a ratio whose denominator, the baseline gap, has an interval that reaches zero in the Compustat-linked rows (any exposure: ${GB['any__compustat_linked']['bootstrap']['baseline_pp']['p2.5']:+.2f}$ to ${GB['any__compustat_linked']['bootstrap']['baseline_pp']['p97.5']:+.2f}$), so its interval there spans the whole range and only the block contributions are informative. Only destination clusters are resampled, so dependence between pairs that share an origin is not reflected in these intervals; the two-way clustered standard errors of Panel A (origin and destination) carry it for the exposure coefficients and are the ones to compare. Panel B: the exposure coefficient within each partition before and after the record block (as labelled) and destination feed age are added. Panel C: the specification of Table~\ref{{tab:sorting}}, Panel A, with the origin's years in the feed and, on pairs with both firms Compustat-linked, both firms' log assets; the first two entries in each group are the coefficients on the appointing board's own record. $^{{*}}p<0.10$, $^{{**}}p<0.05$, $^{{***}}p<0.01$.
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Appendix table: cohorts formed by 2019
MF, MM = N64["never_filed_full_sample"], N64["never_filed_formed_by_2019"]; PF_, PM_ = N64["partitions_full_sample"], N64["partitions_formed_by_2019"]
def gq(d): return f"${d['diff_pp']:+.2f}$ ({d['se_pp']:.2f})"
def gi(d): return f"${d['diff_in_gaps_pp']:+.2f}$ ({d['se_pp']:.2f})"
EXL = [("exposed", "Origin restated at any time before the tie"), ("exposed5y", "Origin restated within 5 years before the tie"), ("exposed_served", "Director present at the origin during the misstatement"), ("exposed_present_at_filing", "Director present at the origin when the restatement was filed")]
rowsA = []
for ex, lab in EXL:
    a, m = MF["panelA"][ex], MM["panelA"][ex]
    rowsA.append(f"{lab} & {m['n_exposed']:,} & {gq(m['post_file'])} & {gq(m['post_onset'])} & {gq(m['post_onset_yearFE'])} & {gq(m['pre_onset'])} & {gi(m['did_onset'])} & {gi(m['did_onset_cohortFE'])} \\\\")
    rowsA.append(f"\\quad full sample, for comparison & {a['n_exposed']:,} & {gq(a['post_file'])} & {gq(a['post_onset'])} & {gq(a['post_onset_yearFE'])} & {gq(a['pre_onset'])} & {gi(a['did_onset'])} & {gi(a['did_onset_cohortFE'])} \\\\")
rowsB = []
for ex, lab in EXL:
    a, m = MF["panelB"][ex], MM["panelB"][ex]
    rowsB.append(f"{lab} & {m['n_exposed']:,} & {gq(m['post_file'])} & {gq(m['post_onset'])} & {gq(m['post_onset_yearFE'])} & {m['post_onset']['exposed_rate']*100:.1f}\\% / {m['post_onset']['clean_rate']*100:.1f}\\% & & \\\\")
    rowsB.append(f"\\quad full sample & {a['n_exposed']:,} & {gq(a['post_file'])} & {gq(a['post_onset'])} & {gq(a['post_onset_yearFE'])} & {a['post_onset']['exposed_rate']*100:.1f}\\% / {a['post_onset']['clean_rate']*100:.1f}\\% & & \\\\")
def g3m(d): return f"${d['gap_pp']:+.2f}$ ({d['se_pp']:.2f})"
rowsP = []
for lab, k in parts:
    m, a = PM_[k], PF_[k]
    rowsP.append(f"{lab} & {m['pre_onset_gap_any']['n']:,} & {g3m(m['pre_onset_gap_any'])} & {g3m(m['pre_onset_gap_recent'])} & {g3m(m['post_onset_gap_any'])} & {g3m(m['pre_file_gap_any'])} & \\emph{{full:}} {g3m(a['pre_onset_gap_any'])}; {g3m(a['post_onset_gap_any'])} & \\\\")
CTm = RVN["N65_partition_contrasts_interaction"]["formed_by_2019"]   # 2026-12-06 (round 3): the interaction estimator, as in Table 9, replaces the independence-SE contrasts
rowsP += [f"\\emph{{Same minus different}}: {lab} & & ${CTm[f'{kind}__pre_onset_gap_any']['contrast_pp']:+.2f}$ ({CTm[f'{kind}__pre_onset_gap_any']['se_pp']:.2f}) & ${CTm[f'{kind}__pre_onset_gap_recent']['contrast_pp']:+.2f}$ ({CTm[f'{kind}__pre_onset_gap_recent']['se_pp']:.2f}) & ${CTm[f'{kind}__post_onset_gap_any']['contrast_pp']:+.2f}$ ({CTm[f'{kind}__post_onset_gap_any']['se_pp']:.2f}) & & & \\\\" for lab, kind in [("industry", "sic2"), ("state", "state"), ("auditor", "auditor")]]
w("tab_mature.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Cohorts formed by 2019, whose three-year post-formation windows are about {100*OBS2019_CORR:.0f} percent observable: destinations with no restatement history, and the partitions by what the two firms share.}}
\label{{tab:mature}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{6.2cm}}rcccccc@{{}}}}\toprule
\multicolumn{{8}}{{@{{}}l}}{{\emph{{Panel A. Destination never filed a restatement before the tie ($N$ = {MM['panelA_n_rows']:,} pairs formed by 2019, {100*MM['panelA_share_of_rows']:.1f}\% of the {N64['n_rows_formed_by_2019']:,} mature-cohort pairs; full sample {MF['panelA_n_rows']:,})}}}} \\
Exposure definition & Exposed pairs & Filed, post & Onset, post & Onset, post, year-adjusted & Onset, pre & Change, after $-$ before & Change, year-adjusted \\\midrule
{chr(10).join(rowsA)}
\midrule
\multicolumn{{8}}{{@{{}}l}}{{\emph{{Panel B. Destination never filed and no misstated period had begun before the tie ($N$ = {MM['panelB_n_rows']:,} pairs formed by 2019; full sample {MF['panelB_n_rows']:,})}}}} \\
Exposure definition & Exposed pairs & Filed, post & Onset, post & Onset, post, year-adjusted & Onset rate, exposed / clean & & \\\midrule
{chr(10).join(rowsB)}
\midrule
\multicolumn{{8}}{{@{{}}l}}{{\emph{{Panel C. Exposed--clean gap in destination onsets by what the two firms share, pairs formed by 2019 (formation-year effects)}}}} \\
Pairs that \ldots & $N$ & Pre-formation, any & Pre-formation, recent & Post-formation, any & Pre-formation filings, any & Full sample: pre, any; post, any & \\\midrule
{chr(10).join(rowsP)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points; two-way clustered SE (origin, destination). Panels A and B repeat Table~\ref{{tab:clean}} on interlocks formed 2004--2019 ({100*N64['share_rows_formed_by_2019']:.1f} percent of the equal-window sample), for which the share of post-window onsets filed by the data horizon is {100*OBS2019_CORR:.1f} percent with the truncation-corrected filing-lag distribution and {100*OBS2019_EMP:.1f} with the empirical one (Table~\ref{{tab:partitions}}, Panel C); ``year-adjusted'' adds formation-year effects (for the change, formation-year $\times$ post effects). Panel C repeats Table~\ref{{tab:partitions}}, Panel A, on the same cohorts, with the full-sample pre- and post-formation gaps for any exposure in the last column; the same-minus-different rows are, as in Table~\ref{{tab:partitions}}, the exposure $\times$ shared-circle interaction from one regression with formation-year effects and two-way clustered SE.
\end{{minipage}}\end{{sidewaystable}}
""")
print("done (N6 tables)")

# ================================================================================================ 2026-12-05 22:3x: round-2 reviewer requests A-F (module N7)
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams.update({"font.size": 10.5, "figure.dpi": 150, "savefig.bbox": "tight"})
FIG = OUT.parent / "figures_k"; FIG.mkdir(parents=True, exist_ok=True)
CA = json.load(open(R / f"N_contamination{PRIMARY}.json")); OB = json.load(open(R / f"N_observability{PRIMARY}.json")); ET7 = json.load(open(R / f"N_eventtime{PRIMARY}.json")); INF = json.load(open(R / f"N_inference{PRIMARY}.json"))
assert all(c["pass"] for c in CA["known_answer_controls"]) and all(c["pass"] for c in OB["known_answer_controls"]) and all(c["pass"] for c in INF["known_answer_controls"]) and all(v["pass"] for v in ET7["known_answer_controls"].values()), "a module N7 known-answer control failed"

# ------------------------------------------------------------------------------------------------ Appendix table: exposure through the destination's other interlocks (A)
AE = CA["estimates"]; AS = CA["shares"]; AR = CA["restricted_sample"]
def arow(lab, d, cov=""):
    return f"{lab} & {d['n_pairs']:,} & {d['n_exposed']:,} & ${d['pre_gap_pp']:+.2f}$ ({d['se_pre_pp']:.2f}) & ${d['diff_in_gaps_pp']:+.2f}$ ({d['se_pp']:.2f}) & ${d['upper_limit_pp']:+.2f}$ & {cov} \\\\"
def cov1(d, lv, lvse, xp, xpse, name=""):
    return f"{name}${d[lv]:+.2f}$ ({d[lvse]:.2f}); $\\times$ Post ${d[xp]:+.2f}$ ({d[xpse]:.2f})"
rowsA7 = []
for x, xl in (("any", "Any exposure"), ("recent", "Recent (5-year) exposure")):
    rowsA7.append(f"\\multicolumn{{7}}{{@{{}}l}}{{\\emph{{{xl}}}}} \\\\")
    rowsA7.append(arow("Table~\\ref{tab:exclusion} specification, all pairs", AE[f"{x}__baseline"]))
    rowsA7.append(arow("Destination with no other inbound-exposed interlock alive in the three years to the appointment", AE[f"{x}__no_other_inbound_exposed_pre_determined"]))
    rowsA7.append(arow("\\quad any-role sense", AE[f"{x}__no_other_anyrole_exposed_pre_determined"]))
    d_ = AE[f"{x}__no_other_inbound_exposed_pre_determined_with_post_stock"]
    rowsA7.append(arow("\\quad with the post-window stock of other inbound-exposed interlocks as covariate", d_, cov1(d_, "coef_in_post_pp", "se_in_post_pp", "coef_in_post_x_post_pp", "se_in_post_x_post_pp", "stock ")))
    d_ = AE[f"{x}__stock_inbound_by_window"]
    rowsA7.append(arow("All pairs, stock of other inbound-exposed interlocks alive in each window", d_, cov1(d_, "coef_stock_inbound_pp", "se_stock_inbound_pp", "coef_stock_inbound_x_post_pp", "se_stock_inbound_x_post_pp", "stock ")))
    d_ = AE[f"{x}__stock_anyrole_by_window"]
    rowsA7.append(arow("\\quad any-role stock", d_, cov1(d_, "coef_stock_anyrole_pp", "se_stock_anyrole_pp", "coef_stock_anyrole_x_post_pp", "se_stock_anyrole_x_post_pp", "stock ")))
    d_ = AE[f"{x}__stock_inbound_by_window_and_formed_post"]
    rowsA7.append(arow("\\quad inbound stock and the number of exposed interlocks formed in the post window", d_, cov1(d_, "coef_in_formed_post_pp", "se_in_formed_post_pp", "coef_in_formed_post_x_post_pp", "se_in_formed_post_x_post_pp", "formed post ")))
    rowsA7.append(arow("Pre-registered restriction: no other inbound-exposed interlock alive or formed in either window (conditions on post-window formations; see notes)", AE[f"{x}__no_other_inbound_exposed"]))
    rowsA7.append(arow("\\quad any-role sense", AE[f"{x}__no_other_anyrole_exposed"]))
    rowsA7.append(arow("\\quad filing outcome", AE[f"{x}__file_no_other_inbound_exposed"]))
# claims the prose makes on this table (steering manuscript_review_integrity section 2): asserted here, on the file
for x in ("any", "recent"):
    assert abs(AE[f"{x}__stock_inbound_by_window"]["diff_in_gaps_pp"] - AE[f"{x}__baseline"]["diff_in_gaps_pp"]) <= 0.5, "prose: delta with the stock held fixed is within half a point of the baseline"
    assert 0 <= AE[f"{x}__stock_inbound_by_window"]["coef_stock_inbound_pp"] <= 1.0, "prose: stock coefficient between 0 and 1 pp per interlock"
assert AE["any__no_other_inbound_exposed_pre_determined"]["upper_limit_pp"] < 1.5 and AE["recent__no_other_inbound_exposed_pre_determined"]["upper_limit_pp"] > 1.5, "prose: the any-exposure restricted upper limit excludes 1.5, the recent one does not"
assert AE["any__no_other_inbound_exposed"]["diff_in_gaps_pp"] < -4 and AE["any__no_other_inbound_exposed"]["pre_gap_pp"] > 5, "notes: the post-selected restriction inflates the pre-gap and pushes the change negative"
w("tab_contamination.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Exposure through the destination's other interlocks: the post-formation change in the exposed--clean onset gap on destinations with no other exposed interlock, and with the stock of other exposed interlocks held fixed.}}
\label{{tab:contamination}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{8.2cm}}rrccrp{{5.6cm}}@{{}}}}\toprule
 & $N$ & Exposed & Pre-gap (SE) & Change (SE) & Upper limit & Other-exposure covariate: level (SE); $\times$ Post (SE) \\\midrule
{chr(10).join(rowsA7)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points; the specification of Table~\ref{{tab:exclusion}}, rows 2 and 3 (onset outcome, formation-year effects, two-way clustered SE by origin and destination). For each pair the destination's \emph{{other}} interlock lifecycles (same firm, different lifecycle) are classified as exposed in two senses: \emph{{inbound}}, the destination is that lifecycle's appointing board and the other firm filed a restatement before that lifecycle formed (the paper's definition applied to the other tie); \emph{{any-role}}, the other firm filed before that lifecycle formed whichever role the destination plays. In {100*AS['destination_has_other_inbound_exposed_alive_in_either_window']:.1f} percent of pairs the destination has another inbound-exposed lifecycle alive in the pre- or post-formation window (on average {AS['mean_other_inbound_exposed_alive_pre']:.2f} alive in the pre window and {AS['mean_other_inbound_exposed_alive_post']:.2f} in the post window), and {100*AS['clean_pairs_with_other_inbound_exposed_in_either_window']:.1f} percent of the clean pairs' destinations do. The restricted samples keep destinations with no other inbound-exposed (or any-role-exposed) lifecycle alive at any time in the three years up to and including the appointment date, a restriction determined by information available at the appointment; the stock covariate counts the other exposed lifecycles alive in each window and enters the stacked regression on its own and interacted with the post indicator. The last three rows of each panel report the restriction as we specified it before the run (\ref{{app:prereg}}), which also excluded destinations with an exposed lifecycle \emph{{formed}} in the post-formation window; later appointments from restating boards are made more often by boards that restate (Table~\ref{{tab:sorting}}), so that restriction selects on a post-formation outcome and is reported for the record, not as an estimate of the change. \emph{{Upper limit}}: one-sided 95 percent upper limit of the change.
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Appendix table: dependence-robust inference (C)
CR = INF["C_table4_rows"]; CC = INF["C_table9_contrasts"]
rowsI = [f"{r['row']} & {r['n_pairs']:,} & ${r['delta_pp']:+.2f}$ & {r['se_two_way_pp']:.2f} & {r['se_network_pp']:.2f} & {r['ratio_network_to_two_way']:.2f} & {r['se_director_bootstrap_pp']:.2f} & {r['ratio_bootstrap_to_two_way']:.2f} & ${r['upper_limit_two_way_pp']:+.2f}$ & ${r['upper_limit_network_pp']:+.2f}$ \\\\" for r in CR]
clab = {"sic2": "industry", "state": "state", "auditor": "auditor"}; olab = {"pre_onset_gap_any": "pre-formation onset gap, any exposure", "pre_onset_gap_recent": "pre-formation onset gap, recent exposure"}
rowsI2 = []
for r in CC:
    k_, o_ = r["contrast"].split("__"); rowsI2.append(f"Same minus different {clab[k_]}: {olab[o_]} & & ${r['contrast_pp']:+.2f}$ & {r['se_two_way_pp']:.2f} & {r['se_network_pp']:.2f} & {r['ratio_network_to_two_way']:.2f} & & & & \\\\")
rat_min, rat_max = min(r["ratio_network_to_two_way"] for r in CR), max(r["ratio_network_to_two_way"] for r in CR)
ratc_min, ratc_max = min(r["ratio_network_to_two_way"] for r in CC), max(r["ratio_network_to_two_way"] for r in CC)
ratb_min, ratb_max = min(r["ratio_bootstrap_to_two_way"] for r in CR), max(r["ratio_bootstrap_to_two_way"] for r in CR)
max_ul_move = max(abs(r["upper_limit_network_pp"] - r["upper_limit_two_way_pp"]) for r in CR)
assert not any(r["network_variance_negative"] for r in CR + CC), "a network-sandwich variance is negative"
assert max_ul_move < 0.1, "Table 4 note: no upper bound moves by 0.1 points or more under the network-sandwich SE"
def _excl(up_): return (up_ < S_ANY - 0.01, up_ < S_REC - 0.01, abs(up_ - S_ANY) < 0.01, abs(up_ - S_REC) < 0.01)   # the Table 4 exclusion flags (yes / margin) for both reference magnitudes
assert all(_excl(r["upper_limit_two_way_pp"]) == _excl(r["upper_limit_network_pp"]) for r in CR), "tab_inference note: an exclusion statement of Table 4 changes under the network-sandwich SE"   # claim C49b
assert sum(1 for r_ in rowsA7 if "Pre-registered restriction" in r_) == 2 and all(rowsA7[i + 1].startswith("\\quad any-role") and rowsA7[i + 2].startswith("\\quad filing") for i, r_ in enumerate(rowsA7) if "Pre-registered restriction" in r_), "tab_contamination note: the last three rows of each panel are the pre-registered restriction"
assert 0.95 <= rat_min and rat_max <= 1.05, "Table 4 note: network-sandwich SEs within 5 percent of the two-way SEs"
NSDEF = INF["network_sandwich_definition"]
w("tab_inference.tex", rf"""\begin{{sidewaystable}}[htbp]\centering\def\baselinestretch{{1}}\footnotesize\renewcommand{{\arraystretch}}{{0.95}}
\caption{{Standard errors under dependence between pairs that share a firm in either role or a director: the Table~\ref{{tab:exclusion}} changes and the Table~\ref{{tab:partitions}} contrasts.}}
\label{{tab:inference}}
\adjustbox{{max width=\linewidth}}{{\begin{{tabular}}{{@{{}}p{{7.2cm}}rrrrrrrrr@{{}}}}\toprule
 & $N$ & Estimate & SE, two-way & SE, network & Ratio & SE, director bootstrap & Ratio & Upper limit, two-way & Upper limit, network \\\midrule
\multicolumn{{10}}{{@{{}}l}}{{\emph{{Panel A. Post-formation change in the exposed--clean onset gap (Table~\ref{{tab:exclusion}} rows)}}}} \\
{chr(10).join(rowsI)}
\midrule
\multicolumn{{10}}{{@{{}}l}}{{\emph{{Panel B. Same-minus-different contrasts of the pre-formation onset gap (Table~\ref{{tab:partitions}}, Panel A)}}}} \\
{chr(10).join(rowsI2)}
\bottomrule\end{{tabular}}}}
\par\vspace{{3pt}}\begin{{minipage}}{{\linewidth}}\footnotesize \emph{{Notes.}} Percentage points. The point estimates are those of Tables~\ref{{tab:exclusion}} and \ref{{tab:partitions}}. \emph{{Two-way}}: clustered by origin and destination firm (the standard errors reported throughout the paper). \emph{{Network}}: a sandwich estimator that treats two pairs as dependent when they share a firm in either role (origin or destination) or a director, assembled by inclusion--exclusion over the firm, firm-pair, director and director-by-firm groupings in the manner of multiway clustering \citep{{cameron2011}} applied to the dyadic structure \citep{{aronow2015}}; none of the resulting variances is negative. \emph{{Director bootstrap}}: {INF['reps']} draws of director clusters, each director's pairs drawn together, which checks the director dimension alone and therefore omits the firm clustering the two-way estimator carries. \emph{{Ratio}}: the alternative standard error divided by the two-way one; across the rows of Panel A the network ratios run from {rat_min:.2f} to {rat_max:.2f} and the bootstrap ratios from {ratb_min:.2f} to {ratb_max:.2f}; in Panel B the network ratios run from {ratc_min:.2f} to {ratc_max:.2f}. \emph{{Upper limit}}: one-sided 95 percent upper limit of the change under each standard error; the largest difference between the two is {max_ul_move:.2f} points, so none of the exclusion statements of Table~\ref{{tab:exclusion}} for the eleven rows recomputed here changes (the two size-cell rows were not recomputed).
\end{{minipage}}\end{{sidewaystable}}
""")

# ------------------------------------------------------------------------------------------------ Appendix figure: cohort-adjusted event-time gaps (D)
AD, UD, PT = ET7["adjusted"], ET7["unadjusted"], ET7["pretrend"]
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.3), sharey=True)
ks = [str(k) for k in range(-3, 3)]; xs = np.arange(-3, 3) + 0.5
for ax, (lab, key, key5) in zip(axes, (("Restatement filed", "file", "file_recent5y"), ("Misstated period begins", "onset", "onset_recent5y"))):
    for kk, off, col, mk, ls_, lb in ((key, -0.12, "#4C72B0", "o", "-", "origin restated at any time before the tie"), (key5, 0.12, "#C44E52", "s", "--", "origin restated within 5 years before the tie")):
        v = [AD[k][kk]["diff_pp"] for k in ks]; e = [1.96 * AD[k][kk]["se_pp"] for k in ks]; u = [UD[k][kk]["diff_pp"] for k in ks]
        ax.errorbar(xs + off, v, yerr=e, fmt=mk + ls_, color=col, capsize=3, label=lb + " (formation-year effects)")
        ax.plot(xs + off, u, marker=mk, ls="none", mfc="none", mec=col, alpha=0.55, label=lb + " (unadjusted, Figure~4)" if False else None)
    ax.axvline(0, color="k", lw=0.8); ax.axhline(0, color="k", lw=0.5); ax.set_title(lab, fontsize=10); ax.set_xlabel("Years relative to formation")
    ax.set_xticks(xs); ax.set_xticklabels(["−3", "−2", "−1", "0", "+1", "+2"])
from matplotlib.lines import Line2D
hs = [Line2D([], [], marker="o", ls="-", color="#4C72B0", label="any exposure, formation-year effects"), Line2D([], [], marker="s", ls="--", color="#C44E52", label="recent (5-year) exposure, formation-year effects"),
      Line2D([], [], marker="o", ls="none", mfc="none", mec="#4C72B0", alpha=0.55, label="any exposure, unadjusted (as in the main-text event-time figure)"),
      Line2D([], [], marker="s", ls="none", mfc="none", mec="#C44E52", alpha=0.55, label="recent exposure, unadjusted")]   # 2026-12-06 (round 5 borrowed MF9): both unadjusted series named
axes[0].set_ylabel("Exposed − clean gap (pp)"); fig.legend(handles=hs, loc="lower center", ncol=2, fontsize=7.5, frameon=False, bbox_to_anchor=(0.5, -0.1)); fig.text(0.5, -0.17, "Year 0 begins on the formation date", ha="center", fontsize=8)   # legend below both panels: inside either panel it covered error bars (rendered checks, 2026-12-05)
plt.tight_layout(); plt.savefig(FIG / "figN1_eventtime_adjusted.pdf"); plt.close(); print("wrote figN1_eventtime_adjusted.pdf")
po = PT["onset"]["change_minus3_to_minus1"]; pr = PT["onset_recent5y"]["change_minus3_to_minus1"]; pr21 = PT["onset_recent5y"]["change_minus2_to_minus1"]; pr32 = PT["onset_recent5y"]["change_minus3_to_minus2"]
assert pr["change_pp"] < -1.0 and abs(pr["t"]) > 1.96 and abs(pr32["change_pp"]) < 0.1 and pr21["change_pp"] < -1.0, "caption/prose: the recent-exposure pre-formation drop is in the year before the appointment"
assert po["change_pp"] < 0 and abs(po["t"]) < 1.96, "caption/prose: the any-exposure pre-formation change is negative and not distinguishable from zero"
assert all(abs(PT[k]["change_minus3_to_minus1"]["t"]) < 1.0 for k in ("file", "file_recent5y")), "caption: the filing gap's -3 to -1 change is within one SE of zero"
w("fig_eventtime_adjusted.tex", rf"""\begin{{figure}}[htbp]\centering
\includegraphics[width=0.95\textwidth]{{figures_k/figN1_eventtime_adjusted.pdf}}
\caption{{The exposed--clean gap in the destination's restatement filings (left) and misstated-period onsets (right) in each year from three years before to three years after formation, with formation-year effects (filled markers; bars are 95\% intervals with two-way clustered standard errors) and unadjusted (open markers, the series of Figure~\ref{{fig:eventtime}}); primary sample, appointment direction, interlocks formed 2004--2022. The change in the adjusted onset gap between the third and the first year before formation is ${po['change_pp']:+.1f}$ points (SE {po['se_pp']:.1f}) for any exposure and ${pr['change_pp']:+.1f}$ (SE {pr['se_pp']:.1f}) for recent exposure, the latter concentrated in the year before the appointment (${pr32['change_pp']:+.1f}$ from year $-3$ to $-2$, ${pr21['change_pp']:+.1f}$, SE {pr21['se_pp']:.1f}, from $-2$ to $-1$); the filing gap's change over the same years is ${PT['file']['change_minus3_to_minus1']['change_pp']:+.1f}$ (SE {PT['file']['change_minus3_to_minus1']['se_pp']:.1f}) for any exposure and ${PT['file_recent5y']['change_minus3_to_minus1']['change_pp']:+.1f}$ (SE {PT['file_recent5y']['change_minus3_to_minus1']['se_pp']:.1f}) for recent exposure, although the any-exposure filing gap moves ${PT['file']['change_minus3_to_minus2']['change_pp']:+.1f}$ and then ${PT['file']['change_minus2_to_minus1']['change_pp']:+.1f}$ between consecutive pre-formation years. Each change is the exposure $\times$ later-year coefficient of a stacked two-year regression with formation-year effects interacted with the later-year indicator (Section~\ref{{sec:sensitivity}}).}}
\label{{fig:eventtime_adjusted}}\end{{figure}}
""")
print("done (N7 tables and figure)")
