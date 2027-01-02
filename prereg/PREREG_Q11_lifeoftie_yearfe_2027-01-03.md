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

## Outcome (written 2027-01-03 02:12 KST, after the first run, before any Q11 number is used in the paper)
K1 passes (1.918, SE 0.655; 5.641, SE 0.627). Two of four range items hold. The any-exposure gap with formation-year effects is 2.71 (SE 0.62), above its range of 0.5 to 2.5; the recent-exposure SE is 0.594, below its range of 0.6 to 1.2. Both were inspected before reading: the formation-year-adjusted coefficients were recomputed by within-year demeaning (2.712 and 1.837) and agree. Recent exposure is concentrated in the 2007 to 2012 cohorts, whose lives are longer, which is why adjustment lowers the recent-exposure gap from 5.64 to 1.84 and raises the any-exposure gap from 1.92 to 2.71. No coding error was found. Reading rule 2 applies: the mature recent-exposure limits (2.18, 2.55) lie below the unadjusted reference (5.64) but not below the adjusted one (1.84). Under rule 3 the any-exposure adjusted reference (2.71) is reported beside 1.92; the mature any-exposure limits (1.98, 2.30) lie below it.

## Deviation (written 2027-01-03 02:45 KST, after round 28 of the internal review)
The memo's reading rule compares the mature limits with the all-pair references. The memo also specified the estimates on the pairs formed by 2019, which share the cohort support of the mature limits. A reviewer asked for that like-for-like comparison. The text now reads it as the main comparison (3.88 for any exposure and 2.70 for recent exposure, both above all four mature limits) and keeps the rule-2 statement for the all-pair adjusted recent reference (1.84, below the limits) beside it.
