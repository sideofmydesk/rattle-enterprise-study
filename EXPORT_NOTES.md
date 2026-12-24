# Rattle enterprise study: export notes

Prepared 2026-12-24 from the study workspace for a private repository. The originals were not changed.

## What is here
| Folder | Source | Contents |
|---|---|---|
| `article-snippets/` | study write-ups (Edition 5) | builds 1–5 snippets (`BUILDS.md`, `snippets/`, `followup/builds/`), insurance examples, showcase, lambda, rowguard, guards, referee, retention, gaps, followup, E1 (`e1/PROTOCOL.md`, `e1/raw.csv`, harness, programs, twins), build logs |
| `rattle-field-report/` | builds 1–5 | authz-enforcement (1), egress-scrubber (2), smuggling-guard (3), jwt-claims-check (4), partner-file-reconciliation (5): code, contracts, specs, proofs, planted bugs, Rust twins, test harnesses, RESULTS, bench scripts and results |
| `rattle-hands-on/` | hello examples | `NOTES.md` and steps 2–8. h1-max = step2, h2-clamp = step4, h3-at = step7, h4-ticket = step5/linear, h5-add = step5/overflow |
| `build-tools/` | helper scripts | timing, line counting, planting bugs, bench |
| `BUILD_NOTES.md` | Rattle bootstrap notes | machine name lines removed |
| `third_party/rattle/` | Rattle `LICENSE` and `NOTICE` (Apache-2.0) | for the three `MODULE.bazel` files modelled on `rattle/tests/outside` |

## Rattle (not included)
- Upstream: https://github.com/anthropics/rattle
- Pinned commit: `3237c1496bb7566637d2bacf51c67d8c984d4e56` ("Initial release", 2026-12-17)
- Bazel 9.3.1 (`.bazelversion`), AnTT toolchain nightly-2026-08-15.
- The `MODULE.bazel` files use `local_path_override` to `/srv/workspaces/rattle/rattle`. Change that path to your checkout of the pinned commit.
- `.bazelrc` points at a local disk cache path. Change it or remove it.

## E1 pre-registration (the local `e1/.git` is not included)
| Commit | Time (UTC) | Message |
|---|---|---|
| `2b6e957d7e77980353c84b6a2d748f7d1951e077` | 2026-12-23T14:13:07 | E1 protocol, harness, edits and programs (before any timed run) |
| `2ed34ef6116bbd96ee330502ab9fd444a433d9aa` | 2026-12-23T14:39:00 | E1 results: raw.csv, summary script, E1.md |
| `25dc499a605e0b6f0a7fd9e30f2ed3cd39fa7d53` | 2026-12-23T14:39:23 | E1.md: note how containers were checked |
| `6b26f3d26f25c7571d10560dd9258e8f4341c831` | 2026-12-23T14:39:29 | E1.md: be exact about the container check |

## Left out, and why
| Item | Size | Why |
|---|---|---|
| Rattle source tree and its build (`rattle/`) | 8.7 GB | upstream code; pinned commit above |
| `bazel-*` symlinks, Bazel caches, Bazel `*.profile.json.gz` traces | — / 1.7 MB | build outputs and caches |
| Cargo `target*/`, .NET `obj/` `bin/` `out/` `publish/`, Java `out/`, `bin/` folders, ELF binaries (`step8/unproved/clamp`, `referee/cs/.../Referee`), `__pycache__` | ~200 MB | build outputs and binaries |
| `rowguard/java/lib/postgresql-42.7.4.jar`, `rowguard/node/node_modules/` | 1.5 MB | third-party binaries and dependencies (`npm install`, or the PgJDBC jar from Maven Central) |
| `build-tools/dl/` (Bazelisk binary) | 7.8 MB | binary |
| `rattle-field-report/bench/*.in` | 289 MB | regenerate with `bench/gen_*.py`, `guard_reqs.py`, `jwt_reqs.py` |
| `referee/inputs.txt`, `retention/records.txt`, `rowguard/db/data/` | 8.3 MB | regenerate with `referee/gen_inputs.py` (seeded), `retention/diffcheck.py`, `rowguard/db/gen.py` |
| Agent session transcripts: `showcase/agent/e5-probe.jsonl`, `e5-rusttests.jsonl`, `followup/probe/f1-probe.jsonl`, `f1-hint-probe.jsonl` | 0.6 MB | session logs. The prompts (briefs) and FINDINGS reports are included |
| Adapter request logs: `showcase/adapter/requests.jsonl`, `followup/probe/requests-f1*.jsonl` | 17.9 MB | session logs of the probe agents (counts are in the write-ups) |
| `e1/.git` | 0.1 MB | history recorded above. The author metadata holds a personal email |
| `rattle-build.log`, `rattle-example.log`, `rattle-resources.log` | 0.1 MB | logs of the Rattle bootstrap. `BUILD_NOTES.md` summarises them |
| `rattle-study/` | 51 MB | a separate agent-evaluation pilot with session transcripts and a private folder. It is not the source of builds 1–5 or h1–h5 |

## Redactions
- Lines naming the build machine were removed from: `BUILD_NOTES.md` (2), `rattle-field-report/SUMMARY.md` (1), each of the five `rattle-field-report/*/RESULTS.md` (1 each), and `rattle-hands-on/NOTES.md` (1).
- `article-snippets/rowguard/node/guard.js` line 41: the Postgres client line with a password literal was replaced by a comment. Restore it locally before running the Node bench.

## Kept on purpose (checked, not secrets)
- `egress-scrubber/tests/basic.in`: AWS's published documentation example key and the canonical fake SSN 123-45-6789. These are scrubber test inputs.
- Card numbers in scrubber tests, `gaps/` specs and `bench/gen_scrub.py`: well-known public test PANs.
- Emails in `guards/` are at reserved domains (`.example`, `.test`).
- `127.0.0.1` and `0.0.0.0` (loopback-only binding). The `1.3.x.y`-style strings in `MODULE.bazel.lock` are version numbers, not IP addresses.
- The Docker network `e5net`, the container alias `e5pg` and the Unix user `rattleagent` are local names made up for the study.

`MANIFEST.sha256` lists the sha256 of every file except itself.
