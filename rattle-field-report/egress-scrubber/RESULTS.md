# egress-scrubber — results


## What it does

Copies stdin to stdout, byte for byte, but writes `*` over:
- the digits of a **card number**, except its first 6 and last 4. A card number is a *maximal* run of 13–19 ASCII digits that passes Luhn;
- every digit of an **SSN**, `ddd-dd-dddd` with no digit just before or after (the dashes stay);
- the 16 characters after `AKIA` in an **AWS access key id**, `AKIA` followed by 16 of `[A-Z0-9]`.

Everything else is unchanged, and the output has the input's length. Inputs of 2^40 bytes or more are refused (exit 1).

## Contract (written first, `specs/Lib.antt`, 01:33)

The spec is positional: `scrub w` has byte `i` = `cond (masked w i) 42 (byte w i)`, where `masked = card_mask || ssn_mask || akia_mask`. Each of those is spelled out over `get_or`: `left_run`/`right_run` count digits each way (capped at 20, since a run of 20 is no card), `luhn_sum` doubles every second digit from the right, and `ssn_at`/`akia_at` match the patterns at a start position. `fn scrub(w: &[u8]) -> Vec<u8>  ensures { result ≡ specs.scrub w.now }`. Each helper (`left_run`, `right_run`, `luhn_ok`, `card_mask`, `ssn_at`, `ssn_mask`, `keys_from`, `akia_at`, `akia_scan`, `akia_mask`, `masked`, `byte`, `is_digit`, `is_key`) has an exact `ensures` against its spec function.

Field-report properties, proved as lemmas about the spec (`proofs/Properties.antt`):

| Property | Lemma |
|---|---|
| other bytes unchanged | `unmasked-kept`: `k < len → masked w k ≡ false → get_or (scrub w) k 0 ≡ byte w k`; and `scrub-length` |
| masked bytes are `*` | `masked-star` |
| no SSN survives | `ssn-masked`: an SSN at `s` ⇒ each digit at `s + k` (`k ≤ 10`) is masked |
| no AKIA key survives | `akia-masked`: a key id at `s` ⇒ each position `s + k`, `4 ≤ k ≤ 19`, is masked |
| cards keep at most first 6 and last 4 | `card-kept-ends`: a kept digit of a Luhn-valid 13–19 run has `< 6` digits before it in the run, or is one of the last 4 |
| no Luhn 13–19 run survives | `masked-star` + the definition of `card_mask`: all digits of such a run but the first 6 and last 4 are `*` |

## Numbers

| | |
|---|---|
| Lines (non-blank, non-comment) | code=169 contract=86 (clauses=30 specs=56) proof=228. Rust twin: 62 lines. |
| Time to verify | Spec started 01:33:18; whole crate first verified (full build, exit 0) 01:37:05: **~4 min**. The akia early-exit optimization took 01:39 → 01:41:31 (~2.5 min, 6 `.dev` runs). Properties: ~01:36–01:37. About **8 min (0.13 h)** of agent wall time in all, not a person's time. |
| Full verify of the crate (O3) | 11.7–11.8 s (first full builds `logs/scrub-full-2.log`, `-3.log`). After a body edit to `main`: 11.74 / 11.77 / 11.84 s. |
| Incremental (`.dev`) | After a body edit to `main`: 1.72 / 1.72 / 1.72 s. After a comment-only edit: 0.88 / 0.87 / 0.87 s. |
| Throughput vs plain Rust (5 runs, median, identical output) | 28.3 MB of log lines (`bench/gen_scrub.py 400000`): before the early exit, Rattle 1.229 s (23.1 MB/s) vs Rust 1.206 s (23.5 MB/s), **1.02×**. After it (both versions): Rattle 1.069 s (26.5 MB/s) vs Rust 0.905 s (31.3 MB/s), **1.18×** slower. |

Both versions use the same per-position algorithm, which rescans a small window at every byte. That is why both are slow. A single-pass scanner would be much faster, but would need a different proof (see below).

## Tests

- `tests/basic.in` matches `tests/oracle.py` byte for byte. The oracle is an independent Python implementation written from the English rules with regexes, not from the AnTT spec.
- `tests/fuzz.py`: 2,000 random inputs (seed 7) and 2,000 more after the optimization (seed 11), biased towards digit runs, real test card numbers, SSN shapes and `AKIA` strings: **0 mismatches** against the oracle.

## Planted bugs (each refused by the build, then reverted)

```text
card keeps first 7 digits: refused; error: `card_mask` has goals that its tactic doesn't prove  goal returns, line 99 : ⟦result ≡ specs.card_mask w.now i⟧ where w = args.w, i = args.i, result = after-if-n-ge13.value 
card keeps last 5 digits: refused; error: `card_mask` has goals that its tactic doesn't prove  goal returns, line 99 : ⟦result ≡ specs.card_mask w.now i⟧ where w = args.w, i = args.i, result = after-if-n-ge13.value 
SSN window one short: refused; error: `ssn_mask` has goals that its tactic doesn't prove  goal returns, line 130 : ⟦result ≡ specs.ssn_mask w.now i⟧ where w = args.w, i = args.i, result = loop-k.found 
key id needs only 15 characters: refused; error: `akia_at` has goals that its tactic doesn't prove  goal returns, line 154 : ⟦result ≡ specs.akia_at w.now s⟧ where w = args.w, s = args.s, result = after-if-byte-eq65.value 
Luhn parity flipped: refused; error: `luhn_ok` has goals that its tactic doesn't prove  goal loop-j-preserved, line 74 : luhn_ok.loop-j { this-call = this-call; args = args; w = args.w; s = args.s; n = args.n; sum = if-r-eq1.sum; j = j.result; sum-initial = 
never masks: refused; error: `scrub` has goals that its tactic doesn't prove  goal loop-b-preserved, line 202 : scrub.loop-b { this-call = this-call; args = args; w = args.w; out = if.out; i = i.result; b-iterator = borrow-next.new; out-initial =  
early exit on letters only: refused; error: module `Rattle.scrub.crate.needs` has no `akia_mask-returns-then-not-is_key-goal` that can be named from here (names in it that begin alike: `akia_mask-returns-els error: `akia_mask` has goals that its tactic doesn't prove 
```

## What stayed unproved, or is weaker than it may sound

- **`main` has no functional contract.** It is proved safe, reads stdin with `read_to_end`, calls `scrub` and writes the result with `std::io::write_all`. Nothing proves that the bytes on stdout are exactly `scrub(stdin)`, though that is all `main` does.
- **"Survives" is anchored to the input.** The lemmas say every card, SSN and key id found in the **input** is masked. They don't say the **output** contains no new Luhn 13–19 digit run. One case where it could: `AKIA` followed by a run of more than 19 digits, whose first 16 get masked, can leave a shorter run that happens to pass Luhn and wasn't a maximal run in the input.
- **What counts as a card is narrow by design:** only contiguous ASCII digits. Cards written with spaces or dashes (`4111 1111 1111 1111`) are not detected. Neither are SSNs with spaces or without dashes, or other AWS key prefixes (`ASIA`, …). The contract is exactly as narrow as the definition.
- Termination: every function is `#[total]` apart from `main`.

## Contract changes (every one)

1. 01:33 initial spec and exact `ensures` on every function.
2. ~01:35 `keys_from`'s `requires` loosened from `p < 2^40` to `p < 2^41`, because `akia_at` calls it at `s + 4`. This is an internal precondition, made weaker for the caller.
3. ~01:40 new function `akia_scan` with `ensures { result ≡ specs.akia_back w.now i 19 }` (the old loop of `akia_mask`, split out so that the early exit could be proved). `akia_mask`'s contract is unchanged.

No contract on the component was weakened. **No axioms**, no `proved = False`, no unproved modules.
