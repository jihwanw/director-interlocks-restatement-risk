#!/usr/bin/env python3
"""
count_event_flow.py — the two event counts of the Data section ("removes 279,354 events for officers who are not board members"; "a further 14,672
board-member events ... neither open nor close a seat") computed from the raw feed with the exact filter of rebuild_k_timing.py (2026-12-05).
They had been typed by hand and allowlisted in audit_numbers_k.py; rebuild_k_timing.py now records them under K0_edges.event_flow at its next
full run, and until then this step writes results_rebuild/K_eventflow{suffix}.json and asserts the identity
all events - non-board-member events - unused board-member events = board-member start/end events (both sides in K_rebuild{suffix}.json).
Run from the repository root:  python code/count_event_flow.py --suffix _art
"""
import argparse, json, pandas as pd
ap = argparse.ArgumentParser(); ap.add_argument("--suffix", default="_art"); ap.add_argument("--directors-file", default="data/directors_officers_full.csv"); ap.add_argument("--out", default="results_rebuild"); A = ap.parse_args()
START_ACTIONS = {"Appointed", "Returned to Position"}                                                            # rebuild_k_timing.py:67-69
END_ACTIONS = {"Resigned", "Retired", "Employment Ceased", "Dismissed", "Declined Re-election", "Not Re-elected", "Deceased", "Appointment Revoked/Not Accepted"}
dirs = pd.read_csv(A.directors_file, usecols=["eff_date", "action", "is_bdmem_pers"])                            # rebuild_k_timing.py:77-79
dirs["eff_date"] = pd.to_datetime(dirs["eff_date"], errors="coerce"); dirs = dirs.dropna(subset=["eff_date"])
n_all = len(dirs); bd = dirs[dirs["is_bdmem_pers"] == 1]
n_non_board = n_all - len(bd); n_unused = int((~bd["action"].isin(START_ACTIONS | END_ACTIONS)).sum()); n_start_end = len(bd) - n_unused
K = json.load(open(f"{A.out}/K_rebuild{A.suffix}.json"))["K0_edges"]["event_flow"]
assert n_all == K["all_dno_events"], (n_all, K["all_dno_events"])
assert n_start_end == K["board_member_start_or_end_events"], (n_start_end, K["board_member_start_or_end_events"])
out = {"all_dno_events": int(n_all), "non_board_member_events_removed": int(n_non_board), "board_member_events_not_start_or_end_unused": int(n_unused),
       "board_member_start_or_end_events": int(n_start_end), "identity_check": "all - non_board - unused == start_or_end (asserted against K_rebuild)",
       "unused_board_member_actions": {k: int(v) for k, v in bd.loc[~bd["action"].isin(START_ACTIONS | END_ACTIONS), "action"].value_counts().items()}}
json.dump(out, open(f"{A.out}/K_eventflow{A.suffix}.json", "w"), indent=1); print(out)
