#!/bin/bash
# Row guard latency: Java 21 and Node 22, windows of 1/100/1000 rows, baseline vs guarded; then verify at 1000 rows.
R=/srv/workspaces/article-snippets/rowguard; out=$R/results.jsonl; : > $out
J="sudo docker run --rm --network e5net --memory 512m -v $R/java:/app:ro -v $R/bin:/guard:ro -w /app eclipse-temurin:21-jdk java -cp out:lib/postgresql-42.7.4.jar Guard"
N="sudo docker run --rm --network e5net --memory 512m -v $R/node:/app:ro -v $R/bin:/guard:ro -w /app node:22-slim node guard.js"
for L in 1 100 1000; do n=1000; [ $L = 1000 ] && n=300
  for mode in baseline guarded; do $J bench $mode $n $L >> $out; $N bench $mode $n $L >> $out; done; done
$J verify 200 1000 >> $out; $N verify 200 1000 >> $out
cat $out
