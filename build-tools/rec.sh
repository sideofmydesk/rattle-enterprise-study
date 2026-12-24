#!/bin/bash
# rec.sh NOTES STEPDIR LABEL CMD...   (runs CMD from the module root = dirname of NOTES)
# Appends the command, start/end, wall time, exit code and the exact output (Bazel progress lines removed) to NOTES.
notes=$1; dir=$2; label=$3; shift 3
root=$(dirname "$notes"); cd "$root"
log="$dir/$label.log"
s=$(date +%s.%N); start=$(date -Is)
"$@" > "$log" 2>&1; rc=$?
e=$(date +%s.%N); end=$(date -Is)
wall=$(awk -v a=$s -v b=$e 'BEGIN{printf "%.1f", b-a}')
clean=$(tr '\r' '\n' < "$log" | sed -E 's/\x1b\[[0-9;]*[A-Za-z]//g' | grep -v -E '^\[[0-9,]+ / [0-9,]+\]|^INFO: *$|^Loading|^Analyzing|^Computing main repo|^ *$|^INFO: (Invocation ID|Analyzed|Found|From|Elapsed|[0-9]+ process)|^Target |^  bazel-bin|^INFO: Build completed|^INFO: Running command|^INFO: Streaming|^\(.*\) Analyzing|^WARNING: .*disk_cache')
{
  echo
  echo "**Command** ($label): \`$*\`"
  echo
  echo "Start $start · end $end · wall ${wall}s · exit $rc"
  echo
  echo '```text'
  printf '%s\n' "$clean"
  echo '```'
} >> "$notes"
echo "rc=$rc wall=${wall}s"; printf '%s\n' "$clean" | tail -60
