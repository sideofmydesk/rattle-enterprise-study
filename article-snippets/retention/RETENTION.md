# Part 7: Retention filter

A purge job decides which records to delete. The rules are invented, and the records are synthetic: no real company, regulation or data.

- **Categories and periods:** unbound quote, 90 days; policy, 2,555 days after it ends; claim, 3,650 days after it closes; marketing contact, 30 days after consent ends.
- **Purge:** a record goes when it is past its period (`end + period < today`), or when it is marketing data with an erasure request.
- **Overrides:** a legal hold keeps the record, and so does a category the job doesn't know. When in doubt, keep.

`retention/rattle/retention` is a binary. It reads `today`, then `<id> <category> <end_day> <hold> <erase>` lines, and prints the ids to purge. A malformed line purges nothing and exits 1. No axioms.

## Spec

```
abbrev pub known : ℕ → Bool
known cat = leb 1 cat && leb cat 4

abbrev pub period : ℕ → ℕ
period cat = cond (eqb cat 1) 90 (cond (eqb cat 2) 2555 (cond (eqb cat 3) 3650 (cond (eqb cat 4) 30 0)))

abbrev pub expired : ℕ → ℕ → ℕ → Bool
expired today cat end = ltb (end + period cat) today

abbrev pub erasable : ℕ → Bool → Bool
erasable cat erase = erase && eqb cat 4

abbrev pub keep : ℕ → ℕ → ℕ → Bool → Bool → Bool
keep today cat end hold erase = hold || not (known cat) || not (expired today cat end || erasable cat erase)

-- The indices, counted from i, of the records to purge, in order.
abbrev pub purge_from : ℕ → ℕ → List (ℕ × ℕ × Bool × Bool) → List ℕ
purge_from _ _ [] = []
purge_from today i (x ∷ xs) = cond (keep today x.0 x.1 x.2 x.3) [] [ i ] ++ purge_from today (suc i) xs

abbrev pub purge : ℕ → List (ℕ × ℕ × Bool × Bool) → List ℕ
purge today records = purge_from today 0 records
```

## Code

```rust
/// Days a category is kept after its end day; 0 for a category we don't know (it is kept anyway).
#[total]
fn period(cat: u32) -> u64
    ensures { result ≡ specs.period cat }
{
    if cat == 1 {
        90
    } else if cat == 2 {
        2555
    } else if cat == 3 {
        3650
    } else if cat == 4 {
        30
    } else {
        0
    }
}

/// Whether to keep a record (category, end day, hold, erase) today.
#[total]
fn keep(today: u32, cat: u32, end: u32, hold: bool, erase: bool) -> bool
    ensures { result ≡ specs.keep today cat end hold erase }
{
    if hold {
        return true;
    }
    if !(cat >= 1 && cat <= 4) {
        return true;
    }
    let expired = (end as u64) + period(cat) < today as u64;
    let erasable = erase && cat == 4;
    !(expired || erasable)
}

/// The indices of the records to purge, in order.
#[total]
fn purge(today: u32, records: &[(u32, u32, bool, bool)]) -> Vec<usize>
    ensures { result ≡ specs.purge today records.now }
{
    let mut out = Vec::new();
    let mut i: usize = 0;
    for r in records {
        if !keep(today, r.0, r.1, r.2, r.3) {
            out.push(i);
        }
        i += 1;
    }
    out
}
```

`purge`'s contract is `result ≡ specs.purge today records.now`: exactly the indices whose `keep` is false. The parsing glue reuses build 1's proved `parse_id` and `field_end`.

## Properties (proved about the spec)

```
-- A legal hold always keeps the record.
pub hold-keeps : (today cat end : ℕ) (erase : Bool) → keep today cat end true erase ≡ true
hold-keeps today cat end erase = grind_qf

-- A category we don't know is never purged.
pub unknown-keeps : (today cat end : ℕ) (hold erase : Bool) → known cat ≡ false → keep today cat end hold erase ≡ true
unknown-keeps today cat end hold erase h = grind_qf

-- A purged record had no hold.
pub purged-no-hold : (today cat end : ℕ) (hold erase : Bool) → keep today cat end hold erase ≡ false → hold ≡ false
purged-no-hold today cat end hold erase h = grind_qf

-- A record that is neither past its period nor erasable is kept.
pub due-or-kept : (today cat end : ℕ) (hold erase : Bool) → expired today cat end ≡ false → erasable cat erase ≡ false
  → keep today cat end hold erase ≡ true
due-or-kept today cat end hold erase h1 h2 = grind_qf
```

## Verified build

`bazel build //retention/rattle/retention:retention` (real check; the properties are part of it):

```
INFO: 6 processes: 2 internal, 4 processwrapper-sandbox.
INFO: Build completed successfully, 6 total actions
=== END 2026-12-23T03:26:32+00:00 exit=0 wall=4.9s
```

The first build failed on one name: the loop invariant is named after the loop variable (`r-iterator`), not the slice. Nothing else needed changing.

## Differential check

`retention/diffcheck.py` runs 100,000 synthetic records. They sit near each period's edge, anywhere, and near `u32::MAX`, with 10% on hold, 20% with erasure requests, and unknown categories 0 and 5. The Python reference purges 29,447; the binary purges **the same 29,447 ids in the same order**.

## Bugs: all refused

| bug | change | effect on the 100,000 records (Python emulation) | Rattle |
|---|---|---|---|
| `r1_boundary_le` | The last day of the period already purges (<= for <) | wrongly purged: **9,756** | refused |
| `r2_erasure_beats_hold` | An erasure request purges marketing data even under a legal hold | wrongly purged: **550**, of them under legal hold: **550** | refused |
| `r3_unknown_purged` | An unknown category is treated as period 0, so it is purged | wrongly purged: **10,698** | refused |
| `r4_u32_overflow` | end + period in 32 bits (wraps near u32::MAX) | wrongly purged: **572** | refused |
| `p1_false_property` | A false property: "an erasure request always purges marketing data" | — | refused |

The last row is a wrong *property*, not wrong code. The property check refuses it with the counterexample `hold = true`, so a false claim in the write-up can't slip through either.

Refusals (abridged; full text in `logs/retention/<bug>.log`):

**r1_boundary_le**

```
error: `keep` has goals that its tactic doesn't prove
    goal returns, line 41 : ⟦result ≡ specs.keep today cat end hold erase⟧ where today = args.today, cat = args.cat, end = args.end, hold = args.hold, erase = args.erase, result = not after-if-expired.value
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.r1_boundary_le.crate.contracts.keep-ensures-as-written {𝓁} record {} known.this-call known.args.today known.args.cat known.args.end known.args.hold known.args.erase (std.Bool.not known.after-if-expired.value)`
```

**r2_erasure_beats_hold**

```
error: `keep` has goals that its tactic doesn't prove
    goal returns-then-cat-eq4, line 34 : ⟦result ≡ specs.keep today cat end hold erase⟧ where today = args.today, cat = args.cat, end = args.end, hold = args.hold, erase = args.erase, result = false
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.r2_erasure_beats_hold.crate.contracts.keep-ensures-as-written {𝓁} record {} known.this-call known.args.today known.args.cat known.args.end known.args.hold known.args.erase std.Bool.false`
```

**r3_unknown_purged**

```
error: `keep` has goals that its tactic doesn't prove
    goal returns, line 38 : ⟦result ≡ specs.keep today cat end hold erase⟧ where today = args.today, cat = args.cat, end = args.end, hold = args.hold, erase = args.erase, result = not after-if-expired.value
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.r3_unknown_purged.crate.contracts.keep-ensures-as-written {𝓁} record {} known.this-call known.args.today known.args.cat known.args.end known.args.hold known.args.erase (std.Bool.not known.after-if-expired.value)`
```

**r4_u32_overflow**

```
error: `keep` has goals that its tactic doesn't prove
    goal overflow_add-expired, line 39 : (args.end + period.result) < (2 ^ 32)
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌<◌ (Prim.Native.Nat.◌+◌ known.args.end known.period.result) (Prim.Native.Nat.◌^◌ 2 32)`, at `known.args.end`
```

**p1_false_property**

```
error: change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      The hypotheses hold, and the goal fails, where it asks for `keep today 4 end hold true ≡ false`, at `keep today 4 end hold true` = `true`, `hold` = `true`, `hold || not (known 4)` = `true`, `compare (suc (end + 30)) today` = `gt`, `expired today 4 end` = `false`, `expired today 4 end || erasable 4 true` = `true`, `not (expired today 4 end || erasable 4 true)` = `false`, `today` = `0`, `end` 
```

Notes:
- `r2` is the dangerous one: 550 records **under legal hold** would be purged. A test suite would need an erasure request on a held marketing record to see it.
- `r4` only bites for end days near `u32::MAX` (572 of the records here, all generated deliberately). Rattle refuses the 32-bit addition itself, whatever the data.
