# partner-file-reconciliation — results


## What it does

Reads, on stdin, LF-ended lines in three sections: our ledger (`L <ref> <cents>`, zero or more lines), the partner's rows (`P <ref> <cents>`, every following line that starts with `P`), and the partner's trailer (`T <count> <cents>`, exactly one line, last). It prints one line per partner row, `<row> M|F|R`, then `matched … flagged … rejected …`, then `verdict N`, and exits with N.

- **Rejected (R)**: not a well-formed `P` row.
- **Flagged (F)**: its ref is on another well-formed row (both duplicates are flagged), or the ledger has no line with the same ref and cents.
- **Matched (M)**: otherwise.

Verdict: 1 structure (malformed ledger line, missing or malformed trailer, anything after it; nothing but `verdict 1` is printed), 4 the rows' cents overflow 64 bits, 2 the trailer's count isn't the number of P lines, 3 the trailer's cents aren't the sum of the well-formed rows' cents, 0 reconciled.

## Contract (written first, `specs/Lib.antt`, 02:25:14)

- `classes w`: the class of each P line, in order. `verdict w`: the checks above. The sections are defined from the bytes (`run_len`, `ledger`, `rows`, `trailer`), so the parser is in the contract too.
- `fn classes(w: &[u8]) -> Vec<u8>  ensures { result ≡ specs.classes w.now }` and `fn verdict(w: &[u8]) -> u8  ensures { result ≡ specs.verdict w.now }`. Every helper has an exact `ensures`. `cents_n` returns `None` exactly when the spec's unbounded sum passes 2^64 − 1.

The field report's properties, proved in `proofs/Properties.antt`:

| Property | Lemma |
|---|---|
| each row matched, flagged or rejected, exactly once | `each-row-once`: `length (classes w) ≡ lines_n (rows w) …` (one class per P line) and every class ≤ 2. `matched-means` and `rejected-means` say what 0 and 2 mean. |
| count and cents totals equal the trailer | `reconciled`: `verdict w ≡ 0` ⇒ number of P lines ≡ trailer count, sum of well-formed rows' cents ≡ trailer cents, and that sum ≤ 2^64 − 1 |
| no overflow | Every `+`, `-` and `+= 1` in the program is proved not to overflow (the build refuses otherwise; see the third planted bug). `overflow-reported`: if the true sum passes 2^64 − 1, the verdict is 4, or 1 for an earlier structure error. It never wraps. |

## Numbers

| | |
|---|---|
| Lines (non-blank, non-comment) | code=354 contract=140 (clauses=32 specs=108) proof=220. Plain-Rust twin: 63 lines. |
| Time to verify | Spec started 02:25:14, first clean full verifying build 02:27:37, so **~2.4 min (0.04 h)** of agent wall time. Properties were checked at 02:28:18. That is an AI agent's time, not a person's. The helpers were copied from jwt-claims-check and verified unchanged. |
| Full verify of the crate (O3; std cached) | 12.5 s and 12.2 s on the first two full builds (`logs/recon-full-*.log`). After a body edit to `main`: 12.14 / 12.09 / 12.22 s. |
| Incremental (`.dev`) | After a body edit to `main`: 4.77 (first, cold) / 1.81 / 1.80 s (`verify-times.txt`). |
| Throughput vs plain Rust (5 runs each, interleaved, median, identical output checked; 3,000 ledger lines, 3,000 rows, 131 KB) | Rattle 0.444 s, plain-Rust twin 0.056 s: **7.93× slower**. Against a Rust port of the Rattle code itself (`rust-twin-textwalk/`, contracts stripped, same algorithm): Rattle 0.443 s, Rust 0.506 s, **0.88×** (Rattle slightly faster). |

**The throughput gap is the design, not the compiler.** To mirror the spec, my code re-walks the text: for every row it re-scans and re-parses every P line (duplicate count) and every ledger line. The plain-Rust twin parses each line once into vectors. Compiled as Rust, the same re-walking code is a little slower than Rattle's build. The first version was 15.1×. Two contract-neutral code changes brought it to 7.9×:
- compare the ref before parsing the row in `ref_count_n`;
- scan each ledger line once per step in `in_ledger_n`.

Closing the rest would take a parse-once design: the code builds a vector of parsed rows, with a contract relating it to the text. I didn't do that here. Both twins use linear searches, not a hash map, so all three are O(rows × (rows + ledger)).

Details: `../bench/recon-bench.txt`, generator `../bench/gen_recon.py`.

## Testing beyond the proof

- `tests/cases.py`: 23 named cases (duplicates, cents mismatch, unknown ref, malformed rows, overflow, the largest readable total, no trailer, two trailers, a line after the trailer, no final LF, a ledger line among the rows, CRLF). 0 failures for the Rattle binary, both Rust twins and the oracle.
- `tests/fuzz.py` against `tests/oracle.py` (independent, regex-based): 12,000 files, **0 mismatches** (exit code and the whole output). Verdicts in the last run: 0: 944, 1: 3,210, 2: 1,423, 3: 387, 4: 36. The plain-Rust twin: 3,000 files, 0 mismatches.

## Planted bugs (each refused by a full build, then reverted; `planted-bugs.txt`)

```text
duplicate threshold 3: refused; goal returns of class_of
match ignores cents: refused; goal returns-then-same of in_ledger_n
overflow check removed: refused; goal overflow_add-total (lines.total + c < 2^64)
rejected rows left out of the class list: refused; goal lines-preserved of classes_n
line after the trailer allowed: refused; goal returns of trailer_ok
cents total compared with the count field: refused; goal returns-then-total-num of verdict
rejected rows add their cents: refused; goal returns-then-c-total of cents_n
```

## What stayed unproved

- **`main`'s printing has no functional contract.** It is proved safe, and its counters can't overflow (`count_of` ensures `result ≤ length`). It is not proved that the printed `<row> M|F|R` lines are `classes` in order. The tests check the whole output.
- **The walks are bounded by fuel** (`length + 1`). That bound is enough, but this is not proved. If it weren't, input would be misread conservatively (a section cut short leads to verdict 1), never miscounted silently.
- A trailer total of 2^64 − 1 down to 18,446,744,073,709,551,610 can't be written: `parse_num` refuses those numbers, so such a file gets verdict 1 (shown in `tests/cases.py`).
- Reconciliation semantics are my reading of the request. Matching is by exact ref and cents. Both duplicates are flagged. Rejected rows count toward the trailer's count but not its cents.
- The O3 executable is covered by the backend's theorem only as the project's threat model states. `rattle` itself is unverified (bootstrap note).

## Contract changes (every one)

1. 02:25:14 initial spec and exact `ensures` on every function. **No spec change after that.**
2. 02:27 (code only) **added** `count_of` with `ensures { result ≤ length cs.now }`, so that `main`'s counters provably don't overflow. That is a new function, not a changed contract.
3. ~02:33 (code only) the two speed-ups above. Same contracts. The lemma `drop-shorter` was added for a third attempt that I reverted. It is still in `proofs/Lib.antt`, proved and unused.

No contract was weakened. **No axioms**: the build printed none, and `BUILD.bazel` lists none. No `proved = False`, no unproved modules, no hand answers.
