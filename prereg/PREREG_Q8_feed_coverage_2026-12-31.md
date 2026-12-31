# PREREG Q8 — within-firm estimates on firm-years covered by the director feed (written 2026-12-31 11:15 KST, before any Q8 code is run)

## Why
The empirical pipeline gate (2026-12-31) found that the firm-year panel of `rebuild_k_timing.py` (integrated_panel_k_art.csv, 133,231 firm-years) fills the tie counts with zero (line 911) for every firm-year without a recorded tie. For firms that appear in the Audit Analytics director feed in that year this zero is a true zero. But 14.65 percent of the firm-years belong to registrants with no director or officer event at all in the feed, and 21,809 firm-years precede the registrant's first event in the feed. There the zero means "not observed". The rule of the gate is that a missing value is not turned into an economic zero without a check.

## Sample and estimator (copied, not re-specified)
Panel: data/integrated_panel_k_art.csv. Estimator: PanelOLS with entity and time effects, clustered by entity, drop_absorbed=True, exactly as `rebuild_k_timing.py` lines 916-918. Specifications copied from lines 935-938:
- row 13: restate_onset on nexp5_lag1 + nnew_lag1 + degree_lag + betweenness_lag + size + leverage + roa + had_prior_restate;
- row 14 (stock): restate_onset on nexp5_boy + nalive_boy + the same controls + had_prior_restate;
- row 16 (inbound): restate_onset on nexp5_in_lag1 + nnew_in_lag1 + nnew_out_lag1 + nexp5_out_lag1 + controls + had_prior_restate.
Feed coverage: the registrant's first event of any kind in data/directors_officers_full.csv (CIK normalised as in module K), the same quantity as FIRST_EVENT_ALL in module K (line 154).

## Known-answer controls (before any new number is used)
K1: on the full panel the three coefficients reproduce K_rebuild_art.json K2_panel models lag1_onset_exposed5y_plus_prior, boy_stock_onset_exposed5y_plus_prior and lag1_onset_inbound_recent5y_plus_prior within 1e-6 (coefficient) and 1e-6 (SE).
K2: the covered sample has fewer firm-years than the full panel, and every dropped firm-year either belongs to a registrant without a feed event or precedes its first event year.

## Estimates
S1: firm-years of registrants with at least one feed event, from the calendar year of the first event onward (year >= first event year).
S2: S1 without the calendar year of the first event itself (year > first event year), to allow for a first event recorded during the year.
For each sample, the three coefficients and SEs above, n, and the onset rate.

## Expected ranges (written before the run)
Row 13 in S1 and S2: +0.20 to +0.80 percentage points per tie, SE 0.24 to 0.35. Row 14: +0.15 to +0.70, SE 0.15 to 0.25. Row 16: +0.20 to +0.90, SE 0.33 to 0.50. Coding-error boundary: any coefficient beyond ±3 points or any SE outside 0.05 to 1.0 points is inspected as a possible error before it is read.

## Reading rule
1. If each of the three S1 coefficients lies within 0.15 points of the full-panel value and keeps its sign, the text says that the within-firm estimates are unchanged when firm-years outside the feed's coverage are dropped, and reports the S1 values once (Section 4.6 and the notes to Appendix Table A.4).
2. Otherwise the S1 estimates become the reported within-firm estimates in Sections 1, 4.6, 5.1 and 6.1 and Table 10, the full-panel estimates are reported beside them, and every sentence that relies on 0.48 (t = 1.86) or 0.40 (t = 2.4) is rechecked against the S1 values.
3. S2 is reported in the notes only.
