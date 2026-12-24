# 1. Authorization filter: the records a caller may see

Side Of My Desk™ article snippet, build 1. Invented rules and synthetic data. Axioms: none.

Source: `builds/authz-enforcement/src/main.rt`; spec: `builds/authz-enforcement/specs/Lib.antt`.

**Function and contract**

```rust
/// The indices of the records that the caller may see, in order.
#[total]
fn visible(caller: u64, rules: &[(u64, u64, bool)], records: &[(u64, u64)]) -> Vec<usize>
    ensures { result ≡ specs.visible caller rules.now records.now }
{
    let mut out = Vec::new();
    let mut i: usize = 0;
    for record in records {
        if record.0 == caller && allowed(caller, record.1, rules) {
            out.push(i);
        }
        i += 1;
    }
    out
}
```

**Spec the contract names** (excerpt)

```
abbrev pub visible : ℕ → List (ℕ × ℕ × Bool) → List (ℕ × ℕ) → List ℕ
visible c rules records = visible_from c 0 rules records

-- The indices, counted from i, of the records that the caller may see, in order.
abbrev pub visible_from : ℕ → ℕ → List (ℕ × ℕ × Bool) → List (ℕ × ℕ) → List ℕ
visible_from _ _ _ [] = []
visible_from c i rules (x ∷ xs) = cond (eqb x.0 c && allowed c x.1 rules) [ i ] [] ++ visible_from c (suc i) rules xs

-- The decision: deny wins, and no match is deny.
abbrev pub allowed : ℕ → ℕ → List (ℕ × ℕ × Bool) → Bool
allowed c r rules = cond (denies c r rules) false (allows c r rules)

-- Some rule for (caller, resource) says allow.
abbrev pub allows : ℕ → ℕ → List (ℕ × ℕ × Bool) → Bool
allows _ _ [] = false
allows c r (x ∷ xs) = cond (eqb x.0 c && eqb x.1 r && not x.2) true (allows c r xs)

-- Some rule for (caller, resource) says deny.
abbrev pub denies : ℕ → ℕ → List (ℕ × ℕ × Bool) → Bool
denies _ _ [] = false
denies c r (x ∷ xs) = cond (eqb x.0 c && eqb x.1 r && x.2) true (denies c r xs)

-- Some rule names (caller, resource), whatever it says.
abbrev pub matches : ℕ → ℕ → List (ℕ × ℕ × Bool) → Bool
matches _ _ [] = false
matches c r (x ∷ xs) = cond (eqb x.0 c && eqb x.1 r) true (matches c r xs)
```

**Planted bug** (from the field report's `planted-bugs.txt`): visible ignores the tenant, in `visible`.

```diff
- if record.0 == caller && allowed(caller, record.1, rules) {
+ if allowed(caller, record.1, rules) {
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/1-authz:authz
```

The refusal as the compiler printed it (`logs/f3-1-authz-bug.log`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
error: `visible` has goals that its tactic doesn't prove
  --> followup/builds/bugs/1-authz/src/main.rt:47:1
   |
47 | fn visible(caller: u64, rules: &[(u64, u64, bool)], records: &[(u64, u64)]) -> Vec<usize>
   | ^
      [… 30 lines: what is known at this point; full text in logs/f3-1-authz-bug.log …]
    goal loop-record-preserved, line 52 : visible.loop-record { this-call = this-call; args = args; caller = args.caller; rules = args.rules; records = args.records; out = if-allowed-1.out; i = i.result; record-iterator = borrow-next.new; out-initial = new-out.result; i-initial = 0; record-iterator-initial = into_iter.result; target = target; }
    if a goal is false, fix the code, its contract or an invariant
      [… 7 lines: the suggested proof template; full text in logs/f3-1-authz-bug.log …]

found 1 error
ERROR: Build did NOT complete successfully
```

**Build** (the correct version)

```
bazel build //builds/authz-enforcement:authz
```

**Verdict**

```
[55 / 59] Checking the theorem of //builds/authz-enforcement:authz; 0s disk-cache, processwrapper-sandbox
[56 / 59] Checking the verdict of //builds/authz-enforcement:authz; 0s disk-cache, processwrapper-sandbox
INFO: 59 processes: 49 disk cache hit, 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 59 total actions
```

Wall time 16.2 s, including the build's tests crate and linking.
