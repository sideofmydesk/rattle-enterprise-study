# 2. Egress scrubber: mask card numbers, SSNs and AKIA keys

Side Of My Desk™ article snippet, build 2. Invented rules and synthetic data. Axioms: none.

Source: `builds/egress-scrubber/src/main.rt`; spec: `builds/egress-scrubber/specs/Lib.antt`.

**Function and contract**

```rust
/// The scrubbed copy of w.
#[total]
fn scrub(w: &[u8]) -> Vec<u8>
    requires { length w.now < 1099511627776 }
    ensures { result ≡ specs.scrub w.now }
{
    let mut out = Vec::new();
    let mut i: usize = 0;
    for &b in w {
        if masked(w, i) {
            out.push(b'*');
        } else {
            out.push(b);
        }
        i += 1;
    }
    out
}
```

**Spec the contract names** (excerpt)

```
abbrev pub scrub : List ℕ → List ℕ
scrub w = scrub_from w 0 w

-- The output, from position i of w on, where bs is what is left of w.
abbrev pub scrub_from : List ℕ → ℕ → List ℕ → List ℕ
scrub_from w i [] = []
scrub_from w i (b ∷ bs) = cond (masked w i) 42 b ∷ scrub_from w (suc i) bs

abbrev pub masked : List ℕ → ℕ → Bool
masked w i = card_mask w i || ssn_mask w i || akia_mask w i

-- Counting 20 each way is enough: a run that reaches 20 is no card number.
abbrev pub card_mask : List ℕ → ℕ → Bool
card_mask w i = is_digit (byte w i) && card_middle w i (left_run w i 20) (right_run w i 20)

abbrev pub luhn_ok : List ℕ → ℕ → ℕ → Bool
luhn_ok w s n = eqb (luhn_sum w s n % 10) 0

abbrev pub luhn_sum : List ℕ → ℕ → ℕ → ℕ
luhn_sum w p zero = 0
luhn_sum w p (suc r) = cond (eqb (suc r % 2) 0) (luhn_double (byte w p - 48)) (byte w p - 48) + luhn_sum w (suc p) r

-- Luhn: double every second digit from the right. `r` is how many digits are left, this one included,
-- so the digit at p is doubled when r is even.
abbrev pub luhn_double : ℕ → ℕ
luhn_double d = cond (leb 5 d) (d * 2 - 9) (d * 2)
```

**Planted bug** (from the field report's `planted-bugs.txt`): a card keeps its first 7 digits, not 6, in `card_mask`, which `scrub` reaches through `masked`.

```diff
- luhn_ok(w, i - l, n) && l >= 6 && l + 4 < n
+ luhn_ok(w, i - l, n) && l >= 7 && l + 4 < n
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/2-scrubber:scrub
```

The refusal as the compiler printed it (`logs/f3-2-scrubber-bug.log`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
error: `card_mask` has goals that its tactic doesn't prove
  --> followup/builds/bugs/2-scrubber/src/main.rt:89:1
   |
89 | fn card_mask(w: &[u8], i: usize) -> bool
   | ^
      [… 53 lines: what is known at this point; full text in logs/f3-2-scrubber-bug.log …]
    goal returns, line 99 : ⟦result ≡ specs.card_mask w.now i⟧ where w = args.w, i = args.i, result = after-if-n-ge13.value
    if a goal is false, fix the code, its contract or an invariant
      [… 7 lines: the suggested proof template; full text in logs/f3-2-scrubber-bug.log …]

found 1 error
ERROR: Build did NOT complete successfully
```

**Build** (the correct version)

```
bazel build //builds/egress-scrubber:scrub
```

**Verdict**

```
[55 / 59] Checking the theorem of //builds/egress-scrubber:scrub; 1s disk-cache, processwrapper-sandbox
[56 / 59] Checking the verdict of //builds/egress-scrubber:scrub; 1s disk-cache, processwrapper-sandbox
INFO: 10 processes: 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 10 total actions
```

Wall time 12.6 s, including the build's tests crate and linking.
