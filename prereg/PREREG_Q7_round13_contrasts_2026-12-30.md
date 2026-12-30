# Pre-specification memo — module Q7: contrasts requested in review round 13 (written 2026-12-30, before any Q7 code was run)

Origin: review round 13 (2026-12-30, Fable 5.2), MUST-FIX 4–6. Author instruction (2026-12-30): "새 추정을 진행해주세요. 모두 권장한대로 진행해주세요." No earlier estimate is re-run; the module adds four contrasts.

## Estimates
Q7.1 Industry location on the 20,057 pairs with historical Compustat codes (construction copied from rebuild_q5_histsic_baseline.py): the same-minus-different contrast in the pre-formation onset gap, estimated in one pre-window regression of pre_onset_3y on exposure, the historical same-industry indicator, their interaction and formation-year dummies, two-way clustered (origin, destination); any and recent exposure. The interaction coefficient is the contrast. The same regression with the current EDGAR same-industry indicator on the 19,974 pairs that also have a current code, for comparison.
Q7.2 Timing (H3b): the same-minus-different contrast in the excess co-timing share over the industry-matched benchmark, within twelve months and on the same day, for industry (same_sic2 vs different_sic2) and for auditor (same_auditor vs different_auditor), computed from the stored group excesses in N_cotiming_art.json (mean and destination-clustered SE). The groups are disjoint sets of pairs; the SE of the difference is sqrt(se1^2 + se2^2), which ignores destinations that appear in both groups, and is reported as an approximation.
Q7.3 Carrier contrast on the internal-control outcome: carrier_contrast of rebuild_n_iref.py (copied, with the outcome as an argument), carrier = director present during the origin's misstatement (exposed_served), outcome = adverse opinion in the window (pre_adv / post_adv, construction copied from rebuild_q6_icfr_size.py), on pairs with an opinion in both windows; unadjusted and with formation-year effects.
Q7.4 Audit-committee triple interaction in the primary sample with the six-board cap applied: did_fe_triple of rebuild_k_timing.py (copied), modifier = the appointing event names the audit committee, comparator = all other appointments, onsets, for any, recent and carrier exposure, on primary-sample pairs whose director holds at most six firms in the primary-sample edge lifecycles.

## Known-answer controls (before any new number is used)
K1 (Q7.1) the historical-code sample has 20,057 pairs. K2 (Q7.2) the stored group excesses are read unchanged (n and mean equal the file). K3 (Q7.3) carrier_contrast on onsets, full sample, formation-year effects, reproduces the stored N_iref N102 contrast for present_during_misstatement within 0.005 pp. K4 (Q7.4) did_fe_triple on the uncapped primary sample reproduces the stored K_rebuild_art triple_exposed5y_onset_vs_all_other (0.722, SE 1.676) within 0.005 pp. Any failure: stop.

## Expected ranges (written before the run)
Q7.1 any exposure, historical codes: contrast +1.0 to +4.5, SE 1.2 to 2.2. Q7.2 industry twelve-month contrast −6 to −1; auditor twelve-month contrast 0 to +8; SEs 1.5 to 4. Q7.3 contrast −1 to +3, SE 0.8 to 1.8. Q7.4 recent-exposure triple 0 to +4, SE 1.4 to 2.4. Coding-error boundary: any estimate above 10 in absolute value or any SE outside 0.3 to 5.

## Reading rules
1. Q7.1: if the any-exposure contrast exceeds 1.96 SE, the text says the industry location holds on historical codes; otherwise one industry verdict ("not distinguishable from zero") is used in §4.2, §5.1 and §6.
2. Q7.2: H3b is stated by benchmark and window: supported for a carrier where its same-minus-different contrast exceeds 1.96 SE, not supported where it is negative or within 1.96 SE; the same-day measure is labelled exploratory.
3. Q7.3 and Q7.4 are reported as found in §5.1 and Table 10. If the capped-primary triple exceeds 1.96 SE, the text says the audit-committee widening of the alternative sample survives the exclusions; otherwise it says that it depends on the records the exclusions remove.
