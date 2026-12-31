# PREREG Q9 — every firm-year panel estimate on firm-years covered by the director feed (written 2026-12-31 11:25 KST, before any Q9 code is run)

## Why
Module Q8 re-estimated the three within-firm rows that the text interprets (rows 13, 14 and 16 of Appendix Table A.4) on firm-years the Audit Analytics director feed covers; reading rule 2 applied. The same zero-filled firm-year panel (`rebuild_k_timing.py` line 911, `integrated_panel_k<suffix>.csv`) also feeds every other firm-year estimate in the paper: the remaining rows of Appendix Table A.4 (including the rows without blank-check firms), the Nickell check with year effects only, the 2005–2020 onset rows, the pooled and out-of-sample screening logits (module K), the two-step-neighbour regressions (module L, lines 338–352, where the neighbour shares are also zero-filled at line 340), the adverse-opinion panel (module M, lines 99–112), and the same panel blocks in the variant samples `_full`, `_le6`, `_artns`, `_art_name` and `_art_noest`. Q8 did not cover them. Q9 does, with the Q8 coverage rule and no other change.

## Sample, estimator and code change
Coverage rule copied from Q8 (S1): keep firm-years of registrants with at least one event in `data/directors_officers_full.csv` (CIK normalised as in module K), from the calendar year of the first event onward. A new option `--panel-filter feed_covered` (default `none`) and `--out-tag` (default empty) are added to `rebuild_k_timing.py`, `rebuild_l_identification.py` and `rebuild_m_icfr.py`. The filter is applied to the firm-year panel after it is written or read and before any estimate; nothing else changes. Output files carry the tag `_fc`. With the default options the three modules must write byte-identical CSV panels and the same JSON as before (timestamps aside).

## Known-answer controls (before any new number is used)
K1: default-option reruns reproduce the stored K_rebuild_art, L_identification_art and M_icfr_art JSONs (all keys except timestamps) and the five panel CSVs byte for byte.
K2: in `K_rebuild_art_fc.json` the three Q8 rows (lag1_onset_exposed5y_plus_prior, boy_stock_onset_exposed5y_plus_prior, lag1_onset_inbound_recent5y_plus_prior) reproduce `Q8_feed_coverage_art.json` S1 within 1e-6 (coefficient and SE), and the estimation sample has 91,903 firm-years.
K3: every non-panel block of each `_fc` JSON (K1_pairs, K3, K4, K5 and the L and M pair-level blocks) equals the corresponding unfiltered JSON.

## Expected ranges (written before the run)
Tie-count coefficients (K2 models, Nickell, 2005–2020 rows, M2 models): S1 coefficient between the full-panel value minus 0.40 and plus 0.15 percentage points; S1 SE between 0.85 and 1.30 times the full-panel SE. Two-step and direct neighbour shares (module L, per unit share): S1 between the full value minus 1.0 and plus 0.5 points. Screening AUC gains: within 0.01 of the full-panel value. Coding-error boundary: a tie-count coefficient beyond ±3 points, a share coefficient beyond ±6 points, or an SE outside 0.5 to 2 times the full value is inspected as a possible error before it is read.

## Reading rule
1. Appendix table "Firm-year estimates on feed-covered firm-years" lists every firm-year estimate printed in the main text or the Online Appendix with the full-panel and S1 values side by side.
2. A printed sentence keeps its full-panel number when the S1 estimate keeps its sign and its classification at the 5 percent level (|t| ≥ 1.96 or not; for a stated one-sided upper limit, whether the limit still excludes the value the sentence compares it with; for a screening gain, its sign). The table note then says so once.
3. When the classification changes, the S1 value becomes the reported value in that sentence and the full-panel value is given beside it, as in Q8 reading rule 2; the sentence's reading is rechecked against the S1 value.
4. Variant-sample estimates (`_full`, `_le6`, `_artns`, `_art_name`, `_art_noest`) are reported in the same table; rule 2 and 3 apply to any sentence that cites them.
