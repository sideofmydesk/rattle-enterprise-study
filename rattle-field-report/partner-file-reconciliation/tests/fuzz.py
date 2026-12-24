"""Differential test against the oracle. fuzz.py BINARY ORACLE N SEED"""
import random, subprocess, sys
binary, oracle, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rng = random.Random(seed)
refs = ["A1", "A2", "A3", "B-7", "x.y:z/1", "A1 ", "", "A\"", "a1"]
def cents():
    return rng.choice(["0", "1", "100", "250", "18446744073709551609", "9223372036854775808", "x", "", "-1", "1 2"]) if rng.random() < 0.15 else str(rng.choice([0, 1, 100, 250, 999]))
def row(k): return f"{k} {rng.choice(refs) if rng.random() < 0.1 else rng.choice(refs[:5])} {cents()}"
def case():
    led = [row("L") for _ in range(rng.randint(0, 4))]
    if rng.random() < 0.05: led.append("L bad")
    ps = [row("P") for _ in range(rng.randint(0, 6))]
    if rng.random() < 0.5:  # a near-valid trailer
        good = [p for p in ps if len(p.split(" ")) == 3 and p.split(" ")[2].isdigit()]
        tot = sum(int(p.split(" ")[2]) for p in good)
        cnt = len(ps) + rng.choice([0, 0, 0, 1, -1])
        tr = f"T {max(cnt, 0)} {tot + rng.choice([0, 0, 0, 1])}"
    else:
        tr = rng.choice(["T 0 0", "T 1 100", "T x 1", "T 1", ""])
    lines = led + ps + [tr]
    if rng.random() < 0.05: lines.append(rng.choice(["P A1 1", "T 0 0", ""]))
    if rng.random() < 0.05: rng.shuffle(lines)
    end = "\n" if rng.random() < 0.95 else ""
    return ("\n".join(lines) + end).encode()
bad, seen = 0, {}
for t in range(n):
    data = case()
    a = subprocess.run([binary], input=data, capture_output=True)
    b = subprocess.run([sys.executable, "-I", oracle], input=data, capture_output=True)
    seen[a.returncode] = seen.get(a.returncode, 0) + 1
    if (a.returncode, a.stdout) != (b.returncode, b.stdout):
        bad += 1
        if bad <= 3: print("MISMATCH", data, a.returncode, b.returncode, a.stdout[-60:], b.stdout[-60:])
print(f"{n} random files, {bad} mismatches; verdicts seen: {dict(sorted(seen.items()))}")
