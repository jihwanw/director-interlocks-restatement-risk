# Module N9 — round-6 venue request NE1: the pre/post comparison on a relative scale (run 2026-12-07 15:0x KST, re-run 15:2x after a precision fix; note generated 2026-12-07 15:32 from the result files)

Code: `50_Reproducibility_Repo/code/rebuild_n_relative.py` (stacked pairs × windows model of equation (4) re-estimated as a logit and as a Poisson/log-relative-risk GLM, two-way clustered SE by inclusion–exclusion; the LPM is the known-answer control against `K_rebuild_art.json`). Result file: `results/N_relative_art.json` (34,211 appointment-direction pairs formed by 2022; generated 2026-12-07 15:23). Pre-registration: `PREREG_N9_relative_scale_2026-12-07.md`, written before the first run. Claims C82–C84 in `check_claims_n6.py`; table `tab_relative.tex` (Appendix Table, label `tab:relative`) and the Table 4 note from `make_tables_n.py`.

## Known-answer controls (LPM must reproduce the published pp changes to 0.001 pp)
- any__nofe: recomputed +0.039 (0.824) against published +0.039 (0.824) — PASS
- any__fe: recomputed +0.192 (0.816) against published +0.192 (0.816) — PASS
- recent__fe: recomputed +0.040 (0.768) against published +0.040 (0.768) — PASS

## Pre-registration outcome: 13 of 15 held (recorded in `N_claims_art.json` as 13/15; claim C84)

| item | expected | found | outcome |
|---|---|---|---|
| any, no FE: log-RR change | +0.02 to +0.06 | +0.0334 | held |
| any, no FE: SE | 0.04 to 0.07 | 0.0391 | **missed** — the SE sits just under the lower edge of a range set by scaling the LPM SE (0.824 pp) by the window rates; the logit SE (0.0494) is inside the range; the LPM control reproduces, so this is a range-calibration miss, not an estimator fault |
| any, no FE: z below 1.5 | yes | +0.85 | held |
| any, FE: log-RR change | +0.03 to +0.12 | +0.0426 | held |
| any, FE: one-sided upper limit | +0.10 to +0.22 | +0.1065 (relative widening not excluded 11.2 percent) | held |
| recent, no FE: log-RR change | +0.08 to +0.14 | +0.1056 | held |
| recent, no FE: z | 1.5 to 2.5 | +3.07 | **missed** — the pp cell has t = 1.62 (+1.231 (0.759)); the relative scale adds the base-rate fall (under proportional risk the pp change would have been -0.83, so the observed +1.23 is +2.06 pp away from it), and the expected range understated that addition; the bug-first boundary (|z| > 4) is not crossed, the logit agrees (+0.1175, z +2.67), and the cell vanishes with formation-year × post effects (next row), so the reading is the one the manuscript already gives for the pp version of this cell: cohort composition, not a within-cohort change |
| recent, FE: log-RR change | +0.02 to +0.12 | +0.0248 | held |
| recent, FE: z below 1.5 | yes | +0.72 | held |
| logit and Poisson within 0.03 in every cell | yes | largest difference 0.0119 | held |
| implied pp change under proportional risk, any | −0.58 | -0.582 | held |
| implied pp change under proportional risk, recent | −0.83 | -0.827 | held |
| bug-first: largest |z| | below 4 | 3.07 | held |
| bug-first: FE log-RR sign equals FE pp sign | yes | all four cells agree | held |
| bug-first: logit and Poisson differ by more than 0.1 | no | 0.0119 | held |

## Cells (coefficient on exposure × post; two-way clustered SE)
- any exposure, no FE: LPM +0.039 (0.824) pp; logit +0.0315 (0.0494), z +0.64, upper limit +0.1128, widening not excluded 11.9 percent; Poisson/log-RR +0.0334 (0.0391), z +0.85, upper limit +0.0978, widening not excluded 10.3 percent
- any exposure, formation-year × post FE: LPM +0.192 (0.816) pp; logit +0.0449 (0.0498), z +0.90, upper limit +0.1268, widening not excluded 13.5 percent; Poisson/log-RR +0.0426 (0.0389), z +1.10, upper limit +0.1065, widening not excluded 11.2 percent
- recent exposure, no FE: LPM +1.231 (0.759) pp; logit +0.1175 (0.0440), z +2.67, upper limit +0.1898, widening not excluded 20.9 percent; Poisson/log-RR +0.1056 (0.0344), z +3.07, upper limit +0.1622, widening not excluded 17.6 percent
- recent exposure, formation-year × post FE: LPM +0.040 (0.768) pp; logit +0.0247 (0.0449), z +0.55, upper limit +0.0985, widening not excluded 10.4 percent; Poisson/log-RR +0.0248 (0.0345), z +0.72, upper limit +0.0816, widening not excluded 8.5 percent

## Window rates
- Any exposure: clean 25.2 → 17.0 percent, exposed 27.0 → 18.9; gap 1.80 → 1.84 pp, 7.2 → 10.8 percent of the clean rate; proportional risk implies -0.58 pp, observed +0.04.
- Recent exposure: clean 25.4 → 16.9, exposed 27.9 → 20.5; gap 2.45 → 3.68 pp, 9.6 → 21.8 percent; proportional risk implies -0.83, observed +1.23.

## Reading rule applied
The formation-year-adjusted log-RR changes have |z| < 1.96 in both exposure definitions, so the "unchanged in percentage points" wording stays; the one-sided upper limits lie below log(1.25), so the text says what is excluded: a relative widening of more than 11.2 percent (any) and 8.5 percent (recent) of the clean rate; the logit limits leave 13.5 and 10.4 percent open. The pp bounds of Table 4 remain the design's statement.

## What changed in the manuscript
- §4.2: a passage after the mature-cohort bounds states the base-rate fall, the relative gap by window, the pp change proportional risk would have produced, the logit / log-RR changes with their one-sided limits, and the no-FE recent-exposure cell as the relative-scale form of the cohort-composition widening (claims C82, C83).
- §5.1: the relative-scale sentence beside the pp verdict. Table 4 note: the base-rate sentence and the adjusted log-RR changes with their limits. Table 13 transmission row: the relative-scale bound. New Appendix Table (`tab:relative`, after the inference table): Panel A the twelve cells, Panel B the window rates and the proportional-risk implication. Appendix C: the sixth-round addition as group 4 of Table C.1 (13 of 15 held) and the sentence naming it.

## Faults found and fixed during the wiring (2026-12-07 15:1x–15:4x)
- Double rounding: the first result file stored the GLM quantities to four decimals; 0.1035 printed as 10.3 percent while the unrounded value (10.3540) rounds to 10.4. The module now stores six decimals; claim C83 failed on the four-decimal file and passes on the six-decimal one with the same text. No other value changed at the printed precision.
- The generated table's rows ended in a single backslash (an escaped `\\` lost in the f-string) and Panel B had one cell more than its header, which broke the build (3 errors). Fixed in `make_tables_n.py`; the table was also split into two tabulars with wrapped headers because the one-tabular version was shrunk to an unreadable width.
- Seven "Appendix Appendix B/C" renderings (elsarticle's `\thesection` already carries the word; three in §1, §4.3, §5.4 and four in generator notes) dated from the 2026-12-07 restructure and had passed round 6 and the text audits, which do not see rendered references. Fixed by dropping the word before `\ref{app:…}`; `pdftotext` of the build now has zero occurrences.
