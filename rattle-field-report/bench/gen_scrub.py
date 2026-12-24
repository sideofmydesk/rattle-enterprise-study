"""Deterministic egress-scrubber input: log lines, about 1 in 20 carrying a card, SSN or key id. gen_scrub.py LINES"""
import random, sys
n = int(sys.argv[1]); rng = random.Random(3)
cards = ["4111111111111111", "5555555555554444", "378282246310005", "6011111111111117"]
out = []
for i in range(n):
    r = rng.random()
    extra = ""
    if r < 0.02: extra = " card=" + rng.choice(cards)
    elif r < 0.035: extra = f" ssn={rng.randint(100,999)}-{rng.randint(10,99)}-{rng.randint(1000,9999)}"
    elif r < 0.05: extra = " key=AKIA" + "".join(rng.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567") for _ in range(16))
    out.append(f"2026-12-21T01:{i % 60:02d}:{i % 59:02d}Z req={i:09d} user=u{rng.randint(1, 99999)} status={rng.choice([200, 200, 404, 500])} bytes={rng.randint(0, 99999)}{extra}")
sys.stdout.write("\n".join(out) + "\n")
