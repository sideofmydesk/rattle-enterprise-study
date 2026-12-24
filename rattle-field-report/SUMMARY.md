# Field report — five builds, summary


| Build | LOC code / contract / proof | Hours to verify | Full verify (after a body edit) | Incremental `.dev` | Throughput vs Rust (5 runs, median) | Planted bugs refused |
|---|---|---|---|---|---|---|
| authz-enforcement | 166 / 33 / 110 | 0.06 h | 4.9 s | 1.8 s | 1.00× (1M records); 1.12× slower (2,048 rules) | 5 / 5 |
| egress-scrubber | 169 / 86 / 228 | 0.13 h | 11.8 s | 1.7 s | 1.18× slower (1.02× before an optimization done in both) | 7 / 7 |
| smuggling-guard | 200 / 132 / 250 | 0.12 h | 7.2 s | 1.7 s | 0.95× (200 MiB body); 0.59× per request (start-up) | 6 / 6 |
| jwt-claims-check | 285 / 132 / 117 | 0.03 h | 4.9 s | 1.7 s | 1.71× slower (563 KB of lists); 0.60× per check (start-up) | 7 / 7 |
| partner-file-reconciliation | 354 / 140 / 220 | 0.04 h | 12.1 s | 1.8 s | 7.93× slower vs plain Rust; 0.88× vs a Rust port of the same code | 7 / 7 |

Throughput ratios are Rattle time ÷ Rust time, so above 1 means Rattle is slower. Rattle binaries are `o3 = True`. Rust twins are cargo `--release` (rustc 1.100.1). For the three per-request components, the twins were also built static (`+crt-static`) to match Rattle's static-pie binaries.

## Axioms and weakened contracts

**None in any build.** No build printed an axiom. No `BUILD.bazel` lists `axioms`, `proved = False` or unproved modules. No contract was weakened to get a pass. Every contract change is listed in each `RESULTS.md`:
- egress-scrubber loosened one `requires` (2^40 → 2^41), which accepts more inputs.
- smuggling-guard made five spec functions `unfoldable` instead of `abbrev` (same definitions), and added a line-by-line spec `walk` proved equal to the declarative `verdict`.
- The rest are additions.

Hand-written answers to generated goals: two in smuggling-guard (`verdict`). One in egress-scrubber (early exit of `akia_mask`).

## What stayed unproved, across builds

- **`main` (IO, printing) has no functional contract in any build.** It is proved safe (no overflow, no out-of-bounds) but not proved to print what the core computed. Every build's tests compare the whole output with an independent Python oracle: 0 mismatches over 4,000–18,000 random inputs per build.
- authz-enforcement's line parser (`parse_line`) has no functional contract. In the other four builds the parser is inside the contract.
- jwt-claims-check and partner-file-reconciliation bound their walks by fuel (`length + 1`). Proving the fuel is enough was not done. If it weren't enough, input would be refused, never wrongly accepted.
- The specs are my reading of each one-line requirement. Each `RESULTS.md` says where I chose (for example: duplicate Content-Length refused even when equal; both duplicate refs flagged).

## Findings

- Rattle's compiled code ran as fast as Rust for the same algorithm: 0.88×–1.18× in every like-for-like comparison. The large ratios come from the design:
  - partner-file-reconciliation re-walks text to mirror its spec (7.9×). The same code compiled as Rust is slower than Rattle's.
  - jwt compares tokens byte by byte, because using slice `==` (memcmp) needs a lemma tying the library's `list_eq` to my spec.
- The tactic proved most loops from invariants alone. smuggling-guard's main loop over literals 8192 and 100 hit the per-declaration step limit, with no diagnostic. It was fixed by making the recursive specs `unfoldable`, restating the loop as a `walk` spec, and adding two hand answers.
- Every planted bug (32) was refused. In two cases the error pointed at a hand-written proof that no longer fit, not at the bug itself (smuggling-guard `RESULTS.md`).
