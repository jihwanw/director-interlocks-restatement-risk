# Pre-specification memo — module Q1: how often does the feed misdate the formation of a tie? (written 2026-12-25, before any Q1 code was run)

## Why
The EDGAR check of the named cases (NAMED_CASE_PRIMARY_CHECK_2026-12-24.md) found that the Audit Analytics director feed records Jeffrey Ettinger's appointment as Ecolab's Lead Director (4 May 2017) as an "Appointed" board-member event and has no record of his election to Ecolab's board about two years earlier (Ecolab DEF 14A 2017: "Years of Service: 2"). The spell builder opens a seat at the first appointment, so this tie is dated two years late. If this is common, pre-formation outcomes are partly post-formation outcomes and the central timing comparison (equation 4) is contaminated. Q1 measures the rate and, under a fixed rule, its effect on the headline change.

## Sample
The 34,211 appointment-direction pairs formed 2004–2022 (pair_base_k_art.csv, src_is_origin == True, by <= 2022). The formation date is the destination spell start (`birth`).

## Q1a — feed-internal signal (all 34,211 pairs)
Flag a pair when the same director key (first|last, as in the primary construction, matched to the event file on lower-cased first and last name) has an event at the destination company with is_bdmem_pers == 1 dated before `birth`, of an action that neither opens nor closes a seat in the construction (Re-elected or Nominated), with no departure event (Resigned, Retired, Employment Ceased, Dismissed, Declined Re-election, Not Re-elected, Deceased, Appointment Revoked/Not Accepted) at that company between that event and `birth`. Such a director was on, or standing for, the board before the recorded appointment.
- Q1a share of flagged pairs: expected 0.5 to 8 percent. Coding-error boundary: above 30 percent.

## Q1b — primary-source sample (EDGAR proxy statements)
- Draw 200 pairs at random (numpy default_rng(20261225)) from pairs formed 2008–2022 (the full-text era of EDGAR proxies), one pair per (director, destination, birth).
- For each, take the destination's first DEF 14A filed between 3 and 18 months after `birth` (data.sec.gov submissions JSON; destination company_fkey is the CIK).
- In the main proxy document, locate the director's last name and, within 1,500 characters after an occurrence that is followed or preceded within 300 characters by the first name, parse the first of: "director since YYYY" / "Director Since: YYYY" / "has served as a director (of the Company) since (Month) YYYY" / "Years of Service: N" (start year = proxy year − N).
- Classify: **confirmed** (parsed start year equals the formation year, or one year earlier for a "Years of Service" count, which rounds); **earlier** (parsed start year at least one year before the formation year, two for a service count); **later** (parsed start year at least two years after); **not parsed**.
- Expected: parse rate 35 to 75 percent; among parsed, share **earlier** 2 to 15 percent; share **later** under 5 percent (a larger share signals a parsing error). Coding-error boundary: share earlier above 50 percent, or parse rate below 15 percent.
- A random 20 of the parsed cases (or all, if fewer) are printed with the matched text window for manual reading before the reading rule is applied; any misparse found in that reading is recorded and the classification corrected for that case only.

## Q1c — effect on the headline change (fixed specification)
Re-estimate the change in the onset gap (equation 4; any and recent exposure; unadjusted and formation-year adjusted; full sample and cohorts formed by 2019) after dropping Q1a-flagged pairs. Expected: each change within ±0.5 points of its headline value; one-sided upper limits within ±0.6. Coding-error boundary: any change moving by more than 2 points.

## Reading rule (fixed now)
1. If the Q1b share earlier (point estimate) is below 10 percent and every Q1c change stays within ±0.5 points: report Q1a, Q1b and Q1c in the Online Appendix and in the limitations as a measured dating error with its effect; no rebuild.
2. If the Q1b share earlier is 10 to 20 percent, or any Q1c change moves by more than 0.5 points: report Q1c beside the headline in the main text and state the timing results conditional on it.
3. If the Q1b share earlier exceeds 20 percent: the construction must be rebuilt (dates from a primary source) before submission; the current timing results are not reported as such.

## Known-answer controls
- The Ettinger–Ecolab pair (director "jeffrey|ettinger", dst 31462, birth 2017-05-04) must parse from Ecolab's DEF 14A of 2018 as earlier (Years of Service 3 on the 2018 proxy, or "since 2015").
- The headline full-sample unadjusted change must be reproduced before any exclusion: +0.039 (K_rebuild_art.json, K1_pairs.equal_window_3y.did_onset).

## Deviation 1 (written 2026-12-25 11:3x, after the first Q1b run and its manual reading, before any rerun)
The manual reading required above found that the first parser attributed another director's "since" year to the sampled director in most "earlier" cases: the 1,500-character window after the name runs into the next nominee's biography (examples: Lee C. Banks for Jillian Evanko; Oliver G. Brewer for Laura Flanagan; Jean-François Formela for Timothy Walbert; Mr. Morral for Thomas Petro). The first run (45 earlier of 106 parsed) is therefore not a measurement and is kept only as the record of a failed parser.
Rerun rule, fixed before the rerun on the same cached documents and the same 200 draws:
- the match must start within 600 characters after an occurrence of the director's last name, the last name must occur within the 250 characters before the match start, and no other match of any pattern may lie between that last-name occurrence and the match;
- role phrases are not tenure: matches preceded within 40 characters by "lead", "chair", "chairman", "presiding" or "lead independent" are skipped;
- every case classified **earlier** by the rerun is read by hand against its snippet and reclassified if the snippet does not concern the sampled director (recorded per case);
- the expected ranges and the reading rule above are unchanged.
