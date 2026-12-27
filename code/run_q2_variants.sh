#!/bin/zsh
# Module Q2 propagation, part 2 (2026-12-26): the construction variants and the six-firm identification layer (zsh arrays, so options split correctly)
set -u
PY=${PY:-python3}   # set PY to the interpreter with the packages listed in README.md
DROP=(--drop-appointments data/q2_drop_appointments.csv)
AUX=(--aux-file data/directors_officers_wrds_2026-10-13.csv.gz)
n=0
step() { n=$((n+1)); echo "=== $(date '+%H:%M:%S') [$n] $*"; "$@" > /tmp/q2var_$n.log 2>&1; echo "    exit=$?"; }
step $PY code/rebuild_k_timing.py --suffix _full $DROP
step $PY code/rebuild_k_timing.py --max-firms 6 --suffix _le6 $DROP
step $PY code/rebuild_k_timing.py --sample artifacts --keep-common-surnames --suffix _artns $AUX --person-key name_mid $DROP
step $PY code/rebuild_k_timing.py --sample artifacts --suffix _art_name $AUX --person-key name $DROP
step $PY code/rebuild_k_timing.py --sample artifacts --suffix _art_noest $AUX --person-key name_mid --drop-estimated-dates $DROP
step $PY code/rebuild_k_timing.py --sample artifacts --suffix _art $AUX --person-key name_mid $DROP
step $PY code/rebuild_l_identification.py --suffix _le6 --max-firms 0
echo "=== done $(date '+%H:%M:%S')"
