"""guard_reqs.py RATTLE RUST N [RUNS] — N separate requests (one process each, as the component runs),
a mix of passing and refused heads, interleaved runs; checks both binaries give the same exit codes."""
import subprocess, sys, time, statistics, random
rattle, rust, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
runs = int(sys.argv[4]) if len(sys.argv) > 4 else 5
rng = random.Random(5)
R = b"GET /a HTTP/1.1\r\n"
kinds = [R + b"Host: a\r\nContent-Length: 3\r\n\r\nabc", R + b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n",
         R + b"Content-Length: 5\r\nContent-Length: 6\r\n\r\n", R + b"".join(b"X-%02d: %s\r\n" % (i, b"v" * 70) for i in range(99)) + b"\r\n",
         R + b"Host: a\n\r\n"]
reqs = [rng.choice(kinds) for _ in range(n)]
res, codes = {"rattle": [], "rust": []}, {}
for r in range(runs):
    for name, b in (("rattle", rattle), ("rust", rust)):
        cs = []
        t = time.perf_counter()
        for q in reqs: cs.append(subprocess.run([b], input=q, stdout=subprocess.DEVNULL).returncode)
        res[name].append(time.perf_counter() - t); codes.setdefault(name, cs)
print(f"{n} requests, one process each; same exit codes: {codes['rattle'] == codes['rust']}")
for name in res:
    m = statistics.median(res[name])
    print(f"{name:6s} runs(s)={' '.join(f'{x:.3f}' for x in res[name])} median={m:.3f}s = {n/m:.0f} requests/s")
print(f"rattle/rust median time ratio: {statistics.median(res['rattle'])/statistics.median(res['rust']):.2f}x")
