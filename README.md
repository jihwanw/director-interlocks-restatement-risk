# Restatement Clustering in the Board Interlock Network Begins Before the Director Arrives

Replication code for the manuscript of that title (Kim and Woo, 2026; submitted to *International Review of Economics & Finance*). Release v3.4 is the archive of the submitted version: every result, table and figure of the submitted manuscript comes from its code and result files. Release v3.0 carries the earlier title "Restatement Clustering in the Board Interlock Network Is in Place Before the Director Arrives"; releases v1.0 and v2.0 carry the title of the superseded accounting-journal version, "Director Interlocks and Restatement Risk: Appointment, Disclosure, and Departure".

This repository contains the code that builds the dated, directed board-interlock network from Audit Analytics board-member events,
estimates every number in the manuscript, generates every table and figure from the results JSON files, and audits the manuscript's
numbers against those files. Aggregate results (`results_rebuild/*.json`) are included; the licensed microdata are not.

## Data (licensed; not redistributed)
- Audit Analytics via WRDS: `audit.feed17_director_and_officer_chan` (board-member events; extract 2026-06-09, middle names and committee
  text 2026-10-13), `audit.feed39_financial_restatements` (2026-06-09), `audit.feed11_sox_404_internal_controls` (2026-10-13).
- Compustat via WRDS: `comp.funda` (fundamentals; historical SIC `sich`), `comp.company`.
- SEC EDGAR submissions API: SIC codes, current and former names, business address (fetched 2026-10-09/10 by `code/fetch_sec_sic.py`, `code/fetch_sec_address.py`).
Place the extracts in `data/` with the file names expected by `code/rebuild_k_timing.py` (see its header docstring).

## Pipeline (run from the repository root; Python 3.13, pandas, numpy, scipy, statsmodels, linearmodels, lifelines, networkx)
```
python code/rebuild_k_timing.py --sample artifacts --suffix _art  --aux-file data/directors_officers_wrds_2026-10-13.csv.gz --person-key name_mid   # primary sample
python code/rebuild_k_timing.py --suffix _full                                                                                                   # all directors, no exclusions
python code/rebuild_k_timing.py --max-firms 6 --suffix _le6                                                                                       # alternative: six-firm cap
python code/rebuild_k_timing.py --sample artifacts --keep-common-surnames --suffix _artns --aux-file ... --person-key name_mid                   # variant
python code/rebuild_k_timing.py --sample artifacts --suffix _art_name  --aux-file ... --person-key name                                           # variant
python code/rebuild_k_timing.py --sample artifacts --suffix _art_noest --aux-file ... --person-key name_mid --drop-estimated-dates               # variant
python code/rebuild_l_identification.py --suffix _art --max-firms 0      # identification layer (latent exposure, falsification, event study, bounds)
python code/rebuild_m_icfr.py --suffix _art                              # SOX 404 outcome; appointment-level analysis
python code/rebuild_n_sorting.py --suffix _art                           # module N (2026-12): appointment equation, where experienced directors go, partitions, five-year windows, revelation lag
python code/rebuild_n_cotiming.py --suffix _art                          # co-timing of connected firms' onsets against pseudo-origin benchmarks (industry, auditor, prior filing, fiscal-year end, onset count), two-way SEs
python code/rebuild_n_reviewer.py --suffix _art                          # Gelbach decomposition of the pre-formation gap, origin controls, mature cohorts, interaction contrasts
python code/rebuild_n_contamination.py --suffix _art; python code/rebuild_n_observability.py --suffix _art; python code/rebuild_n_eventtime.py --suffix _art; python code/rebuild_n_inference.py --suffix _art
python code/rebuild_n_relative.py --suffix _art                          # the pre/post comparison on a relative scale (logit and Poisson/log-relative-risk forms of the stacked model)
python code/count_event_flow.py; python code/opinion_filing_lag.py       # the Data-section event counts and the SOX 404 opinion lag
python code/rebuild_n_iref.py --suffix _art; python code/rebuild_n_iref_b.py --suffix _art   # module N10 (2026-12-24): change in the gap by shared attribute, carrier rows, shared-circle appointment terms, late cohorts
python code/rebuild_q_feed_dating.py --stage local; python code/rebuild_q_feed_dating.py --stage edgar   # module Q1 (2026-12-25): how often the feed's appointment date is later than the proxy's
python code/rebuild_q2_proxy_dates.py --stage fetch                     # module Q2: DEF 14A filings for every destination appointment (SEC EDGAR), first reading
python code/rebuild_q2_estimate.py --stage validate                     # module Q2: counts of the first reading, hand-reading sheet, Q1 known answers
python code/rebuild_q2_llm.py --stage contexts [--all-not-parsed]; python code/rebuild_q2_llm.py --stage classify [--all-not-parsed]   # module Q2, Deviation 1 and Extension 1: passages naming the director and the language-model reading (Amazon Bedrock)
python code/rebuild_q2_apply.py                                         # module Q2: appointment status, validation against the hand labels, drop list
python code/rebuild_q2_estimate.py --stage estimate --status-file data/q2_status_llm.csv   # module Q2: the dating samples S0 to S3
zsh code/run_q2_propagate.sh; zsh code/run_q2_variants.sh               # module Q2: every construction and result module above, rerun without the ties of misdated appointments
python code/rebuild_q3_followups.py --suffix _art                       # module Q3 (2026-12-26): drift ranges, change by formation cohort, confirmed-date contrast, partition-specific cohort effects
for s in sample a b c report; do python code/rebuild_q4_validation.py --stage $s; done   # module Q4 (2026-12-26): validation of the proxy-year discrepancy flags
python code/rebuild_q5_histsic_baseline.py --suffix _art                # module Q5 (2026-12-30): pre-formation gap on pairs with historical industry codes, with and without the industry term
python code/check_claims_n6.py --suffix _art                             # sentence-level claims asserted on the result files (fails if one no longer holds)
python code/make_tables_k.py; python code/make_tables_l.py; python code/make_tables_m.py; python code/make_tables_n.py; python code/make_tables_iref.py; python code/make_tables_q2.py; python code/make_tables_q3.py; python code/make_prereg_ledger.py; python code/make_definitions.py; python code/split_table_notes.py   # tables and figures
python code/audit_numbers_k.py                                           # every number in the prose traced to a JSON value
python code/reproduce_headlines.py                                       # independent re-estimation of the headline numbers
```
Every module added after the design was fixed was run against expected ranges written down beforehand; the memos and outcome notes are in `prereg/` (see `prereg/README.md` for the hashes recorded before each run) and are summarised in the manuscript's Appendix D (`make_prereg_ledger.py` builds its table from the `preregistration_check*` blocks of the result files).
`PRIMARY_SUFFIX` (default `_art`) selects the primary sample for the generators and audits.

- `code/make_figures_design_network.py` draws the design schematic (Figure 3) and the network snapshot and ego networks (Figure 2) from the primary-sample edge lifecycles, tenure spells and restatement records, and writes the counts it prints to `results_rebuild/N_figures_design_network.json`.
- `code/split_table_notes.py` runs after the table generators: it replaces each long table note with a short one and writes the explanatory text to `tables_auto/lead_<table>.tex`, which the manuscript inputs before the table (appendix tables); table bodies are left unchanged.

## Releases and archive
- `v1.0` (2026-03-05): code of a superseded version of the paper, submitted to another journal under a different title; archived at Zenodo 10.5281/zenodo.18872817.
- `v2.0-results` (2026-10-15): the code state that produced the results of the v2.0 manuscript.
- `v3.4` (2026-12-31): the archive of the submitted International Review of Economics & Finance version after the second series of ten internal reviews. Modules Q6 (`code/rebuild_q6_icfr_size.py`, memo `prereg/PREREG_Q6_icfr_size_2026-12-30.md`: the internal-control pre-formation gap with destination and both firms' size held fixed) and Q7 (`code/rebuild_q7_round13_contrasts.py`, `code/make_tables_q7.py`, memo `prereg/PREREG_Q7_round13_contrasts_2026-12-30.md`: industry location on historical codes, timing contrasts by shared attribute, the internal-control carrier contrast and the capped audit-committee contrast). Generator changes, no change to any earlier estimate: Table 5 prints the three-year post-formation gap of each row and compares each row only with the life-of-tie level of its own exposure; Table 10 gains a panel of one line per hypothesis; table labels describe an error begun but not yet disclosed; the tenth and eleventh ledger sets; claims C96–C107 in `check_claims_n6.py` (among them the post-formation gaps, the never-filed pre-formation gaps, and the internal-control carrier change relative to unexposed pairs). Zenodo version DOI: 10.5281/zenodo.25807149 (https://doi.org/10.5281/zenodo.25807149).
- `v3.3` (2026-12-30): the archive of the submitted International Review of Economics & Finance version after the author-directed restructure. Module Q5 (`code/rebuild_q5_histsic_baseline.py`, memo `prereg/PREREG_Q5_histsic_baseline_2026-12-30.md`): the pre-formation onset gap on the 20,057 pairs with historical Compustat industry codes, with and without the industry term, and within same- and different-industry pairs. Generator changes, no change to any earlier estimate: hypothesis labels H1–H4 replace P1–P7 in the verdict table; the comparison group is called "unexposed" in every table, note, figure label and definition; every table note is at most three lines, with the full generated note kept as a lead paragraph or in the online appendix (`split_table_notes.py`, `make_prereg_ledger.py`); Appendix Table B.4 gains the Q5 rows; the ledger gains its ninth set; claims C94–C95 assert the Q5 sentences. Zenodo version DOI: 10.5281/zenodo.25791659 (https://doi.org/10.5281/zenodo.25791659).
- `v3.2` (2026-12-26): the archive of the submitted International Review of Economics & Finance version. The formation date of every tie is checked against the appointing firm's proxy statement, and the ties of appointments that the proxy dates at least a year earlier are dropped from every estimate (modules Q1, Q2). The release also contains modules N10, Q3 and Q4 (validation of the proxy-year discrepancy flags), the table generators `make_tables_iref.py`, `make_tables_q2.py` and `make_tables_q3.py`, the eighth set of the pre-registration ledger, and the memos in `prereg/`. Every result file in `results_rebuild/` was regenerated on the rebuilt sample. Zenodo version DOI: 10.5281/zenodo.25676664 (https://doi.org/10.5281/zenodo.25676664).
- `v3.1` (2026-12-22): the International Review of Economics & Finance submission, retitled "Restatement Clustering in the Board Interlock Network Begins Before the Director Arrives". Generator changes only, no estimate changes: the learning row of the verdict table reports the internal-control narrowing for recent exposure; the Panel C header of the clean-destination table states which subsample the size-tercile table uses; Figure K7 labels the origin with a leader line and its legend says that arrows are appointments to the focal firm; `code/title_share.py` computes the pre-existing share of the post-formation gap (`results_rebuild/T_title_share.json`). Zenodo version DOI: 10.5281/zenodo.25519046 (https://doi.org/10.5281/zenodo.25519046).
- `v3.0` (2026-12-07; tag v3.0 = commit 1e75dcb): the Social Networks submission — module N (sorting, co-timing, decomposition, contamination, observability, event time, inference, relative scale), the sentence-level claim checker, the pre-registration ledger generator and the regenerated figures; Zenodo version DOI: 10.5281/zenodo.24919102 (https://doi.org/10.5281/zenodo.24919102).
- `v2.0` (2026-10-23): the archived submission release of the accounting-journal version — the code of `v2.0-results` plus the final manuscript generators (`make_tables_*.py`, `make_definitions.py`, `split_table_notes.py`, `make_figures_design_network.py`), the numeric audit and documentation; Zenodo version DOI: 10.5281/zenodo.23584371 (https://doi.org/10.5281/zenodo.23584371). Concept DOI (always resolves to the latest version): 10.5281/zenodo.18872816.

## Licence
MIT (see `LICENSE`). The data are licensed by their providers and are not included.
