# PREREG N10 — estimations requested in the IREF ten-round series (rounds 1–3), written 2026-12-24 16:43 KST before the first run

Requested by Claude Fable 5.2 (rounds 1 and 3) and GPT-6.2 Astra (round 2); author decision 2026-12-24: "새 추정을 모두 다 진행해주세요."
Module: `code/rebuild_n_iref.py` → `results_rebuild/N_iref_art.json`. Sample, estimators and clustering exactly as `rebuild_n_reviewer.py`
(appointment-direction pairs formed 2004–2022, N = 34,211; mature cohorts = formed by 2019; stacked pre/post three-year windows; linear
probability; two-way clustered SE by origin and destination). Estimator code copied verbatim from `rebuild_n_reviewer.py`.

## Known-answer controls (the run stops if any differs from the published value by more than 0.0015 pp)
K1. δ any exposure, unadjusted, full sample = +0.04 (K_rebuild equal_window_3y did_onset).
K2. δ any exposure, formation-year effects, full sample = +0.19.
K3. δ any exposure, unadjusted, formed by 2019 = +0.69 (onset_formed_by_2019 did_onset).
K4. δ present during the misstatement, formation-year effects, full sample = −0.32.
K5. Partition pre-gap, share-none, formed by 2019 = 0.64 (N_reviewer N64).
K6. N1 appointment equation, recent exposure, coefficient on the destination's earlier filing = N_sorting value.

## N10.1 Change in the gap (δ) by partition (P7)
For each partition (same / different two-digit SIC among pairs with both known; same / different business state among pairs with both
known; same / different current auditor; none of the three shared), full sample and formed by 2019, any and recent exposure:
δ unadjusted and with formation-year × post effects. Plus the contrast in δ between same and different pairs as the exposure × post ×
same coefficient of one stacked regression (all main effects and two-way interactions included), two-way clustered.
Expected: partition δ between −3 and +4 pp, SE 1.0–2.5; contrasts in δ between −4 and +4, SE 1.4–3.0; none-shared δ formed by 2019 within
[−1, +3] (the pre and post gaps are 0.64 and 1.56). No contrast expected to have |t| > 2.
Bug-first: any |δ| > 6, any SE < 0.5 or > 5, a contrast SE smaller than the larger of its two partition SEs.

## N10.2 Carrier condition (P2, Table 1 "largest for directors present during the misstatement")
(a) Rows formed by 2019 for the three carrier definitions (present during the misstatement; present at the filing; present ex post),
unadjusted and with formation-year effects, with one-sided 95 percent upper and lower limits.
(b) Carrier minus non-carrier contrast in δ among all pairs: indicators E (any exposure) and C (carrier: present during the misstatement,
a subset of E, asserted), stacked with E, C, post, E × post, C × post; the C × post coefficient is the carrier excess in δ over
non-carrier exposed pairs, both measured against clean pairs. Full sample and formed by 2019, unadjusted and with formation-year × post.
Expected: (a) δ between −2.5 and +3, SE 0.9–1.5; (b) contrast between −3 and +2 (full-sample point estimates −0.32 versus +0.19 suggest a
negative contrast near −0.5), SE 0.9–2.0, |t| < 2.
Bug-first: C not a subset of E; contrast SE below 0.6; |contrast| > 5.

## N10.3 Appointment equation with shared-circle terms (P6 against a prior common shock)
N1 specification (dependent: exposure indicator; regressors: the destination's filed record in the previous 12 months, months 13–36,
at any earlier date, adverse internal-control opinion, has opinion, feed age, undisclosed misstatement at the appointment; formation-year
effects; two-way clustered) plus same SIC2 (with both-known indicator), same state (with both-known), same current auditor; then plus the
interactions of the earlier-filing indicator with each shared term. Dependent: any, recent and carrier exposure.
Expected: coefficient on the destination's earlier filing falls by less than one third when the shared terms are added (recent: from about
4.5 to 3.0–5.0; any: from about 6.1 to 4.0–7.0); interactions between −5 and +5 with SE 1.5–4; same-industry coefficient negative for any
exposure (exposed pairs are 8.5 points less often in the same industry).
Bug-first: the earlier-filing coefficient changes sign; any SE < 0.4.

## Reading rules (fixed now)
- P7: if no contrast in δ has |t| ≥ 1.96 in either sample, the text states that the change does not differ detectably by shared
  attribute and reports the contrasts with their SEs; the location verdict stays a statement about the pre-existing gap.
- Carrier: if the carrier-minus-non-carrier contrast is not positive with |t| ≥ 1.645, Table 1's "largest for carriers" is reported as not
  supported; the carrier rows formed by 2019 enter Table 4 and the conclusion with their limits.
- P6: if the earlier-filing coefficient keeps at least two thirds of its size with the shared terms, the text says sorting on the record
  is not explained by shared industry, state or auditor at the appointment; otherwise the verdict is downgraded.
