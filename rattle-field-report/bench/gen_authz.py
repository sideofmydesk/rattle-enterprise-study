"""Deterministic authz input: caller 7, NRULES (default 64) rules over tenants 1..9 and resources 1..40, N records."""
import random, sys
n = int(sys.argv[1]); nrules = int(sys.argv[2]) if len(sys.argv) > 2 else 64; random.seed(1)
out = ["C 7"]
for _ in range(nrules):
    out.append(f"{random.choice('AAD')} {random.randint(1, 9)} {random.randint(1, 40)}")
for i in range(n):
    out.append(f"R {random.randint(1, 9)} {random.randint(1, 40)} record-{i:08d}-payload-abcdefghij")
sys.stdout.write("\n".join(out) + "\n")
