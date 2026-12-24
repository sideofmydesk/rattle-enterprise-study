"""Independent model of partner-file-reconciliation, written from specs/Lib.antt's header."""
import re, sys
TOK = rb"[A-Za-z0-9._:/-]+"
ROW = lambda k: re.compile(k + rb" (" + TOK + rb") ([0-9]+)")
LIMIT, MAX = 1844674407370955160, 2**64 - 1
def num(d):
    v = 0
    for c in d:
        if v > LIMIT: return None
        v = v * 10 + (c - 48)
    return v
def row(k, line):
    m = ROW(k).fullmatch(line)
    if not m: return None
    n = num(m.group(2))
    return None if n is None else (m.group(1), n)
def run(w):
    lines = w.split(b"\n")
    if lines[-1] == b"": lines.pop(); complete = True
    else: complete = False
    # a section is the leading lines that start with the kind byte and end with LF
    full = lines if complete else lines[:-1]
    i = 0
    while i < len(full) and full[i][:1] == b"L": i += 1
    led = full[:i]
    j = i
    while j < len(full) and full[j][:1] == b"P": j += 1
    prow = full[i:j]
    rest = lines[j:]
    led_rows = [row(b"L", l) for l in led]
    good = [row(b"P", l) for l in prow]
    classes = []
    for g in good:
        if g is None: classes.append("R"); continue
        dup = sum(1 for h in good if h is not None and h[0] == g[0]) >= 2
        classes.append("F" if dup or g not in led_rows else "M")
    t = re.compile(rb"T ([0-9]+) ([0-9]+)")
    tm = t.fullmatch(rest[0]) if len(rest) == 1 and complete else None
    tc = (num(tm.group(1)), num(tm.group(2))) if tm else (None, None)
    if None in led_rows or tm is None or None in tc: return 1, classes
    total = sum(g[1] for g in good if g is not None)
    if total > MAX: return 4, classes
    if len(prow) != tc[0]: return 2, classes
    if total != tc[1]: return 3, classes
    return 0, classes
v, cs = run(sys.stdin.buffer.read())
out = []
if v != 1:
    out += [f"{i + 1} {c}" for i, c in enumerate(cs)]
    out.append(f"matched {cs.count('M')} flagged {cs.count('F')} rejected {cs.count('R')}")
out.append(f"verdict {v}")
sys.stdout.write("\n".join(out) + "\n")
sys.exit(v)
