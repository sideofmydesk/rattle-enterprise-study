#!/usr/bin/env python3
"""The retention binary vs a Python reference of the same rules on 100,000 synthetic records."""
import random, subprocess, sys
R = random.Random(7); today = 20000; n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
PERIOD = {1: 90, 2: 2555, 3: 3650, 4: 30}
def keep(cat, end, hold, erase):
    if hold or cat not in PERIOD: return True
    return not (end + PERIOD[cat] < today or (erase and cat == 4))
lines = [str(today)]; want = []
for i in range(n):
    cat = R.choice([1, 2, 3, 4, 4, 0, 5]); p = PERIOD.get(cat, 0)
    end = max(0, today - p + R.choice([-2, -1, 0, 1, 2, R.randrange(-5000, 5000)]))   # near the edge, and anywhere
    if R.random() < 0.01: end = R.choice([4294967295, 4294967295 - 10, 4294967290])   # near u32 max
    hold, erase = R.random() < 0.1, R.random() < 0.2
    lines.append(f'{1000000 + i} {cat} {end} {int(hold)} {int(erase)}')
    if not keep(cat, end, hold, erase): want.append(str(1000000 + i))
open('records.txt', 'w').write('\n'.join(lines) + '\n')
r = subprocess.run(['bin/retention'], input=open('records.txt', 'rb').read(), capture_output=True)
got = r.stdout.decode().split()
print('records', n, 'exit', r.returncode, 'purged (binary)', len(got), 'purged (reference)', len(want), 'identical', got == want)
