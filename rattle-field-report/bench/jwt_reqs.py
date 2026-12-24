"""jwt_reqs.py RATTLE RUST N [RUNS] — N separate small inputs, one process each, interleaved runs."""
import subprocess, sys, time, statistics, random
rattle, rust, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
runs = int(sys.argv[4]) if len(sys.argv) > 4 else 5
P = b"now=1700000000 iss=https://idp.example aud=api,admin scope=read,write\n"
C = b"exp=1700000600 nbf=1699999000 iss=https://idp.example aud=api scope=openid,read,write\n"
kinds = [P + C, P + C.replace(b"exp=1700000600", b"exp=1"), P + C.replace(b"aud=api", b"aud=x"), P + C[:-1]]
rng = random.Random(5); reqs = [rng.choice(kinds) for _ in range(n)]
res, codes = {"rattle": [], "rust": []}, {}
for r in range(runs):
    for name, b in (("rattle", rattle), ("rust", rust)):
        cs = []; t = time.perf_counter()
        for q in reqs: p = subprocess.run([b], input=q, capture_output=True); cs.append((p.returncode, p.stdout))
        res[name].append(time.perf_counter() - t); codes.setdefault(name, cs)
print(f"{n} inputs, one process each; same exit codes and output: {codes['rattle'] == codes['rust']}")
for name in res:
    m = statistics.median(res[name])
    print(f"{name:6s} runs(s)={' '.join(f'{x:.3f}' for x in res[name])} median={m:.3f}s = {n/m:.0f} checks/s")
print(f"rattle/rust median time ratio: {statistics.median(res['rattle'])/statistics.median(res['rust']):.2f}x")
