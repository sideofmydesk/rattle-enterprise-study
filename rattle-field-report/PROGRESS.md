# Field report progress (working notes)

Module: /srv/workspaces/rattle-field-report (MODULE.bazel → /srv/workspaces/rattle/rattle; .bazelrc disk cache /srv/workspaces/.bazel-disk-cache).
Helpers in /srv/workspaces/build-tools: tbuild.sh (logged bazel build), verify-times.sh PKG NAME, loc.sh DIR, bench.py INPUT RATTLE RUST [RUNS], rec.sh/addsrc.sh (hands-on notes).
Benches in bench/ (gen_*.py, *-bench.txt). Logs in logs/. tmux session `field` used for long builds. Never touch tmux `rc`.
Rules: no secrets, push nothing, open no ports, spend nothing, no AWS. Don't run E1-E4. Stop at 90% of usage (can't be measured from here: say so). Disk stop 85%.

Pattern per component: specs/Lib.antt first (exact spec), core fns with `ensures result ≡ specs.X`, properties as lemmas in proofs/Properties.antt,
parser/main proved safe; Rust twin in rust-twin/ (cargo --release); tests/; planted bugs; RESULTS.md.

1. authz-enforcement — DONE 01:31 (RESULTS.md). Gap: parse_line/main no functional contract.
2. egress-scrubber — DONE 01:46 (RESULTS.md). Gap: main no functional contract; input-anchored "survives".
3. smuggling-guard — DONE 02:10 (RESULTS.md)
4. jwt-claims-check — DONE 02:22 (RESULTS.md)
5. partner-file-reconciliation — DONE 02:41 (RESULTS.md)
