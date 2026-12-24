# Part 4: Postgres row guard (postgres:16, Java 21, Node 22)

Synthetic throughout: invented tenants, people ("Ada Quill"…), policy numbers and rules (`rowguard/db/gen.py`, seed 2026). Postgres runs on an `--internal` Docker network: **no host port** and no internet. The apps reach it from containers on that network. No axioms.

## The guard: build 1 + field masking by role

`rowguard/rattle/guard` is build 1 (authz-enforcement) with two additions:

- **Roles and field rules.** The caller line is `C <tenant> <role>`. `F <role> <field>` allow-lists a payload field for a role.
- **Masking.** A record `R <tenant> <resource> <payload>` has `|`-separated fields. A field the caller's role isn't allowed becomes `*`s of the same length, and the separators stay. Deny-by-default carries over: a role with no `F` lines sees only stars.

Row visibility is unchanged from build 1 and proved as before: the tenant must match, deny wins, and no rule means deny. The masking is a new proved function:

```
-- Some field rule names (role, field).
abbrev pub shows : ℕ → ℕ → List (ℕ × ℕ) → Bool
shows _ _ [] = false
shows r f (x ∷ xs) = cond (eqb x.0 r && eqb x.1 f) true (shows r f xs)

-- The payload from field i on, masked for role r.
abbrev pub mask : ℕ → ℕ → List (ℕ × ℕ) → List ℕ → List ℕ
mask _ _ _ [] = []
mask r i frules (b ∷ bs) = cond (eqb b 124) (124 ∷ mask r (suc i) frules bs)
  (cond (shows r i frules) b 42 ∷ mask r i frules bs)
```

```rust
/// Does some field rule name (role, field)?
#[total]
fn shows(role: u64, field: u64, frules: &[(u64, u64)]) -> bool
    ensures { result ≡ specs.shows role field frules.now }
{
    for rule in frules {
        if rule.0 == role && rule.1 == field {
            return true;
        }
    }
    false
}

/// The payload with every field that the role may not see turned into *s; the | separators stay.
#[total]
fn mask(role: u64, frules: &[(u64, u64)], payload: &[u8]) -> Vec<u8>
    ensures { result ≡ specs.mask role 0 frules.now payload.now }
{
    let mut out = Vec::new();
    let mut i: u64 = 0;
    for &b in payload {
        if b == b'|' {
            out.push(b'|');
            i += 1;
        } else if shows(role, i, frules) {
            out.push(b);
        } else {
            out.push(b'*');
        }
    }
    out
}
```

Loop invariant (`proofs/Invariants.antt`):

```
abbrev pub mask {𝓁} : mask-given {𝓁, _}
mask = record {
  loop-b = λ now.
    (now.out ++ s.mask now.role now.i now.frules.now now.b-iterator ≡ s.mask now.role 0 now.frules.now now.payload.now)
    × (now.i + length now.b-iterator ≤ length now.payload.now);
}
```

`bazel build //rowguard/rattle/guard:guard` proved, with the theorem and verdict run in the sandbox:

```
INFO: 7 processes: 2 internal, 5 processwrapper-sandbox.
INFO: Build completed successfully, 7 total actions
=== END 2026-12-23T03:13:19+00:00 exit=0 wall=5.0s
```

The first attempt failed honestly. `mask` proved at once, but `main` re-parsed the record head to find the payload, and two `field_end` preconditions (`start ≤ length line`) couldn't be shown. The fix keeps the payload offset from the parse (`Line::Record(t, r, p)`) and splits with `get(..p)` / `get(p..)`, with no arithmetic. As in build 1, `main`'s parsing and printing are `#[unconfined]` glue without a contract. What is proved is `visible` and `mask`.

Example (role 1 = agent: fields 0 and 3; role 2 = underwriter: all; role 9: none):

```
C 7 1 … F 1 0 / F 1 3 …  →  R 7 100 P-0001|************|****|123400
C 7 2 …                  →  R 7 100 P-0001|Ada Lovelace|4321|123400
C 7 9 …                  →  R 7 100 ******|************|****|******
```

Other tenants' rows, denied rows and rows with no rule are not printed. The old `C <tenant>` line (no role) is refused with exit 1 (fail closed).

## The apps

`rowguard/java/Guard.java` (Java 21, JDBC 42.7.4) and `rowguard/node/guard.js` (Node 22, `pg` 8.13.1) do the same thing. A request is a caller (tenant 1–20, role) asking for a window of L policies by resource. **The window query is deliberately not filtered by tenant.** The app sends the caller line, the caller's ACL rows, the role's field rules and the fetched rows to the guard binary, and returns only what comes back. A non-zero exit fails closed.

**Correctness: guard vs SQL.** In `verify` mode, each request is also answered by one SQL query that applies the same rules: tenant match, allow without deny, and `regexp_replace(.., '.', '*', 'g')` for fields the role lacks. Role 4, which has no field rules, is included.

| app | requests | window | rows fetched | rows shown | mismatches |
|---|---|---|---|---|---|
| java | 300 | 100 | 30,000 | 744 | **0** |
| node | 300 | 100 | 30,000 | 758 | **0** |
| java | 200 | 1000 | 199,169 | 5,231 | **0** |
| node | 200 | 1000 | 198,382 | 5,032 | **0** |

## Latency

`rowguard/bench.sh` → `rowguard/results.jsonl`. Each run had 50 warm-ups, then n requests in sequence with one connection. Times are end-to-end per request in ms: ACL query, field-rule query, window query, building the input, and, when guarded, spawning the guard and reading its output. The "guard" column is the guard step alone. Containers had `--memory 512m`; this host's CPU was not capped.

| app | window L | n | baseline p50 | p99 | guarded p50 | p99 | added p50 | guard step p50 / p99 |
|---|---|---|---|---|---|---|---|---|
| java | 1 | 1000 | 0.345 | 0.706 | 1.388 | 1.844 | +1.043 | 0.966 / 1.285 |
| node | 1 | 1000 | 0.587 | 1.122 | 2.176 | 3.069 | +1.589 | 1.501 / 1.711 |
| java | 100 | 1000 | 0.646 | 0.962 | 1.585 | 2.173 | +0.939 | 0.988 / 1.310 |
| node | 100 | 1000 | 0.801 | 1.265 | 2.470 | 3.330 | +1.669 | 1.542 / 1.832 |
| java | 1000 | 300 | 1.817 | 3.824 | 3.184 | 5.144 | +1.367 | 1.239 / 1.603 |
| node | 1000 | 300 | 2.247 | 3.961 | 4.289 | 5.912 | +2.042 | 2.049 / 2.484 |

How to read this:
- The guard adds about **1.0 ms (Java) to 1.5 ms (Node)** per request at 1–100 rows, and about 1.2–2.0 ms at 1,000 rows. Most of it is spawning a process. Node's `spawnSync` costs more than Java's `ProcessBuilder`. The rule work itself (ACL scan and masking) is a small part.
- An in-process route (FFI to a shared object, as in part 3's experimental P/Invoke) would remove the spawn, at the cost of the verdict. Part 3 measured about 5 µs for a check called in-process.
- Postgres row-level security could do the row part inside the database. The guard's case is different: it is proved, it sits after any query (here an unfiltered one), and the same binary serves both stacks.

## Files

`rowguard/rattle/guard/` (spec, code, proofs), `rowguard/bin/guard` (static binary), `rowguard/db/` (generator, schema), `rowguard/java/`, `rowguard/node/`, `rowguard/bench.sh`, `rowguard/results.jsonl`, `logs/rowguard/guard.log`.
