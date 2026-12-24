"""Independent model of smuggling-guard, written from the rules in specs/Lib.antt's header.
Reads one request on stdin; exits with the verdict; echoes the input only if the verdict is 0."""
import sys
MAX, LINES = 8192, 100
def eol(b, p):
    """The index of the first CR or LF at or after p within MAX bytes, or None."""
    for i in range(p, min(len(b), p + MAX)):
        if b[i] in (13, 10): return i
    return None
def value_ok(v, ok):
    if v[:1] == b" ": v = v[1:]
    return ok(v)
def line_ok(line):
    if line[:1] in (b" ", b"\t"): return False
    c = line.find(b":")
    if c <= 0: return False
    name = line[:c]
    if b" " in name or b"\t" in name: return False
    n, v = name.lower(), line[c + 1:]
    if n == b"content-length": return value_ok(v, lambda x: 1 <= len(x) <= 18 and all(48 <= d <= 57 for d in x))
    if n == b"transfer-encoding": return value_ok(v, lambda x: x.lower() == b"chunked")
    return True
def verdict(b):
    e = eol(b, 0)
    if e is None or e == 0 or b[e:e + 2] != b"\r\n" or e + 2 > MAX: return 2
    p, names = e + 2, []
    for _ in range(LINES):
        e = eol(b, p)
        if e is None or e + 2 > MAX or b[e:e + 2] != b"\r\n": return 1
        if e == p: break
        names.append(b[p:e]); p = e + 2
    else:
        return 1
    if not all(line_ok(x) for x in names): return 3
    def name(x): return x.split(b":", 1)[0].lower()
    cl = sum(name(x) == b"content-length" for x in names)
    te = sum(name(x) == b"transfer-encoding" for x in names)
    if cl >= 2: return 4
    if cl >= 1 and te >= 1: return 5
    if te >= 2: return 6
    return 0
data = sys.stdin.buffer.read()
v = verdict(data)
if v == 0: sys.stdout.buffer.write(data)
sys.exit(v)
