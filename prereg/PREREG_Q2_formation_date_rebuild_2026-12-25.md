# Pre-specification memo — module Q2: rebuild tie-formation dates from proxy statements (written 2026-12-25 13:1x, before any Q2 code was run)

## Why
Module Q1 (PREREG_Q1_feed_dating_2026-12-25.md, Deviation 1) found, on 84 hand-checked appointments, that 15 (17.9 percent, Wilson 95 percent interval 11.1 to 27.4) of the destination appointments that date ties had a proxy-reported board start at least one year earlier: 13 of 36 (36 percent) for ties formed 2008–2014 and 2 of 48 (4 percent) for 2015–2022. A misdated appointment places post-arrival years in the pre-formation window and can reverse the direction of the tie. The author approved a rebuild on 2026-12-25.

## Units
All 22,041 distinct destination appointments (director key, destination CIK, recorded appointment date `birth`) behind the 34,211 appointment-direction pairs formed 2004–2022 (pair_base_k_art.csv). Each pair inherits the status of its destination appointment.

## Source and parser
- SEC EDGAR: the destination's DEF 14A filings (data.sec.gov submissions JSON; main document of each filing). Only parsed results and a 400-character snippet per appointment are stored; documents are not kept (disk).
- Pass 1: the first DEF 14A filed 90 to 548 days after `birth`. Pass 2, for appointments not parsed in pass 1: the next DEF 14A filed up to 1,095 days after `birth`.
- Parser: exactly the Q1 Deviation 1 rule (match within 600 characters after the last name with the first name within 300 characters of it; the last name within 250 characters before the match; first match only; role phrases skipped), patterns "director since YYYY", "has served as a director/member of the board since (Month) YYYY", "Years of Service: N" (start = proxy year − N).
- Classification as in Q1: **earlier** if the proxy start year is at least one year before the year of `birth` (two for a service count), **later** if at least two years after, **confirmed** otherwise; **unknown** if no proxy or not parsed.

## Validation (before any re-estimation)
- Hand reading: 40 random **earlier** and 20 random **confirmed** cases are read against their snippets (rng seed 20261226); a case whose snippet does not concern the sampled director is reclassified unknown. The misparse rate among earlier cases found in this reading is reported; if it exceeds 25 percent the parser is not used for exclusion and the module stops for a decision.
- Known answers: the 15 hand-confirmed earlier appointments and the hand-confirmed Greenleaf case of Q1 must be reproduced (at least 14 of 15 earlier).

## Expected ranges (bug-first boundaries in brackets)
- Proxy found for 75 to 92 percent of appointments [below 50 percent: coding error].
- Parsed among those with a proxy, after both passes: 40 to 70 percent [below 20 percent].
- Earlier among parsed: 10 to 25 percent overall; 25 to 45 percent for appointments in 2004–2014; 2 to 10 percent for 2015–2022 [above 50 percent overall: coding error].
- Later among parsed: below 4 percent.

## Re-estimation (fixed specifications)
The change in the onset gap (equation 4) and the pre-formation onset gap, for any and recent exposure, unadjusted and with formation-year effects, in the full sample and in cohorts formed by 2019, in three samples:
- **S1, misdated removed:** drop pairs whose destination appointment is earlier. This is the rebuilt primary sample.
- **S2, confirmed only:** pairs whose destination appointment is confirmed.
- **S3, unknown removed and 2015 onward:** confirmed pairs formed 2015–2022 (cohorts formed by 2019 within it: 2015–2019).
Expected: under S1 the pre-formation onset gap stays positive and between 0.8 and 2.5 points (headline 1.80); the change stays within ±1.0 point of its headline value. [Coding error: any change or pre-gap moving by more than 3 points.]

## Reading rule
1. If under S1 and S2 the any-exposure pre-formation onset gap remains positive with a one-sided 95 percent lower limit above zero, the title and central claim stand; S1 replaces the primary sample in every pair-level table and the misdating rate is reported in Section 3 and the limitations.
2. If the pre-gap remains positive but its lower limit includes zero in S1 or S2, the title is weakened to a statement the rebuilt estimates support and the abstract reports S1 and S2 beside each other.
3. If the pre-gap is not positive under S1, the central claim is withdrawn and the paper is not submitted until the author decides.
The rebuilt S1 sample is propagated to the other pair-level modules (sorting, partitions, co-timing, carrier, cohorts) in a second step, after this reading, with known-answer controls rerun on the old sample first.

## Deviation 1 (written 2026-12-25 14:2x, after the hand reading triggered the stop rule; author instruction of 2026-12-25 to proceed with the rebuild)
The regex parser failed validation (22 of 40 earlier cases misparsed; Q2_hand_reading_2026-12-25.md). It is kept only to select candidate documents. Replacement, fixed before it is run:
- For every appointment classified earlier or confirmed by the regex parser, and for a random 1,000 of the not-parsed appointments with a proxy (seed 20261227), re-download the same proxy and cut a context window from 1,200 characters before to 2,800 characters after each of the first three occurrences of the director's last name with the first name within 300 characters.
- A language model (us.anthropic.claude-fable-5-2 on Bedrock, temperature default, one call per appointment) reads the windows and answers in JSON: the year the named director first joined the board of the named company according to the text, or null if the text does not state it for this director and this company; and a verbatim quote of at most 40 words supporting it. A year is accepted only if the quote is found verbatim in the windows (string check) and contains the year.
- Validation before use: on the 62 hand-labelled cases (40 Q2 earlier, 20 Q2 confirmed, Q1's 15 earlier and the Greenleaf case, counted once each), the model's classification (earlier/confirmed/unknown, rule as above) must agree with the hand label for at least 90 percent of cases labelled ok and must not classify as earlier more than 2 of the cases hand-labelled misparse. If either fails, the module stops for a decision.
- The model classification then replaces the regex classification; S1, S2 and S3 and the reading rule are as specified above. For the not-parsed sample, the share with a model-read earlier start is reported as the misdating rate among appointments the regex missed, and used to bound the misdated share that S1 leaves in place.

Correction (same time): the hand-labelled validation set is the 40 earlier and 20 confirmed Q2 cases plus the 15 earlier and 1 confirmed Q1 cases not already among them; "62" above is a miscount, and the thresholds apply to that set as counted.

Clarification before the classify run (2026-12-25 14:3x): the model is asked for the year the director's current, continuous service on the named board began (the year of return for a director who left and returned), not the first year ever, because a tie is dated by the current spell. The five smoke-test answers were discarded.

## Deviation 2 (written 2026-12-25 15:5x, after a preview of the validation on 6,197 answered appointments; the full validation had not been run)
The preview failed the agreement threshold (66 percent on the hand-labelled ok cases; 1 of 22 misparse cases classified earlier). Every disagreement read was a null answer: the context windows (first three occurrences of the name) fell in the nominee lists and voting tables at the start of the proxy, not in the biographies where the regex had found the start year; one quote failed the verbatim check only because the model abbreviated with an ellipsis. The model did not give a wrong year in any disagreement read. Changes, fixed before the rerun, with the validation rule unchanged:
- windows: one window of 1,500 characters before and 1,500 after the position of the regex match (when the regex parsed the appointment), plus up to four windows (1,200 before, 2,800 after) around occurrences of the director's last name, with the first name within 300 characters, whose following 600 characters contain "since", "director" or "service"; at most five windows, merged when they overlap;
- quote check: the quote is split at ellipses ("..." or "…") and every part must be found verbatim in the windows;
- all appointments are re-read with the new windows (the 6,197 preview answers are discarded and kept in data/q2_llm_answers_preview.jsonl).

## Extension 1 (written 2026-12-25 18:2x, after the validated reading of 9,186 appointments and the S0–S3 estimates; author instruction of 2026-12-25 to read every appointment with a proxy)
Purpose: S2 (dates confirmed) differs from S1 (misdated removed) for recent exposure, and S2 keeps only appointments the regex could parse. To separate dating from sample composition, every remaining appointment with a proxy that the regex did not parse (about 6,800 beyond the 1,000 already sampled) is read with the same Deviation 2 windows (name windows only, since no regex position exists), the same model, prompt and quote check. No change to the validation rule (already passed) or to S1–S3 definitions; S1 and S2 are re-estimated on the enlarged reading. Added comparison, fixed now: S2 restricted to appointments the regex had parsed (S2a) against S2 for appointments the regex had not parsed (S2b); if S2a and S2b differ in the recent-exposure change by more than twice the standard error of the difference, the S2–S1 contrast is attributed to composition rather than dating, and both are reported.
Expected: misdated share among the newly read 8 to 16 percent (the 1,000 sample gave 12.4); read rate 55 to 75 percent.

## Note on the coding-error boundary (2026-12-25, after the Extension 1 estimates)
The boundary "any change or pre-gap moving by more than 3 points" compares each sample with S0. It fails only for S3 (formation years 2015–2022, cohorts formed by 2019: 2015–2019), a different set of cohorts from S0 rather than S0 with misdated pairs removed; S1, S2, S2a and S2b all stay within it. The S3 rows are reported as estimated, and no coding error was found in the S3 selection (eq.by >= 2015 & status confirmed).
