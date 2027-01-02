# PREREG Q10 — pre-appointment onset gap on onsets already filed at the appointment (written 2027-01-03 01:25 KST, before any Q10 code is run)

## Why
Round 25 of the internal review (Fable 5.2) asked for the form of H1 that the arriving director cannot have produced: an onset in the three years before the appointment whose restatement had already been filed by the appointment date. 65 percent of pre-window onset records are of this kind (Section 4.4). The complement, pre-window onsets filed on or after the appointment, is the part that revelation after arrival could produce.

## Sample, outcome and estimator (copied, not re-specified)
Pairs: the 31,643 equal-window appointment-direction pairs (pair_base_k_art.csv, src_is_origin True, by <= 2022), as in module K line 382.
Outcomes, built from restatements_with_dates.csv with the rules of module K (CIK normalised, file_date not missing and on or before 2025-12-31, res_begin_date not missing):
- pre_onset_filed_before: the destination has a misstated period beginning in [birth - 1,095 days, birth - 1 day] whose restatement was filed strictly before birth;
- pre_onset_filed_after: the same window, filed on or after birth.
Exposure: exposed and exposed5y as stored. Estimators copied from rebuild_k_timing.py: gap() (lines 371-376; OLS with two-way clustering by origin and destination) and gap_yearfe() (lines 470-473; formation-year effects).

## Known-answer controls
K1: pre_onset_3y rebuilt from the raw file equals the stored column on every pair (0 mismatches), and pre_onset_filed_before OR pre_onset_filed_after equals pre_onset_3y on every pair.
K2: gap() on the rebuilt pre_onset_3y reproduces the stored K1_pairs.equal_window_3y.pre_onset diff_pp and se_pp within 0.001.

## Expected ranges (written before the run)
Any exposure, unadjusted, filed before: +0.5 to +2.0 points, SE 0.4 to 0.8. Filed after: -0.5 to +1.5, SE 0.3 to 0.7. The two gaps must sum, up to pairs with onsets of both kinds, to about the full gap; we check that the sum lies within 0.5 points of 1.787. Recent exposure: filed before +0.2 to +2.0. Coding-error boundary: any gap beyond ±4 points or any SE outside 0.2 to 1.2.

## Reading rule
1. If the filed-before gap for any exposure is positive with |t| >= 1.96, the text says that the pre-appointment gap is present on onsets already filed at the appointment, which an arriving director cannot have revealed, and Table 10A drops the revelation qualifier for those onsets.
2. Otherwise the text reports the filed-before gap as found, with its SE, and Table 10A keeps the qualifier "revelation after arrival not excluded".
3. Both gaps are reported in Section 4.2 and in an Online Appendix table, unadjusted and with formation-year effects, for any and recent exposure.
