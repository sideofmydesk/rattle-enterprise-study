# 5. Partner-file reconciliation: rows against ledger and trailer

Side Of My Desk™ article snippet, build 5. Invented rules and synthetic data. Axioms: none.

Source: `builds/partner-file-reconciliation/src/main.rt`; spec: `builds/partner-file-reconciliation/specs/Lib.antt`.

**Function and contract**

```rust
/// The verdict on the file: 0 reconciles to its trailer.
#[total]
fn verdict(w: &[u8]) -> u8
    ensures { result ≡ specs.verdict w.now }
{
    let a = run_len(b'L', w, w.len() + 1);
    let led = &w[..a];
    let aft = &w[a..];
    let b = run_len(b'P', aft, aft.len() + 1);
    let prows = &aft[..b];
    let t = &aft[b..];
    if !(all_ok_n(b'L', led, led.len() + 1) && trailer_ok(t)) {
        return 1;
    }
    let total = match cents_n(prows, prows.len() + 1) {
        None => return 4,
        Some(x) => x,
    };
    let tl = upto(b'\n', t);
    if lines_n(prows, prows.len() + 1) as u64 != num(fld1(tl)) {
        return 2;
    }
    if total != num(from2(tl)) {
        return 3;
    }
    0
}
```

**Spec the contract names** (excerpt)

```
abbrev pub verdict : List ℕ → ℕ
verdict w =
  cond (not (all_ok_n 76 (ledger w) (suc (length (ledger w))) && trailer_ok (trailer w))) 1 (
  cond (ltb max_u64 (cents_n (rows w) (suc (length (rows w))))) 4 (
  cond (not (eqb (lines_n (rows w) (suc (length (rows w)))) (num (fld 1 (upto 10 (trailer w)))))) 2 (
  cond (not (eqb (cents_n (rows w) (suc (length (rows w)))) (num (from 2 (upto 10 (trailer w)))))) 3 0)))

abbrev pub class_of : List ℕ → List ℕ → List ℕ → ℕ
class_of l prows led =
  cond (not (row_ok 80 l)) 2 (
  cond (leb 2 (ref_count_n (ref_of l) prows (suc (length prows)))) 1 (
  cond (in_ledger_n (ref_of l) (cents_of l) led (suc (length led))) 0 1))
```

**Planted bug** (from the field report's `planted-bugs.txt`): the cents total is compared with the trailer's count field, in `verdict`.

```diff
- if total != num(from2(tl)) {
+ if total != num(fld1(tl)) {
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/5-recon:recon
```

The refusal as the compiler printed it (`logs/f3-5-recon-bug.log`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
error: `verdict` has goals that its tactic doesn't prove
   --> followup/builds/bugs/5-recon/src/main.rt:370:1
    |
370 | fn verdict(w: &[u8]) -> u8
    | ^
      [… 45 lines: what is known at this point; full text in logs/f3-5-recon-bug.log …]
    goal returns-then-total-num, line 391 : ⟦result ≡ specs.verdict w.now⟧ where w = args.w, result = 3
      [… 2 lines: what is known at this point; full text in logs/f3-5-recon-bug.log …]
    goal returns, line 393 : ⟦result ≡ specs.verdict w.now⟧ where w = args.w, result = 0
    if a goal is false, fix the code, its contract or an invariant
      [… 7 lines: the suggested proof template; full text in logs/f3-5-recon-bug.log …]

found 1 error
ERROR: Build did NOT complete successfully
```

**Build** (the correct version)

```
bazel build //builds/partner-file-reconciliation:recon
```

**Verdict**

```
[6 / 10] Checking the theorem of //builds/partner-file-reconciliation:recon; 1s disk-cache, processwrapper-sandbox
[7 / 10] Checking the verdict of //builds/partner-file-reconciliation:recon; 1s disk-cache, processwrapper-sandbox
INFO: 10 processes: 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 10 total actions
```

Wall time 19.5 s, including the build's tests crate and linking.
