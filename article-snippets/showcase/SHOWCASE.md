# Showcase: one `quote()`, ten rules that depend on each other
Everything here is invented: the rules, the rates and the data. No real insurer, rate or regulation is involved. No axioms are used. Every claim below comes from a build log in `logs/showcase/` (START/END, exit code and wall time) or a run transcript in `showcase/agent/`.
## The rules and how they depend on each other
| # | Rule | Depends on |
|---|---|---|
| 1 | Age in whole years on the quote date; a Feb 29 birthday counts on Mar 1 in a year that is not a leap year | — |
| 2 | Under 16: no quote | 1 |
| 3 | Under 25 is youthful: ×150/100 | 1, 9 |
| 4 | Good-student discount ×90/100: youthful, full-time student, GPA ≥ 3.0, no at-fault claims; after rule 3 | 3, 8 (claims), 9 |
| 5 | Surcharge ×125/100 for exactly one at-fault claim; after rule 4 | 4, 8, 9 |
| 6 | Financed vehicle needs collision **and** comprehensive, or no quote | 9 (coverages price in) |
| 7 | Deductible at most $1,000 (100000 cents), or no quote | — |
| 8 | Two or more at-fault claims: no quote | 5 |
| 9 | Premium in whole cents: 61337 base, +40013 collision, +14999 comprehensive; each factor rounds down | 3, 4, 5 order |
| 10 | Monthly plan: ⌈annual / 12⌉ + 300 cents per installment; paid in full, one installment = annual | 9 |
The rates are odd on purpose. With round rates (60000, 40000, 15000) every factor divides exactly, so the order of the factors and "rounds down" never change the answer, and rule 9 would be untestable. With these rates, applying the surcharge before the youthful factor moves the premium by 1 cent for two of the four coverage mixes.
The household rule ("household members 16+ listed or excluded") is left out on purpose. It comes back in the last section.
## Spec
`showcase/quote/specs/Lib.antt`:
```
-- Auto quote rules (invented for this example; no real insurer, rate or regulation).
--
--  1 Age is whole years on the quote date; a Feb 29 birthday falls on Mar 1 in a year that is not a leap year.
--  2 A driver under 16 gets no quote.
--  3 A driver under 25 is youthful: the premium is multiplied by 150/100.
--  4 Good-student discount: a youthful driver who is a full-time student with a GPA of 3.0 or more
--    (30 in tenths) and no at-fault claims gets 90/100, applied after the youthful factor.
--  5 Surcharge: exactly one at-fault claim multiplies the premium by 125/100, applied after the discount.
--  6 A financed vehicle needs both collision and comprehensive coverage, or there is no quote.
--  7 The deductible is at most $1,000 (100000 cents), or there is no quote.
--  8 Two or more at-fault claims: no quote.
--  9 The premium is in whole cents: base liability 61337, collision +40013, comprehensive +14999;
--    each factor rounds down.
-- 10 Monthly plan: each installment is the annual premium divided by 12, rounded up, plus a 300-cent fee.
--    Paid in full, the one installment is the annual premium.

from RattleGenerated.Prelude use Bool, cond, eqb, leb, ltb, not, ℕ, ◌%◌, ◌&&◌, ◌*◌, ◌+◌, ◌-◌, ◌/◌, ◌||◌

-- Rule 1.
abbrev pub leap : ℕ → Bool
leap y = (eqb (y % 4) 0 && not (eqb (y % 100) 0)) || eqb (y % 400) 0

-- Whether the birthday (month bm, day bd) has come by month qm, day qd of year y.
abbrev pub had_birthday : ℕ → ℕ → ℕ → ℕ → ℕ → Bool
had_birthday bm bd y qm qd = cond (eqb bm 2 && eqb bd 29 && not (leap y))
  (ltb 3 qm || (eqb qm 3 && leb 1 qd))
  (ltb bm qm || (eqb bm qm && leb bd qd))

abbrev pub age_on : ℕ → ℕ → ℕ → ℕ → ℕ → ℕ → ℕ
age_on by bm bd qy qm qd = cond (had_birthday bm bd qy qm qd) (qy - by) (qy - by - 1)

-- Rule 3.
abbrev pub youthful : ℕ → Bool
youthful age = ltb age 25

-- Rule 4. Arguments: age, full-time student, GPA in tenths, at-fault claims.
abbrev pub good_student : ℕ → Bool → ℕ → ℕ → Bool
good_student age student gpa claims = youthful age && student && leb 30 gpa && eqb claims 0

-- Rules 2, 6, 7, 8. Arguments: age, financed, collision, comprehensive, deductible cents, at-fault claims.
abbrev pub eligible : ℕ → Bool → Bool → Bool → ℕ → ℕ → Bool
eligible age financed collision comprehensive deductible claims =
  leb 16 age && (not financed || (collision && comprehensive)) && leb deductible 100000 && ltb claims 2

-- Rule 9: the base premium in cents.
abbrev pub base : Bool → Bool → ℕ
base collision comprehensive = 61337 + cond collision 40013 0 + cond comprehensive 14999 0

-- Rules 3, 4, 5, 9, in that order. Arguments: age, collision, comprehensive, student, GPA, claims.
abbrev pub after_youthful : ℕ → Bool → Bool → ℕ
after_youthful age collision comprehensive =
  cond (youthful age) (base collision comprehensive * 150 / 100) (base collision comprehensive)

abbrev pub after_discount : ℕ → Bool → Bool → Bool → ℕ → ℕ → ℕ
after_discount age collision comprehensive student gpa claims =
  cond (good_student age student gpa claims)
    (after_youthful age collision comprehensive * 90 / 100)
    (after_youthful age collision comprehensive)

abbrev pub premium : ℕ → Bool → Bool → Bool → ℕ → ℕ → ℕ
premium age collision comprehensive student gpa claims =
  cond (eqb claims 1)
    (after_discount age collision comprehensive student gpa claims * 125 / 100)
    (after_discount age collision comprehensive student gpa claims)

-- Rule 10. Arguments: annual premium, monthly plan.
abbrev pub installment : ℕ → Bool → ℕ
installment annual monthly = cond monthly ((annual + 11) / 12 + 300) annual
```
## Contract
The contract says the quote is given **if and only if** every rule holds, and that the premium and the installment are exactly what the spec says:
```rust
/// The quote: given if and only if every rule holds, and then for exactly the premium the rules say.
#[total]
pub fn quote(app: Application) -> Quote
    requires { app.birth.year ≤ app.quote_date.year }
    requires { app.quote_date.year ≤ 9999 }
    ensures {
        result.ok ≡ specs.eligible
            (specs.age_on app.birth.year app.birth.month app.birth.day app.quote_date.year app.quote_date.month app.quote_date.day)
            app.financed app.collision app.comprehensive app.deductible_cents app.at_fault_claims
    }
    ensures {
        result.annual_cents ≡ cond result.ok
            (specs.premium
                (specs.age_on app.birth.year app.birth.month app.birth.day app.quote_date.year app.quote_date.month app.quote_date.day)
                app.collision app.comprehensive app.full_time_student app.gpa_tenths app.at_fault_claims)
            0
    }
    ensures { result.installment_cents ≡ cond result.ok (specs.installment result.annual_cents app.monthly) 0 }
```
## First version: age from days / 365
The first version computes the age as days between the dates divided by 365 (`showcase/bugs/b1_days365`). This is the only difference from the fixed version:
```diff
--- fixed
+++ bug
@@ -33,29 +33,25 @@
     pub installment_cents: u64,
 }
 
+/// Days before the first of month m in a year that is not a leap year.
 #[total]
-fn is_leap(y: u32) -> bool
-    ensures { result ≡ specs.leap y }
+fn days_before(m: u32) -> u64
+    ensures { result ≤ 334 }
 {
-    (y % 4 == 0 && y % 100 != 0) || y % 400 == 0
+    if m <= 1 { 0 } else if m == 2 { 31 } else if m == 3 { 59 } else if m == 4 { 90 }
+    else if m == 5 { 120 } else if m == 6 { 151 } else if m == 7 { 181 } else if m == 8 { 212 }
+    else if m == 9 { 243 } else if m == 10 { 273 } else if m == 11 { 304 } else { 334 }
 }
 
-/// Rule 1: the driver's age on the quote date, in whole years.
+/// Days from the start of year 0 to the date.
 #[total]
-fn age_on(birth: Date, quote: Date) -> u32
-    requires { birth.year ≤ quote.year }
-    requires { quote.year ≤ 9999 }
-    ensures { result ≡ specs.age_on birth.year birth.month birth.day quote.year quote.month quote.day }
+fn day_number(d: Date) -> u64
+    requires { d.year ≤ 9999 }
+    ensures { result < 2 ^ 33 }
 {
-    let feb29_moves = birth.month == 2 && birth.day == 29 && !is_leap(quote.year);
-    let (bm, bd) = if feb29_moves { (3, 1) } else { (birth.month, birth.day) };
-    let had_birthday = quote.month > bm || (quote.month == bm && quote.day >= bd);
-    let years = quote.year - birth.year;
-    if had_birthday || years == 0 {
-        years
-    } else {
-        years - 1
-    }
+    let y = d.year as u64;
+    let leap_days = y / 4 + y / 400 - y / 100;
+    365 * y + leap_days + days_before(d.month) + d.day as u64
 }
 
 /// The quote: given if and only if every rule holds, and then for exactly the premium the rules say.
@@ -80,7 +76,8 @@
     let declined = Quote { ok: false, annual_cents: 0, installment_cents: 0 };
 
     // Rule 1: age on the quote date.
-    let age = age_on(app.birth, app.quote_date);
+    let days = day_number(app.quote_date) - day_number(app.birth);
+    let age = (days / 365) as u32;
     // Rule 2: under 16, no quote.
     if age < 16 {
         return declined;
```
**Refusal** (`bazel build //showcase/bugs/b1_days365:b1_days365`; === END 2026-12-23T02:55:58+00:00 exit=1 wall=2.8s). There are four goals:
- `overflow_sub-days`, line 79
- `returns-then-age-lt16`, line 83
- `returns`, line 122
- `returns-clause-unnamed-2`, line 122
- `overflow_sub-days`: if the birth date is later in the year than the quote date, the subtraction goes below zero.
- `returns-then-age-lt16`: days/365 can put the age below 16 when the spec age is 16, so a driver the spec quotes is turned away.
- `returns` and `returns-clause-unnamed-2`: the quoted branch, where both `ok` and the premium (youthful at 24 vs 25) are wrong.
The first 60 lines of the exact output are below. The whole block (167 lines) is in `showcase/refusals/b1_days365.txt`.
```
error: `quote` has goals that its tactic doesn't prove
  --> showcase/bugs/b1_days365/src/lib.rt:59:1
   |
59 | pub fn quote(app: Application) -> Quote
   | ^
      this-call : ThisCall
      args : { app : Application-Value; }
      requires : ⟦app.birth.year ≤ app.quote_date.year; app.quote_date.year ≤ 9999⟧ where app = args.app
      ranges : { app-birth-year : args.app.birth.year < (2 ^ 32); app-birth-month : args.app.birth.month < (2 ^ 32); app-birth-day : args.app.birth.day < (2 ^ 32); app-quote_date-year : args.app.quote_date.year < (2 ^ 32); app-quote_date-month : args.app.quote_date.month < (2 ^ 32); app-quote_date-day : args.app.quote_date.day < (2 ^ 32); app-deductible_cents : args.app.deductible_cents < (2 ^ 64); app-at_fault_claims : args.app.at_fault_claims < (2 ^ 32); app-gpa_tenths : args.app.gpa_tenths < (2 ^ 32); }
      day_number : { result : ℕ; ensures : { value : ⟦result < 2 ^ 33⟧ where result = day_number.result; }; range : day_number.result < (2 ^ 64); }
      day_number-2 : { result : ℕ; ensures : { value : ⟦result < 2 ^ 33⟧ where result = day_number-2.result; }; range : day_number-2.result < (2 ^ 64); }
    goal overflow_sub-days, line 79 : day_number-2.result ≤ day_number.result
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌≤◌ known.day_number-2.result known.day_number.result`, at `known.day_number.result` = `0`
      -- `known.day_number-2.result` = `1`, `known.args.app.birth.year` = `0`, `known.args.app.quote_date.year` = `0`, `known.args.app.birth.month` = `0`, `known.args.app.birth.day` = `0`, `known.args.app.quote_date.month` = `0`, `known.args.app.quote_date.day` = `0`, `known.args.app.deductible_cents` = `0`, `known.args.app.at_fault_claims` = `0`, `known.args.app.gpa_tenths` = `0`
      days : { result : ℕ; is : days.result ≡ day_number.result - day_number-2.result; range : days.result < (2 ^ 64); }
      age : { result : ℕ; is : age.result ≡ days.result / 365; range : age.result < (2 ^ 32); }
      if-age-lt16 : { is : age.result < 16; }
    goal returns-then-age-lt16, line 83 : ⟦result.ok ≡ specs.eligible (specs.age_on app.birth.year app.birth.month app.birth.day app.quote_date.year app.quote_date.month app.quote_date.day) app.financed app.collision app.comprehensive app.deductible_cents app.at_fault_claims⟧ where app = args.app, result = { ok = false; annual_cents = 0; installment_cents = 0; }
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.b1_days365.contracts.quote-ensures-value {𝓁} record {} known.this-call known.args.app record {ok = std.Bool.false; annual_cents = 0; installment_cents = 0}`
      -- at `std.Bool.◌&&◌ (std.Bool.◌&&◌ (std.Bool.◌&&◌ (native.Compare.is_le (Prim.Native.Nat.compare 16 (std.Bool.cond (Rattle.b1_days365.specs.had_birthday known.args.app.birth.month known.args.app.birth.day known.args.app.quote_date.year known.args.app.quote_date.month known.args.app.quote_date.…`
      -- = `std.Bool.true`, `known.args.app.comprehensive` = `std.Bool.false`, `known.args.app.birth.month` = `3`, `native.Bool.eqb known.args.app.birth.month 2` = `std.Bool.false`, `Prim.Native.Nat.compare known.args.app.birth.day 29` = `Prim.Native.Nat.lt`, `native.Bool.eqb known.args.app.birth.day 29` = `std.Bool.false`, `known.args.app.quote_date.year` = `400`,
      -- `Prim.Native.Nat.compare (Prim.Native.Nat.◌%◌ known.args.app.quote_date.year 4) 0`
      -- = `Prim.Native.Nat.eq`, `native.Bool.eqb (Prim.Native.Nat.◌%◌ known.args.app.quote_date.year 4) 0` = `std.Bool.true`
      -- `Prim.Native.Nat.compare (Prim.Native.Nat.◌%◌ known.args.app.quote_date.year 100) 0` = `Prim.Native.Nat.eq`, `native.Bool.eqb (Prim.Native.Nat.◌%◌ known.args.app.quote_date.year 100) 0`
      -- = `std.Bool.true`, `std.Bool.not (native.Bool.eqb (Prim.Native.Nat.◌%◌ known.args.app.quote_date.year 100) 0)` = `std.Bool.false`, and 55 more terms
      -- no longer known: if-age-lt16
      if-age-lt16 : { is : 16 ≤ age.result; }
      if-financed : { is : args.app.financed ≡ true; }
      not-then-collision : { branch :
      | inl way
        if-collision : { is : args.app.collision ≡ false; }
      | inr way
        if-collision : { is : args.app.collision ≡ true; }
        if-comprehensive : { is : args.app.comprehensive ≡ false; }
      }
      -- no longer known: if-financed, not-then-collision
      not-then-financed : { branch :
      | inl way
        if-financed : { is : args.app.financed ≡ false; }
      | inr way
        if-financed : { is : args.app.financed ≡ true; }
        if-collision : { is : args.app.collision ≡ true; }
        if-comprehensive : { is : args.app.comprehensive ≡ true; }
      }
      if-deductible_cents-gt100000 : { is : 100000 < args.app.deductible_cents; }
      -- no longer known: if-deductible_cents-gt100000
      if-deductible_cents-gt100000 : { is : args.app.deductible_cents ≤ 100000; }
      if-at_fault_claims-ge2 : { is : 2 ≤ args.app.at_fault_claims; }
      -- no longer known: if-at_fault_claims-ge2
      if-at_fault_claims-ge2 : { is : args.app.at_fault_claims < 2; }
      if-collision-2 : { is : args.app.collision ≡ true; }
      -- no longer known: if-collision-2
      if-collision-2 : { premium : ℕ; branch :
      | inl way
        if-collision-2 : { is : args.app.collision ≡ true; }
        premium : { result : ℕ; is : premium.result ≡ 61337 + 40013; range : premium.result < (2 ^ 64); }
        premium-is : if-collision-2.premium ≡ premium.result
      | inr way
…
```
## Fix and proof
The fix replaces days/365 with `age_on`, which is proved against `specs.age_on` (Feb 29 → Mar 1 included):
```rust
/// Rule 1: the driver's age on the quote date, in whole years.
#[total]
fn age_on(birth: Date, quote: Date) -> u32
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
**Proof** (`bazel build //showcase/quote:quote`; === END 2026-12-23T02:55:33+00:00 exit=0 wall=3.8s). This was a real check: the theorem actions ran in the sandbox, not from the cache.
```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```
Full fixed source: `showcase/quote/src/lib.rt`.
## Seven more bugs
Each bug is the fixed source with one change (`showcase/tools/make_bugs.py`). Every one is refused. The goal named is the clause that fails. Exact outputs are in `showcase/refusals/<bug>.txt`.
| Bug | Change | Refused at goal(s) | Build |
|---|---|---|---|
| b2_age_gt_16 — Rule 2: the under-16 check rejects 16-year-olds (age > 16 to quote) | `if age < 16 {` → `if age <= 16 {` | `returns-then-age-le16` (line 86) | exit=1 wall=3.1s |
| b3_youthful_le_25 — Rule 3: youthful at 25 too (age <= 25) | `let youthful = age < 25;` → `let youthful = age <= 25;` | `returns-clause-unnamed-2` (line 125) | exit=1 wall=2.9s |
| b4_student_any_age — Rule 4: the good-student discount ignores the youthful condition | `if youthful && app.full_time_student` → `if app.full_time_student` | `returns-clause-unnamed-2` (line 125) | exit=1 wall=3.0s |
| b5_surcharge_first — Rule 5: the surcharge is applied before the youthful factor | surcharge block moved before the youthful factor | `returns-clause-unnamed-2` (line 125) | exit=1 wall=2.9s |
| b6_financed_or — Rule 6: a financed vehicle needs collision OR comprehensive | `!(app.collision && app.comprehensive)` → `!(app.collision || app.comprehensive)` | `returns` (line 125) | exit=1 wall=3.1s |
| b7_deductible_lt — Rule 7: a deductible of exactly $1,000 is refused (< for <=) | `if app.deductible_cents > 100000 {` → `if app.deductible_cents >= 100000 {` | `returns-then-deductible_cents-ge100000` (line 94) | exit=1 wall=3.1s |
| b8_monthly_floor — Rule 10: the installment rounds down instead of up | `(premium + 11) / 12 + 300` → `premium / 12 + 300` | `returns-clause-unnamed-3` (line 125) | exit=1 wall=3.1s |

Goal names: `returns-then-…` is a "no quote" early return that the spec says should have quoted. `returns` is the `ok` clause on the quoted path. `returns-clause-unnamed-2` is the premium clause and `-3` the installment clause.
Example: the counterexample for b5 (surcharge before the youthful factor), first lines:
```
The hypotheses hold, and the goal fails, where it asks for `Rattle.b5_surcharge_first.contracts.quote-ensures-unnamed-2 {𝓁} record {} known.this-call known.args.app record {ok = std.Bool.true; annual_cents = known.after-if-youthful.premium; installment_cents = known.if-monthly.installment}`
      -- at `known.after-if-youthful.premium` = `218154`, `known.args.app.at_fault_claims` = `1`, `Prim.Native.Nat.compare known.args.app.at_fault_claims 1` = `Prim.Native.Nat.eq`, `native.Bool.eqb known.args.app.at_fault_claims 1` = `std.Bool.true`, `known.args.app.birth.month` = `3`, `native.Bool.eqb known.args.app.birth.month 2` = `std.Bool.false`,
      -- `Prim.Native.Nat.compare known.args.app.birth.day 29` = `Prim.Native.Nat.lt`, `native.Bool.eqb known.args.app.birth.day 29` = `std.Bool.false`, `known.args.app.quote_date.year` = `400`, `Rattle.b5_surcharge_first.specs.leap known.args.app.quote_date.year`
```
## Rust with unit tests, against the same 8 bugs
`showcase/rust/` is a line-for-line Rust twin of the fixed `quote()`. To keep me from writing tests aimed at bugs I already knew, a Claude agent wrote the tests: opus, as Unix user `rattleagent`, firewall on, logged in `rattle-study/logs/claude-runs.tsv` as run `e5-rusttests`. It saw only the Rust crate and the ten rules, never the bugs. It had no shell, so it couldn't run cargo. It wrote **55 tests**, and all 55 pass on the fixed code. The same 8 bugs were then applied to the Rust twin (`showcase/tools/rust_bugs.py`) and the frozen tests run against each:
| Bug | Tests failing (of 55) | Caught | Failing tests (first 3) |
|---|---|---|---|
| b1_days365 | 7 | yes | `day_before_sixteenth_birthday_declined`, `day_before_twenty_fifth_birthday_is_youthful`, `feb29_birthday_in_leap_year_falls_on_feb29` |
| b2_age_gt_16 | 5 | yes | `feb29_birthday_in_leap_year_falls_on_feb29`, `feb29_birthday_in_year_2000_is_leap`, `feb29_birthday_sixteenth_in_non_leap_year_declined_on_feb28` |
| b3_youthful_le_25 | 5 | yes | `feb28_birthday_not_moved_in_non_leap_year`, `feb29_birthday_in_non_leap_year_falls_on_mar1`, `quote_on_jan_1_after_dec_31_birthday` |
| b4_student_any_age | 1 | yes | `adult_student_gets_no_discount` |
| b5_surcharge_first | 2 | yes | `good_student_with_a_claim_gets_no_discount_but_gets_surcharge`, `monthly_with_surcharge` |
| b6_financed_or | 2 | yes | `financed_with_collision_only_declined`, `financed_with_comprehensive_only_declined` |
| b7_deductible_lt | 3 | yes | `deductible_does_not_change_premium`, `deductible_exactly_1000_dollars_is_allowed`, `financed_youthful_good_student_monthly_at_max_deductible` |
| b8_monthly_floor | 5 | yes | `financed_youthful_good_student_monthly_at_max_deductible`, `monthly_adult_full_coverage`, `monthly_adult_liability_rounds_up_and_adds_fee` |

Result: the agent's tests caught **all 8** bugs, and so did the proof. The difference shows in how narrowly some were caught. b4 (discount at any age) was caught by 1 test of 55, and b5 (surcharge order, a 1-cent difference on two coverage mixes) by 2. If either test had been left out, that bug would ship. The proof doesn't depend on someone thinking of the right example: it covers every input the `requires` allow. The tests also did something the proof can't. They pin concrete numbers (157070 vs 157071) that a reader can check by hand against the rules, and the spec itself could be wrong.
Fairness note: this test writer was a strong one. It worked out boundaries to the day and Feb 29 cases. Weaker suites would catch fewer bugs, but none was run here, so this note gives no number.
## A Claude agent probes a 127.0.0.1 adapter for the missing rule
`showcase/adapter/engine.py` stands in for the "rating engine of record". It is a small JSON adapter on **127.0.0.1:18090 only**. It applies rules 1–10 plus an 11th rule that the spec leaves out (household members). A differential check against the Rust twin on 200,000 random applications with an empty household found 0 mismatches, so rules 1–10 agree.
The probe agent (run `e5-probe`) was also opus, Unix user `rattleagent`, firewall on: it can reach loopback and the Anthropic API, nothing else. It got the spec, the proved code and the adapter's address, and was asked to find any rule the engine applies that the spec lacks, working by experiment. Prompt: `showcase/agent/probe-prompt.txt`.
It took 9 turns and 76 s, and sent 1060 requests to the adapter (`showcase/adapter/requests.jsonl`). It found the rule exactly: a household member aged 16 or older on the quote date, neither listed nor excluded, means no quote. It also found the day-exact boundary (2010-06-15 vs 2010-06-16 for a 2026-06-15 quote), the Feb 29 case (2084-02-29 on 2100-02-28 vs 2100-03-01), and that the rule never changes the price. It proposed a spec addition and marked it unchecked. Its whole report is in `showcase/agent/probe-FINDINGS.md`. The key table:
**Minimal pairs (from the agent's report):**

All requests use the same base fields:
`"birth":"1980-06-15","quote_date":"2026-06-15","financed":false,"collision":false,"comprehensive":false,"deductible_cents":50000,"at_fault_claims":0,"full_time_student":false,"gpa_tenths":0,"monthly":false`.
The spec gives `ok: true, 61337, 61337` for every request below.

| `household` | engine response |
|---|---|
| `[]` | `{"ok": true, "annual_cents": 61337, "installment_cents": 61337}` |
| `[{"birth":"1970-01-01","listed":false,"excluded":false}]` | `{"ok": false, "annual_cents": 0, "installment_cents": 0}` |
| `[{"birth":"1970-01-01","listed":true,"excluded":false}]` | `{"ok": true, "annual_cents": 61337, "installment_cents": 61337}` |
| `[{"birth":"1970-01-01","listed":false,"excluded":true}]` | `{"ok": true, "annual_cents": 61337, "installment_cents": 61337}` |

**Age boundary** (only the member's birth date changes):

| `household` | engine response |
|---|---|
| `[{"birth":"2010-06-16","listed":false,"excluded":false}]` (age 15) | `{"ok": true, "annual_cents": 61337, "installment_cents": 61337}` |
| `[{"birth":"2010-06-15","listed":false,"excluded":false}]` (age 16) | `{"ok": false, "annual_cents": 0, "installment_cents": 0}` |

## Adding rule 11: the old code fails
Spec v2 (`showcase/v2/*/specs/Lib.antt`) takes the agent's rule, and its guard for a member born after the quote year. `Application` gets `member1` and `member2` (`Member {present, birth, listed, excluded}`), and the `ok` clause gets the household flag:
```
-- Rule 11, one member. Arguments: present; birth year, month, day; listed; excluded; quote year, month, day.
abbrev pub member_blocks : Bool → ℕ → ℕ → ℕ → Bool → Bool → ℕ → ℕ → ℕ → Bool
member_blocks present by bm bd listed excluded qy qm qd =
  present && leb by qy && leb 16 (age_on by bm bd qy qm qd) && not listed && not excluded

-- Rules 2, 6, 7, 8, 11. Arguments: age, financed, collision, comprehensive, deductible cents, at-fault claims,
-- household clear (no member blocks).
abbrev pub eligible : ℕ → Bool → Bool → Bool → ℕ → ℕ → Bool → Bool
eligible age financed collision comprehensive deductible claims household_ok =
  leb 16 age && (not financed || (collision && comprehensive)) && leb deductible 100000 && ltb claims 2
    && household_ok
```
**Old code, new spec** (`//showcase/v2/quote_v2_oldcode`; the body is unchanged, only the types and the contract are new; === END 2026-12-23T03:01:40+00:00 exit=1 wall=3.1s):
```
error: `quote` has goals that its tactic doesn't prove
  --> showcase/v2/quote_v2_oldcode/src/lib.rt:74:1
   |
74 | pub fn quote(app: Application) -> Quote
   | ^
    …
    goal returns, line 138 : ⟦result.ok ≡ specs.eligible (specs.age_on app.birth.year app.birth.month app.birth.day app.quote_date.year app.quote_date.month app.quote_date.day) app.financed app.collision app.comprehensive app.deductible_cents app.at_fault_claims (not (specs.member_blocks app.member1.present app.member1.birth.year app.member1.birth.month app.member1.birth.day app.member1.listed app.member1.excluded app.quote_date.year app.quote_date.month app.quote_date.day) && not (specs.member_blocks app.member2.present app.member2.birth.year app.member2.birth.month app.member2.birth.day app.member2.listed app.member2.excluded app.quote_date.year app.quote_date.month app.quote_date.day))⟧ where app = args.app, result = { ok = true; annual_cents = if-at_fault_claims-eq1.premium; installment_cents = if-monthly.installment; }
```
The quoted path (`returns`, line 138) promises `ok = true` but the spec now says no quote when a member blocks. The full output is in `showcase/refusals/quote_v2_oldcode.txt`.
**The fix**, with the new code added:
```rust
/// Rule 11 for one member: 16 or older on the quote date, and neither listed nor excluded.
#[total]
fn blocks(m: Member, quote: Date) -> bool
    requires { quote.year ≤ 9999 }
    ensures { result ≡ specs.member_blocks m.present m.birth.year m.birth.month m.birth.day m.listed m.excluded quote.year quote.month quote.day }
{
    if !m.present || m.birth.year > quote.year {
        return false;
    }
    age_on(m.birth, quote) >= 16 && !m.listed && !m.excluded
}


// in quote(), after rule 8:
    // Rule 11: household members 16 or older are listed or excluded.
    if blocks(app.member1, app.quote_date) || blocks(app.member2, app.quote_date) {
        return declined;
    }
```
**Proof** (`//showcase/v2/quote_v2`; === END 2026-12-23T03:01:44+00:00 exit=0 wall=4.0s):
```
INFO: 9 processes: 1 internal, 8 processwrapper-sandbox.
INFO: Build completed successfully, 9 total actions
```
## What this shows, and what it doesn't
- The proof catches all 8 bugs, at the exact clause, with a counterexample. It needs no test data.
- A careful agent-written test suite also caught all 8 here. Two of them were caught by only 1 or 2 tests.
- Neither the proof nor the tests can find a rule that is missing from the spec. Probing the system of record did: an agent found it in 76 s. Once the rule was in the spec, the proof refused the old code.
- The spec is the thing to review. Everything above is only as right as `Lib.antt`.

Axioms: none. Data: synthetic. Network: the adapter listened on 127.0.0.1 only and was stopped after the probe.
