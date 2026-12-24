#!/usr/bin/env python3
"""Synthetic data for the row guard: invented tenants, policies, people and rules. Writes db/data/*.tsv."""
import os, random
R = random.Random(2026); d = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data'); os.makedirs(d, exist_ok=True)
FIRST = ['Ada', 'Bram', 'Cleo', 'Dov', 'Esme', 'Fitz', 'Gia', 'Hal', 'Ines', 'Jory', 'Kai', 'Lux', 'Mira', 'Noor', 'Otto', 'Pia']
LAST = ['Quill', 'Rook', 'Sorrel', 'Tamsin', 'Umber', 'Vale', 'Wren', 'Xylo', 'Yarrow', 'Zephyr']
TENANTS, RESOURCES, POLICIES = 20, 200, 50000
with open(f'{d}/policies.tsv', 'w') as f:
    for i in range(POLICIES):
        t = R.randrange(1, TENANTS + 1); r = R.randrange(1, RESOURCES + 1)
        f.write(f'{i+1}\t{t}\t{r}\tP-{i+1:07d}\t{R.choice(FIRST)} {R.choice(LAST)}\t{R.randrange(10000):04d}\t{R.randrange(20000, 400000)}\n')
with open(f'{d}/acl.tsv', 'w') as f:
    for t in range(1, TENANTS + 1):
        for r in range(1, RESOURCES + 1):
            x = R.random()
            if x < 0.6: f.write(f'{t}\t{r}\tf\n')            # allow
            if 0.5 < x < 0.7: f.write(f'{t}\t{r}\tt\n')      # deny (some (t, r) have both: deny wins)
# roles: 1 agent (number, premium), 2 underwriter (all), 3 auditor (number only). Fields: 0 number, 1 name, 2 ssn4, 3 premium.
with open(f'{d}/field_rules.tsv', 'w') as f:
    for role, fields in {1: [0, 3], 2: [0, 1, 2, 3], 3: [0]}.items():
        for fld in fields: f.write(f'{role}\t{fld}\n')
print('ok')
