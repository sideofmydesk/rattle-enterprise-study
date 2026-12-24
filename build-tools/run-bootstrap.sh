#!/bin/bash
# Runs the README's build step and records start/end/exit.
source "$HOME/.cargo/env"
cd /srv/workspaces/rattle/rattle
echo "=== START $(date -Is)"
/usr/bin/time -v ./bootstrap.sh
rc=$?
echo "=== END $(date -Is) exit=$rc"
