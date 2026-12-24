#!/bin/bash
# tbuild.sh LOG TARGET... — bazel build in the current module, logs output with start/end/wall/exit.
log=$1; shift
s=$(date +%s.%N); echo "=== START $(date -Is) bazel build $*" > "$log"
bazel build "$@" >> "$log" 2>&1; rc=$?
e=$(date +%s.%N); echo "=== END $(date -Is) exit=$rc wall=$(awk -v a=$s -v b=$e 'BEGIN{printf "%.1f", b-a}')s" >> "$log"
