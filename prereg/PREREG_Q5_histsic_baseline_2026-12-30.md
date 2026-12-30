# Pre-specification memo — module Q5: is the smaller pre-formation onset gap under historical industry codes a sample effect or an industry effect? (written 2026-12-30, before any Q5 code was run)

Origin: cross-review 2026-12-30 (Anthropic referee): "Report the onset gap on the 20,057 historical-code pairs with and without the industry term." The manuscript reports the pre-formation onset gap 0.47 points (SE 0.80) on the 20,057 appointment-direction pairs whose two firms have a historical Compustat 2-digit SIC code, with formation-year effects and a same-industry (historical) indicator (`K_rebuild_art.json` K1_pairs.common_shock_controls.historical_sic.did_onset_cohortFE_sameSIChist), against 1.9 on all pairs with formation-year effects. The result files do not hold the same-sample estimate without the industry term, so the drop cannot be attributed.

Author instruction (2026-12-30): run it.

## Sample and estimator (copied, not re-specified)
Pairs: `data/pair_base_k_art.csv`, appointment direction, formed by 2022 (as rebuild_q3_followups.py). Historical code: rebuild_k_timing.py lines 676–691 copied verbatim (Compustat `sich` of the formation fiscal year, else the nearest of y−1, y−2, y−3, y+1, via the CIK–GVKEY crosswalk). Estimators `did`, `did_fe` copied from rebuild_q3_followups.py (which copies rebuild_k_timing.py). Outcome: misstated-period onset in the three years before (pre_onset_3y) and after (out_onset_3y). Exposure: any (exposed) and recent (exposed5y). Two-way clustered SE (origin, destination).

## Known-answer control (must pass before any new number is used)
K1: the historical-code sample has exactly the stored `n_rows_both_available` (20,057). K2: `did_fe` with the historical same-industry indicator reproduces the stored pre-gap 0.47 and change 0.08 within 0.005 pp. K3: `did_fe` with no extra term on all pairs formed by 2022 reproduces the stored formation-year-effects onset pre-gap of the primary sample within 0.005 pp. Any failure: stop; no Q5 number is used.

## Estimates
Q5.1 On the 20,057 pairs: pre-gap and change, (a) unadjusted (`did`), (b) formation-year effects only (`did_fe`, no extra), (c) formation-year effects + historical same-industry (= stored), for any and recent exposure.
Q5.2 On the pairs that also have a current EDGAR code (the overlap set used in the stored agreement statistic): (b), (c), and (d) formation-year effects + current same-industry indicator.
Q5.3 Attribution: sample effect = (b on all pairs) − (b on the 20,057); industry-term effect = (b) − (c) on the 20,057. SEs of differences are not computed (same pairs, correlated); the two components are reported as point decompositions.

## Expected ranges (written before the run)
Q5.1(b) any-exposure pre-gap on the 20,057 pairs: 0.6 to 1.6 (Compustat-linked destinations give 1.31 in Table 9). Industry-term effect (b − c): 0.1 to 0.6 (on all pairs the current same-industry term moves the gap from 1.9 to about 1.5). Coding-error boundary: |pre-gap| > 6 or SE outside 0.4–1.6 in any cell.

## Reading rule
1. If (b) on the 20,057 pairs is within 0.3 of 0.47, the drop is a sample effect: the text says that on pairs with historical codes the pre-formation onset gap is small with or without the industry control, and H1's size is stated for the full sample only, with the Compustat-coded subsample as the exception.
2. If (b) − (c) exceeds 0.5, the drop is an industry effect: the text says the historical same-industry indicator absorbs most of the gap on these pairs, which places the pre-existing gap within industries as measured at formation (a sorting or common-industry reading of H3), not a gap that is absent.
3. Otherwise both components are reported with their sizes.
The text reports Q5 in Section 4.2 next to the 0.47 sentence and in the H1 verdict; no other estimate is re-run.

## Deviation 1 (2026-12-30 18:1x, after the first run, before any text was written)
The industry-term effect for any exposure (0.729) lies above its expected range (0.1 to 0.6), so it was inspected first as a possible error. A hand split of the 20,057 pairs showed that same-industry pairs are less often exposed (62.6 against 77.1 percent) and have a lower pre-formation onset rate (21.7 against 26.9 percent), with a raw exposed–unexposed pre-formation gap of −0.19 points in different-industry pairs and 2.8 in same-industry pairs, so the indicator is correlated with both exposure and the outcome and absorbs the gap; the same happens with the current EDGAR indicator on the same pairs (0.578, stored). No coding error. Added to the module, as a second route and for reporting: the pre-formation onset gap within same- and different-industry pairs (historical codes), with formation-year effects and two-way clustered SE, for any and recent exposure. No pre-registered estimate is changed.
