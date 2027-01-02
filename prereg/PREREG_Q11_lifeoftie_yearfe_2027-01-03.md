# PREREG Q11 — life-of-tie reference gaps with formation-year effects (written 2027-01-03 02:05 KST, before any Q11 code is run)

## Why
Round 27 of the internal review (Fable 5.2) observed that H2 compares formation-year-adjusted upper limits with the unadjusted life-of-tie levels 1.92 (any exposure) and 5.64 (recent exposure). The like-for-like reference is the same life-of-tie gap with formation-year effects.

## Sample, outcome and estimator (copied, not re-specified)
The 33,735 appointment-direction pairs of module K (pair_base_k_art.csv, src_is_origin True; rebuild_k_timing.py line 343), outcome out_onset (an onset over the life of the tie plus a year, line 315), exposures exposed and exposed5y. Estimators copied from rebuild_k_timing.py: gap() (lines 371-376) and gap_yearfe() (lines 470-473), two-way clustering by origin and destination. Also on the pairs formed by 2019.

## Known-answer control
K1: gap() reproduces K1_pairs.outcome_onset_in_window and outcome_onset_in_window_exposed5y diff_pp and se_pp in K_rebuild_art.json within 0.001.

## Expected ranges (written before the run)
All pairs, formation-year effects: any exposure +0.5 to +2.5, SE 0.5 to 1.0; recent exposure +1.5 to +5.5, SE 0.6 to 1.2. Coding-error boundary: beyond ±8 points or SE outside 0.3 to 2.0.

## Reading rule
1. If the recent-exposure gap with formation-year effects exceeds both mature-cohort recent-exposure upper limits (2.18 and 2.55), the text keeps the statement that the limits lie below the recent-exposure reference and gives the adjusted reference beside the unadjusted one.
2. Otherwise the text states that the recent-exposure limits lie below the unadjusted reference but not below the adjusted one, in the abstract, Section 1, Section 4.2, Section 5.1, Section 6 and Table 10.
3. The any-exposure adjusted reference is reported beside 1.92 in the same places, with the statement that 1.92 lies below the minimum detectable effects of the any-exposure comparisons.
