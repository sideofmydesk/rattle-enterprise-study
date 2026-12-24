#!/bin/bash
# verify-times.sh PKG NAME — from the module root. Three rounds: append a unique comment to src/main.rt, then time
# `bazel build //PKG:NAME` (full verify of the crate) and, after another unique edit, `bazel run //PKG:NAME.dev`.
pkg=$1; name=$2; f=$pkg/src/main.rt; cp $f /tmp/claude-1002/-srv-workspaces/55c11d86-979b-5f86-9244-84a7aac5728a/scratchpad/vt-orig.rt
t() { local s=$(date +%s.%N); "$@" > /tmp/claude-1002/-srv-workspaces/55c11d86-979b-5f86-9244-84a7aac5728a/scratchpad/vt.log 2>&1; local rc=$?; awk -v a=$s -v b=$(date +%s.%N) -v rc=$rc 'BEGIN{printf "%.2fs (exit %d)", b-a, rc}'; }
for i in 1 2 3; do
  echo "// timing edit $(date +%s%N)" >> $f; echo "round $i: full verify after edit: $(t bazel build //$pkg:$name)"
  echo "// timing edit $(date +%s%N)" >> $f; echo "round $i: .dev after edit: $(t bazel run //$pkg:$name.dev)"
done
cp /tmp/claude-1002/-srv-workspaces/55c11d86-979b-5f86-9244-84a7aac5728a/scratchpad/vt-orig.rt $f
