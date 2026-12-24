# 3. Request-smuggling guard: one verdict per HTTP request head

Side Of My Desk™ article snippet, build 3. Invented rules and synthetic data. Axioms: none.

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

**Planted bug** (from the field report's `planted-bugs.txt`): two Content-Length headers allowed (cl >= 2 becomes cl >= 3), in `verdict`.

```diff
- } else if cl >= 2 {
+ } else if cl >= 3 {
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/3-smuggling:guard
```

The refusal as the compiler printed it (`logs/f3-3-smuggling-bug.log`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
error: `verdict` has goals that its tactic doesn't prove
   --> followup/builds/bugs/3-smuggling/src/main.rt:210:1
    |
210 | fn verdict(w: &[u8]) -> u8
    | ^
      [… 126 lines: what is known at this point; full text in logs/f3-3-smuggling-bug.log …]
    goal returns, line 249 : ⟦result ≡ specs.verdict w.now⟧ where w = args.w, result = if-not-ok.value
    if a goal is false, fix the code, its contract or an invariant
      [… 7 lines: the suggested proof template; full text in logs/f3-3-smuggling-bug.log …]

found 1 error
ERROR: Build did NOT complete successfully
```

**Build** (the correct version)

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
