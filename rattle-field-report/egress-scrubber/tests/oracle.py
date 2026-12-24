"""Independent oracle for egress-scrubber, written from the English rules with regexes (not from the AnTT spec).
Usage: oracle.py < input > output"""
import re, sys

def luhn(ds):
    total = 0
    for k, ch in enumerate(reversed(ds)):
        d = ord(ch) - 48
        if k % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0

def scrub(data: bytes) -> bytes:
    s = data.decode("latin-1")
    out = list(s)
    for m in re.finditer(r"[0-9]+", s):                       # maximal digit runs
        run = m.group()
        if 13 <= len(run) <= 19 and luhn(run):
            for i in range(m.start() + 6, m.end() - 4):
                out[i] = "*"
    for m in re.finditer(r"(?<![0-9])(?=([0-9]{3}-[0-9]{2}-[0-9]{4})(?![0-9]))", s):
        for i in range(m.start(), m.start() + 11):
            if s[i].isdigit():
                out[i] = "*"
    for m in re.finditer(r"(?=AKIA[A-Z0-9]{16})", s):        # overlapping matches too
        for i in range(m.start() + 4, m.start() + 20):
            out[i] = "*"
    return "".join(out).encode("latin-1")

sys.stdout.buffer.write(scrub(sys.stdin.buffer.read()))
