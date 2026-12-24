# Speed of the one-pass recon against the original and the plain-Rust twin; outputs must be identical.
import subprocess, sys, time, hashlib, statistics, json
bins = dict(old=sys.argv[1], onepass=sys.argv[2], rust=sys.argv[3]); res = {}
for inp in sys.argv[4:]:
    data = open(inp, "rb").read(); outs = {}; times = {k: [] for k in bins}
    for rep in range(5):
        for k, b in bins.items():
            t = time.perf_counter(); p = subprocess.run([b], input=data, capture_output=True); times[k].append(time.perf_counter() - t)
            outs[k] = (p.returncode, hashlib.sha256(p.stdout).hexdigest()[:12])
    med = {k: statistics.median(v) for k, v in times.items()}
    res[inp.split("/")[-1]] = dict(bytes=len(data), identical=len(set(outs.values())) == 1, outputs=outs, median_s={k: round(v, 4) for k, v in med.items()},
        old_over_onepass=round(med["old"] / med["onepass"], 2), onepass_over_rust=round(med["onepass"] / med["rust"], 2))
print(json.dumps(res, indent=1)); json.dump(res, open("gaps/onepass_bench.json", "w"), indent=1)
