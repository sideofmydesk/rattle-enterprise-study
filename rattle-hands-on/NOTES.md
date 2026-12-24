# Hello, Rattle — hands-on notes

All times UTC. "Wall" is measured around the whole command. Outputs are exact, except that Bazel's progress lines (`[n / m] …`, `Loading`, `Analyzing`, `INFO: Elapsed …` and similar) are removed. Full logs are next to each step as `<label>.log`.

The module is `/srv/workspaces/rattle-hands-on`, modeled on `rattle/tests/outside`: `MODULE.bazel` (`bazel_dep(name = "rattle")` + `local_path_override` to `/srv/workspaces/rattle/rattle`), `.bazelversion` 9.3.1, `.bazelrc` with a local `--disk_cache` on this box. Each step is a package `stepN/`.

## Step 2 — own Bazel module, `bazel run`

A plain-Rattle binary with `src/main.rt`, `specs/`, `proofs/` and `BUILD.bazel`. `max` is verified against `specs.larger` by the default tactic (`auto`); `main` prints, so it is `#[unconfined]` (GUIDE: "A `main` that uses `println!` has to be unconfined").

`MODULE.bazel`

```python
"""Hands-on Rattle module, modeled on rattle/tests/outside."""

bazel_dep(name = "rattle")
local_path_override(
    module_name = "rattle",
    path = "/srv/workspaces/rattle/rattle",
)
```

`step2/BUILD.bazel`

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "hello",
    deps = ["@rattle//library/std"],
)
```

`step2/specs/Lib.antt`

```text
from Prim.Native.Nat use ℕ
from native.Bool use ltb
from std.Bool use cond

abbrev pub larger : ℕ → ℕ → ℕ
larger x y = cond (ltb x y) y x
```

`step2/proofs/Lib.antt`

```text
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

`step2/src/main.rt`

```rust
//! Hello, Rattle: prints a greeting and a verified maximum.

#[total]
fn max(x: u8, y: u8) -> u8
    ensures { result ≡ specs.larger x y }
{
    if x < y { y } else { x }
}

#[unconfined]
fn main() {
    println!("Hello, Rattle!");
    println!("max(3, 7) = {}", max(3, 7));
}
```

**Command** (first-run): `bazel run //step2:hello` — start 2026-12-21T01:03:05, end 01:10:10, wall 7m05s, exit 0. The first build in a new module rechecks the theorems of `core` and `std`, which is most of the time.

```text
Hello, Rattle!
max(3, 7) = 7
```

**Command** (rerun): `bazel run //step2:hello`

Start 2026-12-21T01:10:39+00:00 · end 2026-12-21T01:10:40+00:00 · wall 0.7s · exit 0

```text
Hello, Rattle!
max(3, 7) = 7
```

## Step 3 — the same program in the Rust dialect, proved safe, no contracts

A `.rs` crate root is in the Rust dialect with no attribute, and "as a root, it makes its crate unconfined" (`tests/dialect/README.md`), so `main` needs no `#[unconfined]`. There are no `specs/` or `proofs/`, and no contracts. The build still proves the crate safe: overflow and bad indices would become checks that abort, and a contract on `max` is not allowed in a `.rs` file at all.

`step3/BUILD.bazel`

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "hello",
    deps = ["@rattle//library/std"],
)
```

`step3/src/main.rs`

```rust
//! Hello, Rattle in the Rust dialect: a `.rs` root, no contracts, no specs or proofs.

fn max(x: u8, y: u8) -> u8 {
    if x < y { y } else { x }
}

fn main() {
    println!("Hello, Rattle!");
    println!("max(3, 7) = {}", max(3, 7));
}
```

**Command** (build): `bazel build //step3:hello`

Start 2026-12-21T01:10:50+00:00 · end 2026-12-21T01:10:55+00:00 · wall 4.5s · exit 0

```text

```

**Command** (run): `bazel run //step3:hello`

Start 2026-12-21T01:10:55+00:00 · end 2026-12-21T01:10:55+00:00 · wall 0.2s · exit 0

```text
Hello, Rattle!
max(3, 7) = 7
```

## Step 4 — `clamp` with `ensures`, the `auto` tactic

`proofs/Lib.antt` is only the default-tactic line from the GUIDE. `clamp` has three named `ensures` clauses: it equals the spec `specs.clamp`, it lies in `[lo, hi]`, and it leaves an in-range `v` alone. `requires { lo ≤ hi }` makes each caller prove the bounds are ordered. Here `main`'s constant arguments are discharged automatically. No handwritten proof was needed.

`step4/BUILD.bazel`

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "clamp",
    deps = ["@rattle//library/std"],
)
```

`step4/specs/Lib.antt`

```text
from Prim.Native.Nat use ℕ
from native.Bool use ltb
from std.Bool use cond

-- v, pushed into [lo, hi]
abbrev pub clamp : ℕ → ℕ → ℕ → ℕ
clamp v lo hi = cond (ltb v lo) lo (cond (ltb hi v) hi v)
```

`step4/proofs/Lib.antt`

```text
pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic
```

`step4/src/main.rt`

```rust
//! A clamp with a full contract, proved by the default tactic.

#[total]
fn clamp(v: u8, lo: u8, hi: u8) -> u8
    requires { lo ≤ hi }
    ensures exact { result ≡ specs.clamp v lo hi }
    ensures within { lo ≤ result × result ≤ hi }
    ensures kept { lo ≤ v → v ≤ hi → result ≡ v }
{
    if v < lo {
        lo
    } else if hi < v {
        hi
    } else {
        v
    }
}

#[unconfined]
fn main() {
    println!("clamp(5, 10, 20) = {}", clamp(5, 10, 20));
    println!("clamp(15, 10, 20) = {}", clamp(15, 10, 20));
    println!("clamp(25, 10, 20) = {}", clamp(25, 10, 20));
}
```

**Command** (dev): `bazel run //step4:clamp.dev`

Start 2026-12-21T01:11:18+00:00 · end 2026-12-21T01:11:19+00:00 · wall 0.8s · exit 0

```text
clamp passes its trial. Only a build checks the rest, and gives a verdict.
```

**Command** (build): `bazel build //step4:clamp`

Start 2026-12-21T01:11:19+00:00 · end 2026-12-21T01:11:23+00:00 · wall 4.5s · exit 0

```text

```

**Command** (run): `bazel run //step4:clamp`

Start 2026-12-21T01:11:23+00:00 · end 2026-12-21T01:11:23+00:00 · wall 0.2s · exit 0

```text
clamp(5, 10, 20) = 10
clamp(15, 10, 20) = 15
clamp(25, 10, 20) = 20
```

## Step 4 (extra) — a weak clamp verifies a function that returns the minimum

`step4-weak/`. The contract keeps only `ensures { result ≤ hi }`. The body returns `min(v, hi)` and never looks at `lo`. The build accepts it, and the program prints `clamp(5, 10, 20) = 5`, below `lo`. This is the GUIDE's warning that "a contract can be too weak and still prove".

`step4-weak/src/main.rt`

```rust
//! A clamp whose contract is too weak: it only promises `result ≤ hi`.
//! The body returns the minimum of `v` and `hi` and ignores `lo`, and it still verifies.

#[total]
fn clamp(v: u8, lo: u8, hi: u8) -> u8
    requires { lo ≤ hi }
    ensures { result ≤ hi }
{
    if v < hi { v } else { hi }
}

#[unconfined]
fn main() {
    println!("clamp(5, 10, 20) = {}", clamp(5, 10, 20));
    println!("clamp(15, 10, 20) = {}", clamp(15, 10, 20));
    println!("clamp(25, 10, 20) = {}", clamp(25, 10, 20));
}
```

**Command** (build-weak): `bazel build //step4-weak:clamp`

Start 2026-12-21T01:11:46+00:00 · end 2026-12-21T01:11:47+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run-weak): `bazel run //step4-weak:clamp`

Start 2026-12-21T01:11:47+00:00 · end 2026-12-21T01:11:47+00:00 · wall 0.2s · exit 0

```text
clamp(5, 10, 20) = 5
clamp(15, 10, 20) = 15
clamp(25, 10, 20) = 20
```

The same body under step 4's `exact` and `within` clauses (`step4-weak/strong-main.rt`, copied over `src/main.rt` for this one build) is refused. The build prints a counterexample: `v = 0, lo = 1, hi = 1` gives `0`, which is below `lo`.

**Command** (build-strong): `bazel build //step4-weak:clamp`

Start 2026-12-21T01:11:47+00:00 · end 2026-12-21T01:11:49+00:00 · wall 1.8s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step4-weak/BUILD.bazel:3:14: Checking the theorem of //step4-weak:clamp failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step4-weak:clamp) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name clamp --output bazel-out/k8-fastbuild/bin/step4-weak/clamp.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `clamp` has goals that its tactic doesn't prove
 --> step4-weak/src/main.rt:5:1
  |
5 | fn clamp(v: u8, lo: u8, hi: u8) -> u8
  | ^
      this-call : ThisCall
      args : { v : ℕ; lo : ℕ; hi : ℕ; }
      requires : ⟦lo ≤ hi⟧ where lo = args.lo, hi = args.hi
      ranges : { v : args.v < (2 ^ 8); lo : args.lo < (2 ^ 8); hi : args.hi < (2 ^ 8); }
      if-v-hi : { value : ℕ; branch :
      | inl way
        if-v-hi : { is : args.v < args.hi; }
        value-is : if-v-hi.value ≡ args.v
      | inr way
        if-v-hi : { is : args.hi ≤ args.v; }
        value-is : if-v-hi.value ≡ args.hi
      }
      ranges-if-v-hi : { value : if-v-hi.value < (2 ^ 8); }
    goal returns-clause-exact, line 10 : ⟦result ≡ specs.clamp v lo hi⟧ where v = args.v, lo = args.lo, hi = args.hi, result = if-v-hi.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.clamp.crate.contracts.clamp-ensures-exact {𝓁} record {} known.this-call known.args.v known.args.lo known.args.hi known.if-v-hi.value`
      -- at `Rattle.clamp.specs.clamp known.args.v known.args.lo known.args.hi` = `1`, `known.if-v-hi.value` = `0`, `known.args.lo` = `1`, `native.Bool.ltb known.args.v known.args.lo` = `std.Bool.true`
      -- `known.args.hi` = `1`, `Prim.Native.Nat.compare (Prim.Native.Nat.suc known.args.hi) known.args.v` = `Prim.Native.Nat.gt`, `native.Bool.ltb known.args.hi known.args.v` = `std.Bool.false`
      -- `known.args.v` = `0`, `std.Bool.cond (native.Bool.ltb known.args.hi known.args.v) known.args.hi known.args.v` = `0`
    goal returns-clause-within, line 10 : ⟦lo ≤ result × result ≤ hi⟧ where lo = args.lo, hi = args.hi, result = if-v-hi.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌≤◌ known.args.lo known.if-v-hi.value`, at `known.args.lo` = `1`, `known.if-v-hi.value` = `0`, `known.args.hi` = `1`, `known.args.v` = `0`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.clamp.crate.needs use clamp-returns-clause-exact-goal
      pub clamp-returns-clause-exact {𝓁} : clamp-returns-clause-exact-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      clamp-returns-clause-exact known = grind_qf
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```
After this, `src/main.rt` was restored to the weak version.

## Step 5 — three errors and their fixes

Each error is its own package under `step5/`, with one `BUILD.bazel`, `specs/` and `proofs/Lib.antt` (the default-tactic line). Each variant file (`bad.rt`, `fix-*.rt`, `fixed.rt`) was copied over `src/main.rt` for its build. The fixed version is left in `src/main.rt`.

### 5a — `a + b` overflow

`step5/overflow/bad.rt`

```rust
//! `a + b` on `u8` with no contract: the build must prove it can't overflow.

#[total]
fn add(a: u8, b: u8) -> u8 {
    a + b
}

#[unconfined]
fn main() {
    println!("add(100, 27) = {}", add(100, 27));
}
```

**Command** (bad-build): `bazel build //step5/overflow:overflow`

Start 2026-12-21T01:12:33+00:00 · end 2026-12-21T01:12:35+00:00 · wall 1.8s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step5/overflow/BUILD.bazel:3:14: Checking the theorem of //step5/overflow:overflow failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step5/overflow:overflow) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name overflow --output bazel-out/k8-fastbuild/bin/step5/overflow/overflow.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `add` has goals that its tactic doesn't prove
 --> step5/overflow/src/main.rt:4:1
  |
4 | fn add(a: u8, b: u8) -> u8 {
  | ^
      this-call : ThisCall
      args : { a : ℕ; b : ℕ; }
      ranges : { a : args.a < (2 ^ 8); b : args.b < (2 ^ 8); }
    goal overflow_add-result, line 5 : (args.a + args.b) < (2 ^ 8)
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Prim.Native.Nat.◌<◌ (Prim.Native.Nat.◌+◌ known.args.a known.args.b) (Prim.Native.Nat.◌^◌ 2 8)`, at `known.args.a` = `255`
      -- `known.args.b` = `1`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.overflow.crate.needs use add-overflow_add-result-goal
      pub add-overflow_add-result {𝓁} : add-overflow_add-result-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      add-overflow_add-result known = grind_qf
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

Fix 1, `requires`: callers prove the sum fits, and `ensures` passes the exact sum back to them. Fix 2, `wrapping_add`: no goal, and the result wraps (`200 + 100` gives `44`).

`step5/overflow/fix-requires.rt`

```rust
//! Fix 1: each caller proves the sum fits.

#[total]
fn add(a: u8, b: u8) -> u8
    requires { a + b < 256 }
    ensures { result ≡ a + b }
{
    a + b
}

#[unconfined]
fn main() {
    println!("add(100, 27) = {}", add(100, 27));
}
```

**Command** (fix-requires-build): `bazel build //step5/overflow:overflow`

Start 2026-12-21T01:12:35+00:00 · end 2026-12-21T01:12:35+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run-requires): `bazel run //step5/overflow:overflow`

Start 2026-12-21T01:12:35+00:00 · end 2026-12-21T01:12:35+00:00 · wall 0.2s · exit 0

```text
add(100, 27) = 127
```

`step5/overflow/fix-wrapping.rt`

```rust
//! Fix 2: say that the sum wraps.

#[total]
fn add(a: u8, b: u8) -> u8 {
    a.wrapping_add(b)
}

#[unconfined]
fn main() {
    println!("add(100, 27) = {}", add(100, 27));
    println!("add(200, 100) = {}", add(200, 100));
}
```

**Command** (fix-wrapping-build): `bazel build //step5/overflow:overflow`

Start 2026-12-21T01:12:35+00:00 · end 2026-12-21T01:12:35+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run-wrapping): `bazel run //step5/overflow:overflow`

Start 2026-12-21T01:12:35+00:00 · end 2026-12-21T01:12:36+00:00 · wall 0.2s · exit 0

```text
add(100, 27) = 127
add(200, 100) = 44
```

### 5b — an implementation that breaks its `ensures`

`step5/broken/bad.rt`

```rust
//! An implementation that breaks its own `ensures`: the bounds are swapped.

#[total]
fn clamp(v: u8, lo: u8, hi: u8) -> u8
    requires { lo ≤ hi }
    ensures { result ≡ specs.clamp v lo hi }
{
    if v < lo {
        hi
    } else if hi < v {
        lo
    } else {
        v
    }
}

#[unconfined]
fn main() {
    println!("clamp(5, 10, 20) = {}", clamp(5, 10, 20));
}
```

**Command** (bad-build): `bazel build //step5/broken:broken`

Start 2026-12-21T01:12:36+00:00 · end 2026-12-21T01:12:37+00:00 · wall 1.7s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step5/broken/BUILD.bazel:3:14: Checking the theorem of //step5/broken:broken failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step5/broken:broken) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name broken --output bazel-out/k8-fastbuild/bin/step5/broken/broken.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `clamp` has goals that its tactic doesn't prove
 --> step5/broken/src/main.rt:4:1
  |
4 | fn clamp(v: u8, lo: u8, hi: u8) -> u8
  | ^
      this-call : ThisCall
      args : { v : ℕ; lo : ℕ; hi : ℕ; }
      requires : ⟦lo ≤ hi⟧ where lo = args.lo, hi = args.hi
      ranges : { v : args.v < (2 ^ 8); lo : args.lo < (2 ^ 8); hi : args.hi < (2 ^ 8); }
      if-v-lo : { value : ℕ; branch :
      | inl way
        if-v-lo : { is : args.v < args.lo; }
        value-is : if-v-lo.value ≡ args.hi
      | inr way
        if-v-lo : { is : args.lo ≤ args.v; }
        if-hi-v : { value : ℕ; branch :
        | inl way
          if-hi-v : { is : args.hi < args.v; }
          value-is : if-hi-v.value ≡ args.lo
        | inr way
          if-hi-v : { is : args.v ≤ args.hi; }
          value-is : if-hi-v.value ≡ args.v
        }
        ranges-if-hi-v : { value : if-hi-v.value < (2 ^ 8); }
        value-is : if-v-lo.value ≡ if-hi-v.value
      }
      ranges-if-v-lo : { value : if-v-lo.value < (2 ^ 8); }
    goal returns, line 14 : ⟦result ≡ specs.clamp v lo hi⟧ where v = args.v, lo = args.lo, hi = args.hi, result = if-v-lo.value
      -- change the statement, or bring in a hypothesis that rules out the values shown — `grind_qf`: the goal does not follow.
      -- The hypotheses hold, and the goal fails, where it asks for `Rattle.broken.crate.contracts.clamp-ensures-as-written {𝓁} record {} known.this-call known.args.v known.args.lo known.args.hi known.if-v-lo.value`
      -- at `Rattle.broken.specs.clamp known.args.v known.args.lo known.args.hi` = `1`, `known.if-v-lo.value` = `2`, `known.args.lo` = `1`, `native.Bool.ltb known.args.v known.args.lo` = `std.Bool.true`
      -- `known.args.hi` = `2`, `Prim.Native.Nat.compare (Prim.Native.Nat.suc known.args.hi) known.args.v` = `Prim.Native.Nat.gt`, `native.Bool.ltb known.args.hi known.args.v` = `std.Bool.false`
      -- `known.args.v` = `0`, `std.Bool.cond (native.Bool.ltb known.args.hi known.args.v) known.args.hi known.args.v` = `0`
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.broken.crate.needs use clamp-returns-goal
      pub clamp-returns {𝓁} : clamp-returns-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      clamp-returns known = grind_qf
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

`step5/broken/fixed.rt`

```rust
//! Fixed: each branch returns the bound it tested.

#[total]
fn clamp(v: u8, lo: u8, hi: u8) -> u8
    requires { lo ≤ hi }
    ensures { result ≡ specs.clamp v lo hi }
{
    if v < lo {
        lo
    } else if hi < v {
        hi
    } else {
        v
    }
}

#[unconfined]
fn main() {
    println!("clamp(5, 10, 20) = {}", clamp(5, 10, 20));
}
```

**Command** (fixed-build): `bazel build //step5/broken:broken`

Start 2026-12-21T01:12:37+00:00 · end 2026-12-21T01:12:38+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run): `bazel run //step5/broken:broken`

Start 2026-12-21T01:12:38+00:00 · end 2026-12-21T01:12:38+00:00 · wall 0.2s · exit 0

```text
clamp(5, 10, 20) = 10
```

### 5c — a linear value that is never consumed

`Ticket` has no `#[derive(Drop)]`, so it is linear (GUIDE: "letting it go out of scope is an error"). The fix consumes it with a pattern that names all its fields.

`step5/linear/bad.rt`

```rust
//! A linear value (no `Drop`) that is never consumed.

struct Ticket {
    id: u32,
}

#[total]
fn issue(id: u32) -> Ticket {
    Ticket { id }
}

#[unconfined]
fn main() {
    let ticket = issue(7);
    println!("issued a ticket");
}
```

**Command** (bad-build): `bazel build //step5/linear:linear`

Start 2026-12-21T01:12:38+00:00 · end 2026-12-21T01:12:38+00:00 · wall 0.2s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step5/linear/BUILD.bazel:3:14: Running the bodies step of //step5/linear:linear failed: (Exit 1): rattle failed: error executing RattleBodies command (from _binary rule target //step5/linear:linear) bazel-out/k8-fastbuild/bin/external/rattle+/rattle bodies --crate-name linear --threads 1 --output bazel-out/k8-fastbuild/bin/step5/linear/linear.rtb --interface ... (remaining 10 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: a value that can't be dropped is lost here; pass it on, or give its type `Drop` by a derive or a bound
  --> step5/linear/src/main.rt:15:5
   |
15 |     println!("issued a ticket");
   |     ^^^^^^^^^^^^^^^^^^^^^^^^^^^
note: the value is at step5/linear/src/main.rt:14:9
   |
14 |     let ticket = issue(7);
   |         ^^^^^^
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

`step5/linear/fixed.rt`

```rust
//! Fixed: the ticket is consumed exactly once, by a pattern that names all its fields.

struct Ticket {
    id: u32,
}

#[total]
fn issue(id: u32) -> Ticket {
    Ticket { id }
}

#[total]
fn redeem(ticket: Ticket) -> u32 {
    let Ticket { id } = ticket;
    id
}

#[unconfined]
fn main() {
    let ticket = issue(7);
    println!("issued a ticket");
    println!("redeemed ticket {}", redeem(ticket));
}
```

**Command** (fixed-build): `bazel build //step5/linear:linear`

Start 2026-12-21T01:12:38+00:00 · end 2026-12-21T01:12:38+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run): `bazel run //step5/linear:linear`

Start 2026-12-21T01:12:38+00:00 · end 2026-12-21T01:12:38+00:00 · wall 0.2s · exit 0

```text
issued a ticket
redeemed ticket 7
```

## Step 6 — a `?` placeholder and the goal it prints

`step6/` is step 4's `clamp`, with the same `src/main.rt` and `specs/`. The `exact` clause is answered by hand in `proofs/Lib.antt`. A named `pub` answer replaces the default tactic for that one goal, and the other goals stay with `auto`. The answer starts as `?`.

`step6/hole.antt`

```text
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.clamp.crate.needs use clamp-returns-clause-exact-goal

pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

-- The `exact` clause is answered by hand, and the answer is not written yet.
pub clamp-returns-clause-exact {𝓁} : clamp-returns-clause-exact-goal {𝓁}
clamp-returns-clause-exact known = ?
```

**Command** (hole-build): `bazel build //step6:clamp`

Start 2026-12-21T01:13:11+00:00 · end 2026-12-21T01:13:13+00:00 · wall 1.9s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step6/BUILD.bazel:3:14: Checking the theorem of //step6:clamp failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step6:clamp) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name clamp --output bazel-out/k8-fastbuild/bin/step6/clamp.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: this hole needs `clamp-ensures-exact {𝓁} record {} known.this-call known.args.v known.args.lo known.args.hi known.if-v-lo.value
  --> step6/proofs/Lib.antt:10:36
   |
10 | clamp-returns-clause-exact known = ?
   |                                    ^
        (unfolded:
          Path ℕ known.if-v-lo.value (cond (is_le (compare (suc known.args.v) known.args.lo)) known.args.lo (cond (is_le (compare (suc known.args.hi) known.args.v)) known.args.hi
            known.args.v)))
        (`is_le (compare (suc known.args.v) known.args.lo)` computes no further: `is_le` matches on `compare (suc known.args.v) known.args.lo`)`
    this_target : ThisTarget
    known : clamp-known-4 {𝓁}
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

The goal: `known.if-v-lo.value` must equal the spec with the first `if` already unfolded. The first attempt split on that `if` with `elim … [ inl way ↦ grind_qf | inr way ↦ grind_qf ]`, but had no imports. AnTT files import nothing by themselves, as the skill warns:

**Command** (no-import-build): `bazel build //step6:clamp`

Start 2026-12-21T01:13:13+00:00 · end 2026-12-21T01:13:15+00:00 · wall 1.9s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step6/BUILD.bazel:3:14: Checking the theorem of //step6:clamp failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step6:clamp) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name clamp --output bazel-out/k8-fastbuild/bin/step6/clamp.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `inl` is applied to arguments in a pattern, but no constructor `inl` is in scope: add `from RattleGenerated.Prelude use inl` (module `RattleGenerated.Prelude`, which a `use` line of this file names, has one, but no line brings it in) (a pattern is made of constructors, variables and `_`)
  --> step6/proofs/Lib.antt:10:64
   |
10 | clamp-returns-clause-exact known = elim known.if-v-lo.branch [ inl way ↦ grind_qf | inr way ↦ grind_qf ]
   |                                                                ^^^
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

With `from RattleGenerated.Prelude use inl, inr` added, the proof checks:

`step6/answered.antt`

```text
from RattleGenerated.Prelude use ThisTarget
mod proofs ⦃this_target : ThisTarget⦄ where

from Rattle.clamp.crate.needs use clamp-returns-clause-exact-goal
from RattleGenerated.Prelude use inl, inr

pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic

-- The `exact` clause is answered by hand, split on the first `if`, then `grind_qf` on each arm.
pub clamp-returns-clause-exact {𝓁} : clamp-returns-clause-exact-goal {𝓁}
clamp-returns-clause-exact known = elim known.if-v-lo.branch [ inl way ↦ grind_qf | inr way ↦ grind_qf ]
```

**Command** (answered-build): `bazel build //step6:clamp`

Start 2026-12-21T01:13:15+00:00 · end 2026-12-21T01:13:15+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run): `bazel run //step6:clamp`

Start 2026-12-21T01:13:15+00:00 · end 2026-12-21T01:13:15+00:00 · wall 0.2s · exit 0

```text
clamp(5, 10, 20) = 10
clamp(15, 10, 20) = 15
clamp(25, 10, 20) = 20
```

## Step 7 — an index accessor with `requires`, and an unproved caller

`at` reads `items[index]` with no run-time check. Its `requires` moves the bounds proof to each caller. `#![targets("x86_64-linux")]` fixes `usize` at 64 bits (GUIDE, "Operators need proofs"). `last_or_zero` is a proved caller, because its `if` supplies the fact. `pick` passes an arbitrary `k`, and the build refuses it with goal `at-requires`. The variant files were copied over `src/main.rt` in turn, and the good version is left in place.

`step7/BUILD.bazel`

```python
load("@rattle//bazel:rules.bzl", "rattle_binary")

rattle_binary(
    name = "index",
    deps = ["@rattle//library/std"],
)
```

`step7/good.rt`

```rust
//! An accessor with no bounds check: each caller proves the index is in bounds.

#![targets("x86_64-linux")]

ghost { from native.List use get_elem? };

#[total]
fn at(items: &[u32], index: usize) -> u32
    requires { index < length items.now }
    ensures { get_elem? items.now index ≡ Some result }
{
    items[index]
}

/// A proved caller: the `if` gives the fact that `at` requires.
#[total]
fn last_or_zero(items: &[u32]) -> u32 {
    let n = items.len();
    if n > 0 { at(items, n - 1) } else { 0 }
}

#[unconfined]
fn main() {
    let items = [10, 20, 30];
    println!("at(items, 1) = {}", at(&items, 1));
    println!("last_or_zero(items) = {}", last_or_zero(&items));
}
```

**Command** (good-build): `bazel build //step7:index`

Start 2026-12-21T01:13:37+00:00 · end 2026-12-21T01:13:37+00:00 · wall 0.2s · exit 0

```text

```

**Command** (run): `bazel run //step7:index`

Start 2026-12-21T01:13:37+00:00 · end 2026-12-21T01:13:37+00:00 · wall 0.2s · exit 0

```text
at(items, 1) = 20
last_or_zero(items) = 30
```

`step7/unproved.rt`

```rust
//! The same accessor with a caller that can't prove its `requires`.

#![targets("x86_64-linux")]

ghost { from native.List use get_elem? };

#[total]
fn at(items: &[u32], index: usize) -> u32
    requires { index < length items.now }
    ensures { get_elem? items.now index ≡ Some result }
{
    items[index]
}

/// An unproved caller: nothing says `k` is in bounds.
#[total]
fn pick(items: &[u32], k: usize) -> u32 {
    at(items, k)
}

#[unconfined]
fn main() {
    let items = [10, 20, 30];
    println!("pick(items, 1) = {}", pick(&items, 1));
}
```

**Command** (unproved-build): `bazel build //step7:index`

Start 2026-12-21T01:13:37+00:00 · end 2026-12-21T01:13:39+00:00 · wall 1.8s · exit 1

```text
ERROR: /srv/workspaces/rattle-hands-on/step7/BUILD.bazel:3:14: Checking the theorem of //step7:index failed: (Exit 1): rattle failed: error executing RattleTheorem command (from _binary rule target //step7:index) bazel-out/k8-fastbuild/bin/external/rattle+/rattle theorem --crate-name index --output bazel-out/k8-fastbuild/bin/step7/index.theorem --threads 12 --logic-hashes ... (remaining 109 arguments skipped)
Use --sandbox_debug to see verbose messages from the sandbox and retain the sandbox build root for debugging
error: `pick` has goals that its tactic doesn't prove
  --> step7/src/main.rt:17:1
   |
17 | fn pick(items: &[u32], k: usize) -> u32 {
   | ^
      this-call : ThisCall
      args : { items : slice-RefSlice-Value ℕ; k : ℕ; }
      target : Target
      target-width : address_space target ≡ 2 ^ usize_bits
      wide_words : { pointer_size : target.pointer_size ≡ bits64; address_space : address_space target ≡ 2 ^ 64; }
      ranges : { items-length : (2 * (length args.items.now)) < (address_space target); items-items : EachItem ℕ (λ item. item < (2 ^ 32)) args.items.now; k : args.k < (address_space target); }
    goal at-requires, line 18 : ⟦index < length items.now⟧ where items = args.items, index = args.k
    if a goal is false, fix the code, its contract or an invariant
    otherwise answer each goal in proofs/, like this:
      from RattleGenerated.Prelude use ThisTarget
      mod proofs ⦃this_target : ThisTarget⦄ where
      from Rattle.index.crate.needs use pick-at-requires-goal
      pub pick-at-requires {𝓁} : pick-at-requires-goal {𝓁}
      -- A tactic sees inside an `unfoldable` spec only with the line `unfolding NAME` here.
      pick-at-requires known = grind_qf
found 1 error
Use --verbose_failures to see the command lines of failed build steps.
ERROR: Build did NOT complete successfully
```

## Step 8 — `.dev` incremental checking and `rattle build --unproved --watch` (informal timings)

`step8/` is a copy of step 4 (`clamp` + `main`). These timings are informal: wall time from a shell around each command, on a crate of about 20 lines, after a warm Bazel server. Every edit used a value not seen before, so Bazel's disk cache could not answer. Toggling an edit back to an earlier value hits the cache and takes 0.2 s, which says nothing about Rattle.

### `.dev` vs a full verifying build, after an edit to `main` (2026-12-21 ~01:13)

Commands, from `/srv/workspaces/rattle-hands-on`: `bazel build //step8:clamp`, `bazel run //step8:clamp.dev`, `bazel run //step8:clamp.dev -- --only main`. These edits changed only the string literal in the first `println!` (`"clamp(5, 10, 20) = {}"` → `"clamp(31, 10, 20) = {}"` and so on).

```text
edit 1 (main: clamp(31,…)) full build: 4.35s rc=0
edit 1 (main: clamp(61,…)) .dev: 1.67s rc=0
edit 1 (main: clamp(91,…)) .dev --only main: 2.14s rc=0
edit 2 (main: clamp(32,…)) full build: 4.33s rc=0
edit 2 (main: clamp(62,…)) .dev: 2.19s rc=0
edit 2 (main: clamp(92,…)) .dev --only main: 2.11s rc=0
edit 3 (main: clamp(33,…)) full build: 4.44s rc=0
edit 3 (main: clamp(63,…)) .dev: 2.19s rc=0
edit 3 (main: clamp(93,…)) .dev --only main: 2.13s rc=0
edit 4 (main: clamp(34,…)) full build: 4.35s rc=0
edit 4 (main: clamp(64,…)) .dev: 2.20s rc=0
edit 4 (main: clamp(94,…)) .dev --only main: 2.13s rc=0
edit 5 (main: clamp(35,…)) full build: 4.36s rc=0
edit 5 (main: clamp(65,…)) .dev: 2.20s rc=0
edit 5 (main: clamp(95,…)) .dev --only main: 2.13s rc=0
```

On this tiny crate: full build ≈ 4.4 s, `.dev` ≈ 1.7–2.2 s, `--only main` ≈ 2.1 s, so no gain at this size. `.dev` prints `clamp passes its trial. Only a build checks the rest, and gives a verdict.` With `--only clamp` it prints `clamp passes its trial, given --only clamp. Only a build checks the rest, and gives a verdict.`

### `rattle build --unproved --watch`

Following rattle/README.md "Building without proofs", the library's code outputs were built first, from `/srv/workspaces/rattle/rattle`: `bazel build --output_groups=code //library/{core,os,access,heap,global,alloc,std}` (8 s, all action-cache hits). Then a one-shot build:

```text
$ build/rattle build --unproved --crate-name clamp --output /srv/workspaces/rattle-hands-on/step8/unproved/clamp \
    --library-crates core,os,access,heap,global,alloc,std \
    core=bazel-bin/library/core/core.rti \
    os=bazel-bin/library/os/os.rti \
    access=bazel-bin/library/access/access.rti \
    heap=bazel-bin/library/heap/heap.rti \
    global=bazel-bin/library/global/global.rti \
    alloc=bazel-bin/library/alloc/alloc.rti \
    std=bazel-bin/library/std/std.rti \
    clamp=/srv/workspaces/rattle-hands-on/step8/src/main.rt,core,std
note: this build checks no proof, so no theorem covers it
```

That takes 0.02 s wall. The watcher is the same command with `--watch`, run in tmux session `rattle-watch` and logged to `step8/unproved/watch*.log`. After each rebuild it prints the `note:` line and then `ok`. A script rewrote the call in the first `println!` (in place, same inode) and timed until the output binary's mtime changed (2026-12-21 ~01:18):

```text
edit 1: call → clamp(11, 10, 20); edit→new binary 0.026s; binary prints: clamp(5, 10, 20) = 11
edit 2: call → clamp(12, 10, 20); edit→new binary 0.006s; binary prints: clamp(5, 10, 20) = 12
edit 3: call → clamp(13, 10, 20); edit→new binary 0.011s; binary prints: clamp(5, 10, 20) = 13
edit 4: call → clamp(14, 10, 20); edit→new binary 0.011s; binary prints: clamp(5, 10, 20) = 14
edit 5: call → clamp(15, 10, 20); edit→new binary 0.011s; binary prints: clamp(5, 10, 20) = 15
edit 6: call → clamp(16, 10, 20); edit→new binary 0.011s; binary prints: clamp(5, 10, 20) = 16
edit 7: call → clamp(17, 10, 20); edit→new binary 0.010s; binary prints: clamp(5, 10, 20) = 17
edit 8: call → clamp(18, 10, 20); edit→new binary 0.011s; binary prints: clamp(5, 10, 20) = 18
```

Edit to new binary: **about 6–26 ms**. The binary is ~16.6 MB, unproved and unoptimized.

Observations:
- With `clamp(41, 10, 20)` → `clamp(42, 10, 20)` → … (all clamp to 20), the watcher printed `ok` for each edit but the binary file was not rewritten after the first. One-shot builds of the 41 and 42 versions give **byte-identical binaries** (`cmp`), so the watcher just didn't rewrite an unchanged output. This is not a missed edit. It makes "wait for the binary's mtime" a bad signal when an edit doesn't change the code.
- My first timing attempt used `sed -i`. The binary briefly doesn't exist while it is replaced, and a naive `stat` loop then measured the wrong moment. Those numbers were discarded.
- The program the watcher builds carries no guarantees (`note: this build checks no proof, so no theorem covers it`).
