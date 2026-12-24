#!/usr/bin/env python3
"""One package per retention bug (code bugs, and one false property): rattle/retention with one change."""
import os, shutil
R = os.path.dirname(os.path.abspath(__file__)); base = os.path.join(R, 'rattle', 'retention')
BUGS = {
 'r1_boundary_le': ('The last day of the period already purges (<= for <)', 'src/main.rt',
    'let expired = (end as u64) + period(cat) < today as u64;', 'let expired = (end as u64) + period(cat) <= today as u64;'),
 'r2_erasure_beats_hold': ('An erasure request purges marketing data even under a legal hold', 'src/main.rt',
    '    if hold {\n        return true;\n    }\n', '    if erase && cat == 4 {\n        return false;\n    }\n    if hold {\n        return true;\n    }\n'),
 'r3_unknown_purged': ('An unknown category is treated as period 0, so it is purged', 'src/main.rt',
    '    if !(cat >= 1 && cat <= 4) {\n        return true;\n    }\n', ''),
 'r4_u32_overflow': ('end + period in 32 bits (wraps near u32::MAX)', 'src/main.rt',
    'let expired = (end as u64) + period(cat) < today as u64;', 'let expired = end + (period(cat) as u32) < today;'),
 'p1_false_property': ('A false property: "an erasure request always purges marketing data"', 'proofs/Properties.antt',
    '-- A legal hold always keeps the record.', '''-- (False on purpose: a hold keeps the record.)
pub erase-purges : (today end : ℕ) (hold : Bool) → keep today 4 end hold true ≡ false
erase-purges today end hold = grind_qf

-- A legal hold always keeps the record.'''),
}
if __name__ == '__main__':
    for n, (desc, f, old, new) in BUGS.items():
        d = os.path.join(R, 'bugs', n)
        if os.path.exists(d): shutil.rmtree(d)
        shutil.copytree(base, d)
        p = os.path.join(d, f); s = open(p).read(); assert s.count(old) == 1, n; open(p, 'w').write(s.replace(old, new))
        for g in ('BUILD.bazel', 'proofs/Lib.antt', 'proofs/Invariants.antt', 'proofs/Properties.antt'):
            p = os.path.join(d, g); s = open(p).read()
            open(p, 'w').write(s.replace('name = "retention"', f'name = "{n}"').replace('Rattle.retention.', f'Rattle.{n}.'))
        print(n)
