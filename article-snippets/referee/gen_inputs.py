#!/usr/bin/env python3
"""100,000 synthetic applications for the CI referee: half uniform, half near the rules' boundaries
(16th/25th birthdays, Feb 29, deductible 100000, GPA 29-31, 0-2 claims). Seeded; writes inputs.txt."""
import random, sys
R = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 6); n = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
def leap(y): return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
def dim(y, m): return [31, 29 if leap(y) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
out = []
for i in range(n):
    qy = R.randrange(1990, 2110); qm = R.randrange(1, 13); qd = R.randrange(1, dim(qy, qm) + 1)
    if i % 2 == 0:   # uniform
        by = qy - R.randrange(0, 60); bm = R.randrange(1, 13); bd = R.randrange(1, dim(by, bm) + 1)
        ded = R.randrange(0, 200001); gpa = R.randrange(0, 41); claims = R.randrange(0, 4)
    else:            # near a boundary
        age = R.choice([15, 16, 17, 24, 25, 26]); by = qy - age
        k = R.random()
        if k < 0.25: bm, bd = qm, qd                                  # birthday today
        elif k < 0.5: bm, bd = (qm, qd + 1) if qd < dim(by, qm) else (qm % 12 + 1, 1)   # birthday tomorrow (approx.)
        elif k < 0.75 and leap(by): bm, bd = 2, 29                    # Feb 29 birthday
        else: bm = R.randrange(1, 13); bd = R.randrange(1, dim(by, bm) + 1)
        if bm == 2 and bd == 29 and not leap(by): bd = 28
        if bd > dim(by, bm): bd = dim(by, bm)
        if k >= 0.5 and k < 0.75 and leap(by): qm, qd = R.choice([(2, 28), (3, 1), (2, 29) if leap(qy) else (3, 1)])
        ded = R.choice([0, 99999, 100000, 100001, R.randrange(0, 150000)]); gpa = R.choice([29, 30, 31, R.randrange(0, 41)])
        claims = R.choice([0, 1, 2])
    f = [by, bm, bd, qy, qm, qd, R.randrange(2), R.randrange(2), R.randrange(2), ded, claims, R.randrange(2), gpa, R.randrange(2)]
    out.append(' '.join(map(str, f)))
open('inputs.txt', 'w').write('\n'.join(out) + '\n'); print(len(out), 'lines')
