# Pre-specification memos and analysis notes

These are the internal memoranda that the manuscript's Appendix D and its pre-registration ledger table refer to. Each memo was written before the first run of the analysis it concerns. None was filed with an external registry, and none carries an independent time stamp. The ledger table is built by `code/make_prereg_ledger.py` from the `preregistration_check` blocks of the result files in `results_rebuild/`.

| Ledger set | Memo | Module and result file | Outcome note |
|---|---|---|---|
| Sorting and co-timing analyses | ranges in the docstrings of `code/rebuild_n_sorting.py` and `code/rebuild_n_cotiming.py` (written 2026-12-01, before the first run) | `N_sorting_art.json`, `N_cotiming_art.json` | — |
| First set | `PREREG_N6_reviewer_requests_2026-12-05.md` | `N_reviewer_art.json`, `N_cotiming_art.json` | `ANALYSIS_NOTE_N6_2026-12-05.md` |
| Second set | `PREREG_N7_round2_requests_2026-12-05.md` | `N_contamination_art.json`, `N_cotiming_art.json`, `N_observability_art.json`, `N_eventtime_art.json`, `N_inference_art.json` | `ANALYSIS_NOTE_N7_2026-12-05.md` |
| Third set | `PREREG_N8_round5_requests_2026-12-06.md` | `N_cotiming_art.json`, `N_observability_art.json`, `N_sorting_art.json` (blocks marked N8) | `ANALYSIS_NOTE_N8_2026-12-06.md` |
| Fourth set | `PREREG_N9_relative_scale_2026-12-07.md` | `N_relative_art.json` | `ANALYSIS_NOTE_N9_2026-12-07.md` |
| Fifth set | `PREREG_N10_estimations_2026-12-24.md`, `PREREG_N10b_addendum_2026-12-24.md` | `N_iref_art.json`, `N_iref_b_art.json` | — |
| Sixth set | `PREREG_Q1_feed_dating_2026-12-25.md`, `PREREG_Q2_formation_date_rebuild_2026-12-25.md` | `Q_feed_dating_art.json`, `Q2_proxy_dates_art.json` | — |
| Seventh set | `PREREG_Q3_followups_2026-12-26.md` | `Q3_followups_art.json` | — |
| Eighth set | `PREREG_Q4_flag_validation_2026-12-26.md` | `Q4_flag_validation_art.json` | — |
| Ninth set | `PREREG_Q5_histsic_baseline_2026-12-30.md` | `Q5_histsic_baseline_art.json` | — |
| Tenth set | `PREREG_Q6_icfr_size_2026-12-30.md` | `Q6_icfr_size_art.json` | outcome note in the memo |
| Eleventh set | `PREREG_Q7_round13_contrasts_2026-12-30.md` | `Q7_round13_contrasts_art.json` | — |
| Twelfth set | `PREREG_Q8_feed_coverage_2026-12-31.md` | `Q8_feed_coverage_art.json` | — |
| Thirteenth set | `PREREG_Q9_feed_coverage_all_panel_2026-12-31.md` | `Q9_feed_coverage_all_art.json` (and the `_fc` files of modules K, L, M) | deviations D1–D4 and outcome in the memo |
| Fourteenth set | `PREREG_Q10_prefiled_onsets_2027-01-03.md` | `Q10_prefiled_onsets_art.json` | outcome in the memo |
| Fifteenth set | `PREREG_Q11_lifeoftie_yearfe_2027-01-03.md` | `Q11_lifeoftie_yearfe_art.json` | outcome and one deviation in the memo |

## Hashes recorded before the first run

For thirteen memos, a SHA-256 hash was recorded in the module code or result file before the first run. Deviations were later appended as `## Deviation …` sections (for Q6, an `## Outcome note`), each dated, at the end of the memo. The recorded hash is the hash of the memo text up to, but not including, the newline before its first `## Deviation` or `## Outcome` heading. It can be checked with:

```
python3 - <<'EOF'
import hashlib, re
for f in ["PREREG_N10_estimations_2026-12-24.md", "PREREG_N10b_addendum_2026-12-24.md", "PREREG_Q1_feed_dating_2026-12-25.md",
          "PREREG_Q2_formation_date_rebuild_2026-12-25.md", "PREREG_Q3_followups_2026-12-26.md", "PREREG_Q4_flag_validation_2026-12-26.md", "PREREG_Q5_histsic_baseline_2026-12-30.md",
          "PREREG_Q6_icfr_size_2026-12-30.md", "PREREG_Q7_round13_contrasts_2026-12-30.md",
          "PREREG_Q8_feed_coverage_2026-12-31.md", "PREREG_Q9_feed_coverage_all_panel_2026-12-31.md",
          "PREREG_Q10_prefiled_onsets_2027-01-03.md", "PREREG_Q11_lifeoftie_yearfe_2027-01-03.md"]:
    s = open(f, "rb").read(); m = re.search(rb"\n## (Deviation|Outcome)", s); cut = m.start() if m else len(s)
    print(f, hashlib.sha256(s[:cut]).hexdigest()[:8])
EOF
```

| Memo | Hash recorded before the first run (first 8 hex digits) | Deviation sections appended |
|---|---|---|
| `PREREG_N10_estimations_2026-12-24.md` | 24bec326 | none |
| `PREREG_N10b_addendum_2026-12-24.md` | 71bc410b | 1 |
| `PREREG_Q1_feed_dating_2026-12-25.md` | b1142b8e | 1 |
| `PREREG_Q2_formation_date_rebuild_2026-12-25.md` | b8b1610f | 2 |
| `PREREG_Q3_followups_2026-12-26.md` | 8133fe3f | none |
| `PREREG_Q4_flag_validation_2026-12-26.md` | c3d0df7f | 1 |
| `PREREG_Q5_histsic_baseline_2026-12-30.md` | d493946d | 1 |
| `PREREG_Q6_icfr_size_2026-12-30.md` | 56c35407 | 1 (outcome note) |
| `PREREG_Q7_round13_contrasts_2026-12-30.md` | 3391ba6a | none |
| `PREREG_Q8_feed_coverage_2026-12-31.md` | ee67bd7d | none |
| `PREREG_Q9_feed_coverage_all_panel_2026-12-31.md` | f338984e (also committed as f1583bb before any Q9 code) | 1 (D1–D4) and an outcome section |
| `PREREG_Q10_prefiled_onsets_2027-01-03.md` | 6566f3e2 (committed as 8c7aeeb before any Q10 code) | an outcome section |
| `PREREG_Q11_lifeoftie_yearfe_2027-01-03.md` | 599e7073 (committed as 4ca8fb5 before any Q11 code) | an outcome section and one deviation |

No hash was recorded for the N6 to N9 memos when they were written.

The memos give the file paths of the authors' working folders (for example `20_IREF_2026-12-20/reviews/ten_round/`). Those folders are not part of this repository. The same files are kept here under `prereg/`.
