"""Differential test: random inputs through the binary and the oracle. fuzz.py BINARY ORACLE N SEED"""
import random, subprocess, sys
binary, oracle, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rng = random.Random(seed)
cards = ["4111111111111111", "5555555555554444", "378282246310005", "6011111111111117", "4012888888881881"]
def piece():
    r = rng.random()
    if r < 0.25: return "".join(rng.choice("0123456789") for _ in range(rng.randint(1, 22)))
    if r < 0.35: return rng.choice(cards)
    if r < 0.45: return f"{rng.randint(0,999):03d}-{rng.randint(0,99):02d}-{rng.randint(0,9999):04d}"
    if r < 0.55: return "AKIA" + "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(rng.randint(12, 20)))
    return "".join(rng.choice(" -\nabcAKI0123456789xyz*") for _ in range(rng.randint(0, 6)))
bad = 0
for t in range(n):
    data = "".join(piece() for _ in range(rng.randint(0, 12))).encode()
    a = subprocess.run([binary], input=data, capture_output=True).stdout
    b = subprocess.run([sys.executable, "-I", oracle], input=data, capture_output=True).stdout
    if a != b:
        bad += 1
        if bad <= 3: print("MISMATCH", data, a, b)
print(f"{n} random inputs, {bad} mismatches")
