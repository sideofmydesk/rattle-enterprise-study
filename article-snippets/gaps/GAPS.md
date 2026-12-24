# Gap fixes (Edition 5, part 8)

Side Of My Desk™. Four gaps from the field report and the article builds. All data is synthetic, the
rules are invented, and no real company appears. **Axioms: none.** No gap build uses `axiom`,
`postulate`, `admit` or `unsafe`. Every build below was checked fresh: its log shows
`processwrapper-sandbox` lines, so the checks ran and were not served from cache.

| Gap | Where | Result |
|---|---|---|
| A. Spaced cards | `spaced-cards/` | `4111 1111 1111 1111` and `4111-1111-1111-1111` are now masked. Nothing the old scrubber masked is unmasked. Proved, plus a 1.24 MB differential check (0 mismatches). |
| B. One-pass reconciliation | `onepass-recon/` | Same contract as before. Each section is parsed once into an index. **48× faster** on the field report's 3k/3k file, **77×** on 10k/10k. Output is identical. |
| C. Step budgets | `fuel-jwt/`, `fuel-recon/` | Proved that the fuel each walk is given (length + 1) is enough: more fuel never changes the answer. 3 walks in build 4 and 7 in recon. |
| D. Authz parser contract | `authz-parser/` | Build 1's `parse_line` now has a functional contract. An id swap that the old build accepted is now refused. |

Logs are in `../logs/gaps-*.log`.

## A. Spaced cards (egress scrubber)

**Gap.** The scrubber masked a card number only as one unbroken run of 13–19 digits. The same card
written in groups (`4111 1111 1111 1111`, `4111-1111-1111-1111`, Amex `3782 822463 10005`) went out
in the clear.

**Fix.** The spec has a new rule, `spaced_mask`, alongside the existing card rule (`specs/Lib.antt`):

- **Card character:** a digit, or a single space or dash with a digit on each side (`card_char`).
- **Spaced card:** a maximal run of card characters that holds 13–19 digits and passes Luhn. Luhn
  counts digits only (`sluhn_sum` skips separators). Its middle digits are masked: those with at
  least 6 digits before them and at least 4 after.
- **Run cap:** each side counts at most 40 characters. Two separators are never adjacent, so a run
  of 40 characters holds at least 20 digits and can't be a card.
- **Masking:** `masked = card_mask || spaced_mask || ssn_mask || akia_mask`.

The old rule stays as it is. Replacing it would *unmask* a plain card that sits one space away from
other digits (for example `4111111111111111 12` would become an 18-digit run that fails Luhn).
Adding a rule can only mask more.

The program gains `card_char`, `spaced_left`, `spaced_right`, `digits_in`, `spaced_luhn` and
`spaced_mask`, with four loop invariants and four step lemmas. The existing properties still prove;
one needed a narrower `grind only (notmid, ge, lo, hi, luhn)` because `masked` grew.

```text
$ printf 'card 4111 1111 1111 1111 ok\n' | bazel-bin/gaps/spaced-cards/scrub
card 4111 11** **** 1111 ok
amex 3782 822463 10005 x      ->  amex 3782 82**** *0005 x
double space 4111  1111 1111 1111   ->  unchanged (by design: single separators only)
```

**Differential check** (`spaced_diff.py`, result in `spaced_diff.json`):

- **Input:** 200 synthetic documents, 1,243,183 bytes in all. They mix planted Luhn-valid cards
  (plain and spaced), SSNs, number lists and noise.
- **What it checks**, byte for byte: `new = '*'` exactly where the old binary masked or where an
  independent Python version of `spaced_mask` says to, and `new = old` everywhere else.
- **Result:** **0 mismatches.** The old binary masked 88,004 bytes; the new one masks 142,204, so
  the new rule adds 54,200.

**Planted bugs** (`spaced_bugs.py`); both refused:

| Bug | Refused at |
|---|---|
| sp1: any space or dash counts as a card character | goal `returns` of `card_char` |
| sp2: Luhn parity counted over characters, not digits | goal `returns` of `spaced_mask` |

**Limit.** A double space or a mixed `- ` pair still breaks a run. That is the spec's choice, and
`spaced_diff.py` documents it.

## B. One-pass reconciliation (recon)

**Gap**, as the field report recorded it: "Closing the rest would take a parse-once design: the
code builds a vector of parsed rows, with a contract relating it to the text." To mirror the spec,
recon re-walked the text: for every row it re-scanned and re-parsed every P line and every ledger
line. It was 7.93× slower than a plain-Rust twin.

**Fix.** The contracts of `classes` and `verdict` are unchanged. The spec only gains helper
functions that name the index:

- `drop_lines s k`: s with k lines taken off.
- `hkey`: a hash of a ref, h ← (31h + b) mod 4294967291.
- `st_list`: where each line starts.
- `hk_list`: the hash of each line's ref.

The program:

- **Builds the index once per section:** `line_starts` and `line_hashes` are one pass each, with
  contracts `result ≡ specs.st_list …` and `result ≡ specs.hk_list …`.
- **Searches by index:** `ref_count_ix` and `in_ledger_ix` loop over the index. Their invariants
  are the spec's own walks at `drop_lines s j`.
- **Opens a line only on a hash hit:** `hit_at` and `led_hit_at` compare the stored hash first and
  open line j only when it matches. Lemma `same-hkey` (equal refs have equal hashes) makes skipping
  a line on a hash mismatch sound.
- **Supporting lemmas:** element j of the index starts line j (`st_list-at`), lies inside the
  section (`st_list-below`), holds the hash of line j's ref (`hk_list-at`), and the lines run out
  before the fuel does (`lines_n-end`, `lines_n-le`).

**Tests.**

- **Fuzz:** the field report's `tests/fuzz.py` against its independent oracle, 4,000 files:
  **0 mismatches** (verdicts 0: 645, 1: 2,138, 2: 947, 3: 247, 4: 23).

- **Speed** (`onepass_bench.py`, 5 interleaved runs, median; `onepass_bench.json`). Output, exit
  code and sha256, is identical across all three on both inputs:

  | Input | Original recon | One-pass recon | Plain-Rust twin |
  |---|---|---|---|
  | field report 3k ledger / 3k rows (131 KB) | 0.444 s | **0.0092 s** | 0.056 s |
  | 10k ledger / 10k rows (437 KB) | 4.600 s | **0.060 s** | 0.562 s |

  The one-pass Rattle build is now 6–9× *faster* than the plain-Rust twin, but that comparison is
  not like for like: the twin does no hash pre-check. All three are still O(rows × (rows + ledger)).
  The one-pass version makes that inner step an integer compare. A hash map or a sort would change
  the complexity class, and would need its own proofs.

**Planted bugs** (`onepass_bugs.py`); all refused:

| Bug | Refused at |
|---|---|
| op1: trust the hash, skip the ref compare | the proof of `hit_at`'s `returns` (grind finds no proof: the claim is false) |
| op2: index loop starts at line 1 | goal `loop-j-init` of `ref_count_ix` |
| op3: line offsets off by one (`o + e`) | goal `lines-preserved` of `line_starts` |
| op4: ledger match ignores cents | the proof of `led_hit_at`'s `returns` |

**How the proof was shaped.** Putting the index lemmas into the shared tactic sidetracked it, and
goals that used to pass (`past`, `starts`) stopped proving. So the index lemmas stay out of the
ruleset. The index-loop goals are answered explicitly in `proofs/Lib.antt` with
`grind (lemma at this call's lists)`. Moving the per-line test into `hit_at` and `led_hit_at` kept
each goal's context small.

## C. Step budgets (fuel)

**Gap.** Each walk over lines takes a count n that bounds the lines it looks at, and is called with
`length + 1`. The specs only *said* "which is enough".

**Fix.** These are proofs only; no code or contract changes. Each walk gets two lemmas:

- `<walk>-more`: past the length, one more unit of fuel gives the same answer.
- `<walk>-enough`: so does any amount more,
  `f … (suc (length s)) ≡ f … (suc (length s) + m)`.

Both rest on `past-shorter`: taking a line off makes the list shorter.

| Build | Walks | Lemmas |
|---|---|---|
| build 4, jwt (`fuel-jwt/proofs/Fuel.antt`) | `list_ok_n`, `in_list_n`, `all_in_n` | 7 |
| recon (`fuel-recon/proofs/Fuel.antt`, generated by `fuel_gen.py`) | `run_len`, `lines_n`, `all_ok_n`, `cents_n`, `ref_count_n`, `in_ledger_n`, `classes_n` | 15 |

**Check that the module is really verified:** a planted false lemma
(`lines_n s 1 ≡ lines_n s 2`, false for a two-line s) is refused, and the jwt module was checked the
same way. Logs: `gaps-fuel-recon-planted.log`, `gaps-fuel-jwt.log`.

## D. Authz parser contract (build 1)

**Gap.** Build 1's line parser had no functional contract. Its proofs only covered what the
*parsed* lines allowed, so a parser that read the wrong field still built.

**Fix.** `parse_line` returns `Parsed {kind, a, b}` with
`ensures result.kind ≡ specs.line_kind line.now`, and the same for `a` (`line_a`) and `b`
(`line_b`). The parsing helpers are shared with jwt, and build 4's drop lemmas were added to the
tactic.

**Planted bugs** (`authz_bugs.py`):

| Bug | Before the contract | With the contract |
|---|---|---|
| pa1: a caller line with extra fields is accepted | — | refused, goal `returns` (`result.kind`) |
| pa2: a record line without the space before the payload is accepted | — | refused, goal `returns` (`result.kind`) |
| pa3: tenant and resource swapped | **builds, exit 0** (`pa3_before_contract`) | refused, goals for `result.a` / `result.b` |

**Differential check** (`authz_diff.py`), contracted build vs the original binary: 5,000 random
inputs, **0 differences** in stdout and exit code (exit 0: 2,030; exit 1: 2,970). An earlier run on
10,000 inputs also gave 0.

## Sizes (non-blank, non-comment lines)

| Build | src | proofs | original src / proofs |
|---|---|---|---|
| spaced-cards | 290 | 244 | 199 / 189 |
| onepass-recon | 475 | 397 | 386 / 178 |
| fuel-jwt (proofs only) | 309 | 138 | 309 / 98 |
| fuel-recon (proofs only) | 386 | 269 | 386 / 178 |
| authz-parser | 224 | 101 | 173 / 91 |
