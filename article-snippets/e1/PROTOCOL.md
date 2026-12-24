# E1 protocol: build speed after a one-line edit

Side Of My Desk™ Research. Written and committed locally before any timed run. Nothing is pushed or published.

**Question.** After a one-line edit, how long does a Rattle rebuild with proofs on take, compared with a cargo debug rebuild of a matching Rust program, on the same box?

**Scope.** This is E1 only. There is no E2, no cloud and no spend. All code is invented, with synthetic examples and no real company.

## 1. Box and tools

- **Machine.** The study VM: AMD EPYC 7742, 12 vCPU, 31 GiB RAM, Linux.
- **Rattle.** Commit `3237c1496`, built earlier in `/srv/workspaces/rattle`. Driven by Bazel 9.3.1 from the `article-snippets` module.
- **Rust.** cargo 1.100.1 and rustc 1.100.1.
  - Environment: no `RUSTC_WRAPPER`, no `RUSTFLAGS`, no `CARGO_*` overrides and no `~/.cargo/config.toml`.
  - Incremental compilation is left at the dev-profile default (on).
- **Harness.** `e1/e1.py`, which reads the edits from `e1/edits.json`. Both files are committed with this protocol.

## 2. The ten programs

Each program is a Rattle crate under `e1/programs/<id>/` plus a plain-Rust twin under `e1/twins/<id>/`.

Each Rattle crate is a copy of a program already on this box, with one change: the `o3 = True` line is removed from `BUILD.bazel`. That makes it a dev build, the counterpart of cargo's debug profile. Proofs stay on, as `rattle_binary` always proves.

| id | Rattle source (copied from) | Bazel target | Rattle lines | Twin lines | Twin origin |
|---|---|---|---|---|---|
| h1-max | Hello, Rattle step 2 (`rattle-hands-on/step2`) | `//e1/programs/h1-max:hello` | 14 | 10 | made for E1 (rule below) |
| h2-clamp | step 4 (`step4`) | `//e1/programs/h2-clamp:clamp` | 24 | 17 | made for E1 |
| h3-at | step 7 (`step7`) | `//e1/programs/h3-at:index` | 27 | 16 | made for E1 |
| h4-ticket | step 5, linear fix (`step5/linear`, the fixed source) | `//e1/programs/h4-ticket:linear` | 23 | 20 | made for E1 |
| h5-add | step 5, overflow fix 1 (`step5/overflow`, `fix-requires.rt` as `src/main.rt`) | `//e1/programs/h5-add:overflow` | 14 | 9 | made for E1 |
| b1-authz | `builds/authz-enforcement` | `//e1/programs/b1-authz:authz` | 195 | 88 | existing field-report `rust-twin` |
| b2-scrub | `builds/egress-scrubber` | `//e1/programs/b2-scrub:scrub` | 227 | 66 | existing `rust-twin` |
| b3-guard | `builds/smuggling-guard` | `//e1/programs/b3-guard:guard` | 266 | 58 | existing `rust-twin` |
| b4-jwt | `builds/jwt-claims-check` | `//e1/programs/b4-jwt:jwt` | 347 | 49 | existing `rust-twin` |
| b5-recon | `builds/partner-file-reconciliation` | `//e1/programs/b5-recon:recon` | 436 | 68 | existing `rust-twin` |

### How a twin is made where none exists (h1–h5)

The twin is the Rattle source with everything that only Rattle understands removed, and nothing else changed:

- `requires`/`ensures` clauses;
- `#[total]` and `#[unconfined]` marks;
- `ghost { … }` lines;
- `#![targets(…)]`.

Function bodies, `main`, and the printed strings are kept word for word. Each twin is a `[package]` with no dependencies, named `<id>-twin`.

### The field-build twins (b1–b5)

These are the field report's existing twins, copied unchanged: `Cargo.toml`, `src`, and `Cargo.lock` where present. Each is an independent plain-Rust program with the same input and output behaviour. They are not line-for-line ports, and they are 2–6× shorter than the Rattle crates.

## 3. The one-line edit for each program

Every edit is a whole-line replacement between two states, A and B. A is the text as copied. `edits.json` holds the exact file, line number, A line and B line for each tool.

The harness checks that the line is exactly A or exactly B before every flip, and aborts otherwise.

| id | Rattle line | Twin line | Edit A → B (same text change in both) |
|---|---|---|---|
| h1-max | main.rt:12 | main.rs:8 | `"Hello, Rattle!"` → `"Hello, Rattle!!"` |
| h2-clamp | main.rt:21 | main.rs:14 | `"clamp(5, 10, 20) = {}"` → `"clamp(5, 10, 20) => {}"` |
| h3-at | main.rt:25 | main.rs:14 | `"at(items, 1) = {}"` → `"at(items, 1) => {}"` |
| h4-ticket | main.rt:21 | main.rs:18 | `"issued a ticket"` → `"issued a ticket!"` |
| h5-add | main.rt:13 | main.rs:8 | `"add(100, 27) = {}"` → `"add(100, 27) => {}"` |
| b1-authz | main.rt:146 `return 2;` → `return 102;` | main.rs:59 `exit(2)` → `exit(102)` | stdin read-error exit status |
| b2-scrub | main.rt:217 `return 2;` → `return 102;` | main.rs:62 `exit(2)` → `exit(102)` | same |
| b3-guard | main.rt:256 `return 20;` → `return 120;` | main.rs:54 `exit(20)` → `exit(120)` | same |
| b4-jwt | main.rt:333 `return 20;` → `return 120;` | main.rs:44 `exit(20)` → `exit(120)` | same |
| b5-recon | main.rt:414 `return 20;` → `return 120;` | main.rs:57 `exit(20)` → `exit(120)` | same |

All edits are inside `main`. Each Rattle edit keeps the crate proved: an untimed pilot built every A and B state, and every build passed.

## 4. Build commands

These are run from `/srv/workspaces/article-snippets`:

```
bazel build --disk_cache= --profile=e1/logs/<id>-<phase><nn>.profile.json.gz //e1/programs/<id>:<target>
```

This is run in `e1/twins/<id>/`:

```
~/.cargo/bin/cargo build        # dev profile = debug
```

## 5. What one run is

A run is one program and one tool:

1. Flip the edit line to the other state (A→B or B→A).
2. Start the clock (`time.perf_counter()`).
3. Run the build command as a subprocess to completion.
4. Stop the clock.

Every run is therefore a real rebuild of a changed source. Alternating the edit means no run rebuilds a state that is identical to the one just built.

**Validity checks.** A run counts only if all of these hold:

- **Rattle:**
  - exit 0;
  - at least 1 `processwrapper-sandbox` process (an action really executed);
  - at least 1 `RattleTheorem` or `RattleVerdict` action in the profile (proofs ran);
  - no "disk cache hit" in the output.
- **cargo:**
  - exit 0;
  - the output contains `Compiling <crate> `.

Any failed check aborts the experiment. It is not retried silently.

**Order.** The programs run one after another, in the order h1, h2, h3, h4, h5, b1, b2, b3, b4, b5. Within a program, each run index does Rattle then cargo, interleaved.

## 6. Warm-up

- **Untimed setup.** Done before this protocol was committed: a cold build of every program and twin at state A. The pilot (A→B→A for each program and tool) was also untimed and also done before commit. Its logs are in `e1/logs/pilot/`, and it is not in `raw.csv`.
- **Per program.** 2 warm-up runs per tool (A→B, then B→A), interleaved like the timed runs. They are recorded in `raw.csv` with `phase=warmup` and left out of every summary.
- **Timed runs.** Then 20 timed runs per tool: runs 1, 3, …, 19 flip A→B, and runs 2, 4, …, 20 flip B→A. Each program ends at state A, which the harness asserts.

## 7. Caches

- **Bazel disk cache.** `.bazelrc` sets the shared `--disk_cache=/srv/workspaces/.bazel-disk-cache`. Every E1 Bazel command passes `--disk_cache=`, which turns it off. Without this, alternating A and B would get disk-cache hits from the third run on, and nothing would be rebuilt.
- **Bazel server.** One Bazel server for `article-snippets`, kept warm across all runs and never restarted mid-run. Its in-memory and on-disk action cache stays on; it is Bazel's normal incremental state.
  - The pilot showed a B→A revert re-executes the changed crate's actions (5 sandboxed processes each time).
  - The per-run validity check enforces this throughout.
- **Bazel outputs.** The outputs of everything that does not depend on the edited file (the Rattle standard library, specs, and so on) stay built from setup. That is the normal state of an incremental rebuild.
- **cargo.** Each twin keeps its own `target/` dir, built in setup and never cleaned. There is no shared target dir and no sccache.

## 8. What is measured

Each run writes one row to `e1/raw.csv` with these fields:

- `program`, `tool`, `phase`, `run`, `edit_after`;
- `wall_s`: wall time in seconds, from `perf_counter` around the subprocess;
- `proof_s`: Rattle runs only. The wall time covered by proof-checking actions (mnemonics `RattleTheorem` and `RattleVerdict`, the log's "Checking the theorem of …" and "Checking the verdict of …"). It is the union of their intervals in the Bazel `--profile`, so overlapping actions are not double-counted.
- `rattle_other_s`: the summed duration of the other `Rattle*` actions;
- `proof_actions`, `executed`, `exit`, `ok`;
- `loadavg1`: the 1-minute load average just before the run;
- `started_utc`.

Each run's full build output and profile are kept in `e1/logs/`.

**Proof-checking share** = `proof_s / wall_s` for a Rattle run.

## 9. Summary (E1.md)

Only `phase=timed` rows are used.

- **Per program and tool:** median, IQR (Q3 − Q1, Python `statistics.quantiles(n=4, method="inclusive")`), min and max of `wall_s`.
- **Per program:** ratio = Rattle median / cargo median. Also the median proof-checking share of the Rattle runs.
- **Overall line:**
  - the geometric mean of the 10 per-program ratios;
  - their range;
  - the median Rattle and cargo times across all 200 timed runs per tool.
- **First line:** if Rattle is slower, E1.md says so in its first line.
- **Deviations:** E1.md lists every deviation from this protocol.

## 10. Conditions and stop rules

- **Quiet box.** The box is quiet during the timed phase:
  - no containers;
  - no other Bazel server;
  - no agent runs;
  - nothing else started by me.

  The operator only waits. Before starting, the 1-minute load average must be below 1.0, and every run records it.
- **Usage.** 7-day usage is read with one one-word CLI call before and after the timed phase, never during it. Stop if it is 0.9 or more. The reading before writing this protocol was 0.48.
- **Disk.** The harness aborts if the root filesystem is at 85.0% or more before any run.
  - Before writing this protocol, the disk measured 84.9% after setup. To get headroom, I ran `bazel clean` on the `rattle-hands-on` workspace: those outputs were mine from an earlier task and can be rebuilt from the shared disk cache. That brought the disk to 77.5%.
- **Untouched.** The firewall, tmux `rc` and the VM are left alone.
- **Afterwards.**
  - `bazel shutdown` in `article-snippets`;
  - no containers;
  - no stray processes I started.
