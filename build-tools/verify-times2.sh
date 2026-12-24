#!/bin/bash
# verify-times2.sh PKG NAME — like verify-times.sh, but each edit changes a function body: main's first `return 2;`
# becomes `return N;` with N new each time, so the incremental check has a function to recheck.
pkg=$1; name=$2; f=$pkg/src/main.rt; keep=$(mktemp); cp $f $keep
t() { local s=$(date +%s.%N); "$@" > /dev/null 2>&1; local rc=$?; awk -v a=$s -v b=$(date +%s.%N) -v rc=$rc 'BEGIN{printf "%.2fs (exit %d)", b-a, rc}'; }
cur=${START:-2}; n=40
for i in 1 2 3; do
  n=$((n+1)); sed -i "0,/return $cur;/s//return $n;/" $f; cur=$n; echo "round $i: full verify after body edit (main returns $n): $(t bazel build //$pkg:$name)"
  n=$((n+1)); sed -i "0,/return $cur;/s//return $n;/" $f; cur=$n; echo "round $i: .dev after body edit (main returns $n): $(t bazel run //$pkg:$name.dev)"
done
cp $keep $f; rm -f $keep
