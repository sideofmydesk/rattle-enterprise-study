#!/bin/bash
# Every 30 s: time, used RAM (MiB), root disk used (GiB) and %, build dir size.
while true; do
  m=$(free -m | awk '/^Mem:/{print $3}')
  d=$(df -BG --output=used,pcent / | tail -1 | tr -s ' ')
  echo "$(date -Is) ram_used_mib=$m disk_used_pcent=$d"
  sleep 30
done
