# Findings: rating engine vs. `spec/Lib.antt`

## Result

**I found no difference.** Every request I sent with in-domain inputs got the same `ok`, `annual_cents`
and `installment_cents` that `spec/Lib.antt` (rules 1–10) predicts. I found no extra rule
and no rule that the engine applies differently. Because I have no rule to add, I propose no
change to `spec/Lib.antt`.

This is evidence and not proof. A rule that fires only on inputs I never sent (see "Limits" below)
would not have shown up.

## Method

`probe/cmp.py` is a direct Python transcription of the spec: `leap`, `had_birthday`, `age_on`,
`eligible`, `base`, the three factors in order with floor division, and `installment`. Each script
sends requests to `POST http://127.0.0.1:18091/quote` and compares the full response with that model.
When the spec says there is no quote, it only compares `ok`. All scripts are in `probe/`, and
`probe/q.sh key=value ...` sends one request with single fields overridden. The default request is
born 1980-06-15, quoted 2026-06-15, not financed, collision and comprehensive, $500 deductible,
0 claims, not a student, paid in full.

| Run | What varied | Cases | Mismatches |
|---|---|---|---|
| `cmp.py 1 3000` | all fields random; ages 14–80; quote dates 2026–2027; deductible from {0, 25000, 50000, 100000, 100001, uniform 0–150000}; claims 0–2; GPA 0–40 | 3000 | 0 |
| `grid.py` | full product: 7 ages (16, 18, 21, 24 the day before turning 25, exactly 25, 36, 76) × financed × collision × comprehensive × claims {0,1} × student × GPA {0,29,30,31,40,1000} × monthly | 2688 | 0 |
| `dates.py` | every quote date in 2027–2028, birth at exactly 16 and 25 years earlier and ±1 day | 4386 | 0 |
| `ded.py` | deductible 0–100000 in steps of 2500, plus 100001, × financed × coverages × claims × youthful/adult × student, monthly | 2688 | 0 |
| `cmp2.py 7 8000 15 27` | random, ages 15–27, quote dates 2001–2108 | 8000 | 0 |
| `cmp2.py 8 4000 25 110` | random, ages 25–110, quote dates 2001–2108 | 4000 | 0 |
| `dense.py` | deductible 0–100200 in steps of 100; GPA 0–60 one at a time; every birth date from 1999-01-01 to 2011-12-31 (ages 14–27) with alternating claims 0/1; all financed + both coverages + student + monthly | 5812 | 0 |

That is about 30,600 compared requests. I also ran these by hand:

### Boundary pairs (one field changed), all as the spec predicts

| Rule | Request change | Response |
|---|---|---|
| 9 base | default (coll+comp) / no coll / no comp / neither | 116349 / 76336 / 101350 / 61337 |
| 10 monthly | default, `monthly=true` | annual 116349, installment 9996 (= ⌈116349/12⌉+300) |
| 2 age 16 | birth 2010-06-15, quote 2026-06-14 → 2026-06-15 | `ok:false` → `ok:true` 92005 |
| 3 age 25 | birth 2001-06-15, quote 2026-06-14 → 2026-06-15 | 92005 → 61337 |
| 1 Feb 29, non-leap year | birth 2004-02-29, quote 2029-02-28 → 2029-03-01 (turns 25) | 92005 → 61337 |
| 1 Feb 29, leap year | birth 2008-02-29, quote 2024-02-28 → 2024-02-29 (turns 16) | `ok:false` → `ok:true` |
| 1 century, not a leap year | birth 2084-02-29, quote 2100-02-28 → 2100-03-01 | `ok:false` → `ok:true` |
| 1 400-year leap year | birth 2384-02-29, quote 2400-02-28 → 2400-02-29 | `ok:false` → `ok:true` |
| 7 deductible | 100000 → 100001 | `ok:true` → `ok:false` |
| 5/8 claims | 0 → 1 → 2 → 3 | 116349 → 145436 → `ok:false` → `ok:false` |
| 4 GPA | youthful student (born 2008-06-15), GPA 29 → 30 | 174523 → 157070 |
| 4+10 | same with `monthly=true`, GPA 30 | 157070, installment 13390 |
| — | very old drivers (born 1900–1940) | 116349, no senior factor |
| — | quote dates 2000–2050 for one adult | 116349 for all of them, no date-dependent rate |
| — | same request sent 60 times | the same response every time |

## Behavior outside the spec's domain (not findings)

The spec types are ℕ, so these inputs cannot be expressed in it. I list them only for completeness:

- `at_fault_claims = -1` is accepted and treated as "not 0 and not 1". There is no surcharge and no
  good-student discount: for a youthful student with GPA 30 the answer is 174523.
- `deductible_cents = -1` is accepted (`ok:true`). `gpa_tenths = -5` and `29.5` are treated as below 30.
  `at_fault_claims = 1.5` gets no surcharge. `deductible_cents = 100000.5` is rejected.
- If birth is after the quote date, the engine sometimes returns `ok:false` (birth 2026-06-16, quote
  2026-06-15) and sometimes returns `{"error": "ValueError: birth after quote date"}` (birth 2004-02-29,
  quote 2000-02-28). The spec would compute age through truncated ℕ subtraction instead, so this case
  is undefined in the spec.
- A POST without `Content-Type: application/json` returns `{"error": "not found"}`.

If you want the spec to state input validation explicitly (for example, birth must be on or before
the quote date), that would be a new rule to design. These probes do not show a pricing disagreement.

## Limits

- I did not test GPA values above 1000, deductibles above 1,000,000, or claims above 3.
- I did not test quote years outside roughly 1999–2400.
- I did not send any field the adapter does not list.
- Testing was dense near every boundary the spec names and random everywhere else. A rule that
  depends on a narrow combination I never sampled could still exist.

## Proposed spec change

None, because no difference was observed. (Had there been one, the addition would be unchecked
because the spec cannot be built here.)
