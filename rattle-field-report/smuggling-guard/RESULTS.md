# smuggling-guard — results


## What it does

Reads one HTTP/1.1 request on stdin. If its head is unambiguous it writes the whole request, unchanged, to stdout and exits 0. Otherwise it writes nothing and exits with the verdict: 2 bad request line, 1 a header line not ended by CR LF or past 100 lines or 8192 bytes, 3 a malformed header line, 4 more than one Content-Length, 5 Content-Length with Transfer-Encoding, 6 more than one Transfer-Encoding. Exit 20 means a read or write error. Header names are matched without regard to ASCII case. A Content-Length value is an optional space then 1–18 digits. A Transfer-Encoding value must be `chunked`. Folded lines (starting with a space or tab), whitespace in a name and a missing colon are malformed.

## Contract (written first, `specs/Lib.antt`, 01:48:49)

- `verdict w`: the rules above as declarative checks over the head (`request_ok`, `ends`, `all_ok`, `cl_lines`, `te_lines`), in that order.
- `fn verdict(w: &[u8]) -> u8  ensures { result ≡ specs.verdict w.now }`. Each helper (`scan_line`, `colon_scan`, `line_ok`, `is_cl_line`, …) has an exact `ensures` of the same form.
- `main` writes the input only when `verdict` returned 0.

The field report's properties, proved about the spec in `proofs/Properties.antt` and carried to the code by the exact `ensures`:

| Property | Lemma |
|---|---|
| reject CL+TE | `cl-te-refused`: a CL line and a TE line ⇒ `verdict w ≥ 1` |
| reject duplicate or conflicting CL | `dup-cl-refused`: two CL lines, agreeing or not ⇒ `verdict w ≥ 1` |
| reject oversized headers | `passed`: `verdict w ≡ 0` ⇒ `ends` holds (the empty line within 100 lines), and `ends-fits`: every line `ends` accepts ends, CR LF included, by byte 8192 |
| total parse | every function but `main` is `#[total]`: proved to terminate without panic on every input (no overflow, no out-of-bounds index) |

`passed` also gives every header line well formed, at most one CL, at most one TE and never both.

## Numbers

| | |
|---|---|
| Lines (non-blank, non-comment) | code=200 contract=132 (clauses=35 specs=97) proof=250. Rust twin: 48 lines. |
| Time to verify | Spec started 01:48:49, first clean full verifying build 01:56:08, so **~7.3 min (0.12 h)** of agent wall time. Property lemmas were checked at 01:57:37. That is an AI agent's time, not a person's. |
| Full verify of the crate (O3; std cached) | 7.6 s and 7.5 s on the first two full builds (`logs/guard-full-1.log`, `-2.log`). After a body edit to `main`: 7.25 / 7.23 / 7.22 s. |
| Incremental (`.dev`) | After a body edit to `main`: 1.68 / 1.68 / 1.69 s (`verify-times.txt`). |
| Throughput vs plain Rust (5 runs each, interleaved, median, identical output and exit codes checked) | Passing 99-header head + 200 MiB body (read, verdict, echo): Rattle 0.385 s (545 MB/s), Rust 0.407 s (516 MB/s), **0.95×** (Rattle slightly faster). 2,000 requests, one process each: Rattle 3,148 req/s, Rust 1,844 req/s, **0.59×**. That number measures process start-up, not parsing: the Rattle binary is small and static-pie, and the Rust twin was rebuilt static (`+crt-static`) to be fair. With the default dynamic Rust build the ratio was 0.42×. |

Benchmark details: `../bench/guard-bench.txt`, generators `../bench/gen_guard.py` and `../bench/guard_reqs.py`. The Rust twin (`rust-twin/`) uses the same rules, built by cargo `--release` (rustc 1.100.1 stable).

## Testing beyond the proof

- `tests/cases.py`: 25 named edge cases (8192 and 8193-byte heads, 100 and 101 lines, bare CR, bare LF, folding, `Content-Length : 5`, a 19-digit CL, `5, 5`, mixed-case CL+TE, and others). 0 failures for the Rattle binary, the Rust twin and the oracle.
- `tests/fuzz.py` against `tests/oracle.py`, an independent Python model written from the spec's prose: 10,000 random heads, **0 mismatches** (exit code and stdout). The Rust twin: 3,000 heads, 0 mismatches. Verdicts 4, 5 and 6 are rare in the random mix (11–22 each), which is why the named cases also exist.

## Planted bugs (each refused by a full build, then reverted; `planted-bugs.txt`)

```text
CL+TE check removed: refused; goal returns : result ≡ specs.verdict w.now
duplicate CL allowed (cl >= 2 -> cl >= 3): refused; goal returns : result ≡ specs.verdict w.now
size limit off by one (p + l + 2 <= 8192 -> p + l <= 8192): refused; hand answer no longer type-checks, and a verdict goal fails
line limit raised to 101: refused; goal lines-init (the invariant's n ≤ 100)
malformed lines ignored (ok = ok && line_ok -> ok = ok): refused; the hand answer names a fact the new code no longer has
CL matched on the whole line, not the name: refused; goal returns of is_cl_line
```

Two of the six (size, malformed lines) were refused first because a hand-written answer no longer fit the changed code, not by a goal stated as false. The build still refuses them, but the error message points at the proof, not at the bug.

## What stayed unproved

- **`main` has no functional contract.** It is proved safe (no overflow, no out-of-bounds) but not that it writes exactly the input when the verdict is 0, or nothing otherwise. That is 11 lines, and the tests check it.
- `main` isn't `#[total]` (it does IO, so it is `#[unconfined]`).
- The spec is my reading of the rules in the request. A stricter or looser reading (for example, allowing several spaces before a CL value, `Transfer-Encoding: gzip, chunked`, or allowing a duplicate CL whose values agree) would be a different spec. Here those cases are refused (3 or 4), which fails closed.
- Only the head's framing is checked. The body after the empty line is not compared with Content-Length.
- The O3 executable is covered by the backend's theorem only as the project's threat model states. `rattle` itself is unverified (bootstrap note).

## Contract changes (every one)

1. 01:48:49 initial spec and exact `ensures` on every function.
2. 01:50:52 `scan_line`, `ends`, `all_ok`, `cl_lines`, `te_lines` changed from `abbrev` to `unfoldable`. Same definitions, but the tactic no longer unfolds them on its own, which hit the step limit at the literals 8192 and 100. The proof adds a step lemma for each.
3. 01:51 (code only) `b2n` added with `ensures { result ≡ cond b 1 0 }`, replacing two `if`s in the loop.
4. 01:54:17 **added** spec functions `final` and `walk`: the line-by-line reading the program performs. `verdict`'s contract is unchanged. `walk` appears only in the loop invariant, and the lemma `walk-verdict` proves `request_ok w ≡ true → verdict w ≡ walk w (head0 w) 100 true 0 0`.

No contract was weakened. **No axioms**: the build printed none, and `BUILD.bazel` lists none. No `proved = False`, no unproved modules. There are two hand answers (`verdict-returns-else-p-le8192`, `verdict-lines-preserved`) in `proofs/Lib.antt`.

`history/` keeps the files from before the `walk` restructure.
