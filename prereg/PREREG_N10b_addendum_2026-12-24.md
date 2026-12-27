# PREREG N10b — addendum to N10, written 2026-12-24 before the first run (requested by Fable 5.2, round 5, MUST-FIX 1 and 2)

Module `code/rebuild_n_iref_b.py` → `results_rebuild/N_iref_b_art.json`; sample, estimators and clustering as N10 and `rebuild_n_relative.py`.

Known-answer controls (stop if any differs by more than 0.0015 pp or 0.0005 in log units): full-sample δ any unadjusted +0.039;
cohorts formed by 2020, year-adjusted δ any +0.723 (SE 0.896) and recent +0.564 (SE 0.833) (N_sorting N4 windows); full-sample Poisson
change in the log relative risk, any exposure with formation-year effects, +0.043 (N_relative).

(a) δ on the cohorts formed 2020–2022 alone, any and recent exposure, unadjusted and year-adjusted, with one-sided 95 percent limits.
Expected: negative (the full-sample 0.04 lies below the 2019-cut 0.69), between −4 and +1 pp, SE 1.2–2.5. Bug-first: |δ| > 6.
(b) Cohorts formed by 2020: δ unadjusted and year-adjusted with limits (the year-adjusted cells are the known-answer controls).
Expected: unadjusted any exposure between 0 and +1.5.
(c) Cohorts formed by 2019: logit and Poisson changes, unadjusted and year-adjusted, any and recent; and the proportional-risk pp change
implied by the window rates. Expected: Poisson year-adjusted log RR change for any exposure between +0.02 and +0.15, SE 0.04–0.08;
implied proportional-risk change between −0.9 and −0.3 pp. Bug-first: logit and Poisson changes differing by more than 0.1.

Reading rules: (a) the text reports the late-cohort change and its SE and states how much of the full-versus-mature difference the
0.05–0.18 truncation component leaves unexplained; (b) the abstract and Section 6 state the result under both the 2019 and the 2020 cut;
(c) the mature rows enter Table B.34 and the sorting prediction is stated on both scales.

## Deviation 1 (2026-12-24 20:18, after the first run stopped at the known-answer controls; no estimate was read)
The by-2020 controls failed (0.761 vs 0.723; 0.579 vs 0.564). Cause, verified on the data: N_sorting N4 rebuilds the three-year onset
windows from the restatement file with a half-open post window [t, t + 1,095 days), while the pair base used by Table 4 and by this module
closes it at t + 1,095 days; 10 of 29,401 post-window outcomes differ (pre windows identical). The module keeps the pair-base (closed)
definition for every new estimate and replaces the two by-2020 controls by a reconstruction: the half-open outcome rebuilt inside the run
must reproduce N4 (0.723, 0.564) to 0.0015 pp. Section 4.2 and Appendix A.10 will state which definition each by-2020 figure uses.
