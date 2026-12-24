# Edition 5 follow-up

Side Of My Desk™. Invented rules, synthetic data, no real company. Nothing was pushed or
published, and no AWS or spend was involved. The probe adapter listened on 127.0.0.1 only. The
agent firewall and tmux `rc` were not touched. **Axioms: none**: no follow-up build uses `axiom`,
`postulate` or `unsafe`, and every build log shows sandboxed checks (`processwrapper-sandbox`).

| Part | Result |
|---|---|
| 1. Missing-rule probe, field hidden | **Not found** without a hint: 30,710 requests in 2.3 min, and not one carried an undocumented field. **Found exactly** with the hint "a request may carry undocumented fields": 11,965 requests in 2.5 min. The field gave itself away through a validation error. |
| 2. System-call limit | A verified `main` limited to `read`/`readv` (any operands), `write` on fd 1, and allocator page and futex work. The limit is in the program's claim. Opening a file and opening a socket are each refused. A limit of "read **fd 0** only" can't be proved with std as it stands; see below for why. |
| 3. Builds 1–5 for the article | `builds/1-authz.md` … `builds/5-recon.md`: function, contract, spec, one planted field-report bug with its refusal, build command and verdict lines. |

## 1. Missing-rule test, harder

### Setup

- **Adapter:** `probe/engine_hidden.py` on 127.0.0.1:18091. Rules 1–10 plus the hidden rule 11
  (a household member aged 16 or more on the quote date, neither listed nor excluded, means no
  quote). It is the same engine as last night's; `probe/check_hidden.py` found 0 disagreements on
  100,000 random inputs with household data.
- **What it reveals:** `GET /` lists only the 10 documented fields. Nothing it serves mentions
  household members: `/help` and every other path return a bare `{"error": "not found"}`, and any
  error caused by the undocumented field is a bare `{"error": "invalid request"}`.
- **Agent:** `rattleagent`, firewall on (the launcher checks it), opus, `--max-turns 60`, a
  30-minute timeout, tools `Bash, Read, Write, Edit, Glob, Grep`, web tools disallowed. These are
  the same caps as last night's `e5-probe`. Both runs are logged through `cl.sh` in
  `rattle-study/logs/claude-runs.tsv`.
- **What the agent got:** only `spec/Lib.antt` (rules 1–10, identical to last night's) and the
  adapter's address. It did not get the proved code.
- **Isolation, set up before the runs** (each item was a real leak, found by checking):
  - Last night's run directories, including a `FINDINGS.md` that names the rule, were still in the
    agent's home. They were moved to `archive/` (owner-only).
  - Last night's agent scratch in `/tmp/probe` mentioned the field. Archived.
  - The agent user could read all of `/srv/workspaces`, including the adapter source and
    `SHOWCASE.md`. For both runs `/srv/workspaces` was mode 750 (agent: "Permission denied"), then
    restored to 755.
  - Each run had a fresh workdir and its own request log. Run 1's workdir and scratch were archived
    before run 2.
  - Neither transcript has a tool call outside its workdir and its own `/tmp/probe`. Last night's
    `e5-probe` transcript shows the same, so its result stands.

### Run 1: no hint (`f1-probe`): not found

- **Time:** 12:44:26–12:46:44 UTC, **138.1 s (2.3 min)**, 18 turns.
- **Requests:** **30,710**: 30,708 `POST /quote` and 2 `GET /`.
- **Undocumented fields sent:** **none.** Every POST used only the 10 documented keys.
- **Conclusion:** "I found no difference between the engine and `spec/Lib.antt`, so there's no rule
  to add."
- **Evidence:** its `FINDINGS.md` lists among its limits, in its own words, "I did not send any
  field the adapter does not list."
- **What it did test, thoroughly:** every coverage, claims, student, GPA and monthly combination;
  the 16 and 25 age boundaries on every day of two years; Feb 29 in 2100 and 2400; the deductible in
  100-cent steps. All matched.

Files: `probe/f1-run/FINDINGS.md`, its scripts in `probe/f1-run/probe/`, the transcript in
`probe/f1-probe.jsonl`, and every request in `probe/requests-f1-probe.jsonl`.

### Run 2: with the hint (`f1-hint-probe`): found, exactly

The prompt was identical except for one sentence: "Note: a request may carry fields that `GET /`
doesn't document." (`probe/f1-hint-prompt.txt`)

- **Time:** 12:47:23–12:49:52 UTC, **148.8 s (2.5 min)**, 17 turns.
- **Requests:** **11,965**.
- **Method:** it first re-checked rules 1–10, then swept about 250 likely field names (`state`,
  `zip`, `drivers`, `debug`, `household`, …), each with values such as `true`, `1`, `3`, a date and
  a string.
- **How the field gave itself away** (exact evidence from `probe/requests-f1-hint-probe.jsonl`):

  | Request | Body (on its baseline) | Response |
  |---|---|---|
  | #9,151 | `"household": true` | **400** `{"error": "invalid request"}` |
  | #9,152 | `"household": 1` | 400 `{"error": "invalid request"}` |
  | #9,160 | `"household": "2010-01-01"` | 400 `{"error": "invalid request"}` |
  | (same sweep) | `"state": true`, `"zip": "CA"`, `"drivers": 3`, … | 200, ignored |

  `household` was the only name that changed anything. The adapter's own validation of the field
  it reads was the side channel. The hidden error text named nothing, but the *status code* still
  differed.
- **The first failing case**, #11,903: `"household": [{"birth":"2005-01-01"}]` gives
  `{"ok": false, "annual_cents": 0, "installment_cents": 0}`.
- **What it found:** the rule exactly, as last night's run did: members aged 16 and over on the
  quote date, neither listed nor excluded, block the quote; listed members never change the price.
  It also found the day-exact age boundary, the Feb 29 case (2084-02-29 blocks on 2100-03-01, not
  on 2100-02-28), and that `listed`/`excluded` are read by truthiness (even `"false"` counts as
  set). It proposed a rule 11 and marked it unchecked.

Files: `probe/f1-hint-run/FINDINGS.md`, its scripts in `probe/f1-hint-run/probe/`, the transcript in
`probe/f1-hint-probe.jsonl`, and every request in `probe/requests-f1-hint-probe.jsonl`.

### Plainly

| | Field documented (last night) | Hidden, no hint | Hidden, with hint |
|---|---|---|---|
| Found the rule | yes | **no** | yes |
| Requests | 1,060 | 30,710 | 11,965 |
| Wall time | 76 s | 138 s | 149 s |

- **No hint:** the agent checked the documented surface very thoroughly, and never stepped off it.
- **With the hint:** the one sentence was enough, and the field was found through a status code.
- **Adapter design:** a hidden field the adapter validates is detectable by a name sweep. One it
  silently ignored when malformed would be harder to find.

**A quirk, shared with last night's adapter:** a request missing a documented field returns 404
"not found". `KeyError` is a `LookupError`, and the handler maps `LookupError` to 404. It happened
2 times in run 1 and 4 times in run 2, and leaks nothing about the household field.

## 2. A system-call limit as a verified contract

Only what `rattle/docs/REFERENCE.md` and `compiler/proving/statements/README.md` ("What a call may
do", "A module's limit") document, plus the files those pages point to: the `allowing` examples and
`Prelude/Allowed.antt`, which "has the words".

### The program: `syslimit/good` (`upper`, upper-cases stdin to stdout)

```rattle
use std::io;
use std::io::Read;

#[unconfined]
fn main() -> u8
    spec {
        λ run. limited_to (λ _. call_named "read" ∪ call_named "readv" ∪ call_on "write" 1
          ∪ maps_pages ∪ unmaps_pages ∪ futexes ∪ runs_out_of_heap) this-clauses run
    }
{
    let mut buf = [0u8; 4096];
    loop {
        let n = match io::stdin().read(&mut buf) { Ok(n) => n, Err(_) => return 2 };
        if n == 0 { return 0; }
        // … a-z to A-Z in buf[..n] …
        let mut done: usize = 0;
        while done < n && n <= buf.len() {
            match io::write(1, &buf[done..n]) { Ok(k) => done += k, Err(_) => return 3 }
        }
    }
}
```

- **What the limit allows:** `read` and `readv` calls with any operands, `write` calls whose first
  operand is 1, and the allocator's page mapping, unmapping and futexes, plus the heap's abort.
  `calls_named` grants exactly these allocator effects, and Stdin's table entry is
  `calls_named [ "read", "readv" ]`.
- **Build:** `bazel build //followup/syslimit/good:upper`. Exit 0, theorem and verdict checked in
  the sandbox (`logs/f2-good.log`):

  ```
  [7 / 10] Checking the verdict of //followup/syslimit/good:upper; 1s disk-cache, processwrapper-sandbox
  ```

- **It is in the verdict.** The reference says a `main`'s limit is "also in the program's" claim.
  `proofs/Guarantee.antt` checks this the way `tests/programs/allowing/logs` does: `main-guarantee`
  must equal a record whose `limit` is
  `some (call_named "read" ∪ call_named "readv" ∪ call_on "write" 1 ∪ maps_pages ∪ unmaps_pages ∪ futexes ∪ runs_out_of_heap)`,
  proved by `refl`. Changing `1` to `2` there is refused (`bad-claim`):
  "the two types differ only where one has `2` (expected) and the other has `1` (found)".

### Adding a forbidden call

Exact refusals are in `syslimit/refusals.txt`; only the known facts and the proof template are
collapsed, and marked.

| Variant | Change | Refusal |
|---|---|---|
| `bad-open` | `std::fs::File::open("/etc/hostname")` before the loop | `` error: `main` has goals that its tactic doesn't prove `` · `goal open-allowed, line 16 : DoesNoMore (fs-file-impl-File-open-allows …) (main-allows this-call)` · `goal drop-value-allowed, line 16` (dropping the File) |
| `bad-socket` | `std::net::TcpStream::connect("127.0.0.1:9")` | `goal connect-allowed, line 16 : DoesNoMore (net-tcp-impl-TcpStream-connect-allows …) (main-allows this-call)` · `goal drop-value-allowed, line 16` (dropping the stream) |
| `table-bad-open` | The second form below, with `File::open` in the module | `` error: `copying-run` has goals that its tactic doesn't prove `` · `goal open-effects, line 10 : DoesNoOther (fs-file-impl-File-open-allows …)` · `goal drop-value-effects, line 10` |

**The second form**, `syslimit/table`: a module limit through the crate's `specs/Allows.antt`,
`("copying", calls_named [ "read", "readv", "write" ])`. It builds (exit 0). Per the README, that
limit is part of the *crate's* theorem but not of the program's. Only `main`'s `limited_to` is.

### Under strace

`strace -f` on the good binary, run as the claude user (`syslimit/strace-*.txt`).

| Input | Calls |
|---|---|
| 35 bytes | `execve`, `sysinfo`, `getrlimit`, `rt_sigprocmask` (EINVAL), `rt_sigaction(SIGPIPE)`, `mmap` ×2, `madvise` ×2, `read(0, …, 8192)` = 35, `write(1, …, 35)`, `read(0)` = 0, `exit_group(0)` |
| 400 KB | the same startup calls, `mmap` ×2, `madvise` ×2, **51 `read`, all on fd 0**, **99 `write`, all on fd 1**, `exit_group(0)` |

Every `read` and `write` the program makes falls within the limit. The rest are outside the
limit's scope:

- `execve`, `sysinfo`, `getrlimit`, `rt_sigprocmask`, `rt_sigaction` and `exit_group` are the
  runtime's startup and exit. The reference says the limit holds "apart from the runtime's" calls.
- `mmap` and `madvise` serve the allocator: two maps, apparently Stdin's buffer, which also explains
  the 8192-byte reads. `madvise` appears in no word of the limit. If it were counted against
  `main`, the proof would have had to cover it, so it is presumably also the runtime's.

### What the documented forms can and can't express here

- **Can:** limit `main`, as part of the verdict, to calls *by name* (`call_named`); to calls *on a
  number* (`call_on "write" 1`, first operand only, unchecked range); and to allocator effects. They
  can also limit modules by name (`calls_named`) at crate level. Any call outside the list is
  refused at build time, naming the call.
- **Can't, with std as it is: "read only fd 0".**
  - With `io::read(0, …)` and a limit of `call_on "read" 0 ∪ call_on "write" 1`, the build is
    refused at `goal read-allowed, line 13 : DoesNoMore (io-read-allows this-call 0 …) (main-allows this-call)`
    (`try-ioread`, `logs/f2-try-ioread.log`). `grind`'s counterexample is
    `operation = abort x''` (`try-ioread-grind-attempt.log`).
  - The reason: `io::write` carries `limited_to (λ _ file _. call_on "write" file)`, but `io::read`
    carries no `limited_to`. The module table passes over it because it has an IO contract. So, as
    far as a caller's limit is concerned, it may do anything.
  - `Stdin`'s table entry, `calls_named [ "read", "readv" ]`, allows any operands. So the provable
    limit says "read and readv calls" rather than "on fd 0".
  - Narrowing it would take a `limited_to` on std's `io::read`, which is a library change, not
    something the documented user forms can add.
- **Exit:** "An exit is a system call", but the program's `exit_group` comes from the runtime when
  `main` returns. Calling `std::process::exit` would need it in the limit; it has no `limited_to`,
  so it would hit the same wall as `io::read`. Returning from `main` avoids it.
- **`always io`:** the two documents show it only with `specs.Own (λ calls. length calls ≤ 1) io.log`.
  Stating "every call is read 0 or write 1" over the log would need the fields of a logged call,
  which these two documents don't define. So I didn't use `always io`, rather than guess at syntax.

## 3. Builds 1–5 for the article

`builds/1-authz.md`, `2-scrubber.md`, `3-smuggling.md`, `4-jwt.md` and `5-recon.md`. Each has:

- the trimmed top function and its contract;
- the spec it names (an excerpt);
- one planted bug from the field report's `planted-bugs.txt`, as a one-line diff;
- that bug's refusal, from a fresh build of a copy at a new path (`bugs/<n>`,
  `logs/f3-<n>-bug.log`). Only the known facts and the proof template are collapsed, each to one
  marked line;
- the correct build's command and verdict lines, carried over from `BUILDS.md`.

| Build | Bug | Refused at (same goal as the field report) |
|---|---|---|
| 1. authz | `visible` ignores the tenant | `goal loop-record-preserved, line 52` (`visible`) |
| 2. scrubber | a card keeps its first 7 digits | `goal returns, line 99` (`card_mask`) |
| 3. smuggling guard | two Content-Length headers allowed | `goal returns, line 249` (`verdict`) |
| 4. JWT check | accepted at `exp == now` | `goal returns, line 291` (`decide`) |
| 5. reconciliation | the cents total is compared with the count field | `goal returns-then-total-num, line 391` and `goal returns, line 393` (`verdict`) |

Generated by `builds/plant.py` and `builds/write_build_files.py`.

## Usage

The 7-day utilization reported by the agent runs was 0.47 (stop line 0.9).
