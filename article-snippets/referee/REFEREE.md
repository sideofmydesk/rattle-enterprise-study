# Part 6: CI referee: a C#/Java rule vs Rattle on 100,000 inputs

The rule is the showcase `quote()` (part 2, ten invented rules). It exists three times:

- **Rattle, the referee** (`referee/rattle/quote_ref`). This is the proved `quote()` from part 2, unchanged, plus a parser for lines of 14 numbers. The parser uses build 1's proved `parse_id` and `field_end`. A line that doesn't parse, or that breaks `quote()`'s `requires`, prints `invalid`.
- **C#** (`referee/cs/Program.cs`, .NET 8) and **Java** (`referee/java/Rule.java`, Java 21). These are hand-written ports, as a service team would carry the rule.

`referee/referee.py` is the CI step. It builds each port as written plus the 8 bugs from part 2 (`referee/bugs.py`, one-line changes), runs each on the same 100,000 inputs, and compares line by line with the referee. It exits 1 if the port as written disagrees anywhere. Synthetic data, no axioms.

**Referee build** (`bazel build //referee/rattle/quote_ref:quote_ref`, proved on the first try, real check):

```
INFO: 10 processes: 5 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 10 total actions
=== END 2026-12-23T03:21:18+00:00 exit=0 wall=5.2s
```

**Inputs** (`referee/gen_inputs.py`, seed 6). There are 100,000 lines. Even lines are uniform; odd lines sit near a rule's boundary: the 16th or 25th birthday today or tomorrow, Feb 29 births with Feb 28 / Mar 1 quote dates, deductible 99999/100000/100001, GPA 29–31, 0–2 claims. The referee quotes 16,983 of them. As a cross-check, the part 2 Python engine (which matched the Rust twin on 200,000 inputs) agrees with the referee on all 100,000.

## Result

**PASS: the C# and Java ports as written agree with Rattle on all 100,000 inputs.** Each bug fails the step:

| bug | change | C# disagreements | Java disagreements | in uniform half | in boundary half | caught by the first 1,000 uniform inputs | first disagreement (C#) |
|---|---|---|---|---|---|---|---|
| fixed | the rule as written | 0 | 0 | 0 | 0 | **no** | — |
| b1_days365 | Rule 1: age is days / 365 | 1,377 | 1,377 | 4 | 1,373 | **no** | `2041 4 11 2057 4 10 0 0 1 100000 0 0 30 0` → referee `0 0 0`, got `1 114504 114504` |
| b2_age_gt_16 | Rule 2: rejects 16-year-olds | 2,635 | 2,635 | 147 | 2,488 | yes | `2039 7 31 2056 7 16 0 0 0 99999 1 0 17 1` → referee `1 115006 9884`, got `0 0 0` |
| b3_youthful_le_25 | Rule 3: youthful at 25 too | 2,633 | 2,633 | 126 | 2,507 | yes | `2084 2 29 2109 3 1 1 1 1 0 0 0 31 0` → referee `1 116349 116349`, got `1 174523 174523` |
| b4_student_any_age | Rule 4: discount ignores youthful | 822 | 822 | 287 | 535 | yes | `2001 10 20 2027 10 19 1 1 1 0 0 1 31 1` → referee `1 116349 9996`, got `1 104714 9027` |
| b5_surcharge_first | Rule 5: surcharge before the youthful factor | 2,615 | 2,615 | 333 | 2,282 | yes | `2023 8 2 2048 1 7 0 1 0 53842 1 1 31 0` → referee `1 190031 190031`, got `1 190030 190030` |
| b6_financed_or | Rule 6: collision OR comprehensive | 6,974 | 6,974 | 2,238 | 4,736 | yes | `2011 8 28 2036 8 28 1 0 1 99999 1 0 29 0` → referee `0 0 0`, got `1 95420 95420` |
| b7_deductible_lt | Rule 7: $1,000 exactly is refused | 3,059 | 3,059 | 0 | 3,059 | **no** | `2039 12 6 2065 2 1 0 0 1 100000 0 1 31 1` → referee `1 76336 6662`, got `0 0 0` |
| b8_monthly_floor | Rule 10: installment rounds down | 8,192 | 8,192 | 2,810 | 5,382 | yes | `2040 2 29 2066 2 28 1 1 1 0 1 0 31 1` → referee `1 145436 12420`, got `1 145436 12419` |

Run time for 100,000 lines: C# 0.153 s, Java 0.284 s (inside the container, startup included), and the Rattle referee 0.027 s.

## What it shows

- **A referee is only as good as its inputs.** The uniform half found days/365 only 4 times in 50,000, and never found "$1,000 exactly is refused". Neither shows up in the first 1,000 uniform inputs. The boundary half found both thousands of times. Picking the boundaries is the work: here they were read off the spec.
- **The proof doesn't have this problem.** Part 2's proof refused all 8 bugs without any inputs. The referee carries that guarantee to code the proof can't see (C#, Java): for these inputs, the ports compute exactly what the proved rule computes.
- **Cheap to run.** 100,000 cases take well under a second per language, so the step can run on every commit. Seed and size are parameters (`gen_inputs.py N SEED`).
- C# and Java gave identical counts for every bug, as expected, since they are line-for-line ports.

## As a CI job (example, not wired to any CI here)

```yaml
referee:
  steps:
    - run: bazel build //referee/rattle/quote_ref:quote_ref   # proof checked here
    - run: python3 referee/gen_inputs.py 100000 $SEED
    - run: bazel-bin/referee/rattle/quote_ref/quote_ref < referee/inputs.txt > referee/ref.txt
    - run: python3 referee/referee.py   # exit 1 on any disagreement of the code as written
```

Files: `referee/` (`gen_inputs.py`, `inputs.txt`, `ref.txt`, `bugs.py`, `referee.py`, `results.json`, `cs/`, `java/`, `rattle/`).
