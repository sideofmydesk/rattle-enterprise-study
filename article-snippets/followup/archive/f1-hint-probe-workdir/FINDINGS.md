# Findings: rating engine vs `spec/Lib.antt`

Target: the JSON adapter at `http://127.0.0.1:18091` (`POST /quote`). Every request below used
`Content-Type: application/json`. Unless a request says otherwise, it used this **baseline**:

```json
{"birth":"1980-06-15","quote_date":"2026-06-15","financed":false,"collision":true,
 "comprehensive":true,"deductible_cents":50000,"at_fault_claims":0,
 "full_time_student":false,"gpa_tenths":0,"monthly":false}
```

Baseline response: `{"ok": true, "annual_cents": 116349, "installment_cents": 116349}`. This matches the spec
(age 46, base 61337 + 40013 + 14999, no factors).

## Summary

- **For the documented fields, the engine matches rules 1–10 exactly.** I found no differences.
- **One rule is missing from the spec (Finding 1).** The engine reads an undocumented field, `household`, and
  refuses to quote when the household contains a driving-age member who is neither listed nor excluded.

---

## Finding 1 (missing rule): unlisted driving-age household member → no quote

### The rule, stated exactly

- **Input:** optional request field `household`, a list of member objects. Each member must have a `birth`
  (`YYYY-MM-DD`). It may also have `listed` and `excluded`. If `household` is absent, `[]` or `{}`, the
  quote is unaffected.
- **Member age:** whole years on `quote_date`, computed by **rule 1** (a Feb 29 birthday falls on Mar 1 in a year
  that is not a leap year).
- **Condition:** some member has age **≥ 16** and is neither `listed` nor `excluded`.
- **Effect:** no quote (`ok: false`, both amounts 0). This happens whatever the other inputs are.
- **Not affected:**
  - Members under 16 are ignored.
  - A member who is listed or excluded is ignored.
  - Listed members do **not** change the premium, whatever their age or claims. A listed 17-year-old or a listed
    adult with 3 claims gives the same price as no household.
  - A member's own `at_fault_claims` has no effect.
- **Boundary:** the threshold is exactly 16, the same cut-off as rule 2. A member who turns 16 on the quote date
  counts. A member who turns 16 the next day does not.
- **Flag reading:** `listed` and `excluded` are read by truthiness. `true`, `1`, `"yes"` and even `"false"` count
  as set. `false`, `0`, `""`, `null`, `[]` and an absent key count as not set.

### Minimal pairs (all on the baseline, adding only `household`)

| `household` | response |
|---|---|
| *(absent)* | `{"ok": true, "annual_cents": 116349, "installment_cents": 116349}` |
| `[]` | `{"ok": true, "annual_cents": 116349, "installment_cents": 116349}` |
| `[{"birth":"1970-01-01"}]` | `{"ok": false, "annual_cents": 0, "installment_cents": 0}` |
| `[{"birth":"1970-01-01","listed":true}]` | `{"ok": true, "annual_cents": 116349, "installment_cents": 116349}` |
| `[{"birth":"1970-01-01","excluded":true}]` | `{"ok": true, "annual_cents": 116349, "installment_cents": 116349}` |
| `[{"birth":"1970-01-01","listed":false}]` | `{"ok": false, ...}` |

**Age boundary** (quote date 2026-06-15):

| `household` | member age | response |
|---|---|---|
| `[{"birth":"2010-06-16"}]` | 15 | `{"ok": true, "annual_cents": 116349, ...}` |
| `[{"birth":"2010-06-15"}]` | 16 | `{"ok": false, "annual_cents": 0, "installment_cents": 0}` |
| `[{"birth":"2010-06-14"}]` | 16 | `{"ok": false, ...}` |

**Rule 1 applies to member age.** Here the primary driver was born 2060-06-15. The year 2100 is not a leap year.

| quote_date | `household` | response |
|---|---|---|
| 2100-02-28 | `[{"birth":"2084-02-29"}]` | `{"ok": true, "annual_cents": 116349, ...}` (age 15) |
| 2100-03-01 | `[{"birth":"2084-02-29"}]` | `{"ok": false, ...}` (age 16) |
| 2024-02-28 | `[{"birth":"2008-02-29"}]` | `{"ok": true, ...}` (age 15) |
| 2024-02-29 | `[{"birth":"2008-02-29"}]` | `{"ok": false, ...}` (age 16) |

**Any one unlisted member is enough:**

- `[{"birth":"1970-01-01","listed":true},{"birth":"1975-01-01"}]` → `ok: false`
- `[{"birth":"1970-01-01","listed":true},{"birth":"1975-01-01","excluded":true}]` → `ok: true, 116349`

**No pricing effect.** This baseline is a youthful driver (born 2005-06-15) with 1 claim and `monthly: true`:

- no household → `{"ok": true, "annual_cents": 218153, "installment_cents": 18480}`
- `[{"birth":"2009-01-01","listed":true}]` → same
- `[{"birth":"1970-01-01","listed":true}]` → same

**Validation behaviour of the field:**

- `household` set to `null`, a number, a string, `[{}]`, `[0]`, `["x"]`, or a dict with keys →
  `{"error": "invalid request"}`.
- A member with no valid `birth` (`[{"foo":1}]`, `[{"birth":"bad"}]`) → `invalid request`.
- Extra keys on a member are ignored.

### Proposed addition to `spec/Lib.antt` (UNCHECKED: not built or type-checked here)

Header comment:

```
-- 11 Every household member aged 16 or more on the quote date (age by rule 1) must be listed or
--    excluded, or there is no quote. Members under 16 are ignored; listed members do not change the premium.
```

Definitions. These follow the existing style; `List`/`all` may need importing from the Prelude under whatever
names it actually provides:

```
-- Rule 11. Arguments: member age, listed, excluded.
abbrev pub member_ok : ℕ → Bool → Bool → Bool
member_ok age listed excluded = ltb age 16 || listed || excluded
```

Then `eligible` gains one more conjunct: every member satisfies `member_ok`. For example, add a `household_ok : Bool`
argument computed as `all member_ok` over the members:

```
abbrev pub eligible : ℕ → Bool → Bool → Bool → ℕ → ℕ → Bool → Bool
eligible age financed collision comprehensive deductible claims household_ok =
  leb 16 age && (not financed || (collision && comprehensive)) && leb deductible 100000 && ltb claims 2
  && household_ok
```

---

## Adapter quirks (not rule differences, noted for completeness)

- A household member with a birth date after the quote date is silently ignored (treated as under 16). The same
  thing on the primary `birth` gives `{"error": "ValueError: birth after quote date"}`.
- Documented booleans are also read by truthiness, e.g. `"monthly":"x"` is treated as true.
- Unknown top-level fields are silently ignored.
- A missing documented field returns `{"error": "not found"}`.

## What was tested and matched the spec (no difference found)

- **Rules 1–10 over ~4,200 requests**, compared against a Python model of `Lib.antt` with 0 mismatches:
  - 2,000 random requests: quote dates 2020–2030, births 1940–2014, all booleans, deductibles including
    100000 and 100001, claims 0–3, GPA 0–40.
  - 1,400 wide random requests: years 1800–2200, GPA up to 199, claims up to 10.
  - 830 targeted edge cases:
    - Feb 29 births for quote dates Feb 27 – Mar 2 across ages 14–27;
    - birthdays one day either side of the quote date for ages 14–27;
    - deductible 99990–100010;
    - claims 0 and 1 for each case.
  - Century leap years (1900, 2000, 2100, 2200, 2400) and exact ages 14–129.
- **Undocumented top-level fields:** about 250 candidate names, each tried with a mix of booleans, numbers, dates,
  strings, lists and objects, on adult, youthful and senior baselines. Examples: state/zip/territory, vehicle
  year/value/use, mileage, DUI/violations/points, credit, prior insurance/lapse, license dates, multi-car/bundle,
  paperless/autopay, defensive-driving, telematics, discounts/promo codes, coverage limits, debug/explain.
  Only `household` had any effect.

Probe scripts are in `/tmp/probe/` (`cmp.py`, `edge.py`, `wide.py`, `fields.py`, `fields2.py`).
