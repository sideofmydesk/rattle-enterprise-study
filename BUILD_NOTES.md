
All times UTC.

## Machine (2026-12-20 20:20)
- `grep -c avx2 /proc/cpuinfo` → 12
- `nproc` → 12
- `free -g` → 31 GiB total, 30 available, no swap
- `df -h /` → 96G size, 3.6G used (4%)
- Preinstalled: bash 5.2.21, GNU coreutils 9.4, gcc 13.3.0, git, tmux

## Source
- `git clone https://github.com/anthropics/rattle /srv/workspaces/rattle`
- Commit: 3237c1496bb7566637d2bacf51c67d8c984d4e56 ("Initial release", 2026-12-17 10:59:25 -0800)
- Build steps followed: rattle/README.md "Building from source" (linked from top-level README "Getting Started")
- Toolchain pin: antt/rust-toolchain.toml → nightly-2026-08-15 (minimal + clippy, rustfmt)
- Bazel pin: .bazelversion → 9.3.1

## Prerequisites
- 20:20:42–20:20:52 — rustup from the official installer: `curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs -o rustup-init.sh && sh rustup-init.sh -y --profile minimal` (wall ~10 s)
  - rustup 1.29.4 (373310ae7 2026-12-15), default stable rustc 1.100.1
  - Installed `~/.cargo/bin/rustup` sha256 dd881cd289f588cae10e098b675fe77e2dc66cba7246a2ef2381f33a0f363c13 = official static.rust-lang.org rustup-init.sha256
  - Unexplained: the last lines of installer output were cargo build-script style lines (`cargo:rerun-if-env-changed=CFLAGS_x86_64_unknown_linux_gnu`, `CFLAGS_x86_64-unknown-linux-gnu = None`). Not reproduced; binary checksum matched, no ~/.cargo/config, no CFLAGS/CARGO env vars set.
- 20:21:12–20:21:32 — `(cd ../antt && rustup target add x86_64-unknown-linux-musl)` (README step 1; wall 20 s)
  - Auto-installed the pinned toolchain nightly-2026-08-15 (rustc 1.99.0-nightly d453bdd8f 2026-08-14) plus rust-std for musl
  - rustup printed a deprecation warning: auto-installing the active toolchain via `target add` "is deprecated … may stop working in the future". Still worked.
- Checked before launch: bootstrap.sh / bootstrap/steps.sh read Bazel files but do not invoke `bazel`, so Bazelisk is not needed for the bootstrap itself.

## Bootstrap
- Command (README step 2), in tmux session `rattle-build`:
  `cd rattle && /usr/bin/time -v ./bootstrap.sh 2>&1 | tee /srv/workspaces/rattle-build.log` (with `~/.cargo/env` sourced)
- Resource sampler every 30 s → /srv/workspaces/rattle-resources.log (RAM used, root disk used)
- Start: 2026-12-20 20:21:47 (disk 6G / 7%, RAM used 1.2 GiB at start)

## Bazelisk (needed later for the example; named in rattle/README.md "Getting started")
- 20:22 — Bazelisk v1.31.0 from https://github.com/bazelbuild/bazelisk/releases (official), `bazelisk-linux-amd64`
  - sha256 37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1, matches the release's .sha256 file
  - Installed as `~/.local/bin/bazel` (no sudo needed)
- Stage 0 (Cargo builds AnTT): cargo reported `Finished release profile in 14m 58s` (~20:36:45). Disk 7G/7%, RAM used ~1.5 GiB.
  - Then AnTT printed: `compiler/backend/abi/tables/assembly/src/Print.antt: note: this answer rests on 3 native extension(s) enabled (--allow-native-ext, or the project file)` — informational, not an error.
- Stage 1 (AnTT runs the reference compiler to build the first compiler) started ~20:37 (log line 'Stage 1').
  - Peak RAM so far 7.5 GiB (sampled), disk 11G/11% at 22:24.
  - ~22:24: Stage 1 printed 146 `skipped <n> <function>: <reason>` lines (e.g. "its header is refused" ×53, "a macro declares a variable outside a block" ×33, "elaboration wrote a body that isn't well formed" ×25, "nothing to dereference" ×12). Build continued; this appears to be the README's "harmless note that some functions aren't compiled". Not an error.
- Stage 1 ended ~23:06 with 10 `not compiled: <fn>` lines (all float/math intrinsics, e.g. core::num::floats::_::ceil, sqrt, mul_add, to_u128) — the README's "harmless note that some functions aren't compiled". Stage 1 wall ≈ 2h29m (20:37 → 23:06).
- Stage 2 (stage-1 compiler builds the whole compiler, with prover) started 23:06:00. Peak RAM so far 12.1 GiB (11.8 GiB sampled max); disk 12G/12%.
- Stage 2 ended 23:46:09 (wall ≈ 40m). It included a second Cargo build of AnTT for the image (build_image), `Finished release profile in 14m 53s`.
- Stage 3 (stage-2 compiler, dev build) started 23:46:09. Disk 13G/13%, peak RAM still 12.1 GiB.
- Stage 3 ended 23:53:18 (wall ≈ 7m).
- Stage 4 (stage-3 compiler, -O3 with checked-in profile) started 23:53:18.
- Stage 4 ended 23:56:56 (wall ≈ 3m38s). Stage 5 (stage-4 compiler rebuilds at -O3) started 23:56:56.
- Stage 5 ended ~23:58:5x: `Stages 4 and 5 are equal. The compiler is build/rattle, and no theorem covers it.`
- END 2026-12-20 23:58:59, exit 0.
- `/usr/bin/time -v` for ./bootstrap.sh: elapsed 3:37:11; user 46,232 s; sys 5,559 s; 397% CPU; max RSS of a single process 7.30 GiB (7,651,660 kB); no swaps.
- Stage 5 / final output also printed 418 `note: … stays a call in … (the MIR optimizer: it recurses, or is too large for this call)` lines — informational.
- `build/rattle`: 111,869,920 bytes, sha256 f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0

### Phase wall times (from log markers; boundaries ±30 s)
| Phase | Start | End | Wall |
|---|---|---|---|
| Stage 0 (Cargo builds AnTT; generate sources) | 20:21:47 | ~20:37 | ~15m (cargo: 14m58s) |
| Stage 1 (AnTT builds first compiler) | ~20:37 | 23:06:00 | ~2h29m |
| Stage 2 (whole compiler + image; incl. 14m53s Cargo build) | 23:06:00 | 23:46:09 | 40m09s |
| Stage 3 (dev build) | 23:46:09 | 23:53:18 | 7m09s |
| Stage 4 (O3) | 23:53:18 | 23:56:56 | 3m38s |
| Stage 5 (O3 again + byte compare) | 23:56:56 | 23:58:59 | ~2m |
| **Total** | 20:21:47 | 23:58:59 | **3h37m11s** |

### Peaks
- RAM, system-wide used (30 s samples): 12,066 MiB ≈ 11.8 GiB at 22:58:50 (Stage 1). Largest single process RSS (time -v): 7.30 GiB.
- Disk, root fs (30 s samples): peak 14G used / 14% (from 6G at start). After build: rattle/build = 7.4G, ~/.rustup = 1.5G, ~/.cargo = 34M.
- Never near the 85% stop line. No errors, no retries.

## First program
- Command (rattle/README.md "Getting started", the smallest example), from `rattle/`:
  `echo hello | bazel run //tests/programs/cat`
- Start 2026-12-20 23:59:21, end 2026-12-21 00:04:35, exit 0. Bazel reported `Elapsed time: 313.324s, Critical Path: 297.02s`, 59 actions (54 sandboxed).
- Bazelisk downloaded Bazel 9.3.1 from releases.bazel.build ("Signed by Bazel Developer (Bazel APT repository key)").
- Most time went to "Checking the theorem of //library/core:core" (up to ~173 s) and "//library/std:std" (~157 s), then "Checking the typing of //library/std:std".
- Exact program output (stdout after `INFO: Running command line: bazel-bin/tests/programs/cat/cat`):
  ```
  hello
  ```
- Binary `bazel-bin/tests/programs/cat/cat`: 79,592 bytes.
- During this step: system RAM used peaked at ~15.9 GiB (16,251 MiB sample) — higher than anything in the bootstrap; disk went to 23G / 24% (Bazel output base + the Bazel download). No warnings in the output.

## Cleanup / end state
- `bazel shutdown` (stopped the Bazel server, which listened only on localhost); tmux session `rattle-build` (bootstrap, sampler, example windows) killed at 00:04:52. No antt/bazel/cargo processes left. Box idle from 2026-12-21 00:05 UTC.
- Logs: /srv/workspaces/rattle-build.log, /srv/workspaces/rattle-resources.log, /srv/workspaces/rattle-example.log. Helper scripts: /srv/workspaces/build-tools/.
- Nothing pushed, no ports opened to the network, no secrets used, no paid services.

## Surprises (facts)
1. Bootstrap took 3h37m on 12 cores / 31 GiB — under the README's 4–6 h estimate.
2. Average CPU was 397% of 12 cores; Stage 1 (AnTT interpreting the reference compiler) was 2h29m of the 3h37m.
3. Running the first example used more RAM (~15.9 GiB system-wide) than the whole bootstrap (~11.8 GiB) and added ~9 GB of disk.
4. Bootstrap log carried 146 `skipped …` lines, float/math `not compiled: …` lines, and 418 `note: … stays a call …` lines; none were errors and exit status was 0.
5. rustup installer printed unexplained `cargo:rerun-if-env-changed=CFLAGS_…` lines (binary checksum verified fine).
6. README's `rustup target add` step relies on rustup auto-installing the pinned toolchain, which rustup now warns is deprecated.
