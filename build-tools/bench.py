#!/usr/bin/env python3
"""bench.py INPUT RATTLE_BIN RUST_BIN [RUNS] — runs each binary RUNS times (default 5) on INPUT,
interleaved, checks identical stdout and exit code, prints median wall time and MB/s for each."""
import subprocess, sys, time, statistics, hashlib, os
inp, rattle, rust = sys.argv[1:4]
runs = int(sys.argv[4]) if len(sys.argv) > 4 else 5
size = os.path.getsize(inp)
res = {"rattle": [], "rust": []}
outs = {}
for i in range(runs):
    for name, binary in (("rattle", rattle), ("rust", rust)):
        with open(inp, "rb") as f:
            t = time.perf_counter()
            p = subprocess.run([binary], stdin=f, stdout=subprocess.PIPE)
            dt = time.perf_counter() - t
        res[name].append(dt)
        outs.setdefault(name, (p.returncode, hashlib.sha256(p.stdout).hexdigest(), len(p.stdout)))
same = outs["rattle"] == outs["rust"]
print(f"input {inp}: {size} bytes; outputs identical: {same} (exit, sha256[:12], bytes) rattle={outs['rattle'][0]},{outs['rattle'][1][:12]},{outs['rattle'][2]} rust={outs['rust'][0]},{outs['rust'][1][:12]},{outs['rust'][2]}")
for name in ("rattle", "rust"):
    m = statistics.median(res[name])
    print(f"{name:6s} runs(s)={' '.join(f'{x:.3f}' for x in res[name])} median={m:.3f}s throughput={size/m/1e6:.1f} MB/s")
r = statistics.median(res["rattle"]) / statistics.median(res["rust"])
print(f"rattle/rust median time ratio: {r:.2f}x")
