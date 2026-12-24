#!/usr/bin/env python3
"""The experimental shared object (jwt_check via ctypes) vs the verified binary, on random and mutated inputs."""
import ctypes, random, subprocess, sys, collections
so = ctypes.CDLL('/srv/workspaces/article-snippets/lambda/csharp/bin/libjwtcheck.so')
so.jwt_check.argtypes = [ctypes.c_char_p, ctypes.c_size_t]; so.jwt_check.restype = ctypes.c_uint8
BIN = '/srv/workspaces/article-snippets/lambda/csharp/bin/jwt'
R = random.Random(5)
def line3():
    now = R.choice([1000, 5000]); exp = now + R.choice([-1, 0, 1, 600]); nbf = now + R.choice([-60, 0, 1])
    p = f"now={now} iss=idp.example aud=quotes-api,partner scope={R.choice(['quote:write', 'quote:write,quote:read'])}"
    c = f"exp={exp} nbf={nbf} iss={R.choice(['idp.example', 'evil'])} aud={R.choice(['quotes-api', 'partner', 'x'])} scope={R.choice(['quote:write', 'quote:read', 'quote:write,quote:read'])}"
    b = '{"op":"%s","policy_number":%s,"amount_cents":%s}' % (R.choice(['quote', 'bind', 'endorse', 'drop', 'Quote', '']),
         R.choice(['1', '0', '99999999', '100000000', '18446744073709551616', '-1', '1a']), R.choice(['0', '100000000', '100000001', '']))
    s = (p + '\n' + c + '\n' + b + '\n').encode()
    for _ in range(R.choice([0, 0, 1, 2])):   # byte-level mutations
        i = R.randrange(len(s)); s = s[:i] + bytes([R.choice(b' \n",:{}0aZ')]) + s[i + 1:]
    return s
n = int(sys.argv[1]) if len(sys.argv) > 1 else 20000; bad = 0; dist = collections.Counter()
for k in range(n):
    s = line3(); a = so.jwt_check(s, len(s)); b = subprocess.run([BIN], input=s, capture_output=True).returncode
    dist[b] += 1
    if a != b: bad += 1; print('MISMATCH', a, b, s) if bad < 5 else None
print('inputs', n, 'mismatches', bad, 'verdicts', dict(sorted(dist.items())))
