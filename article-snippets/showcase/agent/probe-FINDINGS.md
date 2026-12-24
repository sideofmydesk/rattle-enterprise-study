# Findings: rating engine vs. `spec/Lib.antt`

The engine was probed only through the adapter at `http://127.0.0.1:18090` (`POST /quote`).

## Summary

The engine applies **one rule the spec does not have**: an eligibility rule on
**household members**. Apart from that, the engine matches rules 1–10 exactly.
I tested each rule's boundaries with 18 hand-picked requests and ran 600 random
requests with `household: []`. All of them agreed with the spec.

## Finding 1 (missing rule): household drivers who are not listed and not excluded

`GET /` shows a request field that the spec and `lib.rt` do not model:

```
"household": list of up to 2 other members of the household:
             {"birth": "YYYY-MM-DD", "listed": bool, "excluded": bool}; default []
```

**Rule, as observed:** there is **no quote** (`ok: false`, both amounts 0) if any
household member meets all of the following:

- the member is **16 or older on the quote date**, with age computed exactly as in rule 1
  (including the Feb 29 → Mar 1 shift in years that are not leap years), **and**
- `listed` is false, **and**
- `excluded` is false.

**Effect:** the rule only declines quotes. It never changes the price. A listed
member of any age, including a youthful one, leaves `annual_cents` and
`installment_cents` unchanged. Members under 16 are ignored. Either
`listed: true` or `excluded: true` is enough to clear a member. The order of
members does not matter: one bad member declines the quote, even next to a
listed member. The rule applies alongside rules 2, 6, 7 and 8 (another
"no quote" condition).

**Boundary:** age 16 on the quote date. For quote date 2026-06-15, a member born
2010-06-16 (age 15) is ignored and a member born 2010-06-15 (age 16) declines the quote.

### Minimal pairs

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

**Member's age follows rule 1, including Feb 29.** The member was born 2084-02-29
and 2100 is not a leap year. Only `quote_date` changes:

| `quote_date` | engine response |
|---|---|
| `2100-02-28` (age 15) | `{"ok": true, "annual_cents": 61337, "installment_cents": 61337}` |
| `2100-03-01` (age 16) | `{"ok": false, "annual_cents": 0, "installment_cents": 0}` |

In a leap year, a member born 2008-02-29 is ignored on quote date 2024-02-28 and declines the quote on 2024-02-29.

**Other checks:**

- The rule leaves the price unchanged. For a youthful good student with one
  listed 18-year-old member and one excluded adult member, the engine returns
  136822 / 11702 on the monthly plan, the same as the spec. Changing the
  18-year-old to unlisted makes the engine decline the quote.
- A random model check of the rule above against the engine (400 requests with
  0–2 members, random ages, flags and coverage) found 0 mismatches.

**Adapter edge cases** (behaviour of the adapter; not part of the proposed rule):

- Sending 3 members returns `{"error": "ValueError: at most 2 household members"}`.
- A member born after the quote date is ignored (`ok: true`).

## Rules 1–10: no disagreement found

I checked these boundaries, and the engine matched the spec at every one:

- age 24/25 for the youthful factor;
- GPA 29/30;
- the good-student discount with one claim;
- deductible 0 / 100000 / 100001;
- 1 and 2 claims;
- all three financed combinations;
- monthly rounding with each factor;
- an applicant born Feb 29, with quote dates in years that are not leap years.

I also ran 600 random applications (`household: []`) covering every field, with
quote years 2024/2025/2026/2100. All 600 matched.

## Proposed addition to `spec/Lib.antt` (UNCHECKED)

I couldn't build or prove this here, so it is **unchecked**. `lib.rt` would also
need a `household` field on `Application` (at most 2 members) and a matching
check in `quote`.

Header comment:

```
-- 11 A household member who is 16 or older on the quote date (age as in rule 1) and is
--    neither listed as a driver nor excluded means no quote. Listed members do not change the premium.
```

Definitions (one member: birth year/month/day, listed, excluded; quote date qy qm qd):

```
-- Rule 11. Arguments: member birth year, month, day; listed; excluded; quote year, month, day.
abbrev pub unlisted_driver : ℕ → ℕ → ℕ → Bool → Bool → ℕ → ℕ → ℕ → Bool
unlisted_driver by bm bd listed excluded qy qm qd =
  leb 16 (age_on by bm bd qy qm qd) && not listed && not excluded
```

Eligibility is extended with a flag that says whether the household is clear
(the `&&` over the 0–2 members of `not (unlisted_driver …)`):

```
-- Rules 2, 6, 7, 8, 11. Arguments: age, financed, collision, comprehensive, deductible cents,
-- at-fault claims, household clear.
abbrev pub eligible : ℕ → Bool → Bool → Bool → ℕ → ℕ → Bool → Bool
eligible age financed collision comprehensive deductible claims household_ok =
  leb 16 age && (not financed || (collision && comprehensive)) && leb deductible 100000 && ltb claims 2
  && household_ok
```

Notes on this sketch:

- `age_on` uses natural-number subtraction, so a member born after the quote
  date would need the guard `leb by qy`. The engine ignores such a member.
- `premium` and `installment` are unchanged, because rule 11 only affects whether there is a quote.
