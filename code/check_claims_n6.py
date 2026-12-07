#!/usr/bin/env python3
"""
check_claims_n6.py — sentence-level claims of the Social Networks manuscript that rest on module N5/N6 (2026-12-05), each evaluated on the
result files and asserted before the sentence is allowed to stand (steering `manuscript_review_integrity.md` §2: counts, universals, orderings,
signs, shares and "a third"-type fractions are numbers; they are generated or asserted, never typed from memory). Derived quantities that the
prose cites (a difference of two excesses and its SE, a share removed, a share explained) are written to results_rebuild/N_claims{suffix}.json so
that audit_numbers_k.py and number_claim_audit.py can trace them. A failed assertion means the SENTENCE is narrowed, not the number.
Run from the repository root:  python code/check_claims_n6.py --suffix _art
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
claim("C1_a_third_of_same_auditor_excess_disappears", "a third of the same-auditor excess disappears when the benchmark firm is a client of the same auditor",
      0.28 <= share_removed <= 0.42, f"attenuation {sa['bench_auditor_matched']['attenuation_sic_matched_minus_this_sync12']} / SIC-matched excess {ex_sa_sic_same} = {share_removed:.3f} on the {sa['bench_auditor_matched']['n_pairs_with_benchmark']} pairs with both benchmarks")
ex_da_aud = da["bench_auditor_matched"]["excess_sync12"]
diff = ex_sa_aud["mean"] - ex_da_aud["mean"]; se_d = math.sqrt(ex_sa_aud["se"] ** 2 + ex_da_aud["se"] ** 2); t_d = diff / se_d
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_pp"] = round(100 * diff, 2)
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_se_pp"] = round(100 * se_d, 2)
OUT["derived"]["same_minus_different_auditor_excess_under_auditor_matched_t"] = round(t_d, 2)
claim("C2_same_auditor_remains_above_different_auditor", "the rest remains and exceeds the different-auditor excess under the same benchmark by about 1.4 standard errors",
      1.2 <= t_d <= 1.6 and diff > 0, f"diff {100*diff:.2f} pp, SE {100*se_d:.2f}, t {t_d:.2f} (independence SE)")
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
claim("C6_share_none_cotiming_excess_range_0.7_to_3.4", "a co-timing excess of 0.7 to 3.4 points, depending on the benchmark, in pairs sharing none of industry, state or auditor (eleven benchmarks: industry-matched, the eight alternative pools and the 100-draw benchmark)",
      f"{min(_sn_vals):.1f}" == "0.7" and f"{max(_sn_vals):.1f}" == "3.4" and len(_sn_vals) == 11, f"values {[round(v, 2) for v in _sn_vals]}")

att = sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]
OUT["derived"]["same_auditor_attenuation_pp"] = round(100 * att["mean"], 2); OUT["derived"]["same_auditor_attenuation_se_pp"] = round(100 * att["se"], 2)
claim("C1b_attenuation_precisely_estimated", "the same-auditor attenuation under the auditor-matched benchmark is precisely estimated (|t| > 3)", att["mean"] / att["se"] > 3, f"{100*att['mean']:.2f} ({100*att['se']:.2f})")
rd = al["bench_sic_and_prior_filing_matched"]["reversal_difference_dst_after"]
OUT["derived"]["all_pairs_dst_after_benchmark_difference_pp"] = round(100 * rd["mean"], 2); OUT["derived"]["all_pairs_dst_after_benchmark_difference_se_pp"] = round(100 * rd["se"], 2)
claim("C4b_reversal_difference_precise", "the prior-filing condition moves the benchmark's destination-after share by about 4 points (SE 0.3)", 3.5 <= 100 * rd["mean"] <= 4.5 and 100 * rd["se"] < 0.5, f"{100*rd['mean']:.2f} ({100*rd['se']:.2f})")
IC = V["N65_partition_contrasts_interaction"]["full_sample"]
OUT["derived"]["interaction_contrasts_full_sample"] = {k: {"pp": v["contrast_pp"], "se": v["se_pp"], "t": v["t"]} for k, v in IC.items()}
claim("C32_interaction_contrasts_text", "same-minus-different contrasts from one regression: industry 2.0 (SE 1.4) and auditor 3.7 (1.7) for any exposure; 3.1 (1.4) and 4.8 (1.5) for recent",
      (round(IC["sic2__pre_onset_gap_any"]["contrast_pp"], 1), round(IC["sic2__pre_onset_gap_any"]["se_pp"], 1), round(IC["auditor__pre_onset_gap_any"]["contrast_pp"], 1), round(IC["auditor__pre_onset_gap_any"]["se_pp"], 1),
       round(IC["sic2__pre_onset_gap_recent"]["contrast_pp"], 1), round(IC["sic2__pre_onset_gap_recent"]["se_pp"], 1), round(IC["auditor__pre_onset_gap_recent"]["contrast_pp"], 1), round(IC["auditor__pre_onset_gap_recent"]["se_pp"], 1)) == (2.0, 1.4, 3.7, 1.7, 3.1, 1.4, 4.8, 1.5),
      str({k: (v["contrast_pp"], v["se_pp"]) for k, v in IC.items() if "pre" in k}))
import math as _m
CH = json.load(open(f"{R}/L_identification{S}.json"))["D_bounds"]["cinelli_hazlett"]
def rv_from_r2(r2):
    f2 = r2 / (1 - r2); return 0.5 * (_m.sqrt(f2 ** 2 + 4 * f2) - f2)
rv13 = rv_from_r2(CH["row13_recent_onset_plus_prior"]["partial_R2_of_exposure"]); rv16 = rv_from_r2(CH["row16_inbound_recent_onset_plus_prior"]["partial_R2_of_exposure"])
OUT["derived"]["RV_q1_from_FWL_partial_R2_row13"] = round(rv13, 4); OUT["derived"]["RV_q1_from_FWL_partial_R2_row16"] = round(rv16, 4)
OUT["derived"]["RV_q1_from_FWL_partial_R2_note"] = "the FWL partial R2 of exposure is stored to 5 decimals (7e-05, 5e-05), so these values carry one significant figure"
claim("C33_RV_from_FWL_about_0.008_and_0.007", "robustness values of about 0.008 and 0.007 from the FWL partial R-squared (0.0068 and 0.0056 from the cluster-robust t statistic)",
      round(rv13, 3) == 0.008 and round(rv16, 3) == 0.007 and CH["row13_recent_onset_plus_prior"]["RV_q1"] == 0.0068 and CH["row16_inbound_recent_onset_plus_prior"]["RV_q1"] == 0.0056, f"{rv13:.4f}, {rv16:.4f}")

si = C["same_sic2"]["excess_vs_matched_sync12"]; up_si = si["mean"] + 1.645 * si["se"]
OUT["derived"]["same_industry_cotiming_excess_upper_limit_pp"] = round(100 * up_si, 2)
claim("C35_same_industry_cotiming_bound", "the same-industry co-timing excess (1.8, SE 2.0) has a one-sided upper limit of 5.2 points, above the all-pairs excess of 4.3, so it neither shows synchronisation nor excludes one as large as the all-pairs excess",
      round(100 * up_si, 1) == 5.2 and up_si > al["excess_vs_matched_sync12"]["mean"] and si["mean"] / si["se"] < 1.645, f"upper {100*up_si:.2f}; all-pairs {100*al['excess_vs_matched_sync12']['mean']:.2f}; t {si['mean']/si['se']:.2f}")

# ---------------------------------------------------------------------------------------------------------------- decomposition (Table 10)
D = V["N61_decomposition_pre_onset_gap"]
sh_any = [D["exposed__oldrecord_circles_feedage"]["gelbach"]["share_explained"], D["exposed__oldrecord_circles_feedage_size_linked"]["gelbach"]["share_explained"]]
sh_rec = [D["exposed5y__oldrecord_circles_feedage"]["gelbach"]["share_explained"], D["exposed5y__oldrecord_circles_feedage_size_linked"]["gelbach"]["share_explained"]]
OUT["derived"]["share_explained_any_exposure_pct_range"] = [round(100 * min(sh_any)), round(100 * max(sh_any))]
OUT["derived"]["share_explained_recent_exposure_pct_range"] = [round(100 * min(sh_rec)), round(100 * max(sh_rec))]
claim("C7_quarter_of_gap_all_pairs_third_linked", "observed sorting covariates account for a quarter of the 1.8-point any-exposure gap on all pairs (0.24) and a third of the 1.27-point gap among Compustat-linked destinations (0.31)",
      0.22 <= sh_any[0] <= 0.27 and 0.30 <= sh_any[1] <= 0.36 and round(D["exposed__oldrecord_circles_feedage_size_linked"]["gelbach"]["baseline_pp"], 2) == 1.27 and round(D["exposed__oldrecord_circles_feedage"]["gelbach"]["baseline_pp"], 2) == 1.81, f"shares {sh_any}; baselines {D['exposed__oldrecord_circles_feedage']['gelbach']['baseline_pp']}, {D['exposed__oldrecord_circles_feedage_size_linked']['gelbach']['baseline_pp']}")
claim("C7b_recent_exposure_14_to_22_pct", "14 to 22 percent for recent exposure", OUT["derived"]["share_explained_recent_exposure_pct_range"] == [14, 22], f"shares {sh_rec}")
claim("C7c_recent_not_quarter_to_third", "the 'quarter to a third' sentence is scoped to any exposure (recent exposure is below a quarter)", max(sh_rec) < 0.25, f"recent shares {sh_rec}")
g_any = D["exposed__record_circles_feedage"]["gelbach"]
claim("C8_record_at_appointment_overlaps_outcome", "holding the record at the appointment fixed removes most of the outcome (share > 1, residual negative)",
      g_any["by_block_share_of_baseline"]["record_at_appointment"] > 1 and g_any["full_pp"] < 0, f"share {g_any['by_block_share_of_baseline']['record_at_appointment']}, full {g_any['full_pp']}")
rb = D["pre_onset_rate_by_record"]
claim("C9_filing_rates_imply_overlap", "78 and 52 percent of destinations that filed in the previous 12 months / months 13-36 have a pre-window onset; 64 percent of pre-window onsets were filed before the appointment",
      round(100 * rb["filed_12m_1"]) == 78 and round(100 * rb["filed_13_36m_1"]) == 52 and round(100 * rb["share_of_pre_onsets_already_filed_before_appointment"]) == 64, f"{rb['filed_12m_1']}, {rb['filed_13_36m_1']}, {rb['share_of_pre_onsets_already_filed_before_appointment']}")
gc = D["exposed__oldrecord_circles_feedage"]["gelbach"]["by_covariate"]
claim("C10_exposed_pairs_less_often_same_industry", "exposed pairs are 8.5 points less often in the same industry", round(100 * gc["same_sic2"]["gamma_on_exposure"], 1) == -8.5, f"gamma {gc['same_sic2']['gamma_on_exposure']}")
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
claim("C18_mature_post_gaps_outside_circles_2.0_both", "outside shared industries and shared auditors the mature-cohort post gap is 2.0 (SE 0.8) in both partitions",
      round(PM["different_sic2"]["post_onset_gap_any"]["gap_pp"], 1) == 2.0 and round(PM["different_auditor"]["post_onset_gap_any"]["gap_pp"], 1) == 2.0, f"{PM['different_sic2']['post_onset_gap_any']['gap_pp']}, {PM['different_auditor']['post_onset_gap_any']['gap_pp']}")
NF = V["N64_mature_cohorts"]["never_filed_formed_by_2019"]["panelA"]; NFf = V["N64_mature_cohorts"]["never_filed_full_sample"]["panelA"]
claim("C19_mature_never_filed_within_prereg_band", "mature-cohort never-filed post gaps lie within -0.5/+1.5 of the full-sample values (all four exposure definitions)",
      all(-0.5 <= NF[e]["post_onset"]["diff_pp"] - NFf[e]["post_onset"]["diff_pp"] <= 1.5 for e in NF), str({e: round(NF[e]["post_onset"]["diff_pp"] - NFf[e]["post_onset"]["diff_pp"], 2) for e in NF}))

# ---------------------------------------------------------------------------------------------------------------- derived counts typed in the text (Section 4.5)
Lj = json.load(open(f"{R}/L_identification{S}.json"))["A_latent_exposure"]["latent_destination_episode_clocks"]
n_after = Lj["began_after_appointment_before_origin_filing"] + Lj["began_after_origin_filing"]
OUT["derived"]["latent_destination_episodes_began_after_appointment"] = int(n_after)
claim("C21_78_destination_episodes_began_after_the_director_arrived", "The 78 destination episodes that began after the director arrived", n_after == 78, f"{Lj['began_after_appointment_before_origin_filing']} + {Lj['began_after_origin_filing']} = {n_after}")
claim("C21b_episode_classes_sum_to_the_four_named_counts", "53 legacy, 68 continued across, 17 after appointment before origin filing, 61 after origin filing", (Lj["legacy_ended_before_appointment"], Lj["began_before_continued_across"], Lj["began_after_appointment_before_origin_filing"], Lj["began_after_origin_filing"]) == (53, 68, 17, 61), str(Lj))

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
claim("C25_full_sample_bounds_exclude_both_reference_magnitudes", "the undated magnitudes 2.27 and 6.17 lie above every full-sample upper limit", all(u < S_ANY for u in up9) and all(u < S_REC for u in up9), f"max upper {max(up9):.2f} < {S_ANY}")
claim("C25b_eight_of_nine_exclude_own_pregap", "a widening as large as the specification's own pre-formation gap lies above the upper limit in eight of the nine", sum(u < p_ for u, p_ in zip(up9, pre9)) == 8, str([round(u - p_, 2) for u, p_ in zip(up9, pre9)]))
tost = [u < p_ and -l < p_ for u, l, p_ in zip(up9, lo9, pre9)]
claim("C25c_five_of_nine_TOST", "in five of the nine the change is also equivalent to zero within that gap by two one-sided tests", sum(tost) == 5, str(tost))
fail_narrow = [(u < p_) and not (-l < p_) for u, l, p_ in zip(up9, lo9, pre9)]; fail_wide = [not (u < p_) for u, p_ in zip(up9, pre9)]
claim("C25d_three_fail_narrowing_one_widening", "of the other four, three fail on the narrowing side, with point estimates of -0.2 to -1.1, and one, the director present at the filing, on the widening side",
      sum(fail_narrow) == 3 and sum(fail_wide) == 1 and fail_wide[4] and all(-1.15 <= rows9[i]["diff_in_gaps_pp"] <= -0.15 for i in range(9) if fail_narrow[i]), f"narrow {fail_narrow}, wide {fail_wide}, estimates {[rows9[i]['diff_in_gaps_pp'] for i in range(9) if fail_narrow[i]]}")
up4 = [r["diff_in_gaps_pp"] + 1.645 * r["se_pp"] for r in rows4]
claim("C25e_three_of_four_mature_above_Sany_fourth_at_margin", "three of the four upper limits lie above 2.27 points and the fourth sits at it", sum(u > S_ANY + 0.01 for u in up4) == 3 and sum(abs(u - S_ANY) <= 0.01 for u in up4) == 1, str([round(u, 3) for u in up4]) + f" vs {S_ANY}")
claim("C25f_mature_exclude_Srecent_not_Sany", "these cohorts exclude a widening of the size attributed to recent exposure but not one of the size attributed to any exposure", all(u < S_REC for u in up4) and not all(u < S_ANY for u in up4), f"{[round(u,2) for u in up4]} vs {S_ANY}, {S_REC}")
claim("C25g_mature_upper_limits_2.3_to_2.9", "their one-sided upper limits are +2.3 to +2.9 points", round(min(up4), 1) == 2.3 and round(max(up4), 1) == 2.9, str([round(u, 2) for u in up4]))
claim("C26_two_specifications_turn_the_sign_recent", "the size-cell and the feed-age-and-size specifications are the two that turn the sign (recent exposure)",
      EW["did_onset_cohortFE_recent"]["diff_in_gaps_pp"] >= 0 and EW["did_onset_cellFE_recent"]["diff_in_gaps_pp"] < 0 and EW["did_onset_cohortFE_recent_dstsize"]["diff_in_gaps_pp"] < 0,
      f"{EW['did_onset_cohortFE_recent']['diff_in_gaps_pp']}, {EW['did_onset_cellFE_recent']['diff_in_gaps_pp']}, {EW['did_onset_cohortFE_recent_dstsize']['diff_in_gaps_pp']}")
claim("C27_about_two_points_before_and_after", "boards appointing directors from restating firms begin misstated periods about two points more often than other boards, both before and after", 1.5 <= EW["pre_onset"]["diff_pp"] <= 2.5 and 1.5 <= EW["post_onset"]["diff_pp"] <= 2.5, f"{EW['pre_onset']['diff_pp']}, {EW['post_onset']['diff_pp']}")
CL = K1["clean_destinations_no_history"]["exposed5y"]
claim("C28_formation_year_adjustment_more_than_halves", "formation-year adjustment more than halves the gap, from 3.0 to 1.3 percentage points", CL["post_onset_yearFE"]["diff_pp"] < CL["post_onset"]["diff_pp"] / 2 and round(CL["post_onset"]["diff_pp"], 1) == 3.0 and round(CL["post_onset_yearFE"]["diff_pp"], 1) == 1.3, f"{CL['post_onset']['diff_pp']} -> {CL['post_onset_yearFE']['diff_pp']}")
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
claim("C31_direct_neighbour_share_bound", "the direct-neighbour share predicts them by 0.7 points per unit share (SE 0.5; one-sided 95 percent upper limit 1.5)",
      round(d_["coef_pp"], 1) == 0.7 and round(d_["se_pp"], 1) == 0.5 and round(d_["coef_pp"] + 1.645 * d_["se_pp"], 1) == 1.5,
      f"direct {d_}, upper {d_['coef_pp'] + 1.645 * d_['se_pp']:.2f} (a 'less than half the two-step coefficient' comparison was dropped on 2026-12-05: in the same regression the two-step coefficient is {t_['coef_pp']}, not 1.7)")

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
claim("C34_screening_gains", "improves the AUC by at most four ten-thousandths in sample and by between nothing and three thousandths out of sample", max(ins) <= 0.0004 and min(oos) >= -0.0002 and 0.0025 <= max(oos) <= 0.0035, f"in-sample max {max(ins)}, out-of-sample {min(oos)} to {max(oos)}")

# ---------------------------------------------------------------------------------------------------------------- module N7 (2026-12-05 22:4x): round-2 requests A-F and Amendment B'
CA = json.load(open(f"{R}/N_contamination{S}.json")); OBS = json.load(open(f"{R}/N_observability{S}.json")); ETJ = json.load(open(f"{R}/N_eventtime{S}.json")); INF = json.load(open(f"{R}/N_inference{S}.json"))
OUT["generated_from"] += [f"N_contamination{S}.json", f"N_observability{S}.json", f"N_eventtime{S}.json", f"N_inference{S}.json"]
# A — exposure through the destination's other interlocks (Section 4.2, Appendix Table tab:contamination)
AE = CA["estimates"]; AS = CA["shares"]
claim("C44_other_exposure_is_the_rule", "83.8 percent of destinations have another inbound tie from a restating board alive in either window (1.7 pre, 4.2 post on average); 76.3 percent of clean pairs' destinations do",
      (round(100 * AS["destination_has_other_inbound_exposed_alive_in_either_window"], 1), round(AS["mean_other_inbound_exposed_alive_pre"], 1), round(AS["mean_other_inbound_exposed_alive_post"], 1), round(100 * AS["clean_pairs_with_other_inbound_exposed_in_either_window"], 1)) == (83.8, 1.7, 4.2, 76.3), str(AS))
for x, base in (("any", 0.2), ("recent", 0.0)):
    d_ = AE[f"{x}__stock_inbound_by_window"]; b_ = AE[f"{x}__baseline"]
    claim(f"C45_stock_moves_change_by_less_than_half_a_point__{x}", "entering the stock of other exposed ties moves the change by less than half a point, to -0.2 (SE 0.8), from 0.2 / 0.0",
          abs(d_["diff_in_gaps_pp"] - b_["diff_in_gaps_pp"]) < 0.5 and round(d_["diff_in_gaps_pp"], 1) == -0.2 and round(d_["se_pp"], 1) == 0.8 and round(b_["diff_in_gaps_pp"], 1) == base, f"{d_['diff_in_gaps_pp']} ({d_['se_pp']}) vs {b_['diff_in_gaps_pp']}")
    claim(f"C45b_stock_coefficient_0.3_per_tie__{x}", "the stock itself predicts onsets by 0.3 points per tie (SE 0.2)", round(d_["coef_stock_inbound_pp"], 1) == 0.3 and round(d_["se_stock_inbound_pp"], 1) == 0.2, f"{d_['coef_stock_inbound_pp']} ({d_['se_stock_inbound_pp']})")
ra, rr = AE["any__no_other_inbound_exposed_pre_determined"], AE["recent__no_other_inbound_exposed_pre_determined"]
claim("C46_restricted_sample_estimates", "7,836 pairs; any: pre-gap 3.9 (1.1), change -1.8 (1.5), upper limit 0.6; recent: 1.9 (1.1), -0.3 (1.5), upper limit 2.1",
      ra["n_pairs"] == 7836 and (round(ra["pre_gap_pp"], 1), round(ra["se_pre_pp"], 1), round(ra["diff_in_gaps_pp"], 1), round(ra["se_pp"], 1), round(ra["upper_limit_pp"], 1)) == (3.9, 1.1, -1.8, 1.5, 0.6)
      and (round(rr["pre_gap_pp"], 1), round(rr["se_pre_pp"], 1), round(rr["diff_in_gaps_pp"], 1), round(rr["se_pp"], 1), round(rr["upper_limit_pp"], 1)) == (1.9, 1.1, -0.3, 1.5, 2.1), f"{ra} | {rr}")
claim("C46b_widening_of_1.5_excluded_for_any_not_recent", "a widening of 1.5 points or more that dilution had hidden is excluded for any exposure and not for recent exposure", ra["upper_limit_pp"] < 1.5 < rr["upper_limit_pp"], f"{ra['upper_limit_pp']}, {rr['upper_limit_pp']}")
ps = AE["any__no_other_inbound_exposed"]
claim("C46c_post_selected_restriction_for_the_record", "the pre-registered restriction (conditioning on post-window formations) gives a pre-formation gap of 5.4 and a change of -4.2", round(ps["pre_gap_pp"], 1) == 5.4 and round(ps["diff_in_gaps_pp"], 1) == -4.2, f"{ps['pre_gap_pp']}, {ps['diff_in_gaps_pp']}")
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
claim("C48_recent_adjusted_series", "the recent-exposure onset gap is 1.1, 1.1, -0.1 before and 0.8, 0.3, 0.9 after", [round(v, 1) for v in rec] == [1.1, 1.1, -0.1, 0.8, 0.3, 0.9], str(rec))
c32, c21, c31 = PT["onset_recent5y"]["change_minus3_to_minus2"], PT["onset_recent5y"]["change_minus2_to_minus1"], PT["onset_recent5y"]["change_minus3_to_minus1"]
claim("C48b_recent_pretrend_flat_then_falls_1.3", "flat between years -3 and -2 (0.0, SE 0.6), falls by 1.3 (SE 0.6) in the year before, change over the three pre years -1.3 (SE 0.6)",
      (round(c32["change_pp"], 1), round(c32["se_pp"], 1), round(abs(c21["change_pp"]), 1), round(c21["se_pp"], 1), round(c31["change_pp"], 1), round(c31["se_pp"], 1)) == (0.0, 0.6, 1.3, 0.6, -1.3, 0.6), f"{c32} {c21} {c31}")
claim("C48c_pretrend_sign_hides_widening", "the sign of the pre-formation movement is the one that would hide a widening (the gap falls before the appointment)", c31["change_pp"] < 0 and c21["change_pp"] < 0, f"{c31['change_pp']}, {c21['change_pp']}")
claim("C48d_largest_pre_movement_1.3", "the largest pre-formation year-to-year movement is 1.3 points (recent exposure, adjusted)", round(max(abs(rec[1] - rec[0]), abs(rec[2] - rec[1])), 1) == 1.3, f"{abs(rec[1]-rec[0]):.3f}, {abs(rec[2]-rec[1]):.3f}")
ca = PT["onset"]["change_minus3_to_minus1"]
claim("C48e_any_adjusted_pre_gaps_and_change", "for any exposure the three pre-formation gaps are 1.2, 1.4 and 0.4 and the change -0.9 (SE 0.6)", [round(v, 1) for v in anyv[:3]] == [1.2, 1.4, 0.4] and (round(ca["change_pp"], 1), round(ca["se_pp"], 1)) == (-0.9, 0.6), f"{anyv[:3]}, {ca}")
claim("C48f_filing_gap_no_pre_movement", "the filing gap shows no such movement (-0.6 and -0.3, SE 0.6)", (round(PT["file"]["change_minus3_to_minus1"]["change_pp"], 1), round(PT["file"]["change_minus3_to_minus1"]["se_pp"], 1), round(PT["file_recent5y"]["change_minus3_to_minus1"]["change_pp"], 1), round(PT["file_recent5y"]["change_minus3_to_minus1"]["se_pp"], 1)) == (-0.6, 0.6, -0.3, 0.6) and all(abs(PT[k]["change_minus3_to_minus1"]["t"]) < 1 for k in ("file", "file_recent5y")), str({k: PT[k]["change_minus3_to_minus1"] for k in ("file", "file_recent5y")}))
OUT["derived"]["recent_onset_gap_year_minus1_minus_mean_of_minus3_minus2_pp"] = round(rec[2] - (rec[0] + rec[1]) / 2, 3)
claim("C48g_intro_wording_lower_in_year_before_than_the_two_before", "Section 1: the recent-exposure onset gap was 1.3 points lower in the year before the appointment than in the two years before that", round(abs(rec[2] - (rec[0] + rec[1]) / 2), 1) == 1.3, str(OUT["derived"]["recent_onset_gap_year_minus1_minus_mean_of_minus3_minus2_pp"]))
# C — dependence-robust SEs (Table 4 note, Appendix Table tab:inference)
CR = INF["C_table4_rows"]; rat = [r["ratio_network_to_two_way"] for r in CR]
claim("C49_network_se_within_5_percent_no_bound_moves_0.1", "network-sandwich SEs lie within 5 percent of the two-way ones and move no upper bound by as much as 0.1 points; no negative variance",
      all(0.95 <= r_ <= 1.05 for r_ in rat) and max(abs(r["upper_limit_network_pp"] - r["upper_limit_two_way_pp"]) for r in CR) < 0.1 and not any(r["network_variance_negative"] for r in CR), f"ratios {min(rat)}-{max(rat)}")
OUT["derived"]["network_se_ratio_range"] = [min(rat), max(rat)]; OUT["derived"]["network_se_max_abs_deviation_pct"] = round(100 * max(abs(1 - r_) for r_ in rat), 1)
# F — Gelbach bootstrap (Section 4.4, Table 10, Section 5.1)
GB = INF["F_gelbach_bootstrap"]; ga, gr, gl = GB["any__all_pairs"]["bootstrap"], GB["recent__all_pairs"]["bootstrap"], GB["any__compustat_linked"]["bootstrap"]
claim("C50_share_intervals", "95 percent interval of 0.07 to 0.82 for the any-exposure share on all pairs and 0.03 to 0.79 for recent; the linked baseline gap's interval reaches zero",
      (round(ga["share"]["p2.5"], 2), round(ga["share"]["p97.5"], 2), round(gr["share"]["p2.5"], 2), round(gr["share"]["p97.5"], 2)) == (0.07, 0.82, 0.03, 0.79) and gl["baseline_pp"]["p2.5"] < 0 < gl["baseline_pp"]["p97.5"], f"{ga['share']} {gr['share']} {gl['baseline_pp']}")
claim("C50b_block_intervals", "the old record's 0.43 has an interval of 0.18 to 0.70, the shared circles' 0.48 one of 0.27 to 0.69, feed age's -0.48 one of -0.74 to -0.23",
      (round(ga["block_record_older_than_3y"]["p2.5"], 2), round(ga["block_record_older_than_3y"]["p97.5"], 2), round(ga["block_shared_circles"]["p2.5"], 2), round(ga["block_shared_circles"]["p97.5"], 2), round(ga["block_destination_feed_age"]["p2.5"], 2), round(ga["block_destination_feed_age"]["p97.5"], 2)) == (0.18, 0.70, 0.27, 0.69, -0.74, -0.23), str(ga))
# B / B' — fiscal-year-end benchmarks (Sections 1, 4.3, 5.1; Table 9 Panel B'')
s7a, s8s, fsa, s7n = al["bench_fye_status_and_sic_matched"], sa["bench_fye_status_and_auditor_matched"], al["bench_fye_and_sic_matched"], sn["bench_fye_status_and_sic_matched"]
claim("C51_share_of_pairs_sharing_fye_58", "two firms share a fiscal-year end in 58 percent of the connected pairs for which both are known", round(100 * al["fiscal_year_end"]["share_sharing_fye_among_known"]) == 58, str(al["fiscal_year_end"]))
claim("C52_all_pairs_status_matched_calendar_accounts_for_little", "on the 3,729 pairs the within-12-months excess is 4.0 (0.9) against 4.2 industry-matched, attenuation within one SE of zero; same-day 2.8 (0.7) against 3.7",
      s7a["n_pairs_with_benchmark"] == 3729 and (round(100 * s7a["excess_sync12"]["mean"], 1), round(100 * s7a["excess_sync12"]["se"], 1), round(100 * s7a["excess_vs_sic_matched_same_pairs"]["mean"], 1), round(100 * s7a["excess_same_day"]["mean"], 1), round(100 * s7a["excess_same_day"]["se"], 1), round(100 * s7a["excess_same_day_sic_matched_same_pairs"]["mean"], 1)) == (4.0, 0.9, 4.2, 2.8, 0.7, 3.7)
      and abs(s7a["attenuation_sic_matched_minus_this_sync12"]["mean"]) < s7a["attenuation_sic_matched_minus_this_sync12"]["se"], str({k: s7a[k] for k in ("excess_sync12", "excess_vs_sic_matched_same_pairs", "excess_same_day", "excess_same_day_sic_matched_same_pairs", "attenuation_sic_matched_minus_this_sync12")}))
claim("C53_same_auditor_status_matched", "same-auditor pairs: 3.1 (1.8) within twelve months on 830 pairs against 7.5; same-day 6.5 (1.8) against 10.2; attenuation 4.3 (0.7) against 2.9 (0.6) for the audit relationship alone; |t| > 1.5 so the verdict row keeps 'supported in part'",
      s8s["n_pairs_with_benchmark"] == 830 and (round(100 * s8s["excess_sync12"]["mean"], 1), round(100 * s8s["excess_sync12"]["se"], 1), round(100 * s8s["excess_vs_sic_matched_same_pairs"]["mean"], 1), round(100 * s8s["excess_same_day"]["mean"], 1), round(100 * s8s["excess_same_day"]["se"], 1), round(100 * s8s["excess_same_day_sic_matched_same_pairs"]["mean"], 1), round(100 * s8s["attenuation_sic_matched_minus_this_sync12"]["mean"], 1), round(100 * s8s["attenuation_sic_matched_minus_this_sync12"]["se"], 1)) == (3.1, 1.8, 7.5, 6.5, 1.8, 10.2, 4.3, 0.7)
      and round(100 * sa["bench_auditor_matched"]["attenuation_sic_matched_minus_this_sync12"]["mean"], 1) == 2.9 and s8s["excess_sync12"]["mean"] > 0.02 and s8s["excess_sync12"]["mean"] / s8s["excess_sync12"]["se"] > 1.5, str({k: s8s[k] for k in ("excess_sync12", "excess_vs_sic_matched_same_pairs", "excess_same_day", "attenuation_sic_matched_minus_this_sync12")}))
claim("C54_fully_matched_benchmark_over_corrects", "a benchmark in which every pseudo-origin is given the destination's fiscal-year end turns the same-day excess negative (-0.8, SE 0.8, all pairs)", (round(100 * fsa["excess_same_day"]["mean"], 1), round(100 * fsa["excess_same_day"]["se"], 1)) == (-0.8, 0.8) and fsa["same_day_share_benchmark"]["mean"] > al["bench_matched_share_same_day"]["mean"], str(fsa["excess_same_day"]))
claim("C55_share_none_status_matched_3.3", "3.3 (1.2) for the pairs sharing nothing against the industry benchmark with the fiscal-year end matched as the pair shares it", (round(100 * s7n["excess_sync12"]["mean"], 1), round(100 * s7n["excess_sync12"]["se"], 1)) == (3.3, 1.2), str(s7n["excess_sync12"]))
claim("C56_most_of_same_day_coincidence_remains", "Section 1 / 5.1: 'most of the same-day coincidence in place' — the status-matched same-day excess exceeds half of the industry-matched one and is > 1.645 SE", s7a["excess_same_day"]["mean"] > 0.5 * s7a["excess_same_day_sic_matched_same_pairs"]["mean"] and s7a["excess_same_day"]["mean"] > 1.645 * s7a["excess_same_day"]["se"], f"{s7a['excess_same_day']} vs {s7a['excess_same_day_sic_matched_same_pairs']}")

# ---------------------------------------------------------------------------------------------------------------- life-of-tie comparison sample (2026-12-06, round 3 technical MF3 / cold M1)
n_life = Kj["K1_pairs"]["outcome_onset_in_window"]["n_rows"]; n_eq = EW["n_rows"]
OUT["derived"]["life_of_tie_pairs_minus_equal_window_pairs"] = int(n_life - n_eq)
claim("C57_life_of_tie_sample_36303_vs_34211", "the life-of-tie comparison uses the 36,303 appointment-direction pairs: the equal-window sample (34,211) plus the 2,092 pairs formed in 2023",
      n_life == 36303 and n_eq == 34211 and n_life - n_eq == 2092 and Kj["K1_pairs"]["outcome_onset_in_window_exposed5y"]["n_rows"] == 36303, f"{n_life} - {n_eq} = {n_life - n_eq}")

# ---------------------------------------------------------------------------------------------------------------- Ecolab record (2026-12-06, round 3 technical MF9 / venue A15 / borrowed A13)
ef = Fd["ecolab_prior_filings"]
claim("C58_ecolab_four_prior_filings_last_two_2012_2015", "Ecolab had filed four restatements before the appointment (2003, 2007, 2012, 2015), the last two on 2 August 2012 and 27 February 2015",
      len(ef) == 4 and [d[:4] for d in ef] == ["2003", "2007", "2012", "2015"] and ef[-2:] == ["2012-08-02", "2015-02-27"] and all(d < Fd["ecolab_appointment"] for d in ef), str(ef))

# ---------------------------------------------------------------------------------------------------------------- construction magnitudes (2026-12-06, round 4 cold M8)
g_dir = Kj["K1_pairs"]["artifacts_removed_all_directors"]["life_plus1y_file"]["diff_pp"]; g_und = Kj["K1_pairs"]["both_directions_pooled"]["life_plus1y_file"]["diff_pp"]; g_full = Kf["K1_pairs"]["both_directions_pooled"]["life_plus1y_file"]["diff_pp"]
OUT["derived"]["life_plus1y_file_gap_ratio_full_undirected_to_directed"] = round(g_full / g_dir, 2)
claim("C59_constructions_raise_gap_more_than_fourfold", "the appointment order and the names/registrants together raise the apparent life-of-tie filing gap more than fourfold (1.8 directed -> 2.9 undirected -> 8.2 without registrant and name exclusions)",
      round(g_dir, 1) == 1.8 and round(g_und, 1) == 2.9 and round(g_full, 1) == 8.2 and g_full / g_dir > 4, f"{g_dir}, {g_und}, {g_full}; ratio {g_full/g_dir:.2f}")

# ---------------------------------------------------------------------------------------------------------------- pre-registration pass counts for Appendix B (2026-12-06, round 5 venue MF15)
pc = {"round1_N6": (V["preregistration_check"]["passed"], V["preregistration_check"]["total"]), "round1_cotiming_B2_B4": (C["preregistration_check_2026_12_05"]["passed"], C["preregistration_check_2026_12_05"]["total"]),
      "round2_A": (CA["preregistration_check"]["passed"], CA["preregistration_check"]["total"]), "round2_E": (OBS["preregistration_check"]["passed"], OBS["preregistration_check"]["total"]),
      "round2_D": (ETJ["preregistration_check"]["passed"], ETJ["preregistration_check"]["total"]), "round2_CF": (INF["preregistration_check"]["passed"], INF["preregistration_check"]["total"]),
      "round2_B": (C["preregistration_check_B_2026_12_05"]["passed"], C["preregistration_check_B_2026_12_05"]["total"]), "round2_Bprime": (C["preregistration_check_Bprime_2026_12_05"]["passed"], C["preregistration_check_Bprime_2026_12_05"]["total"])}
r1 = (pc["round1_N6"][0] + pc["round1_cotiming_B2_B4"][0], pc["round1_N6"][1] + pc["round1_cotiming_B2_B4"][1]); r2 = (sum(v[0] for k, v in pc.items() if k.startswith("round2")), sum(v[1] for k, v in pc.items() if k.startswith("round2")))
r0 = (N["preregistration_check"]["passed"] + C["preregistration_check"]["passed"], N["preregistration_check"]["total"] + C["preregistration_check"]["total"])   # 2026-12-06 (round 5 borrowed MF6): the sorting/co-timing ranges written 2026-12-01 before the module's first run
OUT["derived"]["prereg_pass_counts"] = {"by_module": {k: list(v) for k, v in pc.items()}, "round1_passed_total": list(r1), "round2_passed_total": list(r2), "module_N_passed_total": list(r0)}
claim("C60_prereg_pass_counts_appendix_B", "Appendix B: 16 of 25 pre-registered expectations held for the first-round additions and 23 of 42 for the second-round additions", r1 == (16, 25) and r2 == (23, 42), f"{r1}, {r2}, {pc}")
icfr_rec = N["N1_appointment_equation"]["exposed5y_on_public_state_plus_undisclosed"]["coef_pp"]["dst_icfr_adverse"]; d12_pp = 100 * (C["same_sic2"]["sync12"]["mean"] - C["different_sic2"]["sync12"]["mean"])
OUT["derived"]["prereg_sign_reversals"] = {"N1_icfr_adverse_recent_pp": icfr_rec, "N1_expected": [2, 8], "E1_same_minus_different_sic2_sync12_pp": round(d12_pp, 2), "E1_expected": [5, 15]}
claim("C63_module_N_prereg_8_of_16_two_sign_reversals", "Appendix B: of the sixteen expectations written for the sorting and co-timing analyses before their first run, eight held; two results had the sign opposite to the one expected (the adverse-opinion coefficient, -5.6 against +2 to +8, and the same-minus-different industry synchronisation, -4.7 against +5 to +15 points)",
      r0 == (8, 16) and N["preregistration_check"]["items"]["N1_icfr_adverse_recent_in_[2,8]"] is False and C["preregistration_check"]["items"]["E1_same_minus_different_sic2_sync12_in_[5,15]pp"] is False and round(icfr_rec, 1) == -5.6 and round(d12_pp, 1) == -4.7, f"{r0}; icfr {icfr_rec}; d12 {d12_pp:.2f}")

# ---------------------------------------------------------------------------------------------------------------- window length of the life-of-tie reference magnitudes (2026-12-06, round 5 borrowed MF4)
K5 = Kj["K5_survival"]   # blocks prior_any (origin restated at any time before the tie) and prior_5y (within five years), as printed in Appendix Tables A.22 and A.23
hr_any = K5["prior_any"]["cox_any_dissolution"]["hr"]; hr_rec = K5["prior_5y"]["cox_any_dissolution"]["hr"]
med = {k: (K5[k]["km_prior"]["median"], K5[k]["km_clean"]["median"]) for k in ("prior_any", "prior_5y")}
OUT["derived"]["life_of_tie_window_by_exposure"] = {"hr_any_dissolution_any_exposure": hr_any, "hr_any_dissolution_recent_exposure": hr_rec, "km_median_years_exposed_clean": med}
claim("C64_life_of_tie_window_longer_for_any_shorter_for_recent", "the life-plus-one-year window is longer for exposed than for clean pairs under any exposure (any-dissolution hazard ratio 0.94; medians 6.7 against 5.7 years) and shorter under recent exposure (1.08; 6.0 against 6.7), so S_any is if anything overstated and S_recent understated as a level gap",
      round(hr_any, 2) == 0.94 and round(hr_rec, 2) == 1.08 and med["prior_any"][0] > med["prior_any"][1] and med["prior_5y"][0] < med["prior_5y"][1] and K5["prior_any"]["cox_any_dissolution"]["ci95"][1] < 1 < K5["prior_5y"]["cox_any_dissolution"]["ci95"][0], f"HR {hr_any}, {hr_rec}; medians {med}")

# ---------------------------------------------------------------------------------------------------------------- anticipation row of the verdict table (2026-12-06, round 5 borrowed MF3)
N1 = N["N1_appointment_equation"]; N2 = N["N2_where_experienced_directors_go"]
u_any, u_rec, u_srv = (N1[f"{x}_on_public_state_plus_undisclosed"] for x in ("exposed", "exposed5y", "exposed_served"))
d_any, d_rec, d_srv = N2["dst_undisclosed_at_appt_on_experienced_any"], N2["dst_undisclosed_at_appt_on_experienced_recent"], N2["dst_undisclosed_at_appt_on_experienced_served"]
claim("C65_anticipation_trace_any_and_present_not_recent", "verdict table: the undisclosed-misstatement trace is present for any exposure and for directors present during the misstatement (appointment equation +1.8 (0.9) and +1.8 (0.7); director level +1.3 (0.7) and +2.1 (0.7)) and absent for recent exposure (+0.4 (0.9); +0.2 (0.6))",
      abs(u_any["t"]["dst_undisclosed_at_appt"]) > 1.96 and abs(u_srv["t"]["dst_undisclosed_at_appt"]) > 2.576 and abs(u_rec["t"]["dst_undisclosed_at_appt"]) < 1 and abs(d_srv["t"]["experienced_served"]) > 2.576 and abs(d_rec["t"]["experienced_recent"]) < 1 and 1.645 < abs(d_any["t"]["experienced_any"]) < 1.96
      and round(u_any["coef_pp"]["dst_undisclosed_at_appt"], 1) == 1.8 and round(u_srv["coef_pp"]["dst_undisclosed_at_appt"], 1) == 1.8 and round(u_rec["coef_pp"]["dst_undisclosed_at_appt"], 1) == 0.4 and round(d_any["coef_pp"]["experienced_any"], 1) == 1.3 and round(d_srv["coef_pp"]["experienced_served"], 1) == 2.1 and round(d_rec["coef_pp"]["experienced_recent"], 1) == 0.2,
      f"appointment equation t: any {u_any['t']['dst_undisclosed_at_appt']}, recent {u_rec['t']['dst_undisclosed_at_appt']}, served {u_srv['t']['dst_undisclosed_at_appt']}; director level t: any {d_any['t']['experienced_any']}, recent {d_rec['t']['experienced_recent']}, served {d_srv['t']['experienced_served']}")

# ---------------------------------------------------------------------------------------------------------------- between-window pre-formation movement, any exposure (2026-12-06, round 5 borrowed MF7)
LJ = json.load(open(f"{R}/L_identification{S}.json")); PB = LJ["D_bounds"]["placebo_formation_dates"]["minus_3y"]; PO = LJ["B_falsification"]["past_outcome_placebo"]["exposed"]
bw_adj, bw_raw = PB["exposed_yfe"], PB["exposed"]   # change in the exposed-clean onset gap from the [-6y,-3y) to the [-3y,0) window, with and without formation-year effects
OUT["derived"]["between_window_movement_any_exposure"] = {"cohort_adjusted": {"change_pp": bw_adj["diff_in_gaps_pp"], "se_pp": bw_adj["se_pp"]}, "unadjusted": {"change_pp": bw_raw["diff_in_gaps_pp"], "se_pp": bw_raw["se_pp"]},
                                                           "unadjusted_gaps_farther_nearer_pp": [PO["onset_6to3y_before"]["diff_pp"], PO["onset_3y_before"]["diff_pp"]]}
claim("C66_any_exposure_between_window_fall", "the change between the two pre-formation windows is -0.9 (SE 0.8) for any exposure with formation-year effects and -1.4 (SE 0.8) without them (the gap is 3.2 points six to three years before and 1.8 in the three years before)",
      round(bw_adj["diff_in_gaps_pp"], 1) == -0.9 and round(bw_adj["se_pp"], 1) == 0.8 and round(bw_raw["diff_in_gaps_pp"], 1) == -1.4 and round(bw_raw["se_pp"], 1) == 0.8
      and abs(bw_raw["diff_in_gaps_pp"] - (PO["onset_3y_before"]["diff_pp"] - PO["onset_6to3y_before"]["diff_pp"])) < 0.01 and round(PO["onset_6to3y_before"]["diff_pp"], 1) == 3.2 and round(PO["onset_3y_before"]["diff_pp"], 1) == 1.8, f"adjusted {bw_adj}; unadjusted {bw_raw}; gaps {PO['onset_6to3y_before']['diff_pp']}, {PO['onset_3y_before']['diff_pp']}")

# ---------------------------------------------------------------------------------------------------------------- Figure 2 caption shares (2026-12-06, round 5 venue A4)
K7 = json.load(open(f"{R}/N_figures_design_network.json"))["K7_snapshot"]
OUT["derived"]["figure2_drawn_recent_restater_share"] = round(K7["drawn_recent_restaters"] / K7["drawn_firms"], 4)
claim("C61_figure2_shares_31_vs_40", "31 percent of the component had filed a restatement in the previous five years, against 40 percent (158) of the 400 drawn", round(100 * K7["component_recent_restaters_share"]) == 31 and round(100 * K7["drawn_recent_restaters"] / K7["drawn_firms"]) == 40 and K7["drawn_recent_restaters"] == 158 and K7["drawn_firms"] == 400, str(K7))

# ---------------------------------------------------------------------------------------------------------------- mechanical narrowing from unfiled onsets in the 2020-2022 cohorts (2026-12-06, round 5 technical MF3)
n_mat = Kj["K1_pairs"]["onset_formed_by_2019"]["did_onset"].get("n_rows") or Kj["K1_pairs"]["onset_formed_by_2019"].get("n_rows")
n_late = EW["n_rows"] - n_mat; w_late = n_late / EW["n_rows"]; post_gap = EW["post_onset"]["diff_pp"]
obs_late = [oc[y] for y in ("2020", "2021", "2022")]
lo = w_late * (1 - max(obs_late)) * post_gap; hi = w_late * (1 - min(obs_late)) * post_gap
OUT["derived"]["late_cohort_pairs_2020_2022"] = int(n_late); OUT["derived"]["late_cohort_share"] = round(w_late, 4)
OUT["derived"]["mechanical_narrowing_if_post_gap_persists_pp_range"] = [round(lo, 3), round(hi, 3)]
claim("C62_mechanical_narrowing_bound", "if the post-formation gap in the 2020-2022 cohorts (7,205 pairs, 21 percent) equalled the full-sample post gap of 1.8 points, the unfiled onsets would remove between 0.05 and 0.18 points from the full-sample change",
      n_late == 7205 and round(100 * w_late) == 21 and round(post_gap, 1) == 1.8 and round(lo, 2) == 0.05 and round(hi, 2) == 0.18, f"n_late {n_late}, share {w_late:.4f}, post gap {post_gap}, obs {obs_late}, range {lo:.3f}-{hi:.3f}")

# ---------------------------------------------------------------------------------------------------------------- verdict-table wording
claim("C20_verdict_row_a_third_lower", "verdict table: same-auditor excess against the auditor-matched benchmark is 'a third lower'", 0.28 <= share_removed <= 0.42, f"{share_removed:.3f}")

# ================================================================================================================ module N8 (2026-12-06; round-5 requests N1, N4, N2, MF8; PREREG_N8)
F1 = lambda x: f"{100*x:.1f}"   # the generators' formatting (format rounding on the stored value), used for the comparisons below
B9 = C["all"]["bench_sic_and_onset_count_matched"]; B9a = C["same_auditor"]["bench_sic_and_onset_count_matched"]; B11a = C["same_auditor"]["bench_auditor_and_onset_count_matched"]; B11 = C["all"]["bench_auditor_and_onset_count_matched"]
OC = C["all"]["onset_counts"]; OCa = C["same_auditor"]["onset_counts"]
OUT["derived"]["N8_onset_count_matched"] = {"all_excess_sync12_pp": round(100 * B9["excess_sync12"]["mean"], 2), "all_excess_sync12_se_pp": round(100 * B9["excess_sync12"]["se"], 2), "all_attenuation_pp": round(100 * B9["attenuation_sic_matched_minus_this_sync12"]["mean"], 2),
                                            "same_auditor_excess_sync12_pp": round(100 * B9a["excess_sync12"]["mean"], 2), "same_auditor_auditor_and_count_excess_sync12_pp": round(100 * B11a["excess_sync12"]["mean"], 2),
                                            "same_auditor_auditor_and_count_upper_limit_pp": round(100 * (B11a["excess_sync12"]["mean"] + 1.645 * B11a["excess_sync12"]["se"]), 2)}
claim("C67_onset_multiplicity_all_pairs", "origins have more onsets in the window than industry-matched pseudo-origins (1.8 against 1.6; same-auditor pairs 2.2 against 1.6), and matching the count lowers the all-pairs within-12-months excess from 4.1 to 2.5 points (SE 0.9) on the 3,776 pairs with both benchmarks, an attenuation of 1.7 (0.4)",
      (f"{OC['origin_mean']:.1f}", f"{OC['industry_matched_pseudo_origin_mean']:.1f}", f"{OCa['origin_mean']:.1f}", f"{OCa['industry_matched_pseudo_origin_mean']:.1f}") == ("1.8", "1.6", "2.2", "1.6")
      and B9["n_pairs_with_benchmark"] == 3776 and (f"{100*B9['excess_vs_sic_matched_same_pairs']['mean']:.1f}", f"{100*B9['excess_sync12']['mean']:.1f}", f"{100*B9['excess_sync12']['se']:.1f}") == ("4.1", "2.5", "0.9")
      and (f"{100*B9['attenuation_sic_matched_minus_this_sync12']['mean']:.1f}", f"{100*B9['attenuation_sic_matched_minus_this_sync12']['se']:.1f}") == ("1.7", "0.4") and OC["origin_minus_pseudo_origin_mean"]["mean"] > 2.576 * OC["origin_minus_pseudo_origin_mean"]["se"],
      f"counts {OC}, same-auditor {OCa}; B9 {B9['excess_sync12']}, same pairs {B9['excess_vs_sic_matched_same_pairs']}, attenuation {B9['attenuation_sic_matched_minus_this_sync12']}")
claim("C68_same_auditor_count_matched", "same-auditor pairs: the within-12-months excess is 3.4 points (SE 1.8) against industry-matched pseudo-origins with the origin's number of onsets (7.4 industry-matched on the same pairs) and 2.0 (1.8), upper limit 5.0, against the destination's auditor's clients with that number of onsets, while the same-day excess stays at 6.8 (1.9) and 5.2 (1.8)",
      (F1(B9a["excess_sync12"]["mean"]), F1(B9a["excess_sync12"]["se"]), F1(B9a["excess_vs_sic_matched_same_pairs"]["mean"])) == ("3.4", "1.8", "7.4")
      and (F1(B11a["excess_sync12"]["mean"]), F1(B11a["excess_sync12"]["se"]), F1(B11a["excess_sync12"]["mean"] + 1.645 * B11a["excess_sync12"]["se"])) == ("2.0", "1.8", "5.0")
      and (F1(B9a["excess_same_day"]["mean"]), F1(B9a["excess_same_day"]["se"]), F1(B11a["excess_same_day"]["mean"]), F1(B11a["excess_same_day"]["se"])) == ("6.8", "1.9", "5.2", "1.8")
      and B11a["excess_same_day"]["mean"] > 2.576 * B11a["excess_same_day"]["se"] and B11a["excess_sync12"]["mean"] < 1.645 * B11a["excess_sync12"]["se"],
      f"B9a {B9a['excess_sync12']} same-day {B9a['excess_same_day']}; B11a {B11a['excess_sync12']} same-day {B11a['excess_same_day']}")
claim("C69_ordering_survives_count_matching", "the destination-after lean does not reverse when the benchmark matches the number of onsets (+2.9, SE 0.9, against +2.6 industry-matched on the same pairs; benchmark difference -0.2, SE 0.3), whereas it reverses under the prior-filing-matched benchmark (-1.7)",
      (F1(B9["excess_dst_after_origin"]["mean"]), F1(B9["excess_dst_after_origin"]["se"]), F1(B9["excess_dst_after_origin_sic_matched_same_pairs"]["mean"])) == ("2.9", "0.9", "2.6")
      and (F1(B9["reversal_difference_dst_after"]["mean"]), F1(B9["reversal_difference_dst_after"]["se"]), F1(C["all"]["bench_sic_and_prior_filing_matched"]["excess_dst_after_origin"]["mean"])) == ("-0.2", "0.3", "-1.7") and B9["excess_dst_after_origin"]["mean"] > 2.576 * B9["excess_dst_after_origin"]["se"],
      f"B9 dst-after {B9['excess_dst_after_origin']}, same pairs {B9['excess_dst_after_origin_sic_matched_same_pairs']}, difference {B9['reversal_difference_dst_after']}")
TW = C["two_way_se_of_excesses"]; tw_ratios = [TW[g][b][s]["ratio_two_way_to_destination"] for g in TW for b in TW[g] for s in TW[g][b] if TW[g][b][s] and TW[g][b][s]["ratio_two_way_to_destination"] is not None]
H100 = C["all"]["bench_sic_matched_100_draws"]
OUT["derived"]["N8_two_way_se_ratio_range"] = [round(min(tw_ratios), 3), round(max(tw_ratios), 3)]; OUT["derived"]["N8_two_way_se_cells"] = len(tw_ratios)
claim("C70_two_way_se_of_excesses", "standard errors that also cluster on the origin-side firm (the actual origin, or the pseudo-origin firm reused across destinations) lie within 0.98 to 1.10 of the destination-clustered ones over the sixty excesses recomputed; the all-pairs within-12-months SE moves from 0.86 to 0.92 and the same-auditor one from 1.83 to 1.85, so no verdict changes",
      f"{min(tw_ratios):.2f}" == "0.98" and f"{max(tw_ratios):.2f}" == "1.10" and len(tw_ratios) == 60 and round(100 * TW["all"]["industry_matched"]["sync12"]["se_destination"], 2) == 0.86 and round(100 * TW["all"]["industry_matched"]["sync12"]["se_two_way"], 2) == 0.92
      and round(100 * TW["same_auditor"]["industry_matched"]["sync12"]["se_destination"], 2) == 1.83 and round(100 * TW["same_auditor"]["industry_matched"]["sync12"]["se_two_way"], 2) == 1.85
      and all(abs(TW[g][b][s]["excess"]) / TW[g][b][s]["se_two_way"] > 2.576 for g, b, s in (("all", "industry_matched", "sync12"), ("same_auditor", "industry_matched", "sync12"), ("all", "industry_matched", "same_day"))),
      f"ratios {min(tw_ratios):.3f}-{max(tw_ratios):.3f} over {len(tw_ratios)}; all sync12 {TW['all']['industry_matched']['sync12']}; same-auditor {TW['same_auditor']['industry_matched']['sync12']}")
claim("C71_100_draws", "redrawing the industry-matched benchmark with 100 pseudo-origins per pair moves the all-pairs within-12-months excess from 4.3 to 4.3 (SE 0.86 to 0.85) and the same-day excess from 3.7 to 3.7",
      (F1(H100["excess_vs_sic_matched_same_pairs"]["mean"]), F1(H100["excess_sync12"]["mean"]), f"{100*H100['excess_vs_sic_matched_same_pairs']['se']:.2f}", f"{100*H100['excess_sync12']['se']:.2f}") == ("4.3", "4.3", "0.86", "0.85")
      and (F1(H100["excess_same_day_sic_matched_same_pairs"]["mean"]), F1(H100["excess_same_day"]["mean"])) == ("3.7", "3.7") and abs(H100["excess_sync12"]["mean"] - H100["excess_vs_sic_matched_same_pairs"]["mean"]) < 0.003,
      f"100 draws {H100['excess_sync12']} vs 20 {H100['excess_vs_sic_matched_same_pairs']}; same day {H100['excess_same_day']} vs {H100['excess_same_day_sic_matched_same_pairs']}")
S1 = C["single_onset_origins"]; S2 = C["two_or_more_onset_origins"]
claim("C72_single_onset_origins", "origins with a single onset in the window (58 percent of pairs) show an excess of 3.3 points (SE 1.2) against single-onset pseudo-origins; origins with two or more onsets show 1.2 (1.2)",
      f"{100*S1['share_of_pairs']:.0f}" == "58" and (F1(S1["bench_sic_and_onset_count_matched"]["excess_sync12"]["mean"]), F1(S1["bench_sic_and_onset_count_matched"]["excess_sync12"]["se"])) == ("3.3", "1.2")
      and (F1(S2["bench_sic_and_onset_count_matched"]["excess_sync12"]["mean"]), F1(S2["bench_sic_and_onset_count_matched"]["excess_sync12"]["se"])) == ("1.2", "1.2"),
      f"single {S1['share_of_pairs']} {S1['bench_sic_and_onset_count_matched']['excess_sync12']}; multi {S2['bench_sic_and_onset_count_matched']['excess_sync12']}")
G8 = OBS["by_group_N8"]["groups"]; RW8 = OBS["by_group_N8"]["reweighted_mature_cohorts_formed_by_2019"]; O04 = OBS["onsets_from_2004_on"]
OUT["derived"]["N8_observability_by_group"] = {"any_exposed_minus_clean_median_years": G8["any__exposed_minus_clean"]["corrected_median_years"], "recent_exposed_minus_clean_median_years": G8["recent__exposed_minus_clean"]["corrected_median_years"],
                                                "obs2019_any_exposed_clean": [G8["any__exposed"]["observability_by_cohort_corrected"]["2019"], G8["any__clean"]["observability_by_cohort_corrected"]["2019"]],
                                                "upper_limit_shift_pp": [RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"], RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]]}
claim("C73_lags_do_not_differ_by_exposure", "the truncation-corrected median lag of post-window onsets is 1.17 years for exposed and 1.33 for clean destinations (any exposure; 1.17 and 1.17 for recent), their corrected 2019-cohort observabilities are 0.984 and 0.983 (0.983 and 0.985), and reweighting the mature-cohort comparison by group observability moves the upper limits by less than 0.02 points (any +0.003, recent -0.015)",
      G8["any__exposed"]["truncation_corrected"]["median"] == 1.17 and G8["any__clean"]["truncation_corrected"]["median"] == 1.33 and G8["recent__exposed"]["truncation_corrected"]["median"] == 1.17 and G8["recent__clean"]["truncation_corrected"]["median"] == 1.17
      and G8["any__exposed"]["observability_by_cohort_corrected"]["2019"] == 0.984 and G8["any__clean"]["observability_by_cohort_corrected"]["2019"] == 0.983 and G8["recent__exposed"]["observability_by_cohort_corrected"]["2019"] == 0.983 and G8["recent__clean"]["observability_by_cohort_corrected"]["2019"] == 0.985
      and abs(RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02 and abs(RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"]) < 0.02 and round(RW8["any"]["shift_of_upper_limit_group_vs_unweighted_pp"], 3) == 0.003 and round(RW8["recent"]["shift_of_upper_limit_group_vs_unweighted_pp"], 3) == -0.015,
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
claim("C76_director_level_icfr_is_size", "experienced directors land on boards with effective rather than adverse opinions by -6.2 points (SE 0.8) over the 17,725 appointments with an opinion, -3.2 (0.8) over the 15,563 with Compustat assets, and -0.8 (0.7) once log assets are held fixed",
      (f"{r_all['coef_pp']['experienced_any']:.1f}", f"{r_all['se_pp']['experienced_any']:.1f}", f"{r_lin['coef_pp']['experienced_any']:.1f}", f"{r_lin['se_pp']['experienced_any']:.1f}", f"{r_sz['coef_pp']['experienced_any']:.1f}", f"{r_sz['se_pp']['experienced_any']:.1f}") == ("-6.2", "0.8", "-3.2", "0.8", "-0.8", "0.7") and r_all["n"] == 17725 and r_lin["n"] == 15563 and r_sz["n"] == 15563 and abs(r_sz["t"]["experienced_any"]) < 1.645 and r_sz["coef_pp"]["dst_size"] < 0,
      f"{r_all['coef_pp']['experienced_any']} ({r_all['se_pp']['experienced_any']}) n {r_all['n']}; linked {r_lin['coef_pp']['experienced_any']} ({r_lin['se_pp']['experienced_any']}); with size {r_sz['coef_pp']['experienced_any']} ({r_sz['se_pp']['experienced_any']}) t {r_sz['t']['experienced_any']}")
pc8 = {"N8_cotiming": (C["preregistration_check_N8_2026_12_06"]["passed"], C["preregistration_check_N8_2026_12_06"]["total"]), "N8_observability": (OBS["preregistration_check_N8"]["passed"], OBS["preregistration_check_N8"]["total"]), "N8_sorting_MF8": (N["preregistration_check_N8"]["passed"], N["preregistration_check_N8"]["total"])}
r8 = (sum(v[0] for v in pc8.values()), sum(v[1] for v in pc8.values())); OUT["derived"]["prereg_pass_counts"]["round5_passed_total"] = list(r8); OUT["derived"]["prereg_pass_counts"]["by_module"].update({k: list(v) for k, v in pc8.items()})
claim("C77_prereg_pass_counts_round5", "Appendix B: 34 of 40 pre-registered expectations held for the additions made after the fifth round", r8 == (34, 40), f"{r8}, {pc8}")

# ================================================================================================================ round 6 (2026-12-07; cold reader M2, M8, M9, M10)
_rows9 = [EW["did_onset"], EW["did_onset_cohortFE"], EW["did_onset_cohortFE_recent"], EW["did_onset_cohortFE_present"], EW["did_onset_cohortFE_present_at_filing"], EW["did_onset_cohortFE_present_expost"], EW["did_onset_cellFE_any"], EW["did_onset_cellFE_recent"], EW["did_onset_cohortFE_feedage_dstsize"]]
_rowsM = [K1["onset_formed_by_2019"][k] for k in ("did_onset", "did_onset_cohortFE", "recent_did_onset", "recent_did_onset_cohortFE")]
_n_excl_full = sum((d["diff_in_gaps_pp"] + 1.645 * d["se_pp"]) < d["pre_gap_pp"] for d in _rows9); _n_excl_mat = sum((d["diff_in_gaps_pp"] + 1.645 * d["se_pp"]) < d["pre_gap_pp"] for d in _rowsM)
OUT["derived"]["rows_whose_upper_limit_lies_below_own_pre_gap"] = {"full_sample_of_9": int(_n_excl_full), "mature_of_4": int(_n_excl_mat)}
claim("C78_pre_gap_sized_widening_excluded_8_of_9_full_0_of_4_mature", "the full sample excludes a widening the size of the pre-existing gap in eight of the nine specifications; the 2019 cohorts do not exclude one in any of their four rows", _n_excl_full == 8 and _n_excl_mat == 0, f"full {_n_excl_full}/9, mature {_n_excl_mat}/4")
_br = Kj["K4_h5"]["interaction_exposed_x_cross_onset_3y_2012plus"]; _br_ul = _br["exposed_x_cross_pp"] + 1.645 * _br["se_interaction_pp"]
OUT["derived"]["bridging_excess_upper_limit_pp"] = round(_br_ul, 3)
claim("C79_bridging_upper_limit_1.76_just_below_pre_gap", "the one-sided upper limit on the bridging excess is 1.8 points (1.76 before rounding), just below the pre-existing gap of 1.8 (any exposure, 1.80 unadjusted / 1.81 with formation-year effects): excluded only at the margin",
      f"{_br_ul:.2f}" == "1.76" and f"{_br_ul:.1f}" == "1.8" and _br_ul < EW["did_onset"]["pre_gap_pp"] < _br_ul + 0.1 and _br_ul < EW["did_onset_cohortFE"]["pre_gap_pp"] < _br_ul + 0.1 and f"{_br['exposed_x_cross_pp']:.1f}" == "-1.0" and f"{_br['se_interaction_pp']:.1f}" == "1.7", f"UL {_br_ul:.4f}; pre-gaps {EW['did_onset']['pre_gap_pp']}, {EW['did_onset_cohortFE']['pre_gap_pp']}")
_wc = LJ["B_falsification"]["wave_cleaned"]
_n_wave_sum = _wc["nonwave"]["n_exposed"] + _wc["waveonly"]["n_exposed"]
OUT["derived"]["wave_split_exposed_counts"] = {"nonwave": _wc["nonwave"]["n_exposed"], "waveonly": _wc["waveonly"]["n_exposed"], "sum": _n_wave_sum}
_n5 = K1["exposure_recent_5y"]["pre_onset"]["n_exposed_rows"]
claim("C80_wave_split_omits_6_boundary_pairs", "the wave split's two subsamples hold 12,017 and 1,690 recent-exposed pairs, six fewer than the 13,713 recent-exposed pairs of the equal-window sample (their origin's only filing within five years lies on the boundary day that the exposure flag's 365.25 x 5 days includes and the split's 5 x 365 days excludes; verified by hand on the pair base 2026-12-07)",
      _wc["nonwave"]["n_exposed"] == 12017 and _wc["waveonly"]["n_exposed"] == 1690 and _n5 == 13713 and _n5 - _n_wave_sum == 6, f"{_wc['nonwave']['n_exposed']} + {_wc['waveonly']['n_exposed']} = {_n_wave_sum}; equal-window recent-exposed pairs {_n5}")
_k5 = Kj["K5_survival"]; _n_any, _n_rec = _k5["prior_any"]["km_prior"]["n"], _k5["prior_5y"]["km_prior"]["n"]
OUT["derived"]["share_of_exposed_interlocks_without_recent_origin_restatement"] = round(1 - _n_rec / _n_any, 4)
claim("C81_44pct_of_exposed_interlocks_have_no_recent_origin_restatement", "44 percent of exposed interlocks have no origin restatement within the previous five years (25,239 exposed interlocks in the survival sample, 14,133 with a restatement within five years)", f"{100*(1 - _n_rec/_n_any):.0f}" == "44" and _n_any == 25239 and _n_rec == 14133, f"{_n_any}, {_n_rec}, share {1 - _n_rec/_n_any:.4f}")

# ================================================================================================================ module N9 (2026-12-07; round-6 venue NE1: relative scale)
REL = json.load(open(f"{R}/N_relative{S}.json")); RC, RG = REL["cells"], REL["relative_gaps"]
F3 = lambda x: f"{x:+.3f}"
OUT["derived"]["N9_relative_scale"] = {"any_fe_log_rr_change": RC["any__fe"]["poisson_log_rr"]["change"], "any_fe_upper_limit": RC["any__fe"]["poisson_log_rr"]["upper_limit"], "any_fe_widening_not_excluded_pct": round(100 * RC["any__fe"]["poisson_log_rr"]["relative_widening_not_excluded"], 1),
                                       "recent_fe_log_rr_change": RC["recent__fe"]["poisson_log_rr"]["change"], "recent_fe_widening_not_excluded_pct": round(100 * RC["recent__fe"]["poisson_log_rr"]["relative_widening_not_excluded"], 1), "clean_rate_pre_post_any": [RG["any"]["clean_rate_pre"], RG["any"]["clean_rate_post"]], "implied_pp_any": RG["any"]["pp_change_implied_by_proportional_risk"]}
claim("C82_relative_scale_unchanged_pp_is_relative_widening", "the clean group's onset rate falls from 25.2 to 17.0 percent between the windows (relative gap 7.2 -> 10.8 percent of the clean rate); as a change in the log relative risk the formation-year-adjusted change is +0.043 (SE 0.039) for any exposure and +0.025 (0.035) for recent exposure, neither distinguishable from zero, with one-sided upper limits leaving a relative widening of at most 11.2 and 8.5 percent open; under proportional risk the pp change would have been -0.58 (any) and -0.83 (recent); without formation-year effects the recent-exposure relative widening is +0.106 (0.034), z 3.1",
      (f"{100*RG['any']['clean_rate_pre']:.1f}", f"{100*RG['any']['clean_rate_post']:.1f}", f"{100*RG['any']['relative_gap_pre']:.1f}", f"{100*RG['any']['relative_gap_post']:.1f}") == ("25.2", "17.0", "7.2", "10.8")
      and (F3(RC["any__fe"]["poisson_log_rr"]["change"]), f"{RC['any__fe']['poisson_log_rr']['se']:.3f}", F3(RC["recent__fe"]["poisson_log_rr"]["change"]), f"{RC['recent__fe']['poisson_log_rr']['se']:.3f}") == ("+0.043", "0.039", "+0.025", "0.035")
      and abs(RC["any__fe"]["poisson_log_rr"]["z"]) < 1.96 and abs(RC["recent__fe"]["poisson_log_rr"]["z"]) < 1.96
      and (f"{100*RC['any__fe']['poisson_log_rr']['relative_widening_not_excluded']:.1f}", f"{100*RC['recent__fe']['poisson_log_rr']['relative_widening_not_excluded']:.1f}") == ("11.2", "8.5")
      and (f"{RG['any']['pp_change_implied_by_proportional_risk']:+.2f}", f"{RG['recent']['pp_change_implied_by_proportional_risk']:+.2f}") == ("-0.58", "-0.83")
      and (F3(RC["recent__nofe"]["poisson_log_rr"]["change"]), f"{RC['recent__nofe']['poisson_log_rr']['se']:.3f}", f"{RC['recent__nofe']['poisson_log_rr']['z']:.1f}") == ("+0.106", "0.034", "3.1") and all(k["pass"] for k in REL["known_answer_controls"]),
      f"cells {RC['any__fe']['poisson_log_rr']}, {RC['recent__fe']['poisson_log_rr']}, {RC['recent__nofe']['poisson_log_rr']}; rates {RG['any']}")
claim("C83_logit_and_poisson_agree", "the logit and the Poisson changes agree within 0.03 in every cell (logit upper limits leave 13.5 and 10.4 percent open with formation-year effects)",
      all(abs(v["logit"]["change"] - v["poisson_log_rr"]["change"]) <= 0.03 for v in RC.values()) and (f"{100*RC['any__fe']['logit']['relative_widening_not_excluded']:.1f}", f"{100*RC['recent__fe']['logit']['relative_widening_not_excluded']:.1f}") == ("13.5", "10.4"),
      f"{[(k, v['logit']['change'], v['poisson_log_rr']['change']) for k, v in RC.items()]}")
pc9 = (REL["preregistration_check"]["passed"], REL["preregistration_check"]["total"]); OUT["derived"]["prereg_pass_counts"]["round6_passed_total"] = list(pc9); OUT["derived"]["prereg_pass_counts"]["by_module"]["N9_relative"] = list(pc9)
claim("C84_prereg_pass_counts_round6", "Appendix C: 13 of 15 pre-registered expectations held for the sixth-round addition", pc9 == (13, 15), f"{pc9}")

OUT["summary"] = {"claims": len(OUT["claims"]), "failed": len(fails)}
os.makedirs(R, exist_ok=True); json.dump(OUT, open(f"{R}/N_claims{S}.json", "w"), indent=1)
print(f"wrote {R}/N_claims{S}.json; {len(OUT['claims'])} claims, {len(fails)} failed")
if fails:
    print("\n".join(fails)); sys.exit(1)
