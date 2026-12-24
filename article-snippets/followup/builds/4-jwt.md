# 4. JWT claims check: the decision on parsed claims

Side Of My Desk™ article snippet, build 4. Invented rules and synthetic data. Axioms: none.

Source: `builds/jwt-claims-check/src/main.rt`; spec: `builds/jwt-claims-check/specs/Lib.antt`.

**Function and contract**

```rust
#[total]
fn decide(now: u64, iss: &[u8], auds: &[u8], need: &[u8], exp: u64, nbf: u64, ciss: &[u8], caud: &[u8], scopes: &[u8]) -> u8
    ensures { result ≡ specs.decide now iss.now auds.now need.now exp nbf ciss.now caud.now scopes.now }
{
    if !(now < exp) {
        2
    } else if !(nbf <= now) {
        3
    } else if !in_list(caud, auds) {
        4
    } else if !same(ciss, iss) {
        5
    } else if !all_in(need, scopes) {
        6
    } else {
        0
    }
}
```

**Spec the contract names** (excerpt)

```
-- The decision on well-formed input, in terms of the fields' values.
abbrev pub decide : ℕ → List ℕ → List ℕ → List ℕ → ℕ → ℕ → List ℕ → List ℕ → List ℕ → ℕ
decide now iss auds need exp nbf ciss caud scopes =
  cond (not (ltb now exp)) 2 (
  cond (not (leb nbf now)) 3 (
  cond (not (in_list caud auds)) 4 (
  cond (not (same ciss iss)) 5 (
  cond (not (all_in need scopes)) 6 0))))
```

**Planted bug** (from the field report's `planted-bugs.txt`): a token is accepted at exp == now (now < exp becomes now <= exp), in `decide`.

```diff
- if !(now < exp) {
+ if !(now <= exp) {
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/4-jwt:jwt
```

The refusal as the compiler printed it (`logs/f3-4-jwt-bug.log`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
error: `decide` has goals that its tactic doesn't prove
   --> followup/builds/bugs/4-jwt/src/main.rt:276:1
    |
276 | fn decide(now: u64, iss: &[u8], auds: &[u8], need: &[u8], exp: u64, nbf: u64, ciss: &[u8], caud: &[u8], scopes: &[u8]) -> u8
    | ^
      [… 54 lines: what is known at this point; full text in logs/f3-4-jwt-bug.log …]
    goal returns, line 291 : ⟦result ≡ specs.decide now iss.now auds.now need.now exp nbf ciss.now caud.now scopes.now⟧ where now = args.now, iss = args.iss, auds = args.auds, need = args.need, exp = args.exp, nbf = args.nbf, ciss = args.ciss, caud = args.caud, scopes = args.scopes, result = if-not-now-exp.value
    if a goal is false, fix the code, its contract or an invariant
      [… 7 lines: the suggested proof template; full text in logs/f3-4-jwt-bug.log …]

found 1 error
ERROR: Build did NOT complete successfully
```

**Build** (the correct version)

```
bazel build //builds/jwt-claims-check:jwt
```

**Verdict**

```
[6 / 10] Checking the theorem of //builds/jwt-claims-check:jwt; 1s disk-cache, processwrapper-sandbox
[7 / 10] Checking the verdict of //builds/jwt-claims-check:jwt; 0s disk-cache, processwrapper-sandbox
INFO: 10 processes: 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 10 total actions
```

Wall time 5.1 s, including the build's tests crate and linking.
