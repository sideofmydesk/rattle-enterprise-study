#!/usr/bin/env python3
"""E1 build-speed harness. Modes: setup (cold builds, untimed), pilot (A->B->A check, untimed), run (the protocol).

One run = flip one line to the other edit (asserting the current text first), then build and time it.
"""
import csv, gzip, json, os, re, subprocess, sys, time

E1 = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(E1)  # the article-snippets Bazel module
CARGO = os.path.expanduser("~/.cargo/bin/cargo")
SPEC = json.load(open(os.path.join(E1, "edits.json")))
ORDER = list(SPEC)  # h1..h5, b1..b5, as in edits.json
WARMUP, TIMED = 2, 20
PROOF = ("RattleTheorem", "RattleVerdict")
LOGS = os.path.join(E1, "logs")


def state(edit):
    path = os.path.join(E1, edit["file"])
    lines = open(path).read().split("\n")
    cur = lines[edit["line"] - 1]
    if cur == edit["A"]:
        return "A"
    if cur == edit["B"]:
        return "B"
    sys.exit(f"ABORT: {path}:{edit['line']} is neither edit A nor edit B: {cur!r}")


def flip(edit):
    path = os.path.join(E1, edit["file"])
    lines = open(path).read().split("\n")
    s = state(edit)
    new = "B" if s == "A" else "A"
    lines[edit["line"] - 1] = edit[new]
    with open(path, "w") as f:
        f.write("\n".join(lines))
    return new


def intervals_union(iv):
    tot, end = 0.0, None
    for s, e in sorted(iv):
        if end is None or s > end:
            tot += e - s; end = e
        elif e > end:
            tot += e - end; end = e
    return tot


def profile_stats(path):
    d = json.load(gzip.open(path, "rt"))
    proof, other, n_proof = [], 0.0, 0
    for e in d["traceEvents"]:
        if e.get("cat") != "action processing":
            continue
        m = e.get("args", {}).get("mnemonic", "")
        s, dur = e.get("ts", 0) / 1e6, e.get("dur", 0) / 1e6
        if m in PROOF:
            proof.append((s, s + dur)); n_proof += 1
        elif m.startswith("Rattle"):
            other += dur
    return intervals_union(proof), other, n_proof


def build_rattle(pid, tag):
    target = f"//e1/programs/{pid}:{SPEC[pid]['target']}"
    prof = os.path.join(LOGS, f"{pid}-{tag}.profile.json.gz")
    cmd = ["bazel", "build", "--disk_cache=", f"--profile={prof}", target]
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    wall = time.perf_counter() - t0
    open(os.path.join(LOGS, f"{pid}-{tag}.rattle.log"), "w").write(p.stdout + p.stderr)
    m = re.search(r"(\d+) processwrapper-sandbox", p.stderr)
    sandboxed = int(m.group(1)) if m else 0
    proof_s, other_s, n_proof = profile_stats(prof)
    ok = p.returncode == 0 and sandboxed > 0 and n_proof > 0 and "disk cache hit" not in p.stderr
    return dict(wall_s=wall, exit=p.returncode, executed=sandboxed, proof_actions=n_proof,
                proof_s=proof_s, rattle_other_s=other_s, ok=ok)


def build_cargo(pid, tag):
    cwd = os.path.join(E1, "twins", pid)
    t0 = time.perf_counter()
    p = subprocess.run([CARGO, "build"], cwd=cwd, capture_output=True, text=True)
    wall = time.perf_counter() - t0
    open(os.path.join(LOGS, f"{pid}-{tag}.cargo.log"), "w").write(p.stdout + p.stderr)
    crate = re.search(r'^name\s*=\s*"([^"]+)"', open(os.path.join(cwd, "Cargo.toml")).read(), re.M).group(1)
    compiled = f"Compiling {crate} " in p.stderr
    return dict(wall_s=wall, exit=p.returncode, executed=int(compiled), proof_actions="",
                proof_s="", rattle_other_s="", ok=p.returncode == 0 and compiled)


def disk_used():
    st = os.statvfs("/")
    used = (st.f_blocks - st.f_bfree) * st.f_frsize
    return 100.0 * used / (used + st.f_bavail * st.f_frsize)


def one(pid, tool, tag):
    if disk_used() >= 85.0:
        sys.exit(f"ABORT: disk at {disk_used():.2f}% (stop line 85%)")
    edit = SPEC[pid][tool]
    new = flip(edit)
    r = (build_rattle if tool == "rattle" else build_cargo)(pid, tag)
    r["edit_after"] = new
    return r


def main():
    mode = sys.argv[1]
    os.makedirs(LOGS, exist_ok=True)
    if mode == "setup":  # cold build of every program at edit A; untimed
        for pid in ORDER:
            for tool in ("rattle", "cargo"):
                assert state(SPEC[pid][tool]) == "A", (pid, tool)
            r = subprocess.run(["bazel", "build", "--disk_cache=", f"//e1/programs/{pid}:{SPEC[pid]['target']}"],
                               cwd=ROOT, capture_output=True, text=True)
            c = subprocess.run([CARGO, "build"], cwd=os.path.join(E1, "twins", pid), capture_output=True, text=True)
            print(pid, "rattle", r.returncode, "cargo", c.returncode, flush=True)
            if r.returncode or c.returncode:
                sys.exit(r.stderr[-3000:] + c.stderr[-3000:])
        return
    if mode == "pilot":  # A->B->A once per program and tool; untimed, not in raw.csv
        for pid in ORDER:
            for tool in ("rattle", "cargo"):
                for k in ("pilotB", "pilotA"):
                    r = one(pid, tool, k)
                    print(pid, tool, k, r["edit_after"], f"{r['wall_s']:.2f}", r["ok"], r["executed"], flush=True)
                    if not r["ok"]:
                        sys.exit("pilot failed")
        return
    if mode == "run":
        out = os.path.join(E1, "raw.csv")
        assert not os.path.exists(out), "raw.csv exists"
        cols = ["program", "tool", "phase", "run", "edit_after", "wall_s", "proof_s", "rattle_other_s",
                "proof_actions", "executed", "exit", "ok", "loadavg1", "started_utc"]
        with open(out, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
            for pid in ORDER:
                for tool in ("rattle", "cargo"):
                    assert state(SPEC[pid][tool]) == "A", (pid, tool)
                runs = [("warmup", i) for i in range(1, WARMUP + 1)] + [("timed", i) for i in range(1, TIMED + 1)]
                for phase, i in runs:
                    for tool in ("rattle", "cargo"):  # interleaved: Rattle then cargo, every run
                        started = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
                        la = os.getloadavg()[0]
                        r = one(pid, tool, f"{phase}{i:02d}")
                        row = dict(program=pid, tool=tool, phase=phase, run=i, loadavg1=f"{la:.2f}",
                                   started_utc=started, **r)
                        for k in ("wall_s", "proof_s", "rattle_other_s"):
                            if isinstance(row[k], float):
                                row[k] = f"{row[k]:.4f}"
                        w.writerow(row); f.flush()
                        print(pid, tool, phase, i, row["wall_s"], row["proof_s"], row["ok"], flush=True)
                for tool in ("rattle", "cargo"):
                    assert state(SPEC[pid][tool]) == "A", (pid, tool, "should end at A")
        return
    sys.exit("mode?")


if __name__ == "__main__":
    main()
