#!/bin/bash
# loc.sh DIR — non-blank, non-comment lines. code: src/*.rt minus contract clause lines; contract: requires/ensures
# clause lines in src plus specs/*.antt; proof: proofs/*.antt.
d=$1
strip() { grep -v -E '^\s*(//|--)' "$@" | grep -v -E '^\s*$'; }
src=$(strip $d/src/*.rt | wc -l)
clauses=$(strip $d/src/*.rt | grep -c -E '^\s*(requires|ensures|always)\b')
specs=$(strip $d/specs/*.antt 2>/dev/null | wc -l)
proofs=$(strip $d/proofs/*.antt 2>/dev/null | wc -l)
echo "code=$((src-clauses)) contract=$((clauses+specs)) (clauses=$clauses specs=$specs) proof=$proofs"
