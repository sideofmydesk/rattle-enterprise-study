# Four short insurance examples

*Synthetic: invented rules, no real insurer or data. Built 2026-12-23 against Rattle 3237c149 in `/srv/workspaces/article-snippets` (Bazel module; each example is a package under `insurance/`).*

Each example has four parts: the bug as a diff against the fix, the compiler's exact output on the bug, the fix (the full source), and the verdict of a verified build.

- **The compiler output** is Rattle's own error text, verbatim from `logs/insurance/<target>.log`. Bazel's lines that name the failing action and its command line are left out; the full logs have them.
- **The verdict lines** are from building an identical copy of each fix at a new path (`verified/`), so that its proof checks actually ran: 8 sandboxed actions each, no cache hit.
- No example uses an axiom, `proved = False` or `unproved`.

## 1. `age_on`: whole years, with a Feb 29 birthday counting as Mar 1

**Rule.** The driver's age on the quote date is the number of whole years since birth. In a year that is not a leap year, a Feb 29 birthday falls on Mar 1.

**Spec** (`insurance/age_on/specs/Lib.antt`):

```
-- Age on a quote date, in whole years. A Feb 29 birthday falls on Mar 1 in a year that is not a leap year.

from RattleGenerated.Prelude use Bool, cond, eqb, leb, ltb, not, ℕ, ◌%◌, ◌&&◌, ◌-◌, ◌||◌

abbrev pub leap : ℕ → Bool
leap y = (eqb (y % 4) 0 && not (eqb (y % 100) 0)) || eqb (y % 400) 0

-- Whether the birthday (month bm, day bd) has come by month qm, day qd of year y.
abbrev pub had_birthday : ℕ → ℕ → ℕ → ℕ → ℕ → Bool
had_birthday bm bd y qm qd = cond (eqb bm 2 && eqb bd 29 && not (leap y))
  (ltb 3 qm || (eqb qm 3 && leb 1 qd))
  (ltb bm qm || (eqb bm qm && leb bd qd))

-- Whole years from the birth date to the quote date.
abbrev pub age_on : ℕ → ℕ → ℕ → ℕ → ℕ → ℕ → ℕ
age_on by bm bd qy qm qd = cond (had_birthday bm bd qy qm qd) (qy - by) (qy - by - 1)
```

**Bug: age as days ÷ 365.** The fix's `age_on` body was replaced by this, with two helpers added. The contract is unchanged.

```rust
/// Days before month m in a year (no leap day).
#[total]
fn days_before(m: u32) -> u64
    ensures { result ≤ 334 }
{
    if m <= 1 { 0 } else if m == 2 { 31 } else if m == 3 { 59 } else if m == 4 { 90 }
    else if m == 5 { 120 } else if m == 6 { 151 } else if m == 7 { 181 } else if m == 8 { 212 }
    else if m == 9 { 243 } else if m == 10 { 273 } else if m == 11 { 304 } else { 334 }
}

/// Days from the start of year 0 to the date.
#[total]
fn day_number(d: Date) -> u64
    requires { d.year ≤ 9999 }
    ensures { result < 2 ^ 33 }
{
    let y = d.year as u64;
    let leap_days = y / 4 + y / 400 - y / 100;
    365 * y + leap_days + days_before(d.month) + d.day as u64
}

/// The driver's age on the quote date, in whole years.
#[total]
pub fn age_on(birth: Date, quote: Date) -> u32
    requires { birth.year ≤ quote.year }
    requires { quote.year ≤ 9999 }
    ensures { result ≡ specs.age_on birth.year birth.month birth.day quote.year quote.month quote.day }
{
    let days = day_number(quote) - day_number(birth);
    (days / 365) as u32
}
```

**Compiler output** (`bazel build //insurance/age_on_bug`):

```
error: `age_on` has goals that its tactic doesn't prove
  --> insurance/age_on_bug/src/lib.rt:42:1
   |
42 | pub fn age_on(birth: Date, quote: Date) -> u32
   | ^
      this-call : ThisCall
      args : { birth : Date-Value; quote : Date-Value; }
      requires : ⟦birth.year ≤ quote.year; quote.year ≤ 9999⟧ where birth = args.birth, quote = args.quote
      ranges : { birth-year : args.birth.year < (2 ^ 32); birth-month : args.birth.month < (2 ^ 32); birth-day : args.birth.day < (2 ^ 32); quote-year : args.quote.year < (2 ^ 32); quote-month : args.quote.month < (2 ^ 32); quote-day : args.quote.day < (2 ^ 32); }
      day_number : { result : ℕ; ensures : { value : ⟦result < 2 ^ 33⟧ where result = day_number.result; }; range : day_number.result < (2 ^ 64); }
      day_number-2 : { result : ℕ; ensures : { value : ⟦result < 2 ^ 33⟧ where result = day_number-2.result; }; range : day_number-2.result < (2 ^ 64); }
    goal overflow_sub-days, line 47 : day_number-2.result ≤ day_number.result
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌≤◌ known.day_number-2.result known.day_number.result`, at `known.day_number.result` = `0`
      -- `known.day_number-2.result` = `1`, `known.args.birth.year` = `0`, `known.args.quote.year` = `0`, `known.args.birth.month` = `0`, `known.args.birth.day` = `0`, `known.args.quote.month` = `0`, `known.args.quote.day` = `0`
      days : { result : ℕ; is : days.result ≡ day_number.result - day_number-2.result; range : days.result < (2 ^ 64); }
    goal returns, line 48 : ⟦result ≡ specs.age_on birth.year birth.month birth.day quote.year quote.month quote.day⟧ where birth = args.birth, quote = args.quote, result = days.result / 365
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.age_on_bug.contracts.age_on-ensures-as-written {𝓁} record {} known.this-call known.args.birth known.args.quote (Prim.Native.Nat.◌/◌ known.days.result 365)`
      -- at `Rattle.age_on_bug.specs.age_on known.args.birth.year known.args.birth.month known.args.birth.day known.args.quote.year known.args.quote.month known.args.quote.day` = `0`
      -- `Prim.Native.Nat.◌/◌ known.days.result 365` = `1`, `known.days.result` = `365`, `known.args.birth.month` = `3`, `native.Bool.eqb known.args.birth.month 2` = `std.Bool.false`, `Prim.Native.Nat.compare known.args.birth.day 29` = `Prim.Native.Nat.lt`, `native.Bool.eqb known.args.birth.day 29` = `std.Bool.false`,
      -- `std.Bool.◌&&◌ (native.Bool.eqb known.args.birth.month 2) (native.Bool.eqb known.args.birth.day 29)`
      -- = `std.Bool.false`, `Prim.Native.Nat.compare (Prim.Native.Nat.◌%◌ known.args.quote.year 4) 0` = `Prim.Native.Nat.eq`, `native.Bool.eqb (Prim.Native.Nat.◌%◌ known.args.quote.year 4) 0`
      -- = `std.Bool.true`, `Prim.Native.Nat.compare (Prim.Native.Nat.◌%◌ known.args.quote.year 100) 0` = `Prim.Native.Nat.eq`, `native.Bool.eqb (Prim.Native.Nat.◌%◌ known.args.quote.year 100) 0`
      -- = `std.Bool.true`, and 39 more terms
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.age_on_bug.crate.needs use age_on-overflow_sub-days-goal
      pub age_on-overflow_sub-days {𝓁} : age_on-overflow_sub-days-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      age_on-overflow_sub-days known = grind_qf

found 1 error
ERROR: Build did NOT complete successfully
```

It reports two goals, and both are real bugs:
- `overflow_sub-days`: the contract allows a birth date later in the same year than the quote date, and then `day_number(quote) - day_number(birth)` would go below zero.
- `returns`: days ÷ 365 isn't whole years.

On concrete dates (`insurance/check_dates.py`, with the bug's own day count):

| Birth | Quote | Spec (age_on) | days/365 |
|---|---|---|---|
| 2000-03-01 | 2004-02-29 | 3 | 4 |
| 2004-02-29 | 2021-02-28 | 16 | 17 |
| 2004-02-29 | 2021-03-01 | 17 | 17 |
| 2008-06-15 | 2024-06-14 | 15 | 16 |
| 2008-06-15 | 2024-06-15 | 16 | 16 |
| 1999-12-31 | 2024-12-30 | 24 | 25 |

Weekly dates 1990–2029, every 13th later date: 86 of 168406 pairs give a different age (0.1%).

So the bug is rare (0.1% of pairs), but always in the days just before a birthday. A driver born 2008-06-15 is 15 on 2024-06-14, and days ÷ 365 says 16, old enough for a quote under example 2's rule.

**Fix** (`insurance/age_on/src/lib.rt`):

```rust
//! Age on a quote date. (Synthetic example: invented rules, no real insurer.)

#![targets("x86_64-linux")]

#[derive(Clone, Copy)]
pub struct Date {
    pub year: u32,
    pub month: u32,
    pub day: u32,
}

#[total]
fn is_leap(y: u32) -> bool
    ensures { result ≡ specs.leap y }
{
    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
}

/// The driver's age on the quote date, in whole years.
#[total]
pub fn age_on(birth: Date, quote: Date) -> u32
    requires { birth.year ≤ quote.year }
    requires { quote.year ≤ 9999 }
    ensures { result ≡ specs.age_on birth.year birth.month birth.day quote.year quote.month quote.day }
{
    let feb29_moves = birth.month == 2 && birth.day == 29 && !is_leap(quote.year);
    let (bm, bd) = if feb29_moves { (3, 1) } else { (birth.month, birth.day) };
    let had_birthday = quote.month > bm || (quote.month == bm && quote.day >= bd);
    let years = quote.year - birth.year;
    if had_birthday || years == 0 {
        years
    } else {
        years - 1
    }
}
```

**Verified build** (`bazel build //insurance/age_on`; fresh check of the copy `//verified/age_on`):

```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```

## 2. `may_quote` and `youthful`: 16 or older may be quoted; under 25 is youthful

**Spec:**

```
-- Eligibility by age (invented rules).

from RattleGenerated.Prelude use Bool, leb, ltb, ℕ

-- A quote may be given to a driver aged 16 or more.
abbrev pub may_quote : ℕ → Bool
may_quote age = leb 16 age

-- A driver under 25 is rated as youthful.
abbrev pub youthful : ℕ → Bool
youthful age = ltb age 25
```

**Bug: `>` for `>=`.**

```diff
@@ -7,7 +7,7 @@
 pub fn may_quote(age: u32) -> bool
     ensures { result ≡ specs.may_quote age }
 {
-    age >= 16
+    age > 16
 }
 
 /// A driver under 25 is rated as youthful.
```

**Compiler output:**

```
error: `may_quote` has goals that its tactic doesn't prove
 --> insurance/may_quote_bug/src/lib.rt:7:1
  |
7 | pub fn may_quote(age: u32) -> bool
  | ^
      this-call : ThisCall
      args : { age : ℕ; }
      ranges : { age : args.age < (2 ^ 32); }
    goal returns, line 10 : ⟦result ≡ specs.may_quote age⟧ where age = args.age, result = ltb 16 args.age
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.may_quote_bug.contracts.may_quote-ensures-as-written {𝓁} record {} known.this-call known.args.age (native.Bool.ltb 16 known.args.age)`
      -- at `native.Bool.ltb 16 known.args.age` = `std.Bool.false`, `Rattle.may_quote_bug.specs.may_quote known.args.age` = `std.Bool.true`, `known.args.age` = `16`, `Prim.Native.Nat.compare 17 known.args.age` = `Prim.Native.Nat.gt`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.may_quote_bug.crate.needs use may_quote-returns-goal
      pub may_quote-returns {𝓁} : may_quote-returns-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      may_quote-returns known = grind_qf

found 1 error
ERROR: Build did NOT complete successfully
```

The goal shows the body's value, `ltb 16 args.age` (16 < age), against `specs.may_quote age` (16 ≤ age). They differ only at 16, and the build stops there.

**Fix:**

```rust
//! Eligibility by age. (Synthetic example: invented rules, no real insurer.)

#![targets("x86_64-linux")]

/// A quote may be given to a driver aged 16 or more.
#[total]
pub fn may_quote(age: u32) -> bool
    ensures { result ≡ specs.may_quote age }
{
    age >= 16
}

/// A driver under 25 is rated as youthful.
#[total]
pub fn youthful(age: u32) -> bool
    ensures { result ≡ specs.youthful age }
{
    age < 25
}
```

**Verified build:**

```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```

## 3. `coverage_ok`: a financed vehicle needs collision and comprehensive

**Spec:**

```
-- Coverage required for a financed vehicle (invented rule).

from RattleGenerated.Prelude use Bool, not, ◌&&◌, ◌||◌

-- A financed vehicle needs both collision and comprehensive.
abbrev pub coverage_ok : Bool → Bool → Bool → Bool
coverage_ok financed collision comprehensive = not financed || (collision && comprehensive)
```

**Bug: `||` for `&&`.**

```diff
@@ -7,5 +7,5 @@
 pub fn coverage_ok(financed: bool, collision: bool, comprehensive: bool) -> bool
     ensures { result ≡ specs.coverage_ok financed collision comprehensive }
 {
-    !financed || (collision && comprehensive)
+    !financed || (collision || comprehensive)
 }
```

**Compiler output:**

```
error: `coverage_ok` has goals that its tactic doesn't prove
 --> insurance/coverage_ok_bug/src/lib.rt:7:1
  |
7 | pub fn coverage_ok(financed: bool, collision: bool, comprehensive: bool) -> bool
  | ^
      this-call : ThisCall
      args : { financed : Bool; collision : Bool; comprehensive : Bool; }
      after-if-not-financed : { value : Bool; branch :
      | inl way
        after-if-not-financed-2 : { branch :
        | inl way
          if-not-financed : { is : args.financed ≡ false; }
        | inr way
          if-not-financed : { is : args.financed ≡ true; }
          after-if-collision : { branch :
          | inl way
            if-collision : { is : args.collision ≡ true; }
          | inr way
            if-collision : { is : args.collision ≡ false; }
            if-comprehensive : { is : args.comprehensive ≡ true; }
          }
        }
        value-is : after-if-not-financed.value ≡ true
      | inr way
        if-not-financed : { is : args.financed ≡ true; }
        if-collision : { is : args.collision ≡ false; }
        if-comprehensive : { is : args.comprehensive ≡ false; }
        value-is : after-if-not-financed.value ≡ false
      }
    goal returns, line 10 : ⟦result ≡ specs.coverage_ok financed collision comprehensive⟧ where financed = args.financed, collision = args.collision, comprehensive = args.comprehensive, result = after-if-not-financed.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.coverage_ok_bug.contracts.coverage_ok-ensures-as-written {𝓁} record {} known.this-call known.args.financed known.args.collision known.args.comprehensive known.after-if-not-financed.value`
      -- at `Rattle.coverage_ok_bug.specs.coverage_ok known.args.financed known.args.collision known.args.comprehensive` = `std.Bool.false`, `known.after-if-not-financed.value` = `std.Bool.true`
      -- `known.args.financed` = `std.Bool.true`, `std.Bool.not known.args.financed` = `std.Bool.false`, `known.args.collision` = `std.Bool.true`, `known.args.comprehensive` = `std.Bool.false`, `std.Bool.◌&&◌ known.args.collision known.args.comprehensive`
      -- = `std.Bool.false`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.coverage_ok_bug.crate.needs use coverage_ok-returns-goal
      pub coverage_ok-returns {𝓁} : coverage_ok-returns-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      coverage_ok-returns known = grind_qf

found 1 error
ERROR: Build did NOT complete successfully
```

**Fix:**

```rust
//! Coverage required for a financed vehicle. (Synthetic example: invented rule, no real insurer.)

#![targets("x86_64-linux")]

/// A financed vehicle needs both collision and comprehensive coverage.
#[total]
pub fn coverage_ok(financed: bool, collision: bool, comprehensive: bool) -> bool
    ensures { result ≡ specs.coverage_ok financed collision comprehensive }
{
    !financed || (collision && comprehensive)
}
```

**Verified build:**

```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```

## 4. `plan_call`: the tenant comes from the session, never from the request

The data layer runs only named queries (`QueryId`). The call's tenant must be the one the session authenticated (`caller_tenant`), whatever the request says. The contract talks about fields, so there is no spec file to show.

**Bug 1: tenant taken from the request.**

```diff
@@ -34,7 +34,7 @@
 {
     Call {
         query: request.query,
-        tenant: caller_tenant,
+        tenant: request.tenant,
         policy_number: request.policy_number,
     }
 }
```

**Compiler output:**

```
error: `plan_call` has goals that its tactic doesn't prove
  --> insurance/plan_call_bug_tenant/src/lib.rt:30:1
   |
30 | pub fn plan_call(caller_tenant: u64, request: &Request) -> Call
   | ^
      this-call : ThisCall
      args : { caller_tenant : ℕ; request : RefValue Request-Value; }
      ranges : { caller_tenant : args.caller_tenant < (2 ^ 64); request-tenant : args.request.now.tenant < (2 ^ 64); request-policy_number : args.request.now.policy_number < (2 ^ 64); }
    goal returns, line 39 : ⟦result.tenant ≡ caller_tenant⟧ where caller_tenant = args.caller_tenant, result = { query = args.request.now.query; tenant = args.request.now.tenant; policy_number = args.request.now.policy_number; }
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.plan_call_bug_tenant.contracts.plan_call-ensures-value {𝓁} record {} known.this-call known.args.caller_tenant known.args.request record {query = known.args.request.now.query; tenant = known.args.request.now.tenant; policy_number = known.args.request.now.policy_number}`
      -- at `known.args.request.now.tenant` = `1`, `known.args.caller_tenant` = `0`, `known.args.request.now.policy_number` = `0`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.plan_call_bug_tenant.crate.needs use plan_call-returns-goal
      pub plan_call-returns {𝓁} : plan_call-returns-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      plan_call-returns known = grind_qf

found 1 error
ERROR: Build did NOT complete successfully
```

This is a **proof refusal**, and the compiler names a counterexample: `request.tenant = 1` while `caller_tenant = 0`.

**Bug 2: returning a SQL string.** The body builds a query string from the request, and the signature still says `-> Call`.

```diff
@@ -32,9 +32,8 @@
     ensures { result.query ≡ request.now.query }
     ensures { result.policy_number ≡ request.now.policy_number }
 {
-    Call {
-        query: request.query,
-        tenant: caller_tenant,
-        policy_number: request.policy_number,
-    }
+    format!(
+        "SELECT * FROM policies WHERE tenant = {} AND policy_number = {}",
+        request.tenant, request.policy_number
+    )
 }
```

**Compiler output:**

```
error: expected `Call`, found `String`
  --> insurance/plan_call_bug_sql/src/lib.rt:35:5
   |
35 |     format!(
   |     ^^^^^^^^

found 1 error
ERROR: Build did NOT complete successfully
```

This is a **type error**, before any proof: the code doesn't make a `Call`. (Two compiler steps report it, so it prints twice.)

**Bug 2b: the same, with the signature changed to `-> String`** and the contract left as it was.

```diff
@@ -27,7 +27,7 @@
 
 /// The call for a request from `caller_tenant`, the tenant the session authenticated.
 #[total]
-pub fn plan_call(caller_tenant: u64, request: &Request) -> Call
+pub fn plan_call(caller_tenant: u64, request: &Request) -> String
     ensures { result.tenant ≡ caller_tenant }
     ensures { result.query ≡ request.now.query }
     ensures { result.policy_number ≡ request.now.policy_number }
```

**Compiler output:**

```
error: `.tenant` projects from a record, but this has type `Rattle.std.contracts.string-String-Value`
  --> insurance/plan_call_bug_sql_sig/src/lib.rt:31:15
   |
31 |     ensures { result.tenant ≡ caller_tenant }
   |               ^^^^^^^^^^^^^

error: `.query` projects from a record, but this has type `Rattle.std.contracts.string-String-Value`
  --> insurance/plan_call_bug_sql_sig/src/lib.rt:32:15
   |
32 |     ensures { result.query ≡ request.now.query }
   |               ^^^^^^^^^^^^

error: `.policy_number` projects from a record, but this has type `Rattle.std.contracts.string-String-Value`
  --> insurance/plan_call_bug_sql_sig/src/lib.rt:33:15
   |
33 |     ensures { result.policy_number ≡ request.now.policy_number }
   |               ^^^^^^^^^^^^^^^^^^^^

found 3 errors
ERROR: Build did NOT complete successfully
```

Now the **contract** no longer type-checks: a string has no `tenant` field.
- So the answer to "type error or proof refusal?" is: a type error in both forms. The proof check never starts.
- It depends on the contract staying. If someone also deleted the three `ensures` lines, the string version would compile, so the contract is part of what must be reviewed.

**Fix:**

```rust
//! Planning a call to the policy data layer. (Synthetic example: invented service, no real insurer.)

#![targets("x86_64-linux")]

/// The queries the data layer runs. There is no free-form query.
#[derive(Clone, Copy)]
pub enum QueryId {
    GetPolicy,
    ListClaims,
}

/// What the client sent. Every field comes from outside, the tenant too.
#[derive(Clone, Copy)]
pub struct Request {
    pub query: QueryId,
    pub tenant: u64,
    pub policy_number: u64,
}

/// The call to the data layer.
#[derive(Clone, Copy)]
pub struct Call {
    pub query: QueryId,
    pub tenant: u64,
    pub policy_number: u64,
}

/// The call for a request from `caller_tenant`, the tenant the session authenticated.
#[total]
pub fn plan_call(caller_tenant: u64, request: &Request) -> Call
    ensures { result.tenant ≡ caller_tenant }
    ensures { result.query ≡ request.now.query }
    ensures { result.policy_number ≡ request.now.policy_number }
{
    Call {
        query: request.query,
        tenant: caller_tenant,
        policy_number: request.policy_number,
    }
}
```

**Verified build:**

```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```

