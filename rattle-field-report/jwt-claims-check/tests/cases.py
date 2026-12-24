"""Named cases with the verdict each should get. cases.py BINARY"""
import subprocess, sys
P = b"now=1700000000 iss=https://idp.example aud=api,admin scope=read,write\n"
C = b"exp=1700000600 nbf=1699999000 iss=https://idp.example aud=api scope=openid,read,write\n"
def sub(line, a, b): return line.replace(a, b, 1)
cases = [
    ("valid", P + C, 0),
    ("second allowed audience", P + sub(C, b"aud=api", b"aud=admin"), 0),
    ("nbf == now", P + sub(C, b"nbf=1699999000", b"nbf=1700000000"), 0),
    ("exp == now", P + sub(C, b"exp=1700000600", b"exp=1700000000"), 2),
    ("expired", P + sub(C, b"exp=1700000600", b"exp=1600000000"), 2),
    ("not yet valid", P + sub(C, b"nbf=1699999000", b"nbf=1700000001"), 3),
    ("wrong audience", P + sub(C, b"aud=api", b"aud=apix"), 4),
    ("audience prefix", P + sub(C, b"aud=api", b"aud=ap"), 4),
    ("wrong issuer", P + sub(C, b"iss=https://idp.example", b"iss=https://idp.example.evil"), 5),
    ("issuer case differs", P + sub(C, b"iss=https://idp.example", b"iss=https://IDP.example"), 5),
    ("missing scope", P + sub(C, b"scope=openid,read,write", b"scope=read"), 6),
    ("scope substring only", P + sub(C, b"scope=openid,read,write", b"scope=readwrite"), 6),
    ("no trailing newline", P + C[:-1], 1),
    ("extra line", P + C + b"x\n", 1),
    ("fields out of order", P + b"nbf=1699999000 exp=1700000600 iss=https://idp.example aud=api scope=read,write\n", 1),
    ("two spaces", P + sub(C, b" nbf", b"  nbf"), 1),
    ("trailing space", P + C[:-1] + b" \n", 1),
    ("empty list item", P + sub(C, b"scope=openid,read,write", b"scope=openid,,read,write"), 1),
    ("trailing comma", P + sub(C, b"scope=openid,read,write", b"scope=openid,read,write,"), 1),
    ("aud list in claims", P + sub(C, b"aud=api", b"aud=api,admin"), 1),
    ("non-digit exp", P + sub(C, b"exp=1700000600", b"exp=17e8"), 1),
    ("empty exp", P + sub(C, b"exp=1700000600", b"exp="), 1),
    ("exp too large", P + sub(C, b"exp=1700000600", b"exp=99999999999999999999"), 1),
    ("exp max u64-ish", P + sub(C, b"exp=1700000600", b"exp=18446744073709551609"), 0),
    ("bad byte in token", P + sub(C, b"aud=api", b"aud=a\"pi"), 1),
    ("extra field", P + C[:-1] + b" jti=1\n", 1),
    ("CRLF", P.replace(b"\n", b"\r\n") + C.replace(b"\n", b"\r\n"), 1),
    ("empty input", b"", 1),
]
bad = 0
for name, data, want in cases:
    r = subprocess.run([sys.argv[1]], input=data, capture_output=True)
    exp_out = b"allow\n" if want == 0 else b"deny %d\n" % want
    good = r.returncode == want and r.stdout == exp_out
    bad += not good
    print(f"{'ok  ' if good else 'FAIL'} {name}: got {r.returncode}, want {want}")
print(f"{len(cases)} cases, {bad} failures")
