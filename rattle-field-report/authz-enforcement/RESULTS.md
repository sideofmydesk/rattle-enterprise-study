# authz-enforcement — results


## What it does

Reads, on stdin, one line per item. `C <tenant>` is the caller, `A <tenant> <resource>` is an allow rule, `D <tenant> <resource>` is a deny rule, and `R <tenant> <resource> <payload>` is a record. Ids are decimal. It prints, in input order, every record line that the caller may see. A malformed line, a missing `C` or a second `C` prints nothing and exits 1 (fail closed).

## Contract (written first, `specs/Lib.antt`, 01:25)

- `visible caller rules records`: the indices of records whose tenant is the caller's **and** whose decision is allow, in order.
- `allowed c r rules = cond (denies c r rules) false (allows c r rules)`: deny wins, and no allow rule means deny.
- `fn visible(..) -> Vec<usize>  ensures { result ≡ specs.visible caller rules.now records.now }`, and the same exact form for `denies`, `allows` and `allowed`.
- `fn parse_id(field) -> Option<u64>  ensures { result ≡ specs.parse_id field.now }`: decimal digits only, non-empty, refused before overflow.

The field report's properties are proved as lemmas about the spec (`proofs/Properties.antt`). Through the exact `ensures` they hold for the code:

| Property | Lemma |
|---|---|
| returned records match the caller's tenant; every returned record went through the decision | `visible-sound`: index `i` in the result ⇒ `records[i].0 ≡ caller` and `allowed caller records[i].1 rules ≡ true` |
| deny wins | `deny-wins`: `denies c r rules ≡ true → allowed c r rules ≡ false` |
| no match = deny | `no-match-deny`: `matches c r rules ≡ false → allowed c r rules ≡ false` |

## Numbers

| | |
|---|---|
| Lines (non-blank, non-comment) | code=166 contract=33 (clauses=7 specs=26) proof=110. Rust twin: 81 lines. |
| Time to verify | Spec started 01:25:20, first clean full verifying build 01:29:03, so **~4 min (0.06 h)** of agent wall time, including 14 `.dev` runs. That is an AI agent's time, not a person's. |
| Full verify of the crate (O3; std cached) | 5.2 s on the first full build (`logs/authz-full-1.log`). After a body edit to `main`: 4.93 / 4.90 / 4.92 s. (After a comment-only edit: 2.35 / 2.33 / 2.32 s, because Bazel skips steps whose inputs didn't change in substance.) |
| Incremental (`.dev`) | After a body edit to `main`: 1.80 / 1.80 / 1.79 s. After a comment-only edit: 0.95 / 0.96 / 0.97 s. |
| Throughput vs plain Rust (5 runs each, interleaved, median, identical output checked) | 1M records, 64 rules (41.8 MB): Rattle 0.087 s (480 MB/s), Rust 0.087 s (478 MB/s), **1.00×**. 200k records, 2,048 rules (8.4 MB): Rattle 0.030 s (279 MB/s), Rust 0.027 s (312 MB/s), **1.12×** slower. |

Throughput details: `../bench/authz-bench.txt`. The Rust twin (`rust-twin/`) uses the same format and algorithm, built by cargo `--release` (rustc 1.100.1 stable). The Rattle binary is `o3 = True`.

## Planted bugs (each refused by the build, then reverted)

```text
visible ignores tenant: refused;  goal loop-record-preserved, line 52 : visible.loop-record { this-call = this-call; args = args; caller = args.caller; rules = args.rules; records = args.record 
visible skips the decision: refused;  goal loop-record-preserved, line 52 : visible.loop-record { this-call = this-call; args = args; caller = args.caller; rules = args.rules; records = args.record 
allow wins over deny: refused;  goal returns, line 42 : ⟦result ≡ specs.allowed caller resource rules.now⟧ where caller = args.caller, resource = args.resource, rules = args.rules, resu 
no match allows: refused;  goal returns, line 42 : ⟦result ≡ specs.allowed caller resource rules.now⟧ where caller = args.caller, resource = args.resource, rules = args.rules, resu 
parse_id without overflow guard: refused;  goal overflow_mul-value, line 74 : (loop-b.value * 10) < (2 ^ 64)  goal overflow_add-value, line 74 : ((loop-b.value * 10) + (in-Some.field-0.now - 48)) < (2 ^ 64) 
```

## What stayed unproved

- **`parse_line` and `main` are proved safe (no overflow, no out-of-bounds, no UB) but have no functional contract.** Nothing proves that the `(tenant, resource)` passed to `visible` are the ones written on the line, or that the printed lines are the records at the returned indices. A bug there (say, reading the resource field as the tenant) would not be caught. The tenant guarantee is therefore proved for the decision core and the id parser, not from stdin bytes to stdout bytes.
- `main` looks up spans with `.get()` and exits 3 if an index were out of range. That path is unreachable by `visible-sound`, but not proved unreachable in `main`.
- Termination and panic-freedom: the core functions are `#[total]`. `parse_line` and `main` aren't marked, so they may panic in principle (for example on allocation failure).
- The O3 executable is covered by the backend's theorem only as the project's threat model states. `rattle` itself is unverified (bootstrap note).

## Contract changes (every one)

1. 01:25 initial spec: `denies`, `allows`, `allowed`, `visible_from`, `visible`, with exact `ensures` on the four core functions.
2. ~01:27 **added** `matches` to the spec, only to state "no match" in the lemma. No code contract changed.
3. ~01:28 **added** `parse_id`/`digits_from`/`id_limit` and `parse_id`'s exact `ensures`. The limit refuses any value that could overflow before the last digit: ids up to 18,446,744,073,709,551,609 parse, larger ones are refused (fail closed).
4. ~01:28 **added** `field_end`'s contract (`requires start ≤ len`, `ensures start ≤ result ≤ len`), which slicing needs.

No contract was weakened. **No axioms**: the build printed none, and `BUILD.bazel` lists none. No `proved = False`, no unproved modules.
