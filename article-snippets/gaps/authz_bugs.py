#!/usr/bin/env python3
"""Planted parser bugs for the contracted build 1 parser: one change each."""
import os, shutil
R = os.path.dirname(os.path.abspath(__file__)); base = os.path.join(R, 'authz-parser')
BUGS = {
 'pa1_caller_trailing': ('A caller line with extra fields is taken as a caller', '        if has(b\' \', r) { 5 } else { 1 }', '        1'),
 'pa2_record_no_payload': ('A record line without the space before the payload is taken as a record', '        if has(b\' \', after) { 4 } else { 5 }', '        4'),
 'pa3_ids_swapped': ('Tenant and resource are swapped', '    Parsed { kind, a, b }', '    Parsed { kind, a: b, b: a }'),
}
for n, (desc, old, new) in BUGS.items():
    d = os.path.join(R, 'bugs-authz', n)
    if os.path.exists(d): shutil.rmtree(d)
    shutil.copytree(base, d); p = os.path.join(d, 'src/main.rt'); s = open(p).read(); assert s.count(old) == 1, n; open(p, 'w').write(s.replace(old, new))
    for g in ('BUILD.bazel', 'proofs/Lib.antt', 'proofs/Invariants.antt', 'proofs/Properties.antt'):
        p = os.path.join(d, g); s = open(p).read(); open(p, 'w').write(s.replace('name = "authz"', f'name = "{n}"').replace('Rattle.authz.', f'Rattle.{n}.'))
    print(n)
