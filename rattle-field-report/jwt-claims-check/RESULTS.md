# jwt-claims-check — results


## What it does

The signature was checked upstream. This component reads exactly two LF-ended lines on stdin, a policy and the token's decoded claims, in a small fixed format:

```text
now=<num> iss=<tok> aud=<list> scope=<list>
exp=<num> nbf=<num> iss=<tok> aud=<tok> scope=<list>
```

Fields are separated by one space and come in this order. `<num>` is digits that fit in 64 bits. `<tok>` is 1+ bytes of `A-Z a-z 0-9 . _ : / -`. `<list>` is tokens separated by commas. The policy's `aud` lists the allowed audiences and its `scope` the required scopes. The claims' `scope` lists the granted scopes.

It prints `allow` (exit 0) or `deny N` (exit N), for the first failing check: 1 schema, 2 expired (not exp > now), 3 not yet valid (not nbf ≤ now), 4 audience not allowed, 5 issuer mismatch, 6 a required scope missing. Exit 20 means an IO error.

## Contract (written first, `specs/Lib.antt`, 02:09:50)

- `verdict w`: `schema_ok w` (framing, then each line's fields by key and kind), then `decide` over the field values.
- `fn check(w: &[u8]) -> u8  ensures { result ≡ specs.verdict w.now }`. Every helper (`index_of`, `upto`, `past`, `starts`, `same`, `tok_ok`, `list_ok`, `in_list`, `all_in`, `parse_num`, `policy_ok`, `claims_ok`, `decide`, …) has an exact `ensures` of the same form. The parser is proved too, not only the decision.

The field report's checks, proved in `proofs/Properties.antt` and carried to the code by the exact `ensures`:

| Check | Lemma `accepted`: `verdict w ≡ 0` ⇒ |
|---|---|
| schema check | `schema_ok w ≡ true` |
| exp > now | `ltb now exp ≡ true` (values read from the fields) |
| nbf ≤ now | `leb nbf now ≡ true` |
| aud allowed | `in_list caud auds ≡ true`: the claimed audience equals one item of the policy's list (whole-token match, not prefix) |
| iss matches | `same ciss iss ≡ true`: byte-for-byte equal |
| scopes present | `all_in need scopes ≡ true`: every required scope is an item of the granted list |

`decided` gives the same five facts for the decision core alone.

## Numbers

| | |
|---|---|
| Lines (non-blank, non-comment) | code=285 contract=132 (clauses=24 specs=108) proof=117. Rust twin: 42 lines. |
| Time to verify | Spec started 02:09:50, first clean full verifying build 02:11:48, so **~2 min (0.03 h)** of agent wall time. Properties were checked at 02:12:52. Two `.dev` rounds were needed: loop invariants, then one lemma (`drop-elem`) for indexing. That is an AI agent's time, not a person's. |
| Full verify of the crate (O3; std cached) | 5.2 s on the first full build (`logs/jwt-full-1.log`). After a body edit to `main`: 4.94 / 4.94 / 4.94 s. |
| Incremental (`.dev`) | After a body edit to `main`: 2.16 / 1.69 / 1.68 s (`verify-times.txt`). |
| Throughput vs plain Rust (5 runs each, interleaved, median, identical output checked) | One large input (563 KB: 200 required scopes, 20,000 granted, 20,000 allowed audiences, linear search in both): Rattle 0.088 s (6.4 MB/s), Rust 0.052 s (10.9 MB/s), **1.71× slower**. 2,000 small inputs, one process each: Rattle 2,952/s, Rust 1,769/s, **0.60×** (process start-up; Rust built static too). |

Why the large input is slower: Rattle's token compare (`starts`) is a byte loop, and Rust's slice `==` is a memcmp. I tried slice `==` in `same`. Its library contract is `cmp.list_eq` over `u8`'s `eq`, so it needs a lemma tying that to my `same`. I didn't prove that lemma, and reverted (no contract changed). That lemma is the way to close the gap.

Details: `../bench/jwt-bench.txt`, generators `../bench/gen_jwt.py` and `../bench/jwt_reqs.py`.

## Testing beyond the proof

- `tests/cases.py`: 28 named cases (exp == now, nbf == now, prefix and case-differing audience and issuer, `readwrite` versus `read,write`, empty list items, trailing comma, extra or reordered fields, two spaces, CRLF, a 20-digit exp, the largest accepted number). 0 failures for the Rattle binary, the Rust twin and the oracle.
- `tests/fuzz.py` against `tests/oracle.py` (independent, regex-based): 18,000 inputs, **0 mismatches**. Half of the inputs in the last run were near-valid with one field nudged. All verdicts appeared there: 0: 658, 1: 1,266, 2: 2,445, 3: 1,013, 4: 315, 5: 186, 6: 117. The Rust twin: 3,000 inputs, 0 mismatches.

## Planted bugs (each refused by a full build, then reverted; `planted-bugs.txt`)

```text
exp check accepts exp == now: refused; goal returns of decide
nbf check flipped: refused; goal returns of decide
audience compared by prefix (same -> starts): refused; goal returns-then-starts of in_list_n
issuer check dropped: refused; goal returns of decide
only the first required scope checked: refused; goal returns of all_in_n
trailing field allowed in claims: refused; goal returns of claims_ok
empty token accepted: refused; goal returns of tok_ok
```

## What stayed unproved

- **`main` has no functional contract.** It is proved safe but not that it prints `allow` exactly when `check` returns 0 (12 lines; the tests check it).
- **The list walks are bounded by fuel** (`length + 1`). That bound is always enough, but this is not proved. If it weren't, a valid list would be refused (fail closed), never wrongly accepted. Soundness doesn't depend on it.
- The spec is my reading of "small fixed format". Real JWT claims are JSON; this component expects them already flattened upstream, and that flattening is outside what is proved.
- Numbers above 18,446,744,073,709,551,609 are refused as schema errors (fail closed).
- The O3 executable is covered by the backend's theorem only as the project's threat model states. `rattle` itself is unverified (bootstrap note).

## Contract changes (every one)

1. 02:09:50 initial spec and exact `ensures` on every function. **No changes after that.** The rest was invariants, lemmas and the properties file. The slice-`==` experiment changed code only and was reverted.

No contract was weakened. **No axioms**: the build printed none, and `BUILD.bazel` lists none. No `proved = False`, no unproved modules, no hand answers.
