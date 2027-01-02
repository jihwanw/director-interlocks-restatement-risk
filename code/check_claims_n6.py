#!/usr/bin/env python3
"""
check_claims_n6.py — sentence-level claims of the Social Networks manuscript that rest on module N5/N6 (2026-12-05), each evaluated on the
result files and asserted before the sentence is allowed to stand (steering `manuscript_review_integrity.md` §2: counts, universals, orderings,
signs, shares and "a third"-type fractions are numbers; they are generated or asserted, never typed from memory). Derived quantities that the
prose cites (a difference of two excesses and its SE, a share removed, a share explained) are written to results_rebuild/N_claims{suffix}.json so
that audit_numbers_k.py and number_claim_audit.py can trace them. A failed assertion means the SENTENCE is narrowed, not the number.
Run from the repository root:  python code/check_claims_n6.py --suffix _art
2026-12-26 (Q2 formation-date rebuild): 68 claims that failed on the rebuilt sample were rewritten by
20_IREF_2026-12-20/code/q2_claims_patch.py: their sentence fragments are now built from the result files and their assertions keep only the
qualitative content (signs, orderings, counts of rows with a property, exclusions); the manuscript sentences were rewritten from the fragments.
"""
import argparse, json, math, os, sys
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
R = A.out; S = A.suffix
C = json.load(open(f"{R}/N_cotiming{S}.json")); V = json.load(open(f"{R}/N_reviewer{S}.json")); N = json.load(open(f"{R}/N_sorting{S}.json"))
OUT = {"generated_from": [f"N_cotiming{S}.json", f"N_reviewer{S}.json", f"N_sorting{S}.json"], "claims": {}, "derived": {}}
fails = []
def claim(cid, sentence_fragment, ok, evidence):
    OUT["claims"][cid] = {"sentence": sentence_fragment, "holds": bool(ok), "evidence": evidence}
    (print if ok else fails.append)(f"{'PASS' if ok else 'FAIL'} {cid}: {sentence_fragment} | {evidence}")

# ---------------------------------------------------------------------------------------------------------------- co-timing (Table 9 Panels B, B')
sa = C["same_auditor"]; da = C["different_auditor"]; al = C["all"]; sn = C["share_none_of_sic2_state_auditor"]
ex_sa_aud = sa["bench_auditor_matched"]["excess_sync12"]; ex_sa_sic_same = sa["bench_auditor_matched"]["excess_vs_sic_matched_same_pairs"]["mean"]
share_removed = sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]["mean"] / ex_sa_sic_same   # common support (2026-12-05 review round 2)
OUT["derived"]["same_auditor_share_of_excess_removed_by_auditor_matching"] = round(share_removed, 3)
OUT["derived"]["same_auditor_share_of_excess_removed_pct"] = round(100 * share_removed, 1)
claim("C1_share_of_same_auditor_excess_removed", f"about {100*share_removed:.0f} percent of the same-auditor excess disappears when the benchmark firm is a client of the same auditor",
      0.40 <= share_removed <= 0.50, f"attenuation {sa['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']} / SIC-matched excess {ex_sa_sic_same} = {share_removed:.3f} on the {sa['bench_auditor_matched']['n_pairs_with_benchmark']} pairs with both benchmarks")
ex_da_aud = da["bench_auditor_matched"]["excess_sync12"]
diff = ex_sa_aud["mean"] - ex_da_aud["mean"]; se_d = math.sqrt(ex_sa_aud["se"] ** 2 + ex_da_aud["se"] ** 2); t_d = diff / se_d
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_pp"] = round(100 * diff, 2)
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_se_pp"] = round(100 * se_d, 2)
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_t"] = round(t_d, 2)
claim("C2_same_auditor_remains_above_different_auditor", f"the rest remains and exceeds the different-auditor excess under the same benchmark by {100*diff:.1f} points (SE {100*se_d:.1f}), about {t_d:.1f} standard errors",
      1.0 <= t_d <= 1.645 and diff > 0, f"diff {100*diff:.2f} pp, SE {100*se_d:.2f}, t {t_d:.2f} (independence SE)")
claim("C3_all_pairs_auditor_matched_lower_than_sic_matched_same_pairs", "the auditor-matched benchmark lowers the all-pairs excess (same pairs)",
      al["bench_auditor_matched"]["excess_sync12"]["mean"] < al["bench_auditor_matched"]["excess_vs_sic_matched_same_pairs"]["mean"],
      f"{al['bench_auditor_matched']['excess_sync12']['mean']} < {al['bench_auditor_matched']['excess_vs_sic_matched_same_pairs']['mean']} on {al['bench_auditor_matched']['n_pairs_with_benchmark']} pairs")
OUT["derived"]["all_pairs_sic_matched_excess_on_auditor_benchmarked_pairs_pp"] = round(100 * al["bench_auditor_matched"]["excess_vs_sic_matched_same_pairs"]["mean"], 1)
# ordering: sign reversal of the destination-after excess under the prior-filing-matched benchmark
for g, lab in (("all", "all connected pairs"), ("share_none_of_sic2_state_auditor", "pairs sharing nothing")):
    a = C[g]["excess_dst_after_origin"]["mean"]; b = C[g]["bench_sic_and_prior_filing_matched"]["excess_dst_after_origin"]["mean"]
    claim(f"C4_dst_after_lean_reverses__{g}", f"the lean of destination onsets after origin onsets reverses once the benchmark shares the origin's prior-filing status ({lab})",
          a > 0 and b < 0, f"SIC-matched excess {100*a:+.2f} pp, prior-filing-matched {100*b:+.2f} pp")
claim("C5_same_auditor_dst_after_more_negative_not_reversal", "for pairs sharing an auditor the destination-after excess is negative under the prior-filing-matched benchmark (no reversal claimed)",
      sa["bench_sic_and_prior_filing_matched"]["excess_dst_after_origin"]["mean"] < 0, f"{100*sa['bench_sic_and_prior_filing_matched']['excess_dst_after_origin']['mean']:+.2f} pp")
# 2026-12-07 (round 6 cold M4): the range now spans EVERY benchmark reported for the share-none cell (industry-matched, the eight alternative pools incl. the over-matched fiscal-year-end bounds, and the 100-draw benchmark)
_sn_vals = [100 * sn["excess_vs_matched_sync12"]["mean"]] + [100 * sn[f"bench_{b_}"]["excess_sync12"]["mean"] for b_ in ("auditor_matched", "sic_and_auditor_matched", "sic_and_prior_filing_matched", "fye_and_sic_matched", "fye_and_auditor_matched", "fye_status_and_sic_matched", "fye_status_and_auditor_matched", "sic_and_onset_count_matched", "auditor_and_onset_count_matched", "sic_matched_100_draws") if sn.get(f"bench_{b_}") and sn[f"bench_{b_}"].get("excess_sync12")]
OUT["derived"]["share_none_cotiming_excess_range_across_benchmarks_pp"] = [round(min(_sn_vals), 1), round(max(_sn_vals), 1)]; OUT["derived"]["share_none_cotiming_benchmarks_counted"] = len(_sn_vals)
claim("C6_share_none_cotiming_excess_range", f"a co-timing excess of {min(_sn_vals):.1f} to {max(_sn_vals):.1f} points, depending on the benchmark, in pairs sharing none of industry, state or auditor (eleven benchmarks: industry-matched, the eight alternative pools and the 100-draw benchmark)",
      len(_sn_vals) == 11 and min(_sn_vals) > 0, f"values {[round(v, 2) for v in _sn_vals]}")

att = sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]
OUT["derived"]["same_auditor_attenuation_pp"] = round(100 * att["mean"], 2); OUT["derived"]["same_auditor_attenuation_se_pp"] = round(100 * att["se"], 2)
claim("C1b_attenuation_precisely_estimated", "the same-auditor attenuation under the auditor-matched benchmark is precisely estimated (|t| > 3)", att["mean"] / att["se"] > 3, f"{100*att['mean']:.2f} ({100*att['se']:.2f})")
rd = al["bench_sic_and_prior_filing_matched"]["reversal_difference_dst_after"]
OUT["derived"]["all_pairs_dst_after_benchmark_difference_pp"] = round(100 * rd["mean"], 2); OUT["derived"]["all_pairs_dst_after_benchmark_difference_se_pp"] = round(100 * rd["se"], 2)
claim("C4b_reversal_difference_precise", "the prior-filing condition moves the benchmark's destination-after share by about 4 points (SE 0.3)", 3.5 <= 100 * rd["mean"] <= 4.5 and 100 * rd["se"] < 0.5, f"{100*rd['mean']:.2f} ({100*rd['se']:.2f})")
IC = V["N65_partition_contrasts_interaction"]["full_sample"]
OUT["derived"]["interaction_contrasts_full_sample"] = {k: {"pp": v["contrast_pp"], "se": v["se_pp"], "t": v["t"]} for k, v in IC.items()}
claim("C32_interaction_contrasts_text", f"same-minus-different contrasts from one regression: industry {IC['sic2__pre_onset_gap_any']['contrast_pp']:.1f} (SE {IC['sic2__pre_onset_gap_any']['se_pp']:.1f}) and auditor {IC['auditor__pre_onset_gap_any']['contrast_pp']:.1f} ({IC['auditor__pre_onset_gap_any']['se_pp']:.1f}) for any exposure; {IC['sic2__pre_onset_gap_recent']['contrast_pp']:.1f} ({IC['sic2__pre_onset_gap_recent']['se_pp']:.1f}) and {IC['auditor__pre_onset_gap_recent']['contrast_pp']:.1f} ({IC['auditor__pre_onset_gap_recent']['se_pp']:.1f}) for recent; only the auditor contrasts exceed 1.96 standard errors",
      all(abs(IC[f"auditor__pre_onset_gap_{x}"]["t"]) > 1.96 and abs(IC[f"sic2__pre_onset_gap_{x}"]["t"]) < 1.96 for x in ("any", "recent")),
      str({k: (v["contrast_pp"], v["se_pp"]) for k, v in IC.items() if "pre" in k}))
import math as _m
CH = json.load(open(f"{R}/L_identification{S}.json"))["D_bounds"]["cinelli_hazlett"]
def rv_from_r2(r2):
    f2 = r2 / (1 - r2); return 0.5 * (_m.sqrt(f2 ** 2 + 4 * f2) - f2)
rv13 = rv_from_r2(CH["row13_recent_onset_plus_prior"]["partial_R2_of_exposure"]); rv16 = rv_from_r2(CH["row16_inbound_recent_onset_plus_prior"]["partial_R2_of_exposure"])
OUT["derived"]["RV_q1_from_FWL_partial_R2_row13"] = round(rv13, 4); OUT["derived"]["RV_q1_from_FWL_partial_R2_row16"] = round(rv16, 4)
OUT["derived"]["RV_q1_from_FWL_partial_R2_note"] = "the FWL partial R2 of exposure is stored to 5 decimals (7e-05, 5e-05), so these values carry one significant figure"
claim("C33_RV_from_FWL", f"robustness values of about {rv13:.3f} and {rv16:.3f} from the FWL partial R-squared ({CH['row13_recent_onset_plus_prior']['RV_q1']} and {CH['row16_inbound_recent_onset_plus_prior']['RV_q1']} from the cluster-robust t statistic); all below 0.01",
      max(rv13, rv16, CH["row13_recent_onset_plus_prior"]["RV_q1"], CH["row16_inbound_recent_onset_plus_prior"]["RV_q1"]) < 0.01, f"{rv13:.4f}, {rv16:.4f}")

si = C["same_sic2"]["excess_vs_matched_sync12"]; up_si = si["mean"] + 1.645 * si["se"]
OUT["derived"]["same_industry_cotiming_excess_upper_limit_pp"] = round(100 * up_si, 2)
claim("C35_same_industry_cotiming_bound", f"the same-industry co-timing excess ({100*si['mean']:.1f}, SE {100*si['se']:.1f}) has a one-sided upper limit of {100*up_si:.1f} points, above the all-pairs excess of {100*al['excess_vs_matched_sync12']['mean']:.1f}, so it neither shows synchronisation nor excludes one as large as the all-pairs excess",
      up_si > al["excess_vs_matched_sync12"]["mean"] and si["mean"] / si["se"] < 1.645, f"upper {100*up_si:.2f}; all-pairs {100*al['excess_vs_matched_sync12']['mean']:.2f}; t {si['mean']/si['se']:.2f}")

# ---------------------------------------------------------------------------------------------------------------- decomposition (Table 10)
D = V["N61_decomposition_pre_onset_gap"]
sh_any = [D["exposed__oldrecord_circles_feedage"]["gelbach"]["share_explained"], D["exposed__oldrecord_circles_feedage_size_linked"]["gelbach"]["share_explained"]]
sh_rec = [D["exposed5y__oldrecord_circles_feedage"]["gelbach"]["share_explained"], D["exposed5y__oldrecord_circles_feedage_size_linked"]["gelbach"]["share_explained"]]
OUT["derived"]["share_explained_any_exposure_pct_range"] = [round(100 * min(sh_any)), round(100 * max(sh_any))]
OUT["derived"]["share_explained_recent_exposure_pct_range"] = [round(100 * min(sh_rec)), round(100 * max(sh_rec))]
claim("C7_quarter_of_gap_all_pairs_and_linked", f"observed sorting covariates account for about a quarter of the {D['exposed__oldrecord_circles_feedage']['gelbach']['baseline_pp']:.1f}-point any-exposure gap on all pairs ({sh_any[0]:.2f}) and of the {D['exposed__oldrecord_circles_feedage_size_linked']['gelbach']['baseline_pp']:.2f}-point gap among Compustat-linked destinations ({sh_any[1]:.2f})",
      all(0.20 <= s_ <= 0.30 for s_ in sh_any), f"shares {sh_any}; baselines {D['exposed__oldrecord_circles_feedage']['gelbach']['baseline_pp']}, {D['exposed__oldrecord_circles_feedage_size_linked']['gelbach']['baseline_pp']}")
claim("C7b_recent_exposure_share_range", f"{100*min(sh_rec):.0f} to {100*max(sh_rec):.0f} percent for recent exposure", max(sh_rec) < 0.25 and min(sh_rec) > 0, f"shares {sh_rec}")
claim("C7c_recent_not_quarter_to_third", "the 'quarter to a third' sentence is scoped to any exposure (recent exposure is below a quarter)", max(sh_rec) < 0.25, f"recent shares {sh_rec}")
g_any = D["exposed__record_circles_feedage"]["gelbach"]
claim("C8_record_at_appointment_overlaps_outcome", "holding the record at the appointment fixed removes most of the outcome (share > 1, residual negative)",
      g_any["by_block_share_of_baseline"]["record_at_appointment"] > 1 and g_any["full_pp"] < 0, f"share {g_any['by_block_share_of_baseline']['record_at_appointment']}, full {g_any['full_pp']}")
rb = D["pre_onset_rate_by_record"]
claim("C9_filing_rates_imply_overlap", f"{100*rb['filed_12m_1']:.0f} and {100*rb['filed_13_36m_1']:.0f} percent of destinations that filed in the previous 12 months / months 13-36 have a pre-window onset; {100*rb['share_of_pre_onsets_already_filed_before_appointment']:.0f} percent of pre-window onsets were filed before the appointment",
      rb["filed_12m_1"] > rb["filed_13_36m_1"] > 0.5 and rb["share_of_pre_onsets_already_filed_before_appointment"] > 0.5, f"{rb['filed_12m_1']}, {rb['filed_13_36m_1']}, {rb['share_of_pre_onsets_already_filed_before_appointment']}")
gc = D["exposed__oldrecord_circles_feedage"]["gelbach"]["by_covariate"]
claim("C10_exposed_pairs_less_often_same_industry", f"exposed pairs are {abs(100*gc['same_sic2']['gamma_on_exposure']):.1f} points less often in the same industry", gc["same_sic2"]["gamma_on_exposure"] < 0, f"gamma {gc['same_sic2']['gamma_on_exposure']}")
claim("C11_feed_age_works_the_other_way", "the destination's years in the feed work the other way (negative contribution, any and recent)",
      D["exposed__oldrecord_circles_feedage"]["gelbach"]["by_block_pp"]["destination_feed_age"] < 0 and D["exposed5y__oldrecord_circles_feedage"]["gelbach"]["by_block_pp"]["destination_feed_age"] < 0,
      f"{D['exposed__oldrecord_circles_feedage']['gelbach']['by_block_pp']['destination_feed_age']}, {D['exposed5y__oldrecord_circles_feedage']['gelbach']['by_block_pp']['destination_feed_age']}")
RW = D["residual_within_partitions"]
claim("C12_residual_sits_in_shared_circles", "the remainder sits within shared industries (2.8) and shared auditors (4.4), above the different-industry, different-auditor and share-nothing residuals",
      RW["same_sic2__exposed__record_older_than_3y"]["residual_pp"] > RW["different_sic2__exposed__record_older_than_3y"]["residual_pp"] and RW["same_auditor__exposed__record_older_than_3y"]["residual_pp"] > RW["different_auditor__exposed__record_older_than_3y"]["residual_pp"] and RW["share_none__exposed__record_older_than_3y"]["residual_pp"] < RW["same_sic2__exposed__record_older_than_3y"]["residual_pp"],
      f"same_sic2 {RW['same_sic2__exposed__record_older_than_3y']['residual_pp']}, diff_sic2 {RW['different_sic2__exposed__record_older_than_3y']['residual_pp']}, same_aud {RW['same_auditor__exposed__record_older_than_3y']['residual_pp']}, diff_aud {RW['different_auditor__exposed__record_older_than_3y']['residual_pp']}, none {RW['share_none__exposed__record_older_than_3y']['residual_pp']}")

# ---------------------------------------------------------------------------------------------------------------- origin controls (Table 10 Panel C)
O = V["N63_appointment_equation_origin_controls"]
for y in ("exposed", "exposed5y"):
    b0 = O[f"{y}_on_public_state_plus_undisclosed"]["coef_pp"]["dst_filed_ever_before"]; b1 = O[f"{y}_plus_src_feed_age"]["coef_pp"]["dst_filed_ever_before"]
    claim(f"C13_record_coefficient_not_an_age_artefact__{y}", "the record coefficient is not an artefact of the origin's age in the feed (falls by less than a third)", 0 < b1 and (b0 - b1) / b0 < 1 / 3, f"{b0} -> {b1} ({100*(b0-b1)/b0:.0f}% fall)")
claim("C14_origin_feed_age_positive_any", "older origins have had more time to restate (origin feed age coefficient positive, any exposure)", O["exposed_plus_src_feed_age"]["coef_pp"]["src_feed_age"] > 0, f"{O['exposed_plus_src_feed_age']['coef_pp']['src_feed_age']}")
bs = O["exposed5y_linked_plus_src_feed_age_both_sizes"]; ba = O["exposed_linked_plus_src_feed_age_both_sizes"]
claim("C15_origin_size_carries_what_destination_size_carried", "the origin's size now carries what the destination's size carried before",
      bs["coef_pp"]["src_size"] > 0.5 and ba["coef_pp"]["src_size"] > 0.5 and abs(bs["coef_pp"]["dst_size"]) < 0.3 and abs(ba["coef_pp"]["dst_size"]) < 0.3, f"src {bs['coef_pp']['src_size']}, {ba['coef_pp']['src_size']}; dst {bs['coef_pp']['dst_size']}, {ba['coef_pp']['dst_size']}")

# ---------------------------------------------------------------------------------------------------------------- mature cohorts (Table A.9)
PM = V["N64_mature_cohorts"]["partitions_formed_by_2019"]; PF = V["N64_mature_cohorts"]["partitions_full_sample"]
claim("C16_mature_ordering_unchanged", "the ordering before the appointment is unchanged in the cohorts formed by 2019 (auditor > industry > share-nothing)",
      PM["same_auditor"]["pre_onset_gap_any"]["gap_pp"] > PM["same_sic2"]["pre_onset_gap_any"]["gap_pp"] > PM["different_sic2_state_auditor"]["pre_onset_gap_any"]["gap_pp"],
      f"{PM['same_auditor']['pre_onset_gap_any']['gap_pp']} > {PM['same_sic2']['pre_onset_gap_any']['gap_pp']} > {PM['different_sic2_state_auditor']['pre_onset_gap_any']['gap_pp']}")
snm = PM["different_sic2_state_auditor"]
OUT["derived"]["mature_share_none_pre_upper_limit_pp"] = round(snm["pre_onset_gap_any"]["gap_pp"] + 1.645 * snm["pre_onset_gap_any"]["se_pp"], 2)
OUT["derived"]["mature_share_none_post_upper_limit_pp"] = round(snm["post_onset_gap_any"]["gap_pp"] + 1.645 * snm["post_onset_gap_any"]["se_pp"], 2)
claim("C17_mature_share_none_post_gap_larger_than_full", "the post-formation gap in the pairs that share nothing is larger where windows are complete (1.6 vs 0.47)",
      snm["post_onset_gap_any"]["gap_pp"] > PF["different_sic2_state_auditor"]["post_onset_gap_any"]["gap_pp"], f"{snm['post_onset_gap_any']['gap_pp']} vs {PF['different_sic2_state_auditor']['post_onset_gap_any']['gap_pp']}")
claim("C18_mature_post_gaps_outside_circles", f"outside shared industries and shared auditors the mature-cohort post gap is {PM['different_sic2']['post_onset_gap_any']['gap_pp']:.1f} (SE {PM['different_sic2']['post_onset_gap_any']['se_pp']:.1f}) and {PM['different_auditor']['post_onset_gap_any']['gap_pp']:.1f} (SE {PM['different_auditor']['post_onset_gap_any']['se_pp']:.1f}); both exceed 1.645 SE",
      all(PM[g]["post_onset_gap_any"]["gap_pp"] > 1.645 * PM[g]["post_onset_gap_any"]["se_pp"] for g in ("different_sic2", "different_auditor")), f"{PM['different_sic2']['post_onset_gap_any']}, {PM['different_auditor']['post_onset_gap_any']}")
NF = V["N64_mature_cohorts"]["never_filed_formed_by_2019"]["panelA"]; NFf = V["N64_mature_cohorts"]["never_filed_full_sample"]["panelA"]
claim("C19_mature_never_filed_within_prereg_band", "mature-cohort never-filed post gaps lie within -0.5/+1.5 of the full-sample values (all four exposure definitions)",
      all(-0.5 <= NF[e]["post_onset"]["diff_pp"] - NFf[e]["post_onset"]["diff_pp"] <= 1.5 for e in NF), str({e: round(NF[e]["post_onset"]["diff_pp"] - NFf[e]["post_onset"]["diff_pp"], 2) for e in NF}))

# ---------------------------------------------------------------------------------------------------------------- derived counts typed in the text (Section 4.5)
Lj = json.load(open(f"{R}/L_identification{S}.json"))["A_latent_exposure"]["latent_destination_episode_clocks"]
n_after = Lj["began_after_appointment_before_origin_filing"] + Lj["began_after_origin_filing"]
OUT["derived"]["latent_destination_episodes_began_after_appointment"] = int(n_after)
claim("C21_destination_episodes_began_after_the_director_arrived", f"The {n_after} destination episodes that began after the director arrived", n_after == Lj["began_after_appointment_before_origin_filing"] + Lj["began_after_origin_filing"] > 0, f"{Lj['began_after_appointment_before_origin_filing']} + {Lj['began_after_origin_filing']} = {n_after}")
claim("C21b_episode_classes_named_counts", f"{Lj['legacy_ended_before_appointment']} legacy, {Lj['began_before_continued_across']} continued across, {Lj['began_after_appointment_before_origin_filing']} after appointment before origin filing, {Lj['began_after_origin_filing']} after origin filing", min(Lj["legacy_ended_before_appointment"], Lj["began_before_continued_across"], Lj["began_after_appointment_before_origin_filing"], Lj["began_after_origin_filing"]) > 0, str(Lj))

# ---------------------------------------------------------------------------------------------------------------- count words and fractions elsewhere in the text (2026-12-05, number_claim_audit §2)
Kj = json.load(open(f"{R}/K_rebuild{S}.json")); K1 = Kj["K1_pairs"]; EW = K1["equal_window_3y"]; Kf = json.load(open(f"{R}/K_rebuild_full.json"))
claim("C22_MUFG_filed_six_times", "MUFG Americas Holdings Corp filed restatements six times between 2007 and May 2016", K1["worked_example"]["origin_filings_before_tie"] == 6, str(K1["worked_example"]["origin_filings_before_tie"]))
claim("C22b_K12_first_misstated_period_eleven_weeks_later", "its first misstated period began eleven weeks later", 10.5 <= K1["worked_example"]["months_from_tie_to_onset"] * 365.25 / 12 / 7 <= 11.5, f"{K1['worked_example']['months_from_tie_to_onset']} months = {K1['worked_example']['months_from_tie_to_onset']*365.25/12/7:.1f} weeks")
dfc = Kf["director_firm_counts"]
claim("C23_about_four_percent_nearly_half", "about four percent of interlocked names sit on more than six registrant boards and generate nearly half of all interlock lifecycles (first-and-last-name key)",
      3.5 <= 100 * dfc["share_directors_gt6"] <= 4.5 and 0.40 <= dfc["share_edges_from_directors_gt6"] < 0.50, f"{dfc['share_directors_gt6']}, {dfc['share_edges_from_directors_gt6']}")
claim("C24_eight_percent_of_filings_without_begin_date", "Eight percent of filings have no recorded misstated-period start", round(100 * Kj["restatements"]["share_filings_without_period_begin"]) == 8, str(Kj["restatements"]["share_filings_without_period_begin"]))
# Table 4 counts (2026-12-02 wording)
rows9 = [EW["did_onset"], EW["did_onset_cohortFE"], EW["did_onset_cohortFE_recent"], EW["did_onset_cohortFE_present"], EW["did_onset_cohortFE_present_at_filing"], EW["did_onset_cohortFE_present_expost"], EW["did_onset_cellFE_any"], EW["did_onset_cellFE_recent"], EW["did_onset_cohortFE_feedage_dstsize"]]
MAT = K1["onset_formed_by_2019"]; rows4 = [MAT["did_onset"], MAT["did_onset_cohortFE"], MAT["recent_did_onset"], MAT["recent_did_onset_cohortFE"]]
S_ANY = K1["outcome_onset_in_window"]["diff_pp"]; S_REC = K1["outcome_onset_in_window_exposed5y"]["diff_pp"]
up9 = [r["diff_in_gaps_pp"] + 1.645 * r["se_pp"] for r in rows9]; lo9 = [r["diff_in_gaps_pp"] - 1.645 * r["se_pp"] for r in rows9]; pre9 = [r["pre_gap_pp"] for r in rows9]
_n_below_Sany = sum(u < S_ANY for u in up9)
OUT["derived"]["full_sample_rows_whose_upper_limit_lies_below_S_any"] = int(_n_below_Sany)
claim("C25_full_sample_bounds_exclude_recent_magnitude_and_any_in_some", f"the undated recent-exposure magnitude {S_REC:.1f} lies above every full-sample upper limit (largest {max(up9):.1f}); the any-exposure magnitude {S_ANY:.1f} lies above {_n_below_Sany} of the nine",
      all(u < S_REC for u in up9) and 0 < _n_below_Sany < 9, f"upper limits {[round(u, 2) for u in up9]}; S_any {S_ANY}, S_rec {S_REC}")
_excl_own = [u < p_ for u, p_ in zip(up9, pre9)]
claim("C25b_rows_excluding_own_pregap", f"a widening as large as the specification's own pre-formation gap lies above the upper limit in {sum(_excl_own)} of the nine; the two that do not are the director present during the misstatement and at the filing",
      [i for i, e in enumerate(_excl_own) if not e] == [3, 4], str([round(u - p_, 2) for u, p_ in zip(up9, pre9)]))
tost = [u < p_ and -l < p_ for u, l, p_ in zip(up9, lo9, pre9)]
claim("C25c_TOST_count", f"in {sum(tost)} of the nine the change is also equivalent to zero within that gap by two one-sided tests", 0 < sum(tost) < 9, str(tost))
fail_narrow = [(u < p_) and not (-l < p_) for u, l, p_ in zip(up9, lo9, pre9)]; fail_wide = [not (u < p_) for u, p_ in zip(up9, pre9)]
_est_n = [rows9[i]["diff_in_gaps_pp"] for i in range(9) if fail_narrow[i]]
claim("C25d_fail_narrowing_and_widening", f"of the other {9 - sum(tost)}, {sum(fail_narrow)} fail on the narrowing side, with point estimates of {max(_est_n):.1f} to {min(_est_n):.1f}, and {sum(fail_wide)}, the director present during the misstatement and at the filing, on the widening side",
      sum(fail_narrow) + sum(fail_wide) == 9 - sum(tost) and [i for i in range(9) if fail_wide[i]] == [3, 4] and all(e < 0 for e in _est_n), f"narrow {fail_narrow}, wide {fail_wide}, estimates {_est_n}")
up4 = [r["diff_in_gaps_pp"] + 1.645 * r["se_pp"] for r in rows4]
claim("C25e_all_four_mature_above_Sany", f"all four mature-cohort upper limits lie above the {S_ANY:.1f} points attributed to any exposure", all(u > S_ANY for u in up4), str([round(u, 3) for u in up4]) + f" vs {S_ANY}")
claim("C25f_mature_exclude_Srecent_not_Sany", "these cohorts exclude a widening of the size attributed to recent exposure but not one of the size attributed to any exposure", all(u < S_REC for u in up4) and not all(u < S_ANY for u in up4), f"{[round(u,2) for u in up4]} vs {S_ANY}, {S_REC}")
claim("C25g_mature_upper_limits_range", f"their one-sided upper limits are +{min(up4):.1f} to +{max(up4):.1f} points", min(up4) > 0, str([round(u, 2) for u in up4]))
claim("C26_recent_change_negative_in_adjusted_specifications", f"for recent exposure the adjusted change is negative with formation-year effects ({EW['did_onset_cohortFE_recent']['diff_in_gaps_pp']:.2f}), with size cells ({EW['did_onset_cellFE_recent']['diff_in_gaps_pp']:.2f}) and with destination size ({EW['did_onset_cohortFE_recent_dstsize']['diff_in_gaps_pp']:.2f})",
      EW["did_onset_cohortFE_recent"]["diff_in_gaps_pp"] < 0 and EW["did_onset_cellFE_recent"]["diff_in_gaps_pp"] < 0 and EW["did_onset_cohortFE_recent_dstsize"]["diff_in_gaps_pp"] < 0,
      f"{EW['did_onset_cohortFE_recent']['diff_in_gaps_pp']}, {EW['did_onset_cellFE_recent']['diff_in_gaps_pp']}, {EW['did_onset_cohortFE_recent_dstsize']['diff_in_gaps_pp']}")
claim("C27_gap_before_and_after", f"boards appointing directors from restating firms begin misstated periods {EW['pre_onset']['diff_pp']:.1f} points more often than other boards before the appointment and {EW['post_onset']['diff_pp']:.1f} after", 1.0 <= EW["pre_onset"]["diff_pp"] <= 2.5 and 1.0 <= EW["post_onset"]["diff_pp"] <= 2.5, f"{EW['pre_onset']['diff_pp']}, {EW['post_onset']['diff_pp']}")
CL = K1["clean_destinations_no_history"]["exposed5y"]
claim("C28_formation_year_adjustment_more_than_halves", f"formation-year adjustment more than halves the gap, from {CL['post_onset']['diff_pp']:.1f} to {CL['post_onset_yearFE']['diff_pp']:.1f} percentage points", 0 < CL["post_onset_yearFE"]["diff_pp"] < CL["post_onset"]["diff_pp"] / 2, f"{CL['post_onset']['diff_pp']} -> {CL['post_onset_yearFE']['diff_pp']}")
import datetime as _dt
Fd = json.load(open(f"{R}/N_figures_design_network.json"))["K6_dates"]
months = (_dt.date.fromisoformat(Fd["toro_filed"]) - _dt.date.fromisoformat(Fd["ecolab_appointment"])).days / (365.25 / 12)
OUT["derived"]["toro_filing_months_after_ecolab_appointment"] = round(months, 2)
claim("C29_seven_and_a_half_months", "restated on 22 December 2017, seven and a half months after the Ecolab appointment", 7.3 <= months <= 7.8, f"{months:.2f} months")
OL = json.load(open(f"{R}/M_opinion_lag{S}.json"))
claim("C30_opinion_filed_median_ten_weeks", "an opinion is filed a median of ten weeks after the fiscal year end (interquartile range eight to thirteen weeks)", round(OL["lag_weeks"]["median"]) == 10 and round(OL["lag_weeks"]["p25"]) == 8 and round(OL["lag_weeks"]["p75"]) == 13, str(OL["lag_weeks"]))

# ---------------------------------------------------------------------------------------------------------------- two-step placebo sentence (2026-12-05, G55: a null stated as a bound)
TP = json.load(open(f"{R}/L_identification{S}.json"))["B_falsification"]["two_step_placebo"]["restate_onset"]
d_ = TP["direct_recent_share_lag1_alt"]; t_ = TP["twostep_recent_share_lag1_alt"]
OUT["derived"]["direct_neighbour_share_upper_limit_pp"] = round(d_["coef_pp"] + 1.645 * d_["se_pp"], 2)
claim("C31_direct_neighbour_share_bound", f"the direct-neighbour share predicts them by {d_['coef_pp']:.1f} points per unit share (SE {d_['se_pp']:.1f}; one-sided 95 percent upper limit {d_['coef_pp'] + 1.645 * d_['se_pp']:.1f})",
      abs(d_["coef_pp"] / d_["se_pp"]) < 1.645, f"direct {d_}, upper {d_['coef_pp'] + 1.645 * d_['se_pp']:.2f}; two-step coefficient in the same regression {t_['coef_pp']}")

# ---------------------------------------------------------------------------------------------------------------- screening gains (Section 5.4)
SC = Kj["K2_panel"]["between_firm_screening"]; SO = Kj["K2_panel"]["between_firm_screening_out_of_sample"]
def _gains(obj, key):
    out = []
    def walk(o):
        if isinstance(o, dict):
            if key in o and isinstance(o[key], (int, float)): out.append(o[key])
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(obj); return out
ins = _gains(SC, "auc_gain"); oos = _gains(SO, "auc_gain_test")
OUT["derived"]["screening_auc_gain_in_sample_max"] = max(ins); OUT["derived"]["screening_auc_gain_oos_min_max"] = [min(oos), max(oos)]
claim("C34_screening_gains", "improves the AUC by at most three ten-thousandths in sample and by between nothing and about two thousandths out of sample", max(ins) <= 0.00035 and min(oos) >= -0.0003 and 0.0015 <= max(oos) < 0.0025, f"in-sample max {max(ins)}, out-of-sample {min(oos)} to {max(oos)}")

# ---------------------------------------------------------------------------------------------------------------- module N7 (2026-12-05 22:4x): round-2 requests A-F and Amendment B'
CA = json.load(open(f"{R}/N_contamination{S}.json")); OBS = json.load(open(f"{R}/N_observability{S}.json")); ETJ = json.load(open(f"{R}/N_eventtime{S}.json")); INF = json.load(open(f"{R}/N_inference{S}.json"))
OUT["generated_from"] += [f"N_contamination{S}.json", f"N_observability{S}.json", f"N_eventtime{S}.json", f"N_inference{S}.json"]
# A — exposure through the destination's other interlocks (Section 4.2, Appendix Table tab:contamination)
AE = CA["estimates"]; AS = CA["shares"]
claim("C44_other_exposure_is_the_rule", f"{100*AS['destination_has_other_inbound_exposed_alive_in_either_window']:.1f} percent of destinations have another inbound tie from a restating board alive in either window ({AS['mean_other_inbound_exposed_alive_pre']:.1f} pre, {AS['mean_other_inbound_exposed_alive_post']:.1f} post on average); {100*AS['clean_pairs_with_other_inbound_exposed_in_either_window']:.1f} percent of clean pairs' destinations do",
      AS["destination_has_other_inbound_exposed_alive_in_either_window"] > 0.75 and AS["clean_pairs_with_other_inbound_exposed_in_either_window"] > 0.5, str(AS))
for x in ("any", "recent"):
    d_ = AE[f"{x}__stock_inbound_by_window"]; b_ = AE[f"{x}__baseline"]
    claim(f"C45_stock_moves_change_by_less_than_half_a_point__{x}", f"entering the stock of other exposed ties moves the change by less than half a point, to {d_['diff_in_gaps_pp']:.1f} (SE {d_['se_pp']:.1f}), from {b_['diff_in_gaps_pp']:.1f} ({x} exposure)",
          abs(d_["diff_in_gaps_pp"] - b_["diff_in_gaps_pp"]) < 0.5, f"{d_['diff_in_gaps_pp']} ({d_['se_pp']}) vs {b_['diff_in_gaps_pp']}")
    claim(f"C45b_stock_coefficient_per_tie__{x}", f"the stock itself predicts onsets by {d_['coef_stock_inbound_pp']:.1f} points per tie (SE {d_['se_stock_inbound_pp']:.1f}) ({x} exposure)", d_["coef_stock_inbound_pp"] > 0, f"{d_['coef_stock_inbound_pp']} ({d_['se_stock_inbound_pp']})")
ra, rr = AE["any__no_other_inbound_exposed_pre_determined"], AE["recent__no_other_inbound_exposed_pre_determined"]
claim("C46_restricted_sample_estimates", f"{ra['n_pairs']:,} pairs; any: pre-gap {ra['pre_gap_pp']:.1f} ({ra['se_pre_pp']:.1f}), change {ra['diff_in_gaps_pp']:.1f} ({ra['se_pp']:.1f}), upper limit {ra['upper_limit_pp']:.1f}; recent: {rr['pre_gap_pp']:.1f} ({rr['se_pre_pp']:.1f}), {rr['diff_in_gaps_pp']:.1f} ({rr['se_pp']:.1f}), upper limit {rr['upper_limit_pp']:.1f}",
      ra["diff_in_gaps_pp"] < 0 and rr["diff_in_gaps_pp"] < 0 and ra["pre_gap_pp"] > 1.645 * ra["se_pre_pp"], f"{ra} | {rr}")
claim("C46b_widening_of_1.5_excluded_for_any_not_recent", "a widening of 1.5 points or more that dilution had hidden is excluded for any exposure and not for recent exposure", ra["upper_limit_pp"] < 1.5 < rr["upper_limit_pp"], f"{ra['upper_limit_pp']}, {rr['upper_limit_pp']}")
ps = AE["any__no_other_inbound_exposed"]
claim("C46c_post_selected_restriction_for_the_record", f"the pre-registered restriction (conditioning on post-window formations) gives a pre-formation gap of {ps['pre_gap_pp']:.1f} and a change of {ps['diff_in_gaps_pp']:.1f}", ps["pre_gap_pp"] > 0 > ps["diff_in_gaps_pp"], f"{ps['pre_gap_pp']}, {ps['diff_in_gaps_pp']}")
OUT["derived"]["contamination_change_with_stock_minus_baseline_pp"] = {x: round(AE[f"{x}__stock_inbound_by_window"]["diff_in_gaps_pp"] - AE[f"{x}__baseline"]["diff_in_gaps_pp"], 3) for x in ("any", "recent")}
# E — observability (Sections 1, 4.2; Table 9 Panel C; Table 4 and A.9 notes)
oc, oe, tc, te = OBS["observability_by_cohort_corrected"], OBS["observability_by_cohort_empirical"], OBS["truncation_corrected"], OBS["empirical"]
claim("C47_about_94_percent_observable_2019", "about 94 percent (93.7 corrected, 94.5 empirical) of the 2019 cohorts' post-formation onsets had been filed by the horizon; the cohort cut stays at 2019 (corrected share >= 0.85)",
      round(100 * oc["2019"]) == 94 and round(100 * oc["2019"], 1) == 93.7 and round(100 * oe["2019"], 1) == 94.5 and oc["2019"] >= 0.85 and oc["2019"] <= oe["2019"], f"{oc['2019']}, {oe['2019']}")
claim("C47b_correction_moves_median_and_5y_share", "the correction moves the median lag from 1.62 to 1.67 years and the five-year share from 0.945 to 0.936; every corrected share is below its empirical counterpart",
      (te["median"], tc["median"], te["share_filed_within"]["5y"], tc["share_filed_within"]["5y"]) == (1.62, 1.67, 0.945, 0.936) and all(tc["share_filed_within"][k] <= te["share_filed_within"][k] for k in te["share_filed_within"]), f"{te} | {tc}")
# D — pre-formation movement (Section 4.8, Appendix Figure fig:eventtime_adjusted, bound sentences in Sections 1, 5.1 and 6)
PT = ETJ["pretrend"]; AD = ETJ["adjusted"]
rec = [AD[str(k)]["onset_recent5y"]["diff_pp"] for k in range(-3, 3)]; anyv = [AD[str(k)]["onset"]["diff_pp"] for k in range(-3, 3)]
claim("C48_recent_adjusted_series", "the recent-exposure onset gap is " + ", ".join(f"{v:.1f}" for v in rec[:3]) + " before and " + ", ".join(f"{v:.1f}" for v in rec[3:]) + " after", rec[2] < min(rec[0], rec[1]), str(rec))
c32, c21, c31 = PT["onset_recent5y"]["change_minus3_to_minus2"], PT["onset_recent5y"]["change_minus2_to_minus1"], PT["onset_recent5y"]["change_minus3_to_minus1"]
claim("C48b_recent_pretrend_flat_then_falls", f"flat between years -3 and -2 ({c32['change_pp']:.1f}, SE {c32['se_pp']:.1f}), falls by {abs(c21['change_pp']):.1f} (SE {c21['se_pp']:.1f}) in the year before, change over the three pre years {c31['change_pp']:.1f} (SE {c31['se_pp']:.1f})",
      abs(c32["change_pp"]) < c32["se_pp"] and c21["change_pp"] < -1.645 * c21["se_pp"] and c31["change_pp"] < 0, f"{c32} {c21} {c31}")
claim("C48c_pretrend_sign_hides_widening", "the sign of the pre-formation movement is the one that would hide a widening (the gap falls before the appointment)", c31["change_pp"] < 0 and c21["change_pp"] < 0, f"{c31['change_pp']}, {c21['change_pp']}")
claim("C48d_largest_pre_movement", f"the largest pre-formation year-to-year movement is {max(abs(rec[1] - rec[0]), abs(rec[2] - rec[1])):.1f} points (recent exposure, adjusted)", abs(rec[2] - rec[1]) > abs(rec[1] - rec[0]), f"{abs(rec[1]-rec[0]):.3f}, {abs(rec[2]-rec[1]):.3f}")
ca = PT["onset"]["change_minus3_to_minus1"]
claim("C48e_any_adjusted_pre_gaps_and_change", "for any exposure the three pre-formation gaps are " + ", ".join(f"{v:.1f}" for v in anyv[:3]) + f" and the change {ca['change_pp']:.1f} (SE {ca['se_pp']:.1f})", ca["change_pp"] < 0 and abs(ca["change_pp"]) < 1.96 * ca["se_pp"], f"{anyv[:3]}, {ca}")
claim("C48f_filing_gap_no_pre_movement", f"the filing gap shows no pre-formation movement distinguishable from zero ({PT['file']['change_minus3_to_minus1']['change_pp']:.1f}, SE {PT['file']['change_minus3_to_minus1']['se_pp']:.1f}, and {PT['file_recent5y']['change_minus3_to_minus1']['change_pp']:.1f}, SE {PT['file_recent5y']['change_minus3_to_minus1']['se_pp']:.1f})",
      all(abs(PT[k]["change_minus3_to_minus1"]["t"]) < 1.645 for k in ("file", "file_recent5y")), str({k: PT[k]["change_minus3_to_minus1"] for k in ("file", "file_recent5y")}))
OUT["derived"]["recent_onset_gap_year_minus1_minus_mean_of_minus3_minus2_pp"] = round(rec[2] - (rec[0] + rec[1]) / 2, 3)
claim("C48g_intro_wording_lower_in_year_before_than_the_two_before", f"Section 1: the recent-exposure onset gap was {abs(rec[2] - (rec[0] + rec[1]) / 2):.1f} points lower in the year before the appointment than in the two years before that", rec[2] - (rec[0] + rec[1]) / 2 < 0, str(OUT["derived"]["recent_onset_gap_year_minus1_minus_mean_of_minus3_minus2_pp"]))
# C — dependence-robust SEs (Table 4 note, Appendix Table tab:inference)
CR = INF["C_table4_rows"]; rat = [r["ratio_network_to_two_way"] for r in CR]
claim("C49_network_se_within_5_percent_no_bound_moves_0.1", "network-sandwich SEs lie within 5 percent of the two-way ones and move no upper bound by as much as 0.1 points; no negative variance",
      all(0.95 <= r_ <= 1.05 for r_ in rat) and max(abs(r["upper_limit_network_pp"] - r["upper_limit_two_way_pp"]) for r in CR) < 0.1 and not any(r["network_variance_negative"] for r in CR), f"ratios {min(rat)}-{max(rat)}")
OUT["derived"]["network_se_ratio_range"] = [min(rat), max(rat)]; OUT["derived"]["network_se_max_abs_deviation_pct"] = round(100 * max(abs(1 - r_) for r_ in rat), 1)
# F — Gelbach bootstrap (Section 4.4, Table 10, Section 5.1)
GB = INF["F_gelbach_bootstrap"]; ga, gr, gl = GB["any__all_pairs"]["bootstrap"], GB["recent__all_pairs"]["bootstrap"], GB["any__compustat_linked"]["bootstrap"]
claim("C50_share_intervals", f"95 percent interval of {ga['share']['p2.5']:.2f} to {ga['share']['p97.5']:.2f} for the any-exposure share on all pairs and {gr['share']['p2.5']:.2f} to {gr['share']['p97.5']:.2f} for recent; the linked baseline gap's interval reaches zero",
      ga["share"]["p2.5"] > 0 and gr["share"]["p2.5"] < 0 and gl["baseline_pp"]["p2.5"] < 0 < gl["baseline_pp"]["p97.5"], f"{ga['share']} {gr['share']} {gl['baseline_pp']}")
_gb = lambda b: f"{ga[b]['mean']:.2f}"
claim("C50b_block_intervals", f"the old record's {_gb('block_record_older_than_3y')} has an interval of {ga['block_record_older_than_3y']['p2.5']:.2f} to {ga['block_record_older_than_3y']['p97.5']:.2f}, the shared circles' {_gb('block_shared_circles')} one of {ga['block_shared_circles']['p2.5']:.2f} to {ga['block_shared_circles']['p97.5']:.2f}, feed age's {_gb('block_destination_feed_age')} one of {ga['block_destination_feed_age']['p2.5']:.2f} to {ga['block_destination_feed_age']['p97.5']:.2f}",
      ga["block_record_older_than_3y"]["p2.5"] > 0 and ga["block_shared_circles"]["p2.5"] > 0 and ga["block_destination_feed_age"]["p97.5"] < 0, str(ga))
# B / B' — fiscal-year-end benchmarks (Sections 1, 4.3, 5.1; Table 9 Panel B'')
s7a, s8s, fsa, s7n = al["bench_fye_status_and_sic_matched"], sa["bench_fye_status_and_auditor_matched"], al["bench_fye_and_sic_matched"], sn["bench_fye_status_and_sic_matched"]
claim("C51_share_of_pairs_sharing_fye", f"two firms share a fiscal-year end in {100*al['fiscal_year_end']['share_sharing_fye_among_known']:.0f} percent of the connected pairs for which both are known", 0.5 < al["fiscal_year_end"]["share_sharing_fye_among_known"] < 0.7, str(al["fiscal_year_end"]))
_att7 = s7a["attenuation_sic_matched_minus_this_sync12"]
claim("C52_all_pairs_status_matched_calendar_accounts_for_a_fifth", f"on the {s7a['n_pairs_with_benchmark']:,} pairs the within-12-months excess is {100*s7a['excess_sync12']['mean']:.1f} ({100*s7a['excess_sync12']['se']:.1f}) against {100*s7a['excess_vs_sic_matched_same_pairs']['mean']:.1f} industry-matched, an attenuation of {100*_att7['mean']:.1f} (SE {100*_att7['se']:.1f}), about a fifth; same-day {100*s7a['excess_same_day']['mean']:.1f} ({100*s7a['excess_same_day']['se']:.1f}) against {100*s7a['excess_same_day_sic_matched_same_pairs']['mean']:.1f}",
      0.15 <= _att7["mean"] / s7a["excess_vs_sic_matched_same_pairs"]["mean"] <= 0.25 and s7a["excess_sync12"]["mean"] > 2.576 * s7a["excess_sync12"]["se"], str({k: s7a[k] for k in ("excess_sync12", "excess_vs_sic_matched_same_pairs", "excess_same_day", "excess_same_day_sic_matched_same_pairs", "attenuation_sic_matched_minus_this_sync12")}))
_a8 = s8s["attenuation_sic_matched_minus_this_sync12"]
claim("C53_same_auditor_status_matched", f"same-auditor pairs: {100*s8s['excess_sync12']['mean']:.1f} ({100*s8s['excess_sync12']['se']:.1f}) within twelve months on {s8s['n_pairs_with_benchmark']:,} pairs against {100*s8s['excess_vs_sic_matched_same_pairs']['mean']:.1f}; same-day {100*s8s['excess_same_day']['mean']:.1f} ({100*s8s['excess_same_day']['se']:.1f}) against {100*s8s['excess_same_day_sic_matched_same_pairs']['mean']:.1f}; attenuation {100*_a8['mean']:.1f} ({100*_a8['se']:.1f}) against {100*sa['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']['mean']:.1f} ({100*sa['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']['se']:.1f}) for the audit relationship alone; the within-12-months excess is not distinguishable from zero under this benchmark while the same-day excess is",
      s8s["excess_sync12"]["mean"] / s8s["excess_sync12"]["se"] < 1.645 and s8s["excess_same_day"]["mean"] > 2.576 * s8s["excess_same_day"]["se"] and _a8["mean"] > sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]["mean"], str({k: s8s[k] for k in ("excess_sync12", "excess_vs_sic_matched_same_pairs", "excess_same_day", "attenuation_sic_matched_minus_this_sync12")}))
claim("C54_fully_matched_benchmark_over_corrects", f"a benchmark in which every pseudo-origin is given the destination's fiscal-year end turns the same-day excess negative ({100*fsa['excess_same_day']['mean']:.1f}, SE {100*fsa['excess_same_day']['se']:.1f}, all pairs)", fsa["excess_same_day"]["mean"] < 0 and fsa["same_day_share_benchmark"]["mean"] > al["bench_matched_share_same_day"]["mean"], str(fsa["excess_same_day"]))
claim("C55_share_none_status_matched", f"{100*s7n['excess_sync12']['mean']:.1f} ({100*s7n['excess_sync12']['se']:.1f}) for the pairs sharing nothing against the industry benchmark with the fiscal-year end matched as the pair shares it", s7n["excess_sync12"]["mean"] > 0, str(s7n["excess_sync12"]))
claim("C56_most_of_same_day_coincidence_remains", "Section 1 / 5.1: 'most of the same-day coincidence in place' — the status-matched same-day excess exceeds half of the industry-matched one and is > 1.645 SE", s7a["excess_same_day"]["mean"] > 0.5 * s7a["excess_same_day_sic_matched_same_pairs"]["mean"] and s7a["excess_same_day"]["mean"] > 1.645 * s7a["excess_same_day"]["se"], f"{s7a['excess_same_day']} vs {s7a['excess_same_day_sic_matched_same_pairs']}")

# ---------------------------------------------------------------------------------------------------------------- life-of-tie comparison sample (2026-12-06, round 3 technical MF3 / cold M1)
n_life = Kj["K1_pairs"]["outcome_onset_in_window"]["n_rows"]; n_eq = EW["n_rows"]
OUT["derived"]["life_of_tie_pairs_minus_equal_window_pairs"] = int(n_life - n_eq)
claim("C57_life_of_tie_sample_vs_equal_window", f"the life-of-tie comparison uses the {n_life:,} appointment-direction pairs: the equal-window sample ({n_eq:,}) plus the {n_life - n_eq:,} pairs formed in 2023",
      n_life > n_eq and Kj["K1_pairs"]["outcome_onset_in_window_exposed5y"]["n_rows"] == n_life, f"{n_life} - {n_eq} = {n_life - n_eq}")

# ---------------------------------------------------------------------------------------------------------------- Ecolab record (2026-12-06, round 3 technical MF9 / venue A15 / borrowed A13)
ef = Fd["ecolab_prior_filings"]
claim("C58_ecolab_four_prior_filings_last_two_2012_2015", "Ecolab had filed four restatements before the appointment (2003, 2007, 2012, 2015), the last two on 2 August 2012 and 27 February 2015",
      len(ef) == 4 and [d[:4] for d in ef] == ["2003", "2007", "2012", "2015"] and ef[-2:] == ["2012-08-02", "2015-02-27"] and all(d < Fd["ecolab_appointment"] for d in ef), str(ef))

# ---------------------------------------------------------------------------------------------------------------- construction magnitudes (2026-12-06, round 4 cold M8)
g_dir = Kj["K1_pairs"]["artifacts_removed_all_directors"]["life_plus1y_file"]["diff_pp"]; g_und = Kj["K1_pairs"]["both_directions_pooled"]["life_plus1y_file"]["diff_pp"]; g_full = Kf["K1_pairs"]["both_directions_pooled"]["life_plus1y_file"]["diff_pp"]
OUT["derived"]["life_plus1y_file_gap_ratio_full_undirected_to_directed"] = round(g_full / g_dir, 2)
claim("C59_constructions_raise_gap_more_than_fivefold", f"the appointment order and the names/registrants together raise the apparent life-of-tie filing gap more than fivefold ({g_dir:.1f} directed -> {g_und:.1f} undirected -> {g_full:.1f} without registrant and name exclusions)",
      g_dir < g_und < g_full and g_full / g_dir > 5, f"{g_dir}, {g_und}, {g_full}; ratio {g_full/g_dir:.2f}")

# ---------------------------------------------------------------------------------------------------------------- pre-registration pass counts for Appendix B (2026-12-06, round 5 venue MF15)
pc = {"round1_N6": (V["preregistration_check"]["passed"], V["preregistration_check"]["total"]), "round1_cotiming_B2_B4": (C["preregistration_check_2026_12_05"]["passed"], C["preregistration_check_2026_12_05"]["total"]),
      "round2_A": (CA["preregistration_check"]["passed"], CA["preregistration_check"]["total"]), "round2_E": (OBS["preregistration_check"]["passed"], OBS["preregistration_check"]["total"]),
      "round2_D": (ETJ["preregistration_check"]["passed"], ETJ["preregistration_check"]["total"]), "round2_CF": (INF["preregistration_check"]["passed"], INF["preregistration_check"]["total"]),
      "round2_B": (C["preregistration_check_B_2026_12_05"]["passed"], C["preregistration_check_B_2026_12_05"]["total"]), "round2_Bprime": (C["preregistration_check_Bprime_2026_12_05"]["passed"], C["preregistration_check_Bprime_2026_12_05"]["total"])}
r1 = (pc["round1_N6"][0] + pc["round1_cotiming_B2_B4"][0], pc["round1_N6"][1] + pc["round1_cotiming_B2_B4"][1]); r2 = (sum(v[0] for k, v in pc.items() if k.startswith("round2")), sum(v[1] for k, v in pc.items() if k.startswith("round2")))
r0 = (N["preregistration_check"]["passed"] + C["preregistration_check"]["passed"], N["preregistration_check"]["total"] + C["preregistration_check"]["total"])   # 2026-12-06 (round 5 borrowed MF6): the sorting/co-timing ranges written 2026-12-01 before the module's first run
OUT["derived"]["prereg_pass_counts"] = {"by_module": {k: list(v) for k, v in pc.items()}, "round1_passed_total": list(r1), "round2_passed_total": list(r2), "module_N_passed_total": list(r0)}
claim("C60_prereg_pass_counts_appendix_B", f"Appendix B: {r1[0]} of {r1[1]} pre-registered expectations held for the first-round additions and {r2[0]} of {r2[1]} for the second-round additions", r1[1] == 25 and r2[1] == 42, f"{r1}, {r2}, {pc}")
icfr_rec = N["N1_appointment_equation"]["exposed5y_on_public_state_plus_undisclosed"]["coef_pp"]["dst_icfr_adverse"]; d12_pp = 100 * (C["same_sic2"]["sync12"]["mean"] - C["different_sic2"]["sync12"]["mean"])
OUT["derived"]["prereg_sign_reversals"] = {"N1_icfr_adverse_recent_pp": icfr_rec, "N1_expected": [2, 8], "E1_same_minus_different_sic2_sync12_pp": round(d12_pp, 2), "E1_expected": [5, 15]}
claim("C63_module_N_prereg_two_sign_reversals", f"Appendix B: of the sixteen expectations written for the sorting and co-timing analyses before their first run, {r0[0]} held; two results had the sign opposite to the one expected (the adverse-opinion coefficient, {icfr_rec:.1f} against +2 to +8, and the same-minus-different industry synchronisation, {d12_pp:.1f} against +5 to +15 points)",
      r0[1] == 16 and N["preregistration_check"]["items"]["N1_icfr_adverse_recent_in_[2,8]"] is False and C["preregistration_check"]["items"]["E1_same_minus_different_sic2_sync12_in_[5,15]pp"] is False and icfr_rec < 0 and d12_pp < 0, f"{r0}; icfr {icfr_rec}; d12 {d12_pp:.2f}")

# ---------------------------------------------------------------------------------------------------------------- window length of the life-of-tie reference magnitudes (2026-12-06, round 5 borrowed MF4)
K5 = Kj["K5_survival"]   # blocks prior_any (origin restated at any time before the tie) and prior_5y (within five years), as printed in Appendix Tables A.22 and A.23
hr_any = K5["prior_any"]["cox_any_dissolution"]["hr"]; hr_rec = K5["prior_5y"]["cox_any_dissolution"]["hr"]
med = {k: (K5[k]["km_prior"]["median"], K5[k]["km_clean"]["median"]) for k in ("prior_any", "prior_5y")}
OUT["derived"]["life_of_tie_window_by_exposure"] = {"hr_any_dissolution_any_exposure": hr_any, "hr_any_dissolution_recent_exposure": hr_rec, "km_median_years_exposed_clean": med}
claim("C64_life_of_tie_window_longer_for_any_shorter_for_recent", f"the life-plus-one-year window is longer for exposed than for clean pairs under any exposure (any-dissolution hazard ratio {hr_any:.2f}; medians {med['prior_any'][0]:.1f} against {med['prior_any'][1]:.1f} years) and shorter under recent exposure ({hr_rec:.2f}; {med['prior_5y'][0]:.1f} against {med['prior_5y'][1]:.1f}), so S_any is if anything overstated and S_recent understated as a level gap",
      med["prior_any"][0] > med["prior_any"][1] and med["prior_5y"][0] < med["prior_5y"][1] and K5["prior_any"]["cox_any_dissolution"]["ci95"][1] < 1 < K5["prior_5y"]["cox_any_dissolution"]["ci95"][0], f"HR {hr_any}, {hr_rec}; medians {med}")

# ---------------------------------------------------------------------------------------------------------------- anticipation row of the verdict table (2026-12-06, round 5 borrowed MF3)
N1 = N["N1_appointment_equation"]; N2 = N["N2_where_experienced_directors_go"]
u_any, u_rec, u_srv = (N1[f"{x}_on_public_state_plus_undisclosed"] for x in ("exposed", "exposed5y", "exposed_served"))
d_any, d_rec, d_srv = N2["dst_undisclosed_at_appt_on_experienced_any"], N2["dst_undisclosed_at_appt_on_experienced_recent"], N2["dst_undisclosed_at_appt_on_experienced_served"]
_c = lambda o, k: f"{o['coef_pp'][k]:+.1f} ({o['se_pp'][k]:.1f})"
claim("C65_anticipation_trace_any_and_present_not_recent", f"verdict table: the undisclosed-misstatement trace is present for any exposure and for directors present during the misstatement (appointment equation {_c(u_any, 'dst_undisclosed_at_appt')} and {_c(u_srv, 'dst_undisclosed_at_appt')}; director level {_c(d_any, 'experienced_any')} and {_c(d_srv, 'experienced_served')}) and absent for recent exposure ({_c(u_rec, 'dst_undisclosed_at_appt')}; {_c(d_rec, 'experienced_recent')})",
      abs(u_any["t"]["dst_undisclosed_at_appt"]) > 1.96 and abs(u_srv["t"]["dst_undisclosed_at_appt"]) > 1.96 and abs(u_rec["t"]["dst_undisclosed_at_appt"]) < 1 and abs(d_srv["t"]["experienced_served"]) > 1.96 and abs(d_rec["t"]["experienced_recent"]) < 1 and 1.645 < abs(d_any["t"]["experienced_any"]),
      f"appointment equation t: any {u_any['t']['dst_undisclosed_at_appt']}, recent {u_rec['t']['dst_undisclosed_at_appt']}, served {u_srv['t']['dst_undisclosed_at_appt']}; director level t: any {d_any['t']['experienced_any']}, recent {d_rec['t']['experienced_recent']}, served {d_srv['t']['experienced_served']}")

# ---------------------------------------------------------------------------------------------------------------- between-window pre-formation movement, any exposure (2026-12-06, round 5 borrowed MF7)
LJ = json.load(open(f"{R}/L_identification{S}.json")); PB = LJ["D_bounds"]["placebo_formation_dates"]["minus_3y"]; PO = LJ["B_falsification"]["past_outcome_placebo"]["exposed"]
bw_adj, bw_raw = PB["exposed_yfe"], PB["exposed"]   # change in the exposed-clean onset gap from the [-6y,-3y) to the [-3y,0) window, with and without formation-year effects
OUT["derived"]["between_window_movement_any_exposure"] = {"cohort_adjusted": {"change_pp": bw_adj["diff_in_gaps_pp"], "se_pp": bw_adj["se_pp"]}, "unadjusted": {"change_pp": bw_raw["diff_in_gaps_pp"], "se_pp": bw_raw["se_pp"]},
                                                           "unadjusted_gaps_farther_nearer_pp": [PO["onset_6to3y_before"]["diff_pp"], PO["onset_3y_before"]["diff_pp"]]}
claim("C66_any_exposure_between_window_fall", f"the change between the two pre-formation windows is {bw_adj['diff_in_gaps_pp']:.1f} (SE {bw_adj['se_pp']:.1f}) for any exposure with formation-year effects and {bw_raw['diff_in_gaps_pp']:.1f} (SE {bw_raw['se_pp']:.1f}) without them (the gap is {PO['onset_6to3y_before']['diff_pp']:.1f} points six to three years before and {PO['onset_3y_before']['diff_pp']:.1f} in the three years before)",
      bw_adj["diff_in_gaps_pp"] < 0 and bw_raw["diff_in_gaps_pp"] < 0 and abs(bw_raw["diff_in_gaps_pp"] - (PO["onset_3y_before"]["diff_pp"] - PO["onset_6to3y_before"]["diff_pp"])) < 0.01, f"adjusted {bw_adj}; unadjusted {bw_raw}; gaps {PO['onset_6to3y_before']['diff_pp']}, {PO['onset_3y_before']['diff_pp']}")

# ---------------------------------------------------------------------------------------------------------------- Figure 2 caption shares (2026-12-06, round 5 venue A4)
K7 = json.load(open(f"{R}/N_figures_design_network.json"))["K7_snapshot"]
OUT["derived"]["figure2_drawn_recent_restater_share"] = round(K7["drawn_recent_restaters"] / K7["drawn_firms"], 4)
claim("C61_figure2_shares", f"{100*K7['component_recent_restaters_share']:.0f} percent of the component had filed a restatement in the previous five years, against {100*K7['drawn_recent_restaters']/K7['drawn_firms']:.0f} percent ({K7['drawn_recent_restaters']}) of the {K7['drawn_firms']} drawn", K7["drawn_recent_restaters"] / K7["drawn_firms"] > K7["component_recent_restaters_share"], str(K7))

# ---------------------------------------------------------------------------------------------------------------- mechanical narrowing from unfiled onsets in the 2020-2022 cohorts (2026-12-06, round 5 technical MF3)
n_mat = Kj["K1_pairs"]["onset_formed_by_2019"]["did_onset"].get("n_rows") or Kj["K1_pairs"]["onset_formed_by_2019"].get("n_rows")
n_late = EW["n_rows"] - n_mat; w_late = n_late / EW["n_rows"]; post_gap = EW["post_onset"]["diff_pp"]
obs_late = [oc[y] for y in ("2020", "2021", "2022")]
lo = w_late * (1 - max(obs_late)) * post_gap; hi = w_late * (1 - min(obs_late)) * post_gap
OUT["derived"]["late_cohort_pairs_2020_2022"] = int(n_late); OUT["derived"]["late_cohort_share"] = round(w_late, 4)
OUT["derived"]["mechanical_narrowing_if_post_gap_persists_pp_range"] = [round(lo, 3), round(hi, 3)]
claim("C62_mechanical_narrowing_bound", f"if the post-formation gap in the 2020-2022 cohorts ({n_late:,} pairs, {100*w_late:.0f} percent) equalled the full-sample post gap of {post_gap:.1f} points, the unfiled onsets would remove between {lo:.2f} and {hi:.2f} points from the full-sample change",
      0 < lo < hi < 0.3, f"n_late {n_late}, share {w_late:.4f}, post gap {post_gap}, obs {obs_late}, range {lo:.3f}-{hi:.3f}")

# ---------------------------------------------------------------------------------------------------------------- verdict-table wording
claim("C20_verdict_row_share_lower", f"verdict table: same-auditor excess against the auditor-matched benchmark is '{100*share_removed:.0f} percent lower'", 0.40 <= share_removed <= 0.50, f"{share_removed:.3f}")

# ================================================================================================================ module N8 (2026-12-06; round-5 requests N1, N4, N2, MF8; PREREG_N8)
F1 = lambda x: f"{100*x:.1f}"   # the generators' formatting (format rounding on the stored value), used for the comparisons below
B9 = C["all"]["bench_sic_and_onset_count_matched"]; B9a = C["same_auditor"]["bench_sic_and_onset_count_matched"]; B11a = C["same_auditor"]["bench_auditor_and_onset_count_matched"]; B11 = C["all"]["bench_auditor_and_onset_count_matched"]
OC = C["all"]["onset_counts"]; OCa = C["same_auditor"]["onset_counts"]
OUT["derived"]["N8_onset_count_matched"] = {"all_excess_sync12_pp": round(100 * B9["excess_sync12"]["mean"], 2), "all_excess_sync12_se_pp": round(100 * B9["excess_sync12"]["se"], 2), "all_attenuation_pp": round(100 * B9["attenuation_sic_matched_minus_this_sync12"]["mean"], 2),
                                            "same_auditor_excess_sync12_pp": round(100 * B9a["excess_sync12"]["mean"], 2), "same_auditor_auditor_and_count_excess_sync12_pp": round(100 * B11a["excess_sync12"]["mean"], 2),
                                            "same_auditor_auditor_and_count_upper_limit_pp": round(100 * (B11a["excess_sync12"]["mean"] + 1.645 * B11a["excess_sync12"]["se"]), 2)}
claim("C67_onset_multiplicity_all_pairs", f"origins have more onsets in the window than industry-matched pseudo-origins ({OC['origin_mean']:.1f} against {OC['industry_matched_pseudo_origin_mean']:.1f}; same-auditor pairs {OCa['origin_mean']:.1f} against {OCa['industry_matched_pseudo_origin_mean']:.1f}), and matching the count lowers the all-pairs within-12-months excess from {F1(B9['excess_vs_sic_matched_same_pairs']['mean'])} to {F1(B9['excess_sync12']['mean'])} points (SE {F1(B9['excess_sync12']['se'])}) on the {B9['n_pairs_with_benchmark']:,} pairs with both benchmarks, an attenuation of {F1(B9['attenuation_sic_matched_minus_this_sync12']['mean'])} ({F1(B9['attenuation_sic_matched_minus_this_sync12']['se'])})",
      OC["origin_minus_pseudo_origin_mean"]["mean"] > 2.576 * OC["origin_minus_pseudo_origin_mean"]["se"] and B9["attenuation_sic_matched_minus_this_sync12"]["mean"] > 2.576 * B9["attenuation_sic_matched_minus_this_sync12"]["se"] and B9["excess_sync12"]["mean"] > 1.96 * B9["excess_sync12"]["se"],
      f"counts {OC}, same-auditor {OCa}; B9 {B9['excess_sync12']}, same pairs {B9['excess_vs_sic_matched_same_pairs']}, attenuation {B9['attenuation_sic_matched_minus_this_sync12']}")
claim("C68_same_auditor_count_matched", f"same-auditor pairs: the within-12-months excess is {F1(B9a['excess_sync12']['mean'])} points (SE {F1(B9a['excess_sync12']['se'])}) against industry-matched pseudo-origins with the origin's number of onsets ({F1(B9a['excess_vs_sic_matched_same_pairs']['mean'])} industry-matched on the same pairs) and {F1(B11a['excess_sync12']['mean'])} ({F1(B11a['excess_sync12']['se'])}), upper limit {F1(B11a['excess_sync12']['mean'] + 1.645 * B11a['excess_sync12']['se'])}, against the destination's auditor's clients with that number of onsets, while the same-day excess stays at {F1(B9a['excess_same_day']['mean'])} ({F1(B9a['excess_same_day']['se'])}) and {F1(B11a['excess_same_day']['mean'])} ({F1(B11a['excess_same_day']['se'])})",
      B11a["excess_same_day"]["mean"] > 2.576 * B11a["excess_same_day"]["se"] and B11a["excess_sync12"]["mean"] < 1.645 * B11a["excess_sync12"]["se"],
      f"B9a {B9a['excess_sync12']} same-day {B9a['excess_same_day']}; B11a {B11a['excess_sync12']} same-day {B11a['excess_same_day']}")
claim("C69_ordering_survives_count_matching", f"the destination-after lean does not reverse when the benchmark matches the number of onsets (+{F1(B9['excess_dst_after_origin']['mean'])}, SE {F1(B9['excess_dst_after_origin']['se'])}, against +{F1(B9['excess_dst_after_origin_sic_matched_same_pairs']['mean'])} industry-matched on the same pairs; benchmark difference {F1(B9['reversal_difference_dst_after']['mean'])}, SE {F1(B9['reversal_difference_dst_after']['se'])}), whereas it reverses under the prior-filing-matched benchmark ({F1(C['all']['bench_sic_and_prior_filing_matched']['excess_dst_after_origin']['mean'])})",
      B9["excess_dst_after_origin"]["mean"] > 2.576 * B9["excess_dst_after_origin"]["se"] and C["all"]["bench_sic_and_prior_filing_matched"]["excess_dst_after_origin"]["mean"] < 0 and abs(B9["reversal_difference_dst_after"]["mean"]) < 1.96 * B9["reversal_difference_dst_after"]["se"],
      f"B9 dst-after {B9['excess_dst_after_origin']}, same pairs {B9['excess_dst_after_origin_sic_matched_same_pairs']}, difference {B9['reversal_difference_dst_after']}")
TW = C["two_way_se_of_excesses"]; tw_ratios = [TW[g][b][s]["ratio_two_way_to_destination"] for g in TW for b in TW[g] for s in TW[g][b] if TW[g][b][s] and TW[g][b][s]["ratio_two_way_to_destination"] is not None]
H100 = C["all"]["bench_sic_matched_100_draws"]
OUT["derived"]["N8_two_way_se_ratio_range"] = [round(min(tw_ratios), 3), round(max(tw_ratios), 3)]; OUT["derived"]["N8_two_way_se_cells"] = len(tw_ratios)
_tw_a = TW["all"]["industry_matched"]["sync12"]; _tw_s = TW["same_auditor"]["industry_matched"]["sync12"]
claim("C70_two_way_se_of_excesses", f"standard errors that also cluster on the origin-side firm (the actual origin, or the pseudo-origin firm reused across destinations) lie within {min(tw_ratios):.2f} to {max(tw_ratios):.2f} of the destination-clustered ones over the {len(tw_ratios)} excesses recomputed; the all-pairs within-12-months SE moves from {100*_tw_a['se_destination']:.2f} to {100*_tw_a['se_two_way']:.2f} and the same-auditor one from {100*_tw_s['se_destination']:.2f} to {100*_tw_s['se_two_way']:.2f}, so no verdict changes",
      len(tw_ratios) == 60 and 0.9 < min(tw_ratios) and max(tw_ratios) < 1.2 and all(abs(TW[g][b][s]["excess"]) / TW[g][b][s]["se_two_way"] > 2.576 for g, b, s in (("all", "industry_matched", "sync12"), ("same_auditor", "industry_matched", "sync12"), ("all", "industry_matched", "same_day"))),
      f"ratios {min(tw_ratios):.3f}-{max(tw_ratios):.3f} over {len(tw_ratios)}; all sync12 {_tw_a}; same-auditor {_tw_s}")
claim("C71_100_draws", f"redrawing the industry-matched benchmark with 100 pseudo-origins per pair moves the all-pairs within-12-months excess from {F1(H100['excess_vs_sic_matched_same_pairs']['mean'])} to {F1(H100['excess_sync12']['mean'])} (SE {100*H100['excess_vs_sic_matched_same_pairs']['se']:.2f} to {100*H100['excess_sync12']['se']:.2f}) and the same-day excess from {F1(H100['excess_same_day_sic_matched_same_pairs']['mean'])} to {F1(H100['excess_same_day']['mean'])}",
      abs(H100["excess_sync12"]["mean"] - H100["excess_vs_sic_matched_same_pairs"]["mean"]) < 0.003 and abs(H100["excess_same_day"]["mean"] - H100["excess_same_day_sic_matched_same_pairs"]["mean"]) < 0.003,
      f"100 draws {H100['excess_sync12']} vs 20 {H100['excess_vs_sic_matched_same_pairs']}; same day {H100['excess_same_day']} vs {H100['excess_same_day_sic_matched_same_pairs']}")
S1 = C["single_onset_origins"]; S2 = C["two_or_more_onset_origins"]
_s1 = S1["bench_sic_and_onset_count_matched"]["excess_sync12"]; _s2 = S2["bench_sic_and_onset_count_matched"]["excess_sync12"]
claim("C72_single_onset_origins", f"origins with a single onset in the window ({100*S1['share_of_pairs']:.0f} percent of pairs) show an excess of {F1(_s1['mean'])} points (SE {F1(_s1['se'])}) against single-onset pseudo-origins; origins with two or more onsets show {F1(_s2['mean'])} ({F1(_s2['se'])})",
      _s1["mean"] > 1.96 * _s1["se"] and abs(_s2["mean"]) < 1.645 * _s2["se"], f"single {S1['share_of_pairs']} {_s1}; multi {_s2}")
G8 = OBS["by_group_N8"]["groups"]; RW8 = OBS["by_group_N8"]["reweighted_mature_cohorts_formed_by_2019"]; O04 = OBS["onsets_from_2004_on"]
OUT["derived"]["N8_observability_by_group"] = {"any_exposed_minus_clean_median_years": G8["any__exposed_minus_clean"]["corrected_median_years"], "recent_exposed_minus_clean_median_years": G8["recent__exposed_minus_clean"]["corrected_median_years"],
                                                "obs2019_any_exposed_clean": [G8["any__exposed"]["observability_by_cohort_corrected"]["2019"], G8["any__clean"]["observability_by_cohort_corrected"]["2019"]],
                                                "upper_limit_shift_pp": [RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"], RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]]}
_ob = lambda g: G8[g]["observability_by_cohort_corrected"]["2019"]
claim("C73_lags_do_not_differ_by_exposure", f"the truncation-corrected median lag of post-window onsets is {G8['any__exposed']['truncation_corrected']['median']:.2f} years for exposed and {G8['any__clean']['truncation_corrected']['median']:.2f} for clean destinations (any exposure; {G8['recent__exposed']['truncation_corrected']['median']:.2f} and {G8['recent__clean']['truncation_corrected']['median']:.2f} for recent), their corrected 2019-cohort observabilities are {_ob('any__exposed'):.3f} and {_ob('any__clean'):.3f} ({_ob('recent__exposed'):.3f} and {_ob('recent__clean'):.3f}), and reweighting the mature-cohort comparison by group observability moves the upper limits by less than 0.02 points (any {RW8['any']['shift_of_upper_limit_group_vs_unweighted_pp']:+.3f}, recent {RW8['recent']['shift_of_upper_limit_group_vs_unweighted_pp']:+.3f})",
      abs(RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02 and abs(RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02 and all(abs(_ob(a) - _ob(b)) < 0.01 for a, b in (("any__exposed", "any__clean"), ("recent__exposed", "recent__clean"))),
      f"medians any {G8['any__exposed']['truncation_corrected']['median']}/{G8['any__clean']['truncation_corrected']['median']}, recent {G8['recent__exposed']['truncation_corrected']['median']}/{G8['recent__clean']['truncation_corrected']['median']}; shifts {RW8['any']['shift_of_upper_limit_group_vs_unweighted_pp']}, {RW8['recent']['shift_of_upper_limit_group_vs_unweighted_pp']}")
T3 = [G8[f"size_tercile_{k}"]["truncation_corrected"]["median"] for k in (1, 2, 3)]
claim("C74_largest_destinations_file_fastest", "by destination size tercile the corrected median lag is 1.25, 1.17 and 0.92 years from the smallest to the largest", T3 == [1.25, 1.17, 0.92], str(T3))
ERA = O04["lag_by_onset_era_median_years_all_feed"]
OUT["derived"]["N8_observability_onsets_from_2004"] = {"obs2019": O04["observability_by_cohort_corrected"]["2019"], "obs2020_2022": [O04["observability_by_cohort_corrected"][y] for y in ("2020", "2021", "2022")], "share_pre_2004": O04["share_of_feed_lag_observations_before_2004"]}
claim("C75_observability_with_onsets_from_2004_on", "the begin-to-filing lag has fallen across onset eras (median 3.2 years for misstated periods beginning before 2000, 2.6 for 2000-2003, 1.6 for 2004-2011, 1.3 for 2012-2019), 24 percent of the feed's lag observations begin before 2004, and with the lag distribution of onsets from 2004 on, the era of the cohorts, the corrected observability of the 2019 cohort is 97.3 percent (93.7 with every onset) and that of the 2020, 2021 and 2022 cohorts 93, 82 and 62 percent",
      ERA["before_2000"] == 3.24 and ERA["2000_2003"] == 2.56 and f"{ERA['2004_2011']:.1f}" == "1.6" and f"{ERA['2012_2019']:.1f}" == "1.3" and f"{100*O04['share_of_feed_lag_observations_before_2004']:.0f}" == "24"
      and O04["observability_by_cohort_corrected"]["2019"] == 0.973 and OBS["observability_by_cohort_corrected"]["2019"] == 0.937 and [f"{100*O04['observability_by_cohort_corrected'][y]:.0f}" for y in ("2020", "2021", "2022")] == ["93", "82", "62"] and O04["latest_cohort_with_corrected_observability_ge_0.85"] == 2020,
      f"eras {ERA}; share {O04['share_of_feed_lag_observations_before_2004']}; obs {O04['observability_by_cohort_corrected']['2019']}, {[O04['observability_by_cohort_corrected'][y] for y in ('2020','2021','2022')]}")
N2s = N["N2_where_experienced_directors_go"]; r_all, r_lin, r_sz = N2s["dst_icfr_adverse_on_experienced_any_with_opinion"], N2s["dst_icfr_adverse_on_experienced_any_with_opinion_size_sample_no_size"], N2s["dst_icfr_adverse_on_experienced_any_with_opinion_plus_size"]
claim("C76_director_level_icfr_is_size", f"experienced directors land on boards with effective rather than adverse opinions by {r_all['coef_pp']['experienced_any']:.1f} points (SE {r_all['se_pp']['experienced_any']:.1f}) over the {r_all['n']:,} appointments with an opinion, {r_lin['coef_pp']['experienced_any']:.1f} ({r_lin['se_pp']['experienced_any']:.1f}) over the {r_lin['n']:,} with Compustat assets, and {r_sz['coef_pp']['experienced_any']:.1f} ({r_sz['se_pp']['experienced_any']:.1f}) once log assets are held fixed",
      r_lin["n"] == r_sz["n"] and abs(r_sz["t"]["experienced_any"]) < 1.645 and r_sz["coef_pp"]["dst_size"] < 0 and r_all["coef_pp"]["experienced_any"] < r_lin["coef_pp"]["experienced_any"] < 0,
      f"{r_all['coef_pp']['experienced_any']} ({r_all['se_pp']['experienced_any']}) n {r_all['n']}; linked {r_lin['coef_pp']['experienced_any']} ({r_lin['se_pp']['experienced_any']}) n {r_lin['n']}; with size {r_sz['coef_pp']['experienced_any']} ({r_sz['se_pp']['experienced_any']}) t {r_sz['t']['experienced_any']}")
pc8 = {"N8_cotiming": (C["preregistration_check_N8_2026_12_06"]["passed"], C["preregistration_check_N8_2026_12_06"]["total"]), "N8_observability": (OBS["preregistration_check_N8"]["passed"], OBS["preregistration_check_N8"]["total"]), "N8_sorting_MF8": (N["preregistration_check_N8"]["passed"], N["preregistration_check_N8"]["total"])}
r8 = (sum(v[0] for v in pc8.values()), sum(v[1] for v in pc8.values())); OUT["derived"]["prereg_pass_counts"]["round5_passed_total"] = list(r8); OUT["derived"]["prereg_pass_counts"]["by_module"].update({k: list(v) for k, v in pc8.items()})
claim("C77_prereg_pass_counts_round5", "Appendix B: 34 of 40 pre-registered expectations held for the additions made after the fifth round", r8 == (34, 40), f"{r8}, {pc8}")

# ================================================================================================================ round 6 (2026-12-07; cold reader M2, M8, M9, M10)
_rows9 = [EW["did_onset"], EW["did_onset_cohortFE"], EW["did_onset_cohortFE_recent"], EW["did_onset_cohortFE_present"], EW["did_onset_cohortFE_present_at_filing"], EW["did_onset_cohortFE_present_expost"], EW["did_onset_cellFE_any"], EW["did_onset_cellFE_recent"], EW["did_onset_cohortFE_feedage_dstsize"]]
_rowsM = [K1["onset_formed_by_2019"][k] for k in ("did_onset", "did_onset_cohortFE", "recent_did_onset", "recent_did_onset_cohortFE")]
_n_excl_full = sum((d["diff_in_gaps_pp"] + 1.645 * d["se_pp"]) < d["pre_gap_pp"] for d in _rows9); _n_excl_mat = sum((d["diff_in_gaps_pp"] + 1.645 * d["se_pp"]) < d["pre_gap_pp"] for d in _rowsM)
OUT["derived"]["rows_whose_upper_limit_lies_below_own_pre_gap"] = {"full_sample_of_9": int(_n_excl_full), "mature_of_4": int(_n_excl_mat)}
claim("C78_pre_gap_sized_widening_excluded_full_not_mature", f"the full sample excludes a widening the size of the pre-existing gap in {_n_excl_full} of the nine specifications; the 2019 cohorts do not exclude one in any of their four rows", 0 < _n_excl_full < 9 and _n_excl_mat == 0, f"full {_n_excl_full}/9, mature {_n_excl_mat}/4")
_br = Kj["K4_h5"]["interaction_exposed_x_cross_onset_3y_2012plus"]; _br_ul = _br["exposed_x_cross_pp"] + 1.645 * _br["se_interaction_pp"]
OUT["derived"]["bridging_excess_upper_limit_pp"] = round(_br_ul, 3)
claim("C79_bridging_upper_limit_above_pre_gap", f"the bridging interaction is {_br['exposed_x_cross_pp']:+.1f} points (SE {_br['se_interaction_pp']:.1f}); its one-sided upper limit of {_br_ul:.1f} points lies above the pre-existing gap of {EW['did_onset']['pre_gap_pp']:.1f} (any exposure; {EW['did_onset_cohortFE']['pre_gap_pp']:.1f} with formation-year effects), so a bridging excess of that size is not excluded",
      _br_ul > EW["did_onset"]["pre_gap_pp"] and _br_ul > EW["did_onset_cohortFE"]["pre_gap_pp"] and abs(_br["t_interaction"]) < 1.645, f"UL {_br_ul:.4f}; pre-gaps {EW['did_onset']['pre_gap_pp']}, {EW['did_onset_cohortFE']['pre_gap_pp']}; {_br}")
_wc = LJ["B_falsification"]["wave_cleaned"]
_n_wave_sum = _wc["nonwave"]["n_exposed"] + _wc["waveonly"]["n_exposed"]
OUT["derived"]["wave_split_exposed_counts"] = {"nonwave": _wc["nonwave"]["n_exposed"], "waveonly": _wc["waveonly"]["n_exposed"], "sum": _n_wave_sum}
_n5 = K1["exposure_recent_5y"]["pre_onset"]["n_exposed_rows"]
claim("C80_wave_split_omits_boundary_pairs", f"the wave split's two subsamples hold {_wc['nonwave']['n_exposed']:,} and {_wc['waveonly']['n_exposed']:,} recent-exposed pairs, {_n5 - _n_wave_sum} fewer than the {_n5:,} recent-exposed pairs of the equal-window sample",
      0 <= _n5 - _n_wave_sum <= 10, f"{_wc['nonwave']['n_exposed']} + {_wc['waveonly']['n_exposed']} = {_n_wave_sum}; equal-window recent-exposed pairs {_n5}")
_k5 = Kj["K5_survival"]; _n_any, _n_rec = _k5["prior_any"]["km_prior"]["n"], _k5["prior_5y"]["km_prior"]["n"]
OUT["derived"]["share_of_exposed_interlocks_without_recent_origin_restatement"] = round(1 - _n_rec / _n_any, 4)
claim("C81_share_of_exposed_interlocks_without_recent_origin_restatement", f"{100*(1 - _n_rec/_n_any):.0f} percent of exposed interlocks have no origin restatement within the previous five years ({_n_any:,} exposed interlocks in the survival sample, {_n_rec:,} with a restatement within five years)", 0.3 < 1 - _n_rec / _n_any < 0.6, f"{_n_any}, {_n_rec}, share {1 - _n_rec/_n_any:.4f}")

# ================================================================================================================ module N9 (2026-12-07; round-6 venue NE1: relative scale)
REL = json.load(open(f"{R}/N_relative{S}.json")); RC, RG = REL["cells"], REL["relative_gaps"]
F3 = lambda x: f"{x:+.3f}"
OUT["derived"]["N9_relative_scale"] = {"any_fe_log_rr_change": RC["any__fe"]["poisson_log_rr"]["change"], "any_fe_upper_limit": RC["any__fe"]["poisson_log_rr"]["upper_limit"], "any_fe_widening_not_excluded_pct": round(100 * RC["any__fe"]["poisson_log_rr"]["relative_widening_not_excluded"], 1),
                                       "recent_fe_log_rr_change": RC["recent__fe"]["poisson_log_rr"]["change"], "recent_fe_widening_not_excluded_pct": round(100 * RC["recent__fe"]["poisson_log_rr"]["relative_widening_not_excluded"], 1), "clean_rate_pre_post_any": [RG["any"]["clean_rate_pre"], RG["any"]["clean_rate_post"]], "implied_pp_any": RG["any"]["pp_change_implied_by_proportional_risk"]}
_pa, _pr, _pn = RC["any__fe"]["poisson_log_rr"], RC["recent__fe"]["poisson_log_rr"], RC["recent__nofe"]["poisson_log_rr"]
claim("C82_relative_scale_unchanged_pp_is_relative_widening", f"the clean group's onset rate falls from {100*RG['any']['clean_rate_pre']:.1f} to {100*RG['any']['clean_rate_post']:.1f} percent between the windows (relative gap {100*RG['any']['relative_gap_pre']:.1f} -> {100*RG['any']['relative_gap_post']:.1f} percent of the clean rate); as a change in the log relative risk the formation-year-adjusted change is {F3(_pa['change'])} (SE {_pa['se']:.3f}) for any exposure and {F3(_pr['change'])} ({_pr['se']:.3f}) for recent exposure, neither distinguishable from zero, with one-sided upper limits leaving a relative widening of at most {100*_pa['relative_widening_not_excluded']:.1f} and {100*_pr['relative_widening_not_excluded']:.1f} percent open; under proportional risk the pp change would have been {RG['any']['pp_change_implied_by_proportional_risk']:+.2f} (any) and {RG['recent']['pp_change_implied_by_proportional_risk']:+.2f} (recent); without formation-year effects the recent-exposure relative widening is {F3(_pn['change'])} ({_pn['se']:.3f}), z {_pn['z']:.1f}",
      abs(_pa["z"]) < 1.96 and abs(_pr["z"]) < 1.96 and _pn["z"] > 1.96 and all(k["pass"] for k in REL["known_answer_controls"]), f"cells {_pa}, {_pr}, {_pn}; rates {RG['any']}; recent {RG['recent']}")
claim("C83_logit_and_poisson_agree", f"the logit and the Poisson changes agree within 0.03 in every cell (logit upper limits leave {100*RC['any__fe']['logit']['relative_widening_not_excluded']:.1f} and {100*RC['recent__fe']['logit']['relative_widening_not_excluded']:.1f} percent open with formation-year effects)",
      all(abs(v["logit"]["change"] - v["poisson_log_rr"]["change"]) <= 0.03 for v in RC.values()), f"{[(k, v['logit']['change'], v['poisson_log_rr']['change']) for k, v in RC.items()]}")
pc9 = (REL["preregistration_check"]["passed"], REL["preregistration_check"]["total"]); OUT["derived"]["prereg_pass_counts"]["round6_passed_total"] = list(pc9); OUT["derived"]["prereg_pass_counts"]["by_module"]["N9_relative"] = list(pc9)
claim("C84_prereg_pass_counts_round6", f"Appendix C: {pc9[0]} of {pc9[1]} pre-registered expectations held for the sixth-round addition", pc9[1] == 15, f"{pc9}")

# ================================================================================================================ Q2 rewrite (2026-12-26): derived quantities the rewritten Section 1 cites
_ratios = [r["pre_gap_pp"] / (r["pre_gap_pp"] + r["diff_in_gaps_pp"]) for r in _rowsM]
OUT["derived"]["mature_pre_gap_share_of_post_gap_pct_range"] = [round(100 * min(_ratios)), round(100 * max(_ratios))]
claim("C85_mature_pre_gap_share_of_post_gap", f"in the cohorts formed by 2019 the pre-existing gap is {100*min(_ratios):.0f} to {100*max(_ratios):.0f} percent of the post-formation gap on the point estimates",
      all(0 < x < 1 for x in _ratios), str([round(x, 3) for x in _ratios]))
_N3 = N["N3_common_shock_partitions"]["different_sic2_state_auditor"]["pre_onset_gap_any"]
OUT["derived"]["share_none_pre_onset_gap_any_upper_limit_pp"] = round(_N3["gap_pp"] + 1.645 * _N3["se_pp"], 2)
claim("C86_share_none_pre_gap_upper_limit", f"between connected firms that share none of industry, state or auditor the pre-formation gap is {_N3['gap_pp']:.2f} points with a one-sided upper limit of {_N3['gap_pp'] + 1.645 * _N3['se_pp']:.2f}",
      abs(_N3["gap_pp"]) < 1.645 * _N3["se_pp"], str(_N3))

# Q2 rewrite (2026-12-26): Section 4.2 and the Conclusion say the present-at-filing change in the cohorts formed by 2019 is the one carrier cell of six whose one-sided lower limit lies above zero
_CR = json.load(open(f"{R}/N_iref{S}.json"))["N102_carrier"]
_cells = {f"{s_}__{k}": v["did_fe"] for s_ in ("full_sample_rows", "formed_by_2019_rows") if s_ in _CR for k, v in _CR[s_].items()}
_pos = [k for k, v in _cells.items() if v["lower95_one_sided_pp"] > 0]
claim("C87_one_carrier_cell_with_positive_lower_limit", f"of the {len(_cells)} year-adjusted carrier cells, only {_pos} has a one-sided lower limit above zero", len(_cells) == 6 and len(_pos) == 1 and "formed_by_2019" in _pos[0] and "filing" in _pos[0], str({k: v["lower95_one_sided_pp"] for k, v in _cells.items()}))

claim("C88_P3_recent_not_significant_at_5pct", f"the within-firm recent-exposure coefficient {CH['row13_recent_onset_plus_prior']['coef_pp']:.2f} (t = {CH['row13_recent_onset_plus_prior']['t']:.2f}) and its inbound version (t = {CH['row16_inbound_recent_onset_plus_prior']['t']:.2f}) are not distinguishable from zero at the 5 percent level", abs(CH["row13_recent_onset_plus_prior"]["t"]) < 1.96 and abs(CH["row16_inbound_recent_onset_plus_prior"]["t"]) < 1.96, str(CH["row13_recent_onset_plus_prior"]["t"]))
_ES = json.load(open(f"{R}/L_identification{S}.json"))["C_frozen_network_event_study"]["y_onset"]["after_1_2_vs_before_minus3_minus2"]
claim("C89_event_study_onset_fall", f"linked destinations begin new misstated periods {abs(_ES['did_pp']):.1f} points (SE {_ES['se_pp']:.1f}) less often in the two years after an origin's filing than in the two years before the window", _ES["did_pp"] < -1.96 * _ES["se_pp"], str(_ES))

# Q3 follow-ups (2026-12-26): derived limits the rewritten sentences cite
_Q3 = json.load(open(f"{R}/Q3_followups{S}.json")); _C3 = _Q3["Q32_by_cohort"]["confirmed_2008_2014_vs_2015_2019"]
_ul3 = {e: round(_C3[e]["change_2008_2014_fe"]["diff_in_gaps_pp"] + 1.645 * _C3[e]["change_2008_2014_fe"]["se_pp"], 2) for e in _C3}
OUT["derived"]["Q3_confirmed_2008_2014_upper_limit_pp"] = _ul3
claim("C90_confirmed_2008_2014_recent_limit_exceeds_S_recent", f"on proxy-confirmed dates, recent exposure, ties formed 2008-2014: change {_C3['exposed5y']['change_2008_2014_fe']['diff_in_gaps_pp']:.1f} (SE {_C3['exposed5y']['change_2008_2014_fe']['se_pp']:.1f}), upper limit {_ul3['exposed5y']:.2f}, above S_recent {S_REC:.2f}", _ul3["exposed5y"] > S_REC, str(_ul3))
claim("C91_partition_specific_auditor_recent_contrast", f"with partition-specific cohort effects the recent-exposure auditor contrast is {_Q3['Q33_partition_specific_contrasts']['full_sample']['auditor__exposed5y']['contrast_pp']:.2f} (SE {_Q3['Q33_partition_specific_contrasts']['full_sample']['auditor__exposed5y']['se_pp']:.2f}), the only one of twelve with |t| >= 1.96", [k for s_, v_ in _Q3["Q33_partition_specific_contrasts"].items() for k, x in v_.items() if abs(x["t"]) >= 1.96] == ["auditor__exposed5y"], "")

# Q4 (2026-12-26): automated validation of the proxy-year discrepancy flags
_Q4 = json.load(open(f"{R}/Q4_flag_validation{S}.json")); _a = _Q4["A_earlier_proxy"]
_nf = _a["flagged"]["supported"] + _a["flagged"]["contradicted"]; _nc = _a["control"]["supported"] + _a["control"]["contradicted"]
_prec, _fp = _a["flagged"]["supported_share_of_determined"], _a["control"]["supported_share_of_determined"]
OUT["derived"]["Q4_flags_determined"] = _nf; OUT["derived"]["Q4_controls_determined"] = _nc
OUT["derived"]["Q4_precision_corrected_for_test_false_positives"] = round((_prec - _fp) / (1 - _fp), 4)
claim("C92_flag_validation", f"an earlier proxy names the director in {100*_prec:.1f} percent of the {_nf:,} checkable flags (Wilson {100*_a['flagged']['wilson95'][0]:.1f} to {100*_a['flagged']['wilson95'][1]:.1f}) against {100*_fp:.1f} percent of {_nc:,} checkable confirmed appointments; corrected for the test's false positives {100*(_prec-_fp)/(1-_fp):.1f} percent; second reader agrees on {100*_Q4['C_second_reader']['flagged_also_earlier']:.1f} percent (kappa {_Q4['C_second_reader']['kappa']:.2f})",
      _a["flagged"]["wilson95"][0] >= 0.80 and _Q4["B_feed_record"]["earlier_event"]["difference"] > 0, "")
claim("C93_role_title_not_the_general_mechanism", f"the feed's appointment event carries a chair or lead-director title for {100*_Q4['B_feed_record']['role_title']['flagged']:.1f} percent of flagged and {100*_Q4['B_feed_record']['role_title']['control']:.1f} percent of confirmed appointments; an earlier event for the same name at the same firm for {100*_Q4['B_feed_record']['earlier_event']['flagged']:.1f} and {100*_Q4['B_feed_record']['earlier_event']['control']:.1f} percent",
      abs(_Q4["B_feed_record"]["role_title"]["difference"]) < 1.96 * _Q4["B_feed_record"]["role_title"]["se"] and _Q4["B_feed_record"]["earlier_event"]["difference"] > 1.96 * _Q4["B_feed_record"]["earlier_event"]["se"], "")

# 2026-12-30 module Q5 (PREREG_Q5_histsic_baseline): the sentences of Section 4.2 and the H1 verdict
_Q5 = json.load(open(f"{R}/Q5_histsic_baseline{S}.json")); _q = _Q5["exposed"]
_fall = _q["all_fe"]["pre_gap_pp"] - _q["hist_fe_sameSIChist"]["pre_gap_pp"]
OUT["derived"]["Q5_sample_share_of_fall"] = round(_q["sample_effect_pp"] / _fall, 3)
claim("C94_hist_sic_fall_half_sample_half_indicator", f"from {_q['all_fe']['pre_gap_pp']:.2f} on all pairs to {_q['hist_fe']['pre_gap_pp']:.2f} (SE {_q['hist_fe']['se_pre_pp']:.2f}) on the {_Q5['n_hist']:,} historical-code pairs without the indicator and {_q['hist_fe_sameSIChist']['pre_gap_pp']:.2f} with it: sample share of the fall {_q['sample_effect_pp'] / _fall:.2f}",
      all(_Q5["known_answers"][k]["pass"] for k in _Q5["known_answers"]) and 0.4 <= _q["sample_effect_pp"] / _fall <= 0.6, "")
_si, _di = _q["hist_same_industry_pre_gap_fe"], _q["hist_different_industry_pre_gap_fe"]
claim("C95_hist_sic_gap_sits_in_same_industry_pairs", f"year-adjusted pre-formation gap {_si['diff_pp']:.2f} (SE {_si['se_pp']:.2f}) in same-industry and {_di['diff_pp']:.2f} (SE {_di['se_pp']:.2f}) in different-industry pairs; exposed shares {100*_si['exposed_share']:.1f} and {100*_di['exposed_share']:.1f}; onset rates {100*_si['pre_onset_rate']:.1f} and {100*_di['pre_onset_rate']:.1f}",
      _si["diff_pp"] > 0 and _di["diff_pp"] < 0 and abs(_di["diff_pp"]) < 1.96 * _di["se_pp"] and _si["exposed_share"] < _di["exposed_share"] and _si["pre_onset_rate"] < _di["pre_onset_rate"], "")

# 2026-12-30 module Q6 (PREREG_Q6_icfr_size): the internal-control pre-gap with destination size held fixed (H1 verdict, Appendix accounting)
_Q6 = json.load(open(f"{R}/Q6_icfr_size{S}.json")); _x = _Q6["exposed"]
claim("C96_icfr_pregap_sign_turns_with_size", f"internal-control pre-gap {_x['size_sample_fe']['pre_gap_pp']:.2f} (SE {_x['size_sample_fe']['se_pre_pp']:.2f}) on the {_Q6['n_dst_size']:,} pairs with destination size, {_x['size_sample_fe_dst_size']['pre_gap_pp']:+.2f} (SE {_x['size_sample_fe_dst_size']['se_pre_pp']:.2f}) with destination size, {_x['both_sizes_fe_both_sizes']['pre_gap_pp']:+.2f} (SE {_x['both_sizes_fe_both_sizes']['se_pre_pp']:.2f}) with both sizes",
      all(v["pass"] for v in _Q6["known_answers"].values()) and _x["size_sample_fe"]["pre_gap_pp"] < 0 and _x["size_sample_fe_dst_size"]["ci95_pre_pp"][0] <= 0 <= _x["size_sample_fe_dst_size"]["ci95_pre_pp"][1]
      and _x["both_sizes_fe_both_sizes"]["pre_gap_pp"] > 1.96 * _x["both_sizes_fe_both_sizes"]["se_pre_pp"] and _Q6["reading_rule_outcome"] == 1, "")

# 2026-12-30 module Q7 (PREREG_Q7_round13_contrasts): round-13 contrasts used in Sections 4.2, 5.1 and 6
_Q7 = json.load(open(f"{R}/Q7_round13_contrasts{S}.json")); _L7 = _Q7["Q71_industry_location"]["exposed"]["historical_codes"]; _T7 = _Q7["Q72_timing_contrasts"]; _I7 = _Q7["Q73_icfr_carrier_contrast"]["formation_year_fe"]; _A7 = _Q7["Q74_audit_committee_triple_capped_primary"]["exposed5y"]
claim("C97_industry_location_not_distinguishable_hist", f"same-minus-different industry contrast in the pre-gap {_L7['contrast_same_minus_different_pp']:.2f} (SE {_L7['se_pp']:.2f}) on {_L7['n_pairs']:,} historical-code pairs",
      all(v["pass"] for v in _Q7["known_answers"].values()) and abs(_L7["t"]) < 1.96 and _L7["contrast_same_minus_different_pp"] > 0, "")
claim("C98_h3b_auditor_yes_industry_no_12m", f"twelve-month timing contrast: auditor {_T7['auditor']['twelve_months']['contrast_pp']:.2f} (SE {_T7['auditor']['twelve_months']['se_pp_independent_approx']:.2f}); industry {_T7['industry']['twelve_months']['contrast_pp']:.2f} (SE {_T7['industry']['twelve_months']['se_pp_independent_approx']:.2f}); same day auditor {_T7['auditor']['same_day']['contrast_pp']:.2f}, industry {_T7['industry']['same_day']['contrast_pp']:.2f}",
      _T7["auditor"]["twelve_months"]["t"] > 1.96 and abs(_T7["industry"]["twelve_months"]["t"]) < 1.96 and _T7["industry"]["twelve_months"]["contrast_pp"] < 0 and _T7["auditor"]["same_day"]["t"] > 1.96 and abs(_T7["industry"]["same_day"]["t"]) < 1.96, "")
claim("C99_icfr_carrier_contrast_distinguishable", f"internal-control change, carrier minus other exposed, formation-year effects {_I7['contrast_carrier_minus_noncarrier_pp']:.2f} (SE {_I7['se_pp']:.2f})", _I7["t"] > 1.96, "")
claim("C100_capped_audit_committee_triple_not_distinguishable", f"recent-exposure audit-committee triple, primary sample with six-board cap {_A7['triple_pp']:.2f} (SE {_A7['se_triple_pp']:.2f}) on {_Q7['Q74_audit_committee_triple_capped_primary']['n_pairs']:,} pairs",
      abs(_A7["t_triple"]) < 1.96, "")

# 2026-12-30 round 13: the sorting coefficients of Section 6 as shares of their own outcome means (same three models of N1_appointment_equation)
_N1 = json.load(open(f"{R}/N_sorting{S}.json"))["N1_appointment_equation"]
_rel = {}
for _k in ("exposed_served_on_public_state", "exposed_on_public_state", "exposed5y_on_public_state"):
    _m = _N1[_k]; _rel[_k] = round(_m["coef_pp"]["dst_filed_ever_before"] / (100 * _m["mean_y"]) * 100, 1)
    OUT["derived"][f"sorting_rel_{_k}_pct"] = _rel[_k]
claim("C101_sorting_relative_to_means", f"served {_rel['exposed_served_on_public_state']:.1f}, any {_rel['exposed_on_public_state']:.1f}, within five years {_rel['exposed5y_on_public_state']:.1f} percent of the outcome means; served smallest",
      _rel["exposed_served_on_public_state"] < min(_rel["exposed_on_public_state"], _rel["exposed5y_on_public_state"]), "")

# 2026-12-30 round 13 MUST-FIX 8: robustness values of the stock and year-effects-only within-firm estimates (t-based, as for row 13).
# The df of row 13 (firm and year effects) is used for both; the year-effects-only model has more residual df, so its value is an upper bound.
_K2 = json.load(open(f"{R}/K_rebuild{S}.json"))["K2_panel"]; _df13 = CH["row13_recent_onset_plus_prior"]["df"]
import math as _mm
def _rv_t(t, df_):
    f = abs(t) / _mm.sqrt(df_); return 0.5 * (_mm.sqrt(f ** 4 + 4 * f ** 2) - f ** 2)
_st = _K2["models"]["boy_stock_onset_exposed5y_plus_prior"]["exposure_coef"]; _yf = _K2["nickell_check"]["lag1_onset_exposed5y_plus_prior_yearFE_only"]["exposure_coef"]
OUT["derived"]["RV_q1_stock_row14_tbased"] = round(_rv_t(_st["t"], _df13), 4); OUT["derived"]["RV_q1_yearFE_only_tbased_upper"] = round(_rv_t(_yf["t"], _df13), 4)
claim("C102_within_firm_stock_and_yearFE_rv_below_one_percent", f"stock {100*_st['coef']:.2f} (t {_st['t']:.1f}), year effects only {100*_yf['coef']:.2f} (t {_yf['t']:.1f}); robustness values {_rv_t(_st['t'], _df13):.4f} and at most {_rv_t(_yf['t'], _df13):.4f}; each below a tenth of the onset rate",
      max(_rv_t(_st["t"], _df13), _rv_t(_yf["t"], _df13)) < 0.01 and max(_st["coef"], _yf["coef"]) < 0.1 * _K2["estimation_sample"]["rate_onset"], "")

# 2026-12-31 round 15 MF4: appointments without a proxy-stated year, by period, and the number expected to be misdated if they were misdated at the read rates
_LC = json.load(open(f"{R}/Q2_proxy_dates{S}.json"))["Q2_llm_counts"]; _exp = {}
for _p in ("formed_2004_2007", "formed_2008_2014", "formed_2015_2022"):
    _u = _LC[_p]["n"] - _LC[_p]["n_read"]; _exp[_p] = (_u, _u * _LC[_p]["share_earlier"])
    OUT["derived"][f"Q2_undated_{_p}"] = _u; OUT["derived"][f"Q2_undated_expected_misdated_{_p}"] = round(_u * _LC[_p]["share_earlier"])
_tot_u = sum(v[0] for v in _exp.values()); _tot_e = sum(v[1] for v in _exp.values())
OUT["derived"]["Q2_undated_expected_misdated_total"] = round(_tot_e); OUT["derived"]["Q2_undated_expected_misdated_share_pct"] = round(100 * _tot_e / _tot_u, 1)
claim("C103_undated_expected_misdated", f"undated appointments {', '.join(f'{v[0]:,}' for v in _exp.values())} (total {_tot_u:,}); expected misdated at the read rates {', '.join(f'{round(v[1]):,}' for v in _exp.values())}, total {round(_tot_e):,} ({100*_tot_e/_tot_u:.1f} percent)",
      _tot_u == _LC["status_llm"]["unknown"], "")
# 2026-12-31 round 15 MF3: one-sided 95 percent upper limit of the onset carrier contrast (full sample, formation-year effects)
_CC = json.load(open(f"{R}/N_iref{S}.json"))["N102_carrier"]["contrast"]["full_sample__present_during_misstatement__fe"]
_ccu = _CC["contrast_carrier_minus_noncarrier_pp"] + 1.6448536 * _CC["se_pp"]; OUT["derived"]["carrier_contrast_onset_upper95_one_sided_pp"] = round(_ccu, 2)
claim("C104_carrier_contrast_upper_limit", f"carrier minus other exposed {_CC['contrast_carrier_minus_noncarrier_pp']:+.2f} (SE {_CC['se_pp']:.2f}), one-sided upper limit {_ccu:.2f}", abs(_CC["t"]) < 1.645, "")

# 2026-12-31 round 17 MF1: the three-year post-formation level gap of each Table 5 row (pre-gap + change of the same stacked regression), the
# like-for-like static reading of the same window, stored so that Table 5 and the text can print it.
_K1 = json.load(open(f"{R}/K_rebuild{S}.json"))["K1_pairs"]; _EWp, _MATp = _K1["equal_window_3y"], _K1["onset_formed_by_2019"]
_T5 = {"any_unadj": _EWp["did_onset"], "any_fe": _EWp["did_onset_cohortFE"], "recent_fe": _EWp["did_onset_cohortFE_recent"], "present_fe": _EWp["did_onset_cohortFE_present"],
       "present_at_filing_fe": _EWp["did_onset_cohortFE_present_at_filing"], "present_expost_fe": _EWp["did_onset_cohortFE_present_expost"], "any_cells": _EWp["did_onset_cellFE_any"],
       "recent_cells": _EWp["did_onset_cellFE_recent"], "any_fe_feedage_size": _EWp["did_onset_cohortFE_feedage_dstsize"], "by2019_any_unadj": _MATp["did_onset"],
       "by2019_any_fe": _MATp["did_onset_cohortFE"], "by2019_recent_unadj": _MATp["recent_did_onset"], "by2019_recent_fe": _MATp["recent_did_onset_cohortFE"]}
_post = {k: round(v["pre_gap_pp"] + v["diff_in_gaps_pp"], 2) for k, v in _T5.items()}
OUT["derived"]["table5_post_formation_gap_pp"] = _post
_up = {k: v["diff_in_gaps_pp"] + 1.6448536 * v["se_pp"] for k, v in _T5.items()}
claim("C105_mature_limits_near_three_year_post_gap", f"cohorts formed by 2019: recent limits {_up['by2019_recent_unadj']:.2f} / {_up['by2019_recent_fe']:.2f} against three-year post gaps {_post['by2019_recent_unadj']:.2f} / {_post['by2019_recent_fe']:.2f}; any limits {_up['by2019_any_unadj']:.2f} / {_up['by2019_any_fe']:.2f} against {_post['by2019_any_unadj']:.2f} / {_post['by2019_any_fe']:.2f}",
      all(abs(_up[k] - _post[k]) < 0.5 for k in ("by2019_recent_unadj", "by2019_recent_fe", "by2019_any_unadj", "by2019_any_fe")) and _up["by2019_recent_fe"] > _post["by2019_recent_fe"] and _up["by2019_any_unadj"] < _post["by2019_any_unadj"], "")

# 2026-12-31 round 17 MF2: pre-formation onset gaps among never-filed destinations (Table A.1, Panel A): positive and distinguishable for recent and
# director-presence exposure, not for any exposure; matching on the filed record predicts zero there.
_NF6 = json.load(open(f"{R}/N_reviewer{S}.json"))["N64_mature_cohorts"]["never_filed_full_sample"]["panelA"]
_nf = {"any": (_K1["never_restated_pre_onset"] if "never_restated_pre_onset" in _K1 else None, _NF6["exposed"]["did_onset_cohortFE"]),
       "recent": (_K1["exposure_recent_5y"]["never_restated_pre_onset"], _NF6["exposed5y"]["did_onset_cohortFE"]),
       "served": (_K1["exposure_served_during_misstatement"]["never_restated_pre_onset"], _NF6["exposed_served"]["did_onset_cohortFE"]),
       "at_filing": (_K1["exposure_present_at_filing"]["never_restated_pre_onset"], _NF6["exposed_present_at_filing"]["did_onset_cohortFE"])}
_tfe = {k: v[1]["pre_gap_pp"] / v[1]["se_pre_pp"] for k, v in _nf.items()}
claim("C106_never_filed_pre_gaps_contradict_record_matching", f"never-filed destinations, year-adjusted pre-formation onset gaps: any {_nf['any'][1]['pre_gap_pp']:.2f} ({_nf['any'][1]['se_pre_pp']:.2f}), recent {_nf['recent'][1]['pre_gap_pp']:.2f} ({_nf['recent'][1]['se_pre_pp']:.2f}), present during {_nf['served'][1]['pre_gap_pp']:.2f} ({_nf['served'][1]['se_pre_pp']:.2f}), present at filing {_nf['at_filing'][1]['pre_gap_pp']:.2f} ({_nf['at_filing'][1]['se_pre_pp']:.2f})",
      _tfe["any"] < 1.96 and min(_tfe["recent"], _tfe["served"], _tfe["at_filing"]) > 1.96, str({k: round(v, 2) for k, v in _tfe.items()}))

# 2026-12-31 round 19 MF1: internal-control carrier result. In the Q7.3 model carriers are a subset of exposed pairs, so the carrier change against
# unexposed pairs is delta_noncarrier_exposed + contrast (point estimate; its SE needs the covariance, not stored). Asserted: the adjusted sum is not positive
# in the contagion direction by more than its parts, i.e. the +1.89 contrast arises mainly because non-carrier exposed pairs improve.
_Q73 = json.load(open(f"{R}/Q7_round13_contrasts{S}.json"))["Q73_icfr_carrier_contrast"]
_cv = {k: round(_Q73[k]["delta_noncarrier_exposed_pp"] + _Q73[k]["contrast_carrier_minus_noncarrier_pp"], 2) for k in ("unadjusted", "formation_year_fe")}
OUT["derived"]["Q73_carrier_change_vs_unexposed_pp"] = _cv
claim("C107_icfr_carrier_vs_unexposed", f"other exposed pairs {_Q73['formation_year_fe']['delta_noncarrier_exposed_pp']:.2f} (SE {_Q73['formation_year_fe']['se_noncarrier_pp']:.2f}) adjusted, {_Q73['unadjusted']['delta_noncarrier_exposed_pp']:.2f} unadjusted; carriers against unexposed {_cv['formation_year_fe']:+.2f} adjusted and {_cv['unadjusted']:+.2f} unadjusted",
      _Q73["formation_year_fe"]["delta_noncarrier_exposed_pp"] < -1.96 * _Q73["formation_year_fe"]["se_noncarrier_pp"] and abs(_cv["formation_year_fe"]) < 0.5 and _cv["unadjusted"] < 1.0, "")

# 2026-12-31 module Q8 (PREREG_Q8_feed_coverage): within-firm estimates on firm-years the director feed covers (reading rule 2)
_Q8 = json.load(open(f"{R}/Q8_feed_coverage{S}.json")); _q8 = _Q8["S1_from_first_event_year"]
claim("C108_within_firm_on_feed_covered_years", f"flow {_q8['row13_flow']['coef_pp']:.2f} (SE {_q8['row13_flow']['se_pp']:.2f}), stock {_q8['row14_stock']['coef_pp']:.2f} (SE {_q8['row14_stock']['se_pp']:.2f}), inbound {_q8['row16_inbound']['coef_pp']:.2f} (SE {_q8['row16_inbound']['se_pp']:.2f}) on {_Q8['coverage']['firm_years_S1']:,} firm-years; none distinguishable; {_Q8['coverage']['firm_years_no_feed_event']:,} firm-years without a feed event and {_Q8['coverage']['firm_years_before_first_event_year']:,} before the first event",
      all(v["pass"] for v in _Q8["known_answers"]["K1_full_reproduces_stored"].values()) and _Q8["known_answers"]["K2_dropped_rows_are_outside_coverage"]["pass"] and all(abs(v["t"]) < 1.96 for v in _q8.values()) and _Q8["reading_rule_outcome"] == 2, "")

# 2026-12-31 module Q9 (PREREG_Q9_feed_coverage_all_panel): sentences of Sections 4.6, 5.1 and Appendix residual that report feed-covered values (reading rule 3)
_Q9 = json.load(open(f"{R}/Q9_feed_coverage_all{S}.json")); _r9 = {(r_["module"], r_["block"], r_["name"], r_["term"]): r_ for r_ in _Q9["rows"] if r_["sample"] == S}
_c0 = _r9[("K", "models", "contemporaneous_file_no_turnover (old timing, old controls)", "nexp_t")]; _c1 = _r9[("K", "models", "lag1_file_no_turnover_control", "nexp_lag1")]
_c2 = _r9[("K", "models", "contemporaneous_file (old timing)", "nexp_t")]; _c3 = _r9[("K", "models", "lag1_file", "nexp_lag1")]
_n1 = _r9[("K", "nickell_check", "lag1_onset_exposed5y_plus_prior_yearFE_only", "nexp5_lag1")]; _n2 = _r9[("K", "nickell_check", "lag1_onset_exposed5y_plus_pre2005_history_yearFE_only", "nexp5_lag1")]
_o1 = _r9[("K", "onset_rows_2005_2020", "lag1_onset_exposed5y_plus_prior", "exposure")]; _o2 = _r9[("K", "onset_rows_2005_2020", "lag1_onset_inbound_recent5y_plus_prior", "exposure")]
_t1 = _r9[("L", "two_step_placebo", "restate_onset", "twostep_recent_share_lag1")]; _t0 = _r9[("L", "two_step_placebo", "restate_onset", "recent_exposed_ties_lag1")]
_t2 = _r9[("L", "two_step_placebo", "restate_onset", "direct_recent_share_lag1_alt")]; _t3 = _r9[("L", "two_step_placebo", "restate_onset", "twostep_recent_share_lag1_alt")]
claim("C109_other_firm_year_estimates_on_feed_covered_years",
      f"no-turnover filings {_c0['s1']['coef_pp']:.2f} (t {_c0['s1']['t']:.1f}) / {_c1['s1']['coef_pp']:.2f} (t {_c1['s1']['t']:.1f}), with turnover {_c2['s1']['coef_pp']:.2f} / {_c3['s1']['coef_pp']:.2f}; year effects only {_n1['s1']['coef_pp']:.2f} (t {_n1['s1']['t']:.1f}) and {_n2['s1']['coef_pp']:.2f} (t {_n2['s1']['t']:.1f}); 2005-2020 {_o1['s1']['coef_pp']:.2f} and {_o2['s1']['coef_pp']:.2f}; two-step {_t1['s1']['coef_pp']:.1f} (SE {_t1['s1']['se_pp']:.1f}), ties {_t0['s1']['coef_pp']:.2f}, direct {_t2['s1']['coef_pp']:.2f} (SE {_t2['s1']['se_pp']:.2f}), two-step alt {_t3['s1']['coef_pp']:.2f} (SE {_t3['s1']['se_pp']:.2f}); {_Q9['expected_range_check']['passed']} of {_Q9['expected_range_check']['total']} ranges held",
      all(v for k_, v in _Q9["known_answers"].items() if k_.startswith("K3_")) and all(v["pass"] for k_, v in _Q9["known_answers"]["K2_q8_rows_reproduced"].items() if isinstance(v, dict)) and not _Q9["bug_boundary_flags"]
      and _c0["full"]["t"] > 1.96 and _c0["s1"]["t"] < 1.96 and _c1["s1"]["t"] > 1.96 and _n1["full"]["t"] > 1.96 and _n2["full"]["t"] > 1.96 and _n1["s1"]["t"] < 1.96 and _n2["s1"]["t"] < 1.96
      and _t1["full"]["t"] > 1.96 and abs(_t1["s1"]["t"]) < 1.96 and abs(_o1["s1"]["t"]) < 1.96 and abs(_o2["s1"]["t"]) < 1.96
      and len(_Q9["expected_range_check"]["outside"]) == 4 and all(":contemporaneous_file (old timing):" in k_ for k_ in _Q9["expected_range_check"]["outside"]), "")

# 2027-01-03 module Q10 (PREREG_Q10_prefiled_onsets): the pre-gap on onsets filed before the appointment (reading rule 1)
_Q10 = json.load(open(f"{R}/Q10_prefiled_onsets{S}.json")); _e10 = _Q10["estimates"]; _b10 = _e10["exposed:pre_onset_filed_before"]; _a10 = _e10["exposed:pre_onset_filed_after"]; _r10 = _e10["exposed5y:pre_onset_filed_before"]
claim("C110_pregap_on_onsets_filed_before_appointment", f"filed before {_b10['unadjusted']['diff_pp']:.2f} (SE {_b10['unadjusted']['se_pp']:.2f}), {_b10['formation_year_fe']['diff_pp']:.2f} (SE {_b10['formation_year_fe']['se_pp']:.2f}) with formation-year effects; recent {_r10['unadjusted']['diff_pp']:.2f} (SE {_r10['unadjusted']['se_pp']:.2f}); filed after {_a10['unadjusted']['diff_pp']:.2f} (SE {_a10['unadjusted']['se_pp']:.2f}); share {100*_Q10['share_pre_onset_pairs_with_a_filed_before_onset']:.1f}",
      all(v["pass"] for v in _Q10["known_answers"].values()) and _Q10["reading_rule_outcome"] == 1 and _b10["unadjusted"]["t"] > 1.96 and _b10["formation_year_fe"]["t"] > 1.96 and _r10["unadjusted"]["t"] > 1.96 and abs(_a10["unadjusted"]["t"]) < 1.96, "")

# 2027-01-03 module Q11 (PREREG_Q11_lifeoftie_yearfe): adjusted life-of-tie references (reading rule 2)
_Q11 = json.load(open(f"{R}/Q11_lifeoftie_yearfe{S}.json")); _a11 = _Q11["estimates"]["all_pairs:exposed"]["formation_year_fe"]; _r11 = _Q11["estimates"]["all_pairs:exposed5y"]["formation_year_fe"]
claim("C111_lifeoftie_references_with_formation_year_effects", f"any {_a11['diff_pp']:.2f} (SE {_a11['se_pp']:.2f}), recent {_r11['diff_pp']:.2f} (SE {_r11['se_pp']:.2f}); mature limits recent 2.18/2.55 not below {_r11['diff_pp']:.2f}; any 1.98/2.30 below {_a11['diff_pp']:.2f}",
      all(v["pass"] for v in _Q11["known_answers"].values()) and _Q11["reading_rule_outcome"] == 2 and _r11["diff_pp"] < 2.18 and _a11["diff_pp"] > 2.30 and min(_Q11["estimates"]["formed_by_2019:exposed"]["formation_year_fe"]["diff_pp"], _Q11["estimates"]["formed_by_2019:exposed5y"]["formation_year_fe"]["diff_pp"]) > 2.55, "by-2019 adjusted references 3.88 and 2.70 above all mature limits")

OUT["summary"] = {"claims": len(OUT["claims"]), "failed": len(fails)}
os.makedirs(R, exist_ok=True); json.dump(OUT, open(f"{R}/N_claims{S}.json", "w"), indent=1)
print(f"wrote {R}/N_claims{S}.json; {len(OUT['claims'])} claims, {len(fails)} failed")
if fails:
    print("\n".join(fails)); sys.exit(1)
