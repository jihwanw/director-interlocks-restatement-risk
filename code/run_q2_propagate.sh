#!/bin/zsh
# Module Q2 propagation (2026-12-25): rebuild every construction and result module without the ties dated by a misdated destination appointment
# (data/q2_drop_appointments.csv, PREREG_Q2 reading-rule outcome 1). Order as in README.md. Run from the repository root.
set -u
PY=${PY:-python3}   # set PY to the interpreter with the packages listed in README.md
DROP=(--drop-appointments data/q2_drop_appointments.csv)   # arrays split the same way under bash and zsh (2026-12-31)
AUX=(--aux-file data/directors_officers_wrds_2026-10-13.csv.gz)
step() { echo "=== $(date '+%H:%M:%S') $*"; "$@" > /tmp/q2prop_$(echo "$*" | tr -c 'a-zA-Z0-9' '_' | cut -c1-60).log 2>&1; echo "    exit=$?"; }
# primary sample (_art) is run separately first; the variants:
step $PY code/rebuild_k_timing.py --suffix _full "${DROP[@]}"
step $PY code/rebuild_k_timing.py --max-firms 6 --suffix _le6 "${AUX[@]}" "${DROP[@]}"   # --aux-file as recorded in K_rebuild_le6.json K0_edges.aux_merge (corrected 2026-12-31, Q9 deviation D2)
step $PY code/rebuild_k_timing.py --sample artifacts --keep-common-surnames --suffix _artns "${AUX[@]}" --person-key name_mid "${DROP[@]}"
step $PY code/rebuild_k_timing.py --sample artifacts --suffix _art_name "${AUX[@]}" --person-key name "${DROP[@]}"
step $PY code/rebuild_k_timing.py --sample artifacts --suffix _art_noest "${AUX[@]}" --person-key name_mid --drop-estimated-dates "${DROP[@]}"
for s in _art _le6; do step $PY code/rebuild_l_identification.py --suffix $s --max-firms 0; done
step $PY code/rebuild_m_icfr.py --suffix _art
step $PY code/rebuild_n_sorting.py --suffix _art
step $PY code/rebuild_n_cotiming.py --suffix _art
step $PY code/rebuild_n_reviewer.py --suffix _art
step $PY code/rebuild_n_contamination.py --suffix _art
step $PY code/rebuild_n_observability.py --suffix _art
step $PY code/rebuild_n_eventtime.py --suffix _art
step $PY code/rebuild_n_inference.py --suffix _art
step $PY code/rebuild_n_relative.py --suffix _art
step $PY code/rebuild_n_iref.py --suffix _art
step $PY code/rebuild_n_iref_b.py --suffix _art
step $PY code/count_event_flow.py
step $PY code/opinion_filing_lag.py
step $PY code/title_share.py
step $PY code/check_claims_n6.py --suffix _art
echo "=== done $(date '+%H:%M:%S')"
