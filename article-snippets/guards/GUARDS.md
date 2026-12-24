# Part 5: Boundary guards

Six small checks for the edges of an invented service: self-limit, allowed services, query guard, tool-call gate, URL check, path guard. They are one Rattle library, `guards/boundary` (crate `guards`). The byte-level helpers (`in_list`, `tok_ok`, `starts`…) and their proofs are build 4's. Synthetic: invented services, hosts, tools and limits. No axioms.

**Verified build** (`bazel build //guards/boundary:guards`; real check, sandboxed):

```
INFO: 5 processes: 1 internal, 4 processwrapper-sandbox.
INFO: Build completed successfully, 5 total actions
=== END 2026-12-23T03:18:21+00:00 exit=0 wall=3.9s
```

The first build failed only because the spec helper `val` had been cut along with build 4's JWT-specific parts. Adding it back made the library prove as written. The path guard's loop needed one invariant and one step lemma, copied from build 4's `list_ok_n` pattern.

**Examples.** `guards/demo` is a binary that calls the library and is proved like any caller: its three `take` calls have to meet `requires used ≤ cap`. Its output is `guards/demo-output.tsv`, shown per guard below.

**Bugs.** Each guard has one realistic bug, made by `guards/make_bugs.py` as the fixed library with one change. All 6 are refused.

| Guard | Bug | Refused at |
|---|---|---|
| Self-limit | the check adds before comparing (wraps in u64) | `take`: `overflow_add-used` (with counterexample) |
| Allowed services | a hard-coded "health" bypass | `service_allowed`: `returns` |
| Query guard | single-row lookups skip the tenant check | `query_allowed`: `returns` (with counterexample) |
| Tool-call gate | "confirmed" lets any tool run | `tool_allowed`: `returns` |
| URL check | the scheme is never checked | `url_allowed`: `returns` |
| Path guard | .. is not refused | `seg_ok`: `returns` |

For bugs that live in list walks (`in_list`, `seg_ok`), the default tactic names the failing goal but prints no counterexample. The refusal suggests `grind_qf` as the way to get one.

## 1. Self-limit

**Rule (spec):**

```
-- 1 Self-limit. A caller holds a budget (used, cap). A step costing c is taken only if used + c ≤ cap;
-- then used grows by c, else nothing changes, so used never passes cap.
abbrev pub may_take : ℕ → ℕ → ℕ → Bool
may_take used cap c = leb (used + c) cap
```

**Code:**

```rust
// 1 Self-limit.

#[derive(Clone, Copy)]
pub struct Budget {
    pub used: u64,
    pub cap: u64,
}

#[derive(Clone, Copy)]
pub struct Step {
    pub ok: bool,
    pub budget: Budget,
}

/// Take a step that costs `cost`, if the budget allows it.
#[total]
pub fn take(b: Budget, cost: u64) -> Step
    requires { b.used ≤ b.cap }
    ensures { result.ok ≡ specs.may_take b.used b.cap cost }
    ensures { result.budget.cap ≡ b.cap }
    ensures { result.budget.used ≡ cond result.ok (b.used + cost) b.used }
    ensures { result.budget.used ≤ result.budget.cap }
{
    if cost <= b.cap - b.used {
        Step { ok: true, budget: Budget { used: b.used + cost, cap: b.cap } }
    } else {
        Step { ok: false, budget: b }
    }
}
```

**Examples:**

| input | verdict |
|---|---|
| `used 900 cap 1000, cost 100` | allow |
| `used 900 cap 1000, cost 101` | deny |
| `used 900 cap 1000, cost 18446744073709551615` | deny |

**Bug `g1_budget_overflow`:** Self-limit: the check adds before comparing (wraps in u64).

```diff
- if cost <= b.cap - b.used {
+ if b.used + cost <= b.cap {
```

`b.used + cost` overflows for a huge cost. In Rust release builds it wraps, and the check passes: cost 2^64−1 with used 900 would be **allowed** and `used` would wrap. Rattle refuses the addition itself: goal `overflow_add-used`. The fixed form compares `cost <= cap - used`, which can't underflow under `requires used ≤ cap`.

Refusal (`logs/guards/g1_budget_overflow.log`):

```
`take` has goals that its tactic doesn't prove
    goal overflow_add-used, line 259 : …
```

## 2. Allowed services

**Rule (spec):**

```
-- 2 Allowed services. The name is a token and exactly one of the allow-list's items.
abbrev pub service_ok : List ℕ → List ℕ → Bool
service_ok name allow = tok_ok name && in_list name allow
```

**Code:**

```rust
// 2 Allowed services.

/// The service is exactly one of the allow-list's comma-separated names.
#[total]
pub fn service_allowed(name: &[u8], allow: &[u8]) -> bool
    ensures { result ≡ specs.service_ok name.now allow.now }
{
    tok_ok(name) && in_list(name, allow)
}
```

**Examples:**

| input | verdict |
|---|---|
| `quotes` | allow |
| `quotes-admin` | deny |
| `health` | deny |
| `(empty)` | deny |
| `Quotes` | deny |
| `claims,billing` | deny |

**Bug `g2_service_health_bypass`:** Allowed services: a hard-coded "health" bypass.

```diff
- tok_ok(name) && in_list(name, allow)
+ tok_ok(name) && (in_list(name, allow) || same(name, b"health"))
```

A convenience bypass that the spec doesn't list. The `returns` goal fails: the result can be true where `service_ok` is false.

Refusal (`logs/guards/g2_service_health_bypass.log`):

```
`service_allowed` has goals that its tactic doesn't prove
    goal returns, line 273 : …
```

## 3. Query guard

**Rule (spec):**

```
-- 3 Query guard. Query ids: 1 get policy, 2 list claims, 3 export all (never from this boundary).
-- The tenant is the caller's, and the limit is 1..100.
abbrev pub query_ok : ℕ → ℕ → ℕ → ℕ → Bool
query_ok caller id tenant limit = eqb tenant caller && (eqb id 1 || eqb id 2) && leb 1 limit && leb limit 100
```

**Code:**

```rust
// 3 Query guard.

pub const GET_POLICY: u32 = 1;
pub const LIST_CLAIMS: u32 = 2;
pub const EXPORT_ALL: u32 = 3;

#[derive(Clone, Copy)]
pub struct Query {
    pub id: u32,
    pub tenant: u64,
    pub limit: u32,
}

/// The planned query may run for a caller of `caller_tenant`.
#[total]
pub fn query_allowed(caller_tenant: u64, q: Query) -> bool
    ensures { result ≡ specs.query_ok caller_tenant q.id q.tenant q.limit }
{
    q.tenant == caller_tenant && (q.id == GET_POLICY || q.id == LIST_CLAIMS) && q.limit >= 1 && q.limit <= 100
}
```

**Examples:**

| input | verdict |
|---|---|
| `get_policy tenant 7 limit 10 (caller 7)` | allow |
| `get_policy tenant 8 limit 1 (caller 7)` | deny |
| `export_all tenant 7 limit 10 (caller 7)` | deny |
| `list_claims tenant 7 limit 0 (caller 7)` | deny |
| `list_claims tenant 7 limit 101 (caller 7)` | deny |

**Bug `g3_query_single_row_skips_tenant`:** Query guard: single-row lookups skip the tenant check.

```diff
- q.tenant == caller_tenant && (q.id
+ (q.limit == 1 || q.tenant == caller_tenant) && (q.id
```

The classic "a single-row lookup by id is safe" IDOR. Counterexample: caller 1, id 1 (get policy), another tenant, limit 1.

Refusal (`logs/guards/g3_query_single_row_skips_tenant.log`):

```
`query_allowed` has goals that its tactic doesn't prove
    goal returns, line 294 : …
```

## 4. Tool-call gate

**Rule (spec):**

```
-- 4 Tool-call gate. A read tool runs; a write tool runs only when the user confirmed it;
-- an unknown tool never runs; the arguments are at most 4096 bytes.
abbrev pub tool_ok : List ℕ → List ℕ → List ℕ → Bool → ℕ → Bool
tool_ok name read write confirmed args_len =
  tok_ok name && (in_list name read || (in_list name write && confirmed)) && leb args_len 4096
```

**Code:**

```rust
// 4 Tool-call gate.

/// The agent's tool call may run.
#[total]
pub fn tool_allowed(name: &[u8], read_tools: &[u8], write_tools: &[u8], confirmed: bool, args_len: usize) -> bool
    ensures { result ≡ specs.tool_ok name.now read_tools.now write_tools.now confirmed args_len }
{
    tok_ok(name) && (in_list(name, read_tools) || (in_list(name, write_tools) && confirmed)) && args_len <= 4096
}
```

**Examples:**

| input | verdict |
|---|---|
| `search, not confirmed, 10 bytes` | allow |
| `send_email, not confirmed, 10 bytes` | deny |
| `send_email, confirmed, 10 bytes` | allow |
| `delete_all, confirmed, 10 bytes` | deny |
| `search, not confirmed, 5000 bytes` | deny |

**Bug `g4_tool_confirm_any`:** Tool-call gate: "confirmed" lets any tool run.

```diff
- (in_list(name, read_tools) || (in_list(name, write_tools) && confirmed))
+ (in_list(name, read_tools) || in_list(name, write_tools) || confirmed)
```

"The user confirmed, so run it": an unknown tool (or a write tool without confirmation) can run. The `returns` goal fails.

Refusal (`logs/guards/g4_tool_confirm_any.log`):

```
`tool_allowed` has goals that its tactic doesn't prove
    goal returns, line 304 : …
```

## 5. URL check

**Rule (spec):**

```
-- 5 URL check. https:// then a host that is exactly one of the allowed hosts, then nothing or a path
-- that starts with / and has only token bytes. So no userinfo (@), port (:443 isn't the host), query (?),
-- fragment (#), percent-encoding (%) or backslash.
abbrev pub k_https : List ℕ
k_https = [ 104, 116, 116, 112, 115, 58, 47, 47 ]

abbrev pub host_of : List ℕ → List ℕ
host_of u = upto 47 (val k_https u)

abbrev pub path_of : List ℕ → List ℕ
path_of u = drop (length (host_of u)) (val k_https u)

abbrev pub url_ok : List ℕ → List ℕ → Bool
url_ok u allow = starts k_https u && in_list (host_of u) allow && all_tok (path_of u)
```

**Code:**

```rust
// 5 URL check.

/// The URL is https to an allowed host, with a strict path or none.
#[total]
pub fn url_allowed(url: &[u8], hosts: &[u8]) -> bool
    ensures { result ≡ specs.url_ok url.now hosts.now }
{
    let rest = val(b"https://", url);
    let host = upto(b'/', rest);
    let path = val(host, rest);
    starts(b"https://", url) && in_list(host, hosts) && all_tok(path)
}
```

**Examples:**

| input | verdict |
|---|---|
| `https://quotes.example/v1/quote` | allow |
| `https://quotes.example` | allow |
| `https://quotes.example.evil.test/` | deny |
| `https://evil.test@quotes.example/` | deny |
| `https://quotes.example@evil.test/` | deny |
| `https://quotes.example:8443/` | deny |
| `http://quotes.example/` | deny |
| `https://quotes.example/a?b=1` | deny |
| `https://quotes.example/%2e%2e/admin` | deny |
| `https://quotes.example\@evil.test/` | deny |
| `HTTPS://quotes.example/` | deny |

**Bug `g5_url_no_scheme_check`:** URL check: the scheme is never checked.

```diff
- starts(b"https://", url) && in_list(host, hosts) && all_tok(path)
+ in_list(host, hosts) && all_tok(path)
```

`val(b"https://", url)` drops 8 bytes whatever they are, so without `starts` `ftp://xxquotes.example/` or `http://xquotes.example/` reads as host `quotes.example`. The `returns` goal fails.

Refusal (`logs/guards/g5_url_no_scheme_check.log`):

```
`url_allowed` has goals that its tactic doesn't prove
    goal returns, line 317 : …
```

## 6. Path guard

**Rule (spec):**

```
-- 6 Path guard. A relative path: segments separated by /, each a token that isn't . or ..;
-- no empty segment, so no leading /, no //, no trailing /.
abbrev pub seg_ok : List ℕ → Bool
seg_ok s = tok_ok s && not (same s [ 46 ]) && not (same s [ 46, 46 ])

-- n bounds the segments looked at; it is always called with length + 1, which is enough.
abbrev pub path_ok_n : List ℕ → ℕ → Bool
path_ok_n p zero = false
path_ok_n p (suc n) = seg_ok (upto 47 p) && (not (has 47 p) || path_ok_n (past 47 p) n)

abbrev pub path_ok : List ℕ → Bool
path_ok p = path_ok_n p (suc (length p))
```

**Code:**

```rust
// 6 Path guard.

/// A segment is a token that isn't . or ..
#[total]
fn seg_ok(s: &[u8]) -> bool
    ensures { result ≡ specs.seg_ok s.now }
{
    tok_ok(s) && !same(s, b".") && !same(s, b"..")
}

#[total]
fn path_ok_n(p: &[u8], n: usize) -> bool
    ensures { result ≡ specs.path_ok_n p.now n }
{
    let mut r: &[u8] = p;
    let mut k = n;
    'segments: loop {
        if k == 0 {
            return false;
        }
        if !seg_ok(upto(b'/', r)) {
            return false;
        }
        if !has(b'/', r) {
            return true;
        }
        r = past(b'/', r);
        k -= 1;
    }
}

/// The relative path stays under its root: no absolute path, no . or .., no empty segment.
#[total]
pub fn path_allowed(p: &[u8]) -> bool
    ensures { result ≡ specs.path_ok p.now }
{
    path_ok_n(p, p.len() + 1)
}
```

**Examples:**

| input | verdict |
|---|---|
| `reports/2026/q4.csv` | allow |
| `a/...` | allow |
| `../etc/passwd` | deny |
| `/etc/passwd` | deny |
| `reports/../../etc/passwd` | deny |
| `a//b` | deny |
| `a/./b` | deny |
| `a/b/` | deny |
| `(empty)` | deny |
| `a\..\b` | deny |

**Bug `g6_path_dotdot`:** Path guard: .. is not refused.

```diff
- tok_ok(s) && !same(s, b".") && !same(s, b"..")
+ tok_ok(s) && !same(s, b".")
```

`..` passes, so `reports/../../etc/passwd` escapes. Refused at `seg_ok`'s `returns` goal.

Refusal (`logs/guards/g6_path_dotdot.log`):

```
`seg_ok` has goals that its tactic doesn't prove
    goal returns, line 327 : …
```

## What these guards don't do

- The URL check is deliberately strict: no ports, no query strings, no percent-encoding, and the scheme is lowercase only. Loosening any of these is a spec change to review, not a code change.
- The path guard checks the text. It doesn't resolve symlinks under the root. Pair it with opening files relative to a directory handle that refuses to follow links.
- The self-limit is a pure function. Keeping the budget across calls (and across processes) is the caller's job.
