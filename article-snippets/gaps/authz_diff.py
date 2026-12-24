#!/usr/bin/env python3
"""The contracted build 1 vs the original build 1 binary: same stdout and exit code on random inputs."""
import random, subprocess, sys
OLD = '/srv/workspaces/article-snippets/bazel-bin/builds/authz-enforcement/authz'
NEW = '/srv/workspaces/article-snippets/bazel-bin/gaps/authz-parser/authz'
R = random.Random(8); n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000; bad = 0; rcs = {}
def num():
    if R.random() < 0.9: return str(R.randrange(4))
    return R.choice(['07', '', 'x', '18446744073709551615', '18446744073709551616', '1x'])
def line():
    k = R.choice('AADDRRRRRCX')
    good = {'C': 1, 'A': 2, 'D': 2, 'R': 2}.get(k, 2)
    parts = [k] + [num() for _ in range(good if R.random() < 0.9 else R.choice([0, 1, 2, 3]))]
    s = (' ' if R.random() < 0.97 else '  ').join(parts)
    if k == 'R' and R.random() < 0.95: s += ' payload ' + str(R.randrange(100))
    return s if R.random() > 0.01 else ''
for i in range(n):
    lines = ['C ' + str(R.randrange(4))] + [line() for _ in range(R.randrange(0, 6))]
    if R.random() < 0.5: R.shuffle(lines)
    inp = ('\n'.join(lines) + R.choice(['\n', ''])).encode()
    a = subprocess.run([OLD], input=inp, capture_output=True); b = subprocess.run([NEW], input=inp, capture_output=True)
    rcs[a.returncode] = rcs.get(a.returncode, 0) + 1
    if (a.stdout, a.returncode) != (b.stdout, b.returncode):
        bad += 1
        if bad <= 3: print('DIFF', inp, a, b)
print('inputs', n, 'differences', bad, 'exit codes (old)', rcs)
