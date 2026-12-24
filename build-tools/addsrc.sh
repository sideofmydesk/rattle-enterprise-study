#!/bin/bash
# addsrc.sh NOTES FILE...  — appends each file's text to NOTES as a fenced block.
notes=$1; shift; root=$(dirname "$notes")
for f in "$@"; do
  case $f in *.rt|*.rs) lang=rust;; *.antt) lang=text;; *.bazel) lang=python;; *) lang=text;; esac
  { echo; echo "\`${f#$root/}\`"; echo; echo "\`\`\`$lang"; cat "$f"; echo '```'; } >> "$notes"
done
