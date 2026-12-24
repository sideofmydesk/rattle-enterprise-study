# Differential check for the spaced-card fix. For random synthetic text (with planted Luhn-valid cards,
# plain and spaced), checks byte for byte that
#   new[i] == '*' if (old[i] == '*' or spaced_mask(i)) else old[i]
# where old/new are the egress-scrubber binaries before/after the fix and spaced_mask is written here
# straight from specs/Lib.antt. So the fix only adds masking, and adds exactly the spec's.
import random, subprocess, sys, json
OLD = "bazel-bin/builds/egress-scrubber/scrub"; NEW = "bazel-bin/gaps/spaced-cards/scrub"
def dig(b): return 48 <= b <= 57
def byte(w, i): return w[i] if 0 <= i < len(w) else 0
def card_char(w, p): return dig(byte(w, p)) or (p >= 1 and byte(w, p) in (32, 45) and dig(byte(w, p-1)) and dig(byte(w, p+1)))
def left(w, i, cap):
    n = 0
    while n < cap and n < i and card_char(w, i-n-1): n += 1
    return n
def right(w, i, cap):
    n = 0
    while n < cap and card_char(w, i+n): n += 1
    return n
def digits_in(w, p, n): return sum(1 for j in range(n) if dig(byte(w, p+j)))
def dbl(d): return d*2-9 if d >= 5 else d*2
def sluhn(w, p, n, d):
    s = 0
    for j in range(n):
        b = byte(w, p+j)
        if dig(b):
            s += dbl(b-48) if d % 2 == 0 else b-48
            d = max(d-1, 0)
    return s % 10 == 0
def spaced_mask(w, i):
    if not dig(byte(w, i)): return False
    l, r = left(w, i, 40), right(w, i, 40)
    D = digits_in(w, i-l, l+r)
    return 13 <= D <= 19 and sluhn(w, i-l, l+r, D) and digits_in(w, i-l, l) >= 6 and digits_in(w, i, r) >= 5
def luhn_card(n, rng):
    ds = [rng.randint(0, 9) for _ in range(n-1)]
    for c in range(10):
        full = ds + [c]
        s = sum((dbl(x) if (len(full)-k) % 2 == 0 else x) for k, x in enumerate(full))
        if s % 10 == 0: return "".join(map(str, full))
def spaced(card, rng):
    out = []
    for k, ch in enumerate(card):
        if k and rng.random() < 0.3: out.append(rng.choice(" -"))
        out.append(ch)
    return "".join(out)
def line(rng):
    parts = []
    for _ in range(rng.randint(1, 6)):
        t = rng.random()
        if t < 0.25: parts.append(spaced(luhn_card(rng.randint(13, 19), rng), rng))
        elif t < 0.35: parts.append(luhn_card(rng.randint(13, 19), rng))
        elif t < 0.55: parts.append(" ".join(str(rng.randint(0, 99999)) for _ in range(rng.randint(1, 5))))
        elif t < 0.65: parts.append("%03d-%02d-%04d" % (rng.randint(0, 999), rng.randint(0, 99), rng.randint(0, 9999)))
        else: parts.append("".join(rng.choice("abc XYZ-.:1234567890  ") for _ in range(rng.randint(1, 30))))
    return rng.choice([" ", "  ", "-", ", ", ""]).join(parts)
rng = random.Random(5); docs = int(sys.argv[1]) if len(sys.argv) > 1 else 200
stats = dict(docs=docs, bytes=0, old_masked=0, new_masked=0, added_by_spaced=0, mismatches=0)
for _ in range(docs):
    w = ("\n".join(line(rng) for _ in range(100)) + "\n").encode()
    old = subprocess.run([OLD], input=w, capture_output=True).stdout
    new = subprocess.run([NEW], input=w, capture_output=True).stdout
    stats["bytes"] += len(w)
    for i in range(len(w)):
        sp = spaced_mask(w, i)
        want = 42 if (old[i] == 42 or sp) else old[i]
        if new[i] != want: stats["mismatches"] += 1
        stats["old_masked"] += old[i] == 42 and w[i] != 42
        stats["new_masked"] += new[i] == 42 and w[i] != 42
        stats["added_by_spaced"] += sp and old[i] != 42
print(json.dumps(stats)); json.dump(stats, open("gaps/spaced_diff.json", "w"), indent=1)
