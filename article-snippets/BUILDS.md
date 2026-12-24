# Field-report builds 1–5: article snippets

Each snippet has four parts: the build's top function as it stands in the source, the contract it carries with the spec definitions that contract names (an excerpt of `specs/Lib.antt`; the other definitions it uses are in the file), the build command, and the verdict lines.

The verdict lines come from a fresh check. On 2026-12-23 each build was copied unchanged (`src/`, `specs/`, `proofs/`, `BUILD.bazel`) into this module, `/srv/workspaces/article-snippets/builds/`, and built there. The copy has a new package path, so its own proof checks (theorem and verdict) ran again in the sandbox. Only Rattle's standard library came from the disk cache. Full logs are in `logs/`.

No build printed an axiom, and none lists `axioms`, `proved = False` or `unproved`.

## 1. Authorization filter: the records a caller may see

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

**Build**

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

## 2. Egress scrubber: mask card numbers, SSNs and AKIA keys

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

**Build**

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

## 3. Request-smuggling guard: one verdict per HTTP request head

Source: `builds/smuggling-guard/src/main.rt`; spec: `builds/smuggling-guard/specs/Lib.antt`.

**Function and contract**

```rust
/// The verdict on a request head: 0 passes it.
#[total]
fn verdict(w: &[u8]) -> u8
    ensures { result ≡ specs.verdict w.now }
{
    let first = scan_line(w, 0, 8192);
    if !(first > 0 && crlf_at(w, first) && first + 2 <= 8192) {
        return 2;
    }
    let mut p = first + 2;
    let mut n: usize = 100;
    let mut ok = true;
    let mut cl: usize = 0;
    let mut te: usize = 0;
    'lines: loop {
        if n == 0 {
            return 1;
        }
        let l = scan_line(w, p, 8192);
        if !(p + l + 2 <= 8192 && crlf_at(w, p + l)) {
            return 1;
        }
        if l == 0 {
            break 'lines;
        }
        ok = ok && line_ok(w, p, l);
        cl += b2n(is_cl_line(w, p, l));
        te += b2n(is_te_line(w, p, l));
        p = p + l + 2;
        n -= 1;
    }
    if !ok {
        3
    } else if cl >= 2 {
        4
    } else if cl >= 1 && te >= 1 {
        5
    } else if te >= 2 {
        6
    } else {
        0
    }
}
```

**Spec the contract names** (excerpt)

```
abbrev pub verdict : List ℕ → ℕ
verdict w =
  cond (not (request_ok w)) 2 (
  cond (not (ends w (head0 w) max_lines)) 1 (
  cond (not (all_ok w (head0 w) max_lines)) 3 (
  cond (leb 2 (cl_lines w (head0 w) max_lines)) 4 (
  cond (leb 1 (cl_lines w (head0 w) max_lines) && leb 1 (te_lines w (head0 w) max_lines)) 5 (
  cond (leb 2 (te_lines w (head0 w) max_lines)) 6 0)))))

abbrev pub request_ok : List ℕ → Bool
request_ok w = ltb 0 (line_len w 0) && crlf_at w (line_len w 0) && leb (line_len w 0 + 2) max_head

-- How many Content-Length lines, and Transfer-Encoding lines, from p up to the empty line.
unfoldable pub cl_lines : List ℕ → ℕ → ℕ → ℕ
cl_lines w p zero = 0
cl_lines w p (suc n) = cond (eqb (line_len w p) 0) 0 (cond (is_cl_line w p (line_len w p)) 1 0 + cl_lines w (p + line_len w p + 2) n)

unfoldable pub te_lines : List ℕ → ℕ → ℕ → ℕ
te_lines w p zero = 0
te_lines w p (suc n) = cond (eqb (line_len w p) 0) 0 (cond (is_te_line w p (line_len w p)) 1 0 + te_lines w (p + line_len w p + 2) n)
```

**Build**

```
bazel build //builds/smuggling-guard:guard
```

**Verdict**

```
[6 / 10] Checking the theorem of //builds/smuggling-guard:guard; 1s disk-cache, processwrapper-sandbox
[7 / 10] Checking the verdict of //builds/smuggling-guard:guard; 1s disk-cache, processwrapper-sandbox
INFO: 10 processes: 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 10 total actions
```

Wall time 7.5 s, including the build's tests crate and linking.

## 4. JWT claims check: the decision on parsed claims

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

**Build**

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

## 5. Partner-file reconciliation: rows against ledger and trailer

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

**Build**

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

