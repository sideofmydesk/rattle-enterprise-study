"""Differential test against the oracle. fuzz.py BINARY ORACLE N SEED"""
import random, subprocess, sys
binary, oracle, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rng = random.Random(seed)
toks = ["api", "read", "write", "api", "read", "admin", "https://idp.x", "r:w", "x-y_z.1", "API"]
def tok(): return rng.choice(toks) if rng.random() < 0.995 else rng.choice(["", "a b", "a,b", "é", "a\"", "a=b"])
def lst(): return ",".join(tok() for _ in range(rng.randint(1, 4))) if rng.random() < 0.995 else rng.choice(["", ",", "a,", ",a", "a,,b"])
def num(): return str(rng.choice([0, 5, 10, 11, 1000, rng.randrange(20), 18446744073709551609, 18446744073709551610, 10**19])) if rng.random() < 0.99 else rng.choice(["", "1a", "-1", "+1", " 1"])
def line(fields):
    fs = [f"{k}={v()}" for k, v in fields]
    if rng.random() < 0.01: rng.shuffle(fs)
    if rng.random() < 0.01: fs.pop()
    sep = " " if rng.random() < 0.995 else rng.choice(["  ", "\t", ""])
    return sep.join(fs)
def near():
    """A valid input, then sometimes one field nudged: exercises verdicts 0 and 2-6."""
    now = rng.randrange(1, 10**12); exp = now + rng.choice([1, 600, 0, -1]); nbf = now - rng.choice([0, 5, -1])
    auds = [rng.choice(toks) for _ in range(rng.randint(1, 4))]
    need = [rng.choice(toks) for _ in range(rng.randint(1, 3))]
    have = need + [rng.choice(toks) for _ in range(rng.randint(0, 3))]
    if rng.random() < 0.2: have = have[1:] or ["zz"]
    rng.shuffle(have)
    iss = rng.choice(toks); ciss = iss if rng.random() < 0.85 else rng.choice(toks)
    caud = rng.choice(auds) if rng.random() < 0.85 else rng.choice(toks)
    p = f"now={now} iss={iss} aud={','.join(auds)} scope={','.join(need)}"
    c = f"exp={max(exp, 0)} nbf={max(nbf, 0)} iss={ciss} aud={caud} scope={','.join(have)}"
    return (p + "\n" + c + "\n").encode()
def case():
    if rng.random() < 0.5: return near()
    p = line([("now", num), ("iss", tok), ("aud", lst), ("scope", lst)])
    c = line([("exp", num), ("nbf", num), ("iss", tok), ("aud", tok), ("scope", lst)])
    data = (p + "\n" + c + ("\n" if rng.random() < 0.95 else "") + ("" if rng.random() < 0.97 else "x\n")).encode()
    return data
bad, seen = 0, {}
for t in range(n):
    data = case()
    a = subprocess.run([binary], input=data, capture_output=True)
    b = subprocess.run([sys.executable, "-I", oracle], input=data, capture_output=True)
    seen[a.returncode] = seen.get(a.returncode, 0) + 1
    if (a.returncode, a.stdout) != (b.returncode, b.stdout):
        bad += 1
        if bad <= 3: print("MISMATCH", data, a.returncode, b.returncode)
print(f"{n} random inputs, {bad} mismatches; verdicts seen: {dict(sorted(seen.items()))}")
