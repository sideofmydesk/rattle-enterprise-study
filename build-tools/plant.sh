#!/bin/bash
# plant.sh PKG NAME DESC FROM TO — from the module root: replace FROM (must occur once) by TO in PKG/src/main.rt,
# full build, report refused or passed (and the first goals), then restore. Appends to PKG/planted-bugs.txt.
pkg=$1; name=$2; desc=$3; from=$4; to=$5; f=$pkg/src/main.rt; keep=$(mktemp); cp $f $keep
python3 -I -c "import sys;p=sys.argv[1];s=open(p).read();a=sys.argv[2];b=sys.argv[3];assert s.count(a)==1,('not once',a);open(p,'w').write(s.replace(a,b))" "$f" "$from" "$to" || { cp $keep $f; exit 1; }
out=$(bazel build //$pkg:$name 2>&1 | tr '\r' '\n')
if echo "$out" | grep -q 'Build completed successfully'; then v="PASSED (bug not caught)"; else v="refused"; fi
g=$(echo "$out" | grep -E '^ *goal|^error' | head -2 | sed -E 's/ +/ /g' | cut -c1-170 | tr '\n' ' ')
echo "$desc: $v; $g" | tee -a $pkg/planted-bugs.txt
cp $keep $f; rm -f $keep
