# Part 3: Lambda request check (C#, .NET 8, RIE, 256 MB)

Synthetic throughout: an invented quotes service, invented issuer and audience, generated requests. No AWS account was used and nothing was spent. The image `public.ecr.aws/lambda/dotnet:8` was pulled anonymously and run locally with its built-in Runtime Interface Emulator (RIE), published on **127.0.0.1:9000 only**. No axioms.

## What runs

- **Build 4 + payload schema** (`lambda/rattle/jwt`). The JWT-claims check from build 4 now takes a third line: the request body as strict canonical JSON, `{"op":"<tok>","policy_number":<num>,"amount_cents":<num>}`. Bodies with spaces, reordered keys, extra keys or a trailing byte are refused with verdict 7. Out-of-range values get verdict 8. The token is judged first (verdicts 1–6), so an unauthenticated body is never examined.
- **C# handler** (`lambda/csharp/src/Functions.cs`). It reads `{"claims", "body"}`, builds the three lines (policy from configuration, `now` from the clock), and has three entry points:
  - `Baseline`: the same parsing and response, with no check. It is the zero line for "added latency".
  - `Checked`: the main path. It runs the verified static binary `/var/task/bin/jwt` as a child process and fails closed on any exit code other than 0–8.
  - `PInvoke`: **EXPERIMENTAL**, see below.
- A newline smuggled into `claims` or `body` makes four lines, and the check refuses that as a framing error (verdict 1). The smoke test showed this: `...amount_cents":0}\nscope=admin` → `{"statusCode":403,"verdict":1}`.

### Spec addition (`lambda/rattle/jwt/specs/Lib.antt`)

```
-- The payload. Keys with their quotes and punctuation: {"op":"  then  ","policy_number":  then  "amount_cents":
abbrev pub k_op : List ℕ
k_op = [ 123, 34, 111, 112, 34, 58, 34 ]
abbrev pub k_pn : List ℕ
k_pn = [ 44, 34, 112, 111, 108, 105, 99, 121, 95, 110, 117, 109, 98, 101, 114, 34, 58 ]
abbrev pub k_amt : List ℕ
k_amt = [ 34, 97, 109, 111, 117, 110, 116, 95, 99, 101, 110, 116, 115, 34, 58 ]

-- The op ends at the next quote (34); policy_number at the next comma (44); amount_cents at } (125).
abbrev pub op_of : List ℕ → List ℕ
op_of b = upto 34 (val k_op b)
abbrev pub after_op : List ℕ → List ℕ
after_op b = past 34 (val k_op b)
abbrev pub pn_of : List ℕ → List ℕ
pn_of b = upto 44 (val k_pn (after_op b))
abbrev pub after_pn : List ℕ → List ℕ
after_pn b = past 44 (val k_pn (after_op b))
abbrev pub amt_of : List ℕ → List ℕ
amt_of b = upto 125 (val k_amt (after_pn b))
abbrev pub after_amt : List ℕ → List ℕ
after_amt b = past 125 (val k_amt (after_pn b))

abbrev pub payload_shape_ok : List ℕ → Bool
payload_shape_ok b =
  starts k_op b && has 34 (val k_op b) && tok_ok (op_of b)
  && starts k_pn (after_op b) && has 44 (val k_pn (after_op b)) && num_ok (pn_of b)
  && starts k_amt (after_pn b) && has 125 (val k_amt (after_pn b)) && num_ok (amt_of b)
  && eqb (length (after_amt b)) 0

abbrev pub op_allowed : List ℕ → Bool
op_allowed op = same op [ 113, 117, 111, 116, 101 ] || same op [ 98, 105, 110, 100 ]
  || same op [ 101, 110, 100, 111, 114, 115, 101 ]

abbrev pub payload_verdict : List ℕ → ℕ
payload_verdict b = cond (not (payload_shape_ok b)) 7 (
  cond (not (op_allowed (op_of b) && leb 1 (num (pn_of b)) && leb (num (pn_of b)) 99999999
             && leb (num (amt_of b)) 100000000)) 8 0)
```

### Code addition (`lambda/rattle/jwt/src/main.rt`)

```rust
/// The payload has the canonical shape {"op":"<tok>","policy_number":<num>,"amount_cents":<num>}.
#[total]
fn payload_shape_ok(b: &[u8]) -> bool
    ensures { result ≡ specs.payload_shape_ok b.now }
{
    let v_op = val(b"{\"op\":\"", b);
    let a = past(b'"', v_op);
    let v_pn = val(b",\"policy_number\":", a);
    let c = past(b',', v_pn);
    let v_amt = val(b"\"amount_cents\":", c);
    starts(b"{\"op\":\"", b) && has(b'"', v_op) && tok_ok(upto(b'"', v_op))
        && starts(b",\"policy_number\":", a) && has(b',', v_pn) && num_ok(upto(b',', v_pn))
        && starts(b"\"amount_cents\":", c) && has(b'}', v_amt) && num_ok(upto(b'}', v_amt))
        && past(b'}', v_amt).len() == 0
}

#[total]
fn op_allowed(op: &[u8]) -> bool
    ensures { result ≡ specs.op_allowed op.now }
{
    same(op, b"quote") || same(op, b"bind") || same(op, b"endorse")
}

/// 7 if the payload is malformed, 8 if a value is out of range, else 0.
#[total]
fn payload_verdict(b: &[u8]) -> u8
    ensures { result ≡ specs.payload_verdict b.now }
{
    if !payload_shape_ok(b) {
        return 7;
    }
    let v_op = val(b"{\"op\":\"", b);
    let a = past(b'"', v_op);
    let v_pn = val(b",\"policy_number\":", a);
    let c = past(b',', v_pn);
    let v_amt = val(b"\"amount_cents\":", c);
    let pn = num(upto(b',', v_pn));
    let amt = num(upto(b'}', v_amt));
    if !(op_allowed(upto(b'"', v_op)) && 1 <= pn && pn <= 99999999 && amt <= 100000000) {
        return 8;
    }
    0
}
```

### Verified build

`bazel build //lambda/rattle/jwt:jwt`, proved on the first try; the theorem and verdict actions ran in the sandbox:

```
INFO: 12 processes: 2 disk cache hit, 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 12 total actions
=== END 2026-12-23T03:04:36+00:00 exit=0 wall=6.1s
```

The binary is a 138,936-byte static-pie with no `.axioms` file. Spot checks: an accepted body gives `allow`, exit 0; `amount_cents` 100000001 gives `deny 8`; op `delete` gives 8; `policy_number` 0 gives 8; a space after a colon gives 7; a trailing space gives 7; reordered keys give 7; `-1` gives 7; an expired token with a garbage body gives 2 (token first); two lines give 1.

## Latency

`lambda/latency.py`, 10 cold starts and 1000 warm invokes per handler. A cold start is a fresh container's first invoke; warm invokes follow 20 warm-ups in the same container. Each container ran with `--memory 256m --memory-swap 256m` and `AWS_LAMBDA_FUNCTION_MEMORY_SIZE=256`. Times are in ms. RTT is the client round trip on loopback. "init" is RIE's `INIT REPORT`. "check" is the handler's own stopwatch around the check alone.

**No CPU cap** (this host's cores):

| Handler | cold RTT p50 | cold init p50 | cold check p50 | warm RTT p50 | p95 | p99 | warm check p50 | check p99 |
|---|---|---|---|---|---|---|---|---|
| Baseline | 163.6 | 123.0 | 0.00 | 0.946 | 1.104 | 1.379 | 0.0000 | 0.0000 |
| Checked | 171.2 | 124.0 | 5.26 | 1.478 | 1.739 | 2.096 | 0.4780 | 0.6090 |
| PInvoke | 165.6 | 123.8 | 0.37 | 0.966 | 1.155 | 1.507 | 0.0050 | 0.0170 |

**`--cpus 0.145`** (256/1769 of a vCPU, a rough stand-in for Lambda's CPU share at 256 MB):

| Handler | cold RTT p50 | cold init p50 | cold check p50 | warm RTT p50 | p95 | p99 | warm check p50 | check p99 |
|---|---|---|---|---|---|---|---|---|
| Baseline | 1172.4 | 872.4 | 0.00 | 0.887 | 89.189 | 93.276 | 0.0000 | 0.0000 |
| Checked | 1180.7 | 869.3 | 90.22 | 1.433 | 91.248 | 95.323 | 0.4810 | 91.1610 |
| PInvoke | 1173.1 | 872.9 | 0.37 | 0.916 | 89.572 | 93.490 | 0.0040 | 0.0090 |

**Added latency vs Baseline (p50):**

| | cold | warm p50 | warm p99 |
|---|---|---|---|
| Checked (child process), no cap | +7.6 ms | +0.532 ms | +0.717 ms |
| PInvoke (experimental), no cap | +1.9 ms | +0.020 ms | +0.128 ms |
| Checked, 0.145 CPU | +8.3 ms | +0.546 ms | (throttling, see below) |
| PInvoke, 0.145 CPU | +0.7 ms | +0.029 ms | (throttling) |

How to read this:
- Warm, the verified binary as a child process adds about half a millisecond, nearly all of it process spawn. The check itself is in the PInvoke row: about 5 µs.
- Cold adds the first spawn, about 5 ms for Checked, and the `dlopen` for PInvoke.
- At 0.145 CPU, every handler's p95 and p99 sit near 90 ms. That is CFS quota throttling in 100 ms periods, not the check: Baseline shows it too. In the cold rows, the Checked handler's own check p50 reaches 90 ms because the spawn often lands on a throttled period.
- RIE is not Lambda. There is no Firecracker microVM, no real cold-start path (image fetch, sandbox) and no billing. RIE's "Max Memory Used" is a placeholder equal to the memory size, so it isn't reported. The numbers compare the handlers with each other on one host. They are not Lambda's numbers.

## P/Invoke (EXPERIMENTAL)

`lambda/rattle/jwt_lib` is the same code as a library. It exports `#[unsafe(no_mangle)] pub extern "C" fn jwt_check(input: &[u8]) -> u8`; C sees `(const uint8_t*, size_t)`. It is linked as a shared object with Rattle's `rattle_exports` → `cc_binary(linkshared, -z nodelete)` → `rattle_join`.

- The crate is proved: every function under the export has the same contracts and proofs. **No verdict covers the joined shared object.** `rattle_join` says so, and a verdict refuses an `extern "C" fn`. Nothing checks the C# side either: it passes a valid pointer and length, calls on a Rattle-safe stack, and the library is never unloaded. That is why this stays experimental.
- It needs GLIBC_2.34 at most, which the Amazon Linux 2023 image has.
- Differential check (`lambda/diffcheck.py`): `jwt_check` in the shared object vs the verified binary on 20,000 random and byte-mutated inputs: **0 mismatches**. Every verdict 0–8 occurred.

```
INFO: 9 processes: 2 action cache hit, 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
=== END 2026-12-23T03:07:08+00:00 exit=0 wall=3.9s
```

## Files

- `lambda/rattle/jwt/`: binary (spec, code, proofs); `lambda/rattle/jwt_lib/`: shared object (experimental).
- `lambda/csharp/`: `src/Functions.cs`, `src/RequestCheck.csproj` (Amazon.Lambda.Core 2.5.0 from nuget.org), `Dockerfile`, `bin/` (the binary and `.so` copied from bazel-bin). Built in `mcr.microsoft.com/dotnet/sdk:8.0`; image `e5-requestcheck:1`.
- `lambda/latency.py`, `lambda/latency.json`, `lambda/diffcheck.py`; build logs in `logs/lambda/`.
