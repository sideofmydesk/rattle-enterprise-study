"""gen_recon.py OUT LEDGER ROWS — a file with LEDGER ledger lines and ROWS partner rows (about 90% match,
some cents differ, a few duplicates and malformed rows), and a correct trailer."""
import sys, random
out, nl, nr = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
rng = random.Random(9)
led = [(f"INV-{i:07d}", rng.randrange(1, 10**7)) for i in range(nl)]
rows, total = [], 0
for i in range(nr):
    r = rng.random()
    if r < 0.01: rows.append("P INV-x bad"); continue
    ref, c = led[rng.randrange(nl)] if r < 0.95 else (f"NEW-{i:07d}", rng.randrange(1, 10**7))
    if rng.random() < 0.05: c += 1
    rows.append(f"P {ref} {c}"); total += c
with open(out, "w") as f:
    f.write("".join(f"L {r} {c}\n" for r, c in led) + "".join(x + "\n" for x in rows) + f"T {nr} {total}\n")
