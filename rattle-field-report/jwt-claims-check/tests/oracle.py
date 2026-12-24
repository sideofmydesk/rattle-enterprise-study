"""Independent model of jwt-claims-check, written from the format in specs/Lib.antt's header."""
import re, sys
TOK = rb"[A-Za-z0-9._:/-]+"
LIST = TOK + rb"(?:," + TOK + rb")*"
NUM = rb"[0-9]+"
POLICY = re.compile(rb"now=(" + NUM + rb") iss=(" + TOK + rb") aud=(" + LIST + rb") scope=(" + LIST + rb")")
CLAIMS = re.compile(rb"exp=(" + NUM + rb") nbf=(" + NUM + rb") iss=(" + TOK + rb") aud=(" + TOK + rb") scope=(" + LIST + rb")")
LIMIT = 1844674407370955160
def num(d):
    v = 0
    for c in d:
        if v > LIMIT: return None
        v = v * 10 + (c - 48)
    return v
def verdict(w):
    if w.count(b"\n") != 2 or not w.endswith(b"\n"): return 1
    p, c, _ = w.split(b"\n")
    mp, mc = POLICY.fullmatch(p), CLAIMS.fullmatch(c)
    if not mp or not mc: return 1
    now, iss, auds, need = mp.groups()
    exp, nbf, ciss, caud, scopes = mc.groups()
    now, exp, nbf = num(now), num(exp), num(nbf)
    if None in (now, exp, nbf): return 1
    if not exp > now: return 2
    if not nbf <= now: return 3
    if caud not in auds.split(b","): return 4
    if ciss != iss: return 5
    if not set(need.split(b",")) <= set(scopes.split(b",")): return 6
    return 0
v = verdict(sys.stdin.buffer.read())
sys.stdout.write("allow\n" if v == 0 else f"deny {v}\n")
sys.exit(v)
