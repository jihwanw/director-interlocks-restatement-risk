# Data directory (intentionally empty — licensed data are not redistributed)

All inputs come from WRDS (institutional subscription required) and from the SEC EDGAR submissions API.

| File expected by the code | Source | Script |
|---|---|---|
| `directors_officers_full.csv` | Audit Analytics `audit.feed17_director_and_officer_chan` (board-member and officer events; June 2026 extract) | `code/00b_download_noninteractive.py` |
| `restatements_with_dates.csv` | Audit Analytics `audit.feed39_financial_restatements` | `code/00b_download_noninteractive.py` |
| `auditor_company.csv` | Audit Analytics `audit.feed07_current_auditor` (one current auditor per registrant as of the extract) | `code/00b_download_noninteractive.py` |
| `compustat_financials.csv` | Compustat `comp.funda` | `code/00b_download_noninteractive.py` |
| `cik_gvkey_crosswalk.csv` | Compustat CIK–gvkey link (27,234 rows; the producing query is not in this repository, see note below) | — |
| `directors_officers_wrds_2026-10-13.csv.gz` | `audit.feed17_director_and_officer_chan` (middle names, suffixes, estimated-date flag, committee text) | `code/fetch_wrds_extracts_2026-10-13.py` |
| `comp_funda_sich_2004_2024.csv` | `comp.funda` historical SIC | `code/fetch_wrds_extracts_2026-10-13.py` |
| `sox404_icfr_wrds_2026-10-13.csv.gz` | `audit.feed11_sox_404_internal_controls` | `code/fetch_wrds_extracts_2026-10-13.py` |
| `sec_sic_by_cik.csv`, `sec_address_by_cik.csv` | SEC EDGAR submissions API (SIC, names, business address) | `code/fetch_sec_sic.py`, `code/fetch_sec_address.py` |

Note (2026-12-31). The four June 2026 extracts were written by `code/00b_download_noninteractive.py` (its counts match `download_manifest.json`); `code/00_download_wrds_data.py` is an earlier interactive version that pulls the auditor file from `audit.feed01_audit_opinions` and was not used for the files above. The crosswalk's CIKs agree with the CIK that `comp.funda` records for 17,847 of the 17,863 gvkeys in both files; the other 16 are registrants that later moved to a new CIK.

## Files written by the proxy-statement modules (Q1 to Q4, 2026-12-25/26)

These files are built from public SEC EDGAR filings, but they are keyed by director names taken from the licensed Audit Analytics feed, so they are not redistributed either.

| File | Written by | Content |
|---|---|---|
| `q2_def14a_lists/<CIK>.json` | `code/rebuild_q2_proxy_dates.py --stage fetch` | DEF 14A filing list per appointing firm (SEC EDGAR submissions API) |
| `q2_proxy_parse.jsonl` | `code/rebuild_q2_proxy_dates.py` | first (pattern-based) reading of the proxy statement for each destination appointment |
| `q2_llm_contexts.jsonl`, `q2_llm_answers.jsonl` | `code/rebuild_q2_llm.py` | passages that name the director, and the language-model reading (start year with a verbatim quote) |
| `q2_status_llm.csv`, `q2_drop_appointments.csv` | `code/rebuild_q2_apply.py` | appointment status (`earlier`, `confirmed`, not dated) and the list of appointments whose ties are dropped |
| `q4_units.csv`, `q4_a_rows.jsonl`, `q4_b_rows.csv`, `q4_c_answers.jsonl` | `code/rebuild_q4_validation.py --stage sample, a, b, c` | flag-validation units (1,803 flagged, 500 confirmed controls), name-test rows with the matched context, feed-record rows, second-model answers |

A new call to a language model need not return the same answer as the stored one. To reproduce the published numbers exactly, the modules must read the stored answer files. Running the reading stages again re-estimates the readings themselves.

Intermediate files (`edge_lifecycles_k*.csv`, `tenure_spells_k*.csv`, `pair_base_k*.csv`, `integrated_panel_k*.csv`, `panel_network_k*.csv`) are written by `code/rebuild_k_timing.py`.
