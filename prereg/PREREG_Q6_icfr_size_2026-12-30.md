# Pre-specification memo — module Q6: the internal-control pre-formation gap with destination size held fixed (written 2026-12-30, before any Q6 code was run)

Origin: review round 11 (2026-12-30, Fable 5.2), MUST-FIX 2: "Add the internal-control pre-gap (−6.1, SE 0.9) to the H1 verdict. Estimate its size-adjusted version, which Appendix C says was not done." The online appendix states: "Exposed destinations are larger (mean log assets 7.36 against 6.48 among Compustat-linked destinations), and we have not estimated a size-adjusted version of this internal-control gap." Author instruction (2026-12-30): proceed with the recommended review series, applying each round.

## Sample and estimator (copied, not re-specified)
Pairs and internal-control windows: rebuild_m_icfr.py lines 45–63 copied verbatim (appointment-direction pairs formed by 2022; a destination opinion in each three-year window; adverse = any 'N' opinion in the window). Estimator `did` of rebuild_m_icfr.py (two-way clustered by origin and destination), with formation-year effects (yfe=True). Destination size: log total assets in the fiscal year before the appointment (else two years before, else the appointment year), as `size_before` in rebuild_q3_followups.py, from data/compustat_financials.csv via data/cik_gvkey_crosswalk.csv. Exposure: any prior restatement (exposed) and within five years (exposed5y).

## Known-answer control (before any new number is used)
K1: the covered sample size equals the stored M_icfr_art.json coverage.pairs_with_opinion_in_both_windows. K2: `did` without year effects reproduces the stored any-exposure adverse pre-gap −6.098 within 0.005 pp. K3: `did` with year effects reproduces the stored did_cohortFE pre-gap within 0.005 pp. Any failure: stop.

## Estimates
Q6.1 On covered pairs with destination size known: pre-gap and change with formation-year effects, (a) without size, (b) with destination log assets and its interaction with post. Any and recent exposure.
Q6.2 The same with formation-year effects and both firms' log assets (pairs with both sizes).
Q6.3 Shares: covered pairs with destination size known; mean log assets of exposed and unexposed destinations in that sample.

## Expected ranges (written before the run)
Q6.1(a) any-exposure pre-gap on the size sample: −7.5 to −4.5. Q6.1(b): −5.0 to −1.0 (larger firms report adverse opinions less often, so holding size fixed should shrink the negative gap without removing it). Coding-error boundary: |pre-gap| > 15 or SE outside 0.5 to 2.5.

## Reading rule
1. If the 95 percent interval of Q6.1(b) for any exposure includes zero, the text says the opposite-signed internal-control pre-gap is accounted for by destination size and does not count against H1.
2. Otherwise the text reports the size-adjusted gap beside the onset gap in the H1 verdict as an outcome on which the pre-existing difference runs the other way, and the conclusion states it.

## Outcome note (2026-12-30 21:4x, after the first run, before any text was written)
Known answers K1–K3 passed. Two of the three expected ranges did not hold, both far from their bounds: the any-exposure pre-gap on the size sample is −2.97 (expected −7.5 to −4.5) and +0.77 (SE 0.75) with destination size (expected −5.0 to −1.0). Inspected first as a possible error: a second route (pre-window only, least squares with formation-year dummies) reproduces both point estimates exactly (−2.973, +0.771); the 2,649 covered pairs without a destination size (11.7 percent) have a raw pre-formation gap of −10.68 points, so the size sample excludes the pairs that carry most of the negative gap; within the size sample the pre-formation adverse rate falls monotonically across destination size quintiles and exposed destinations are larger (mean log assets 7.345 against 6.523). No coding error. Reading rule 1 applies. No estimate was added or changed after the run.
