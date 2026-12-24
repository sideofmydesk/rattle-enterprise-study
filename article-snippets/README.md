# Article snippets (Edition 5)

Side Of My Desk™. Every rule and every piece of data is invented, and no real company is involved.
**Axioms: none**, in any part. Containers bound to 127.0.0.1 only or ran on an internal Docker
network. Nothing was pushed or published.

## 1. Snippets and insurance examples
- `BUILDS.md`: field-report builds 1–5. For each: the trimmed function, its contract, the spec it refers to, the build command, the verdict lines and the wall time. All 5 were rebuilt fresh (sandboxed theorem/verdict actions, no cache hit), and all exited 0.
- `snippets/`: the same five snippets as plain text (`extract.py` regenerates them).
- `INSURANCE.md`: four short insurance examples (`age_on`, `may_quote`, `coverage_ok`, `plan_call`). Each has the bug, the exact compiler output, the fix and a verified build.
- `insurance/`: the packages. A name ending in `_bug*` fails as intended; the plain name is the fix.
- `verified/`: identical copies of the four fixes, built at a new path so that the proof checks really ran.

## 2. Showcase: `quote()` with 10 dependent rules
`showcase/SHOWCASE.md`. It covers:
- the spec, the first version, and the days/365 refusal and its fix;
- 7 more planted bugs, all refused;
- a Rust twin with 55 agent-written unit tests, run against the same 8 bugs;
- a Claude agent (`rattleagent`, firewall on) that probed a 127.0.0.1 adapter and found the hidden household rule;
- the rule added to the spec, where the old code is refused.

## 3. Lambda request check
`lambda/LAMBDA.md`: build 4 plus a payload schema, behind a C# handler on `lambda/dotnet:8` with the Runtime Interface Emulator (RIE), 256 MB. It reports the added latency, cold and warm, and covers the experimental P/Invoke path.

## 4. Postgres row guard
`rowguard/ROWGUARD.md`: build 1 plus field masking by role, called from Java 21 and from Node 22 against `postgres:16`. It reports the added latency.

## 5. Boundary guards
`guards/GUARDS.md`: proved guards for a self-limit (budget), allowed services, queries, tool calls, URLs and paths, with a demo and 6 planted bugs, all refused.

## 6. CI referee
`referee/REFEREE.md`: the proved quote acts as referee for C# and Java ports over 100k inputs. The fixed ports agree on all inputs, and the planted bugs are caught.

## 7. Retention filter
`retention/RETENTION.md`: retention periods, legal hold and erasure, with four proved properties, a 100k-record differential check, and planted bugs that are all refused.

## 8. Gap fixes
`gaps/GAPS.md`:
- spaced card numbers in the scrubber;
- one-pass reconciliation (48–77× faster, same contract);
- step-budget (fuel) lemmas for build 4 and recon;
- a functional contract for build 1's parser.

## Follow-up (Dec 23)
`followup/FOLLOWUP.md`:
- **Hidden-field probe:** the missing-rule probe was rerun with the household field undocumented.
  Without a hint it was not found (30,710 requests, 2.3 min); with the hint it was found exactly
  (11,965 requests, 2.5 min).
- **System-call limit:** a verified program whose `main` is limited to read/readv, write on fd 1 and
  allocation, with refusals for opening a file and a socket, an strace, and why "read fd 0 only"
  can't be proved through std's `io::read`.
- **Build files:** `followup/builds/1-authz.md` … `5-recon.md` give, for each of builds 1–5, the
  function, the contract, the spec, one planted bug with its refusal, and the verdict lines.

`logs/` holds every build log, each with START/END, exit code and wall time.

## E1: build speed after a one-line edit

- [e1/E1.md](e1/E1.md) is the result: after a one-line edit, Rattle with proofs on is **slower** than a cargo debug build, by 54× (geometric mean of 10 programs; range 41× to 105×). Times are 4.3–12.4 s for Rattle against 0.09–0.13 s for cargo, and proof checking is 95–98% of each Rattle rebuild.
- [e1/PROTOCOL.md](e1/PROTOCOL.md) is the protocol. It was committed in the local `e1/` git repo as `2b6e957` before any timed run.
- [e1/raw.csv](e1/raw.csv) holds the raw times for all 440 runs.
