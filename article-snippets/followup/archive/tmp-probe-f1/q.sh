#!/bin/bash
# usage: q.sh key=value ... (overrides defaults)
declare -A f=([birth]='"1980-06-15"' [quote_date]='"2026-06-15"' [financed]=false [collision]=true [comprehensive]=true [deductible_cents]=50000 [at_fault_claims]=0 [full_time_student]=false [gpa_tenths]=0 [monthly]=false)
for a in "$@"; do k=${a%%=*}; v=${a#*=}; f[$k]=$v; done
j="{"; for k in "${!f[@]}"; do j+="\"$k\":${f[$k]},"; done; j="${j%,}}"
echo "$* -> $(curl -s -X POST -H 'Content-Type: application/json' -d "$j" http://127.0.0.1:18091/quote)"
