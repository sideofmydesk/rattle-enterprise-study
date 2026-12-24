"""extract.py BUILD FN SPEC... — prints a function from src/main.rt (doc comment, attributes, body up to the
closing brace in column 0) and the named definitions from specs/Lib.antt (comment lines above, type, equations)."""
import re, sys
d, fn, specs = sys.argv[1], sys.argv[2], sys.argv[3:]
L = open(f"builds/{d}/src/main.rt").read().split("\n")
i = next(k for k, l in enumerate(L) if re.match(r"(pub )?fn %s\b" % fn, l))
s = i
while s > 0 and (L[s - 1].startswith("///") or L[s - 1].startswith("#[")): s -= 1
e = next(k for k in range(i, len(L)) if L[k] == "}")
print("\n".join(L[s:e + 1]))
A = open(f"builds/{d}/specs/Lib.antt").read().split("\n")
for name in specs:
    k = next(k for k, l in enumerate(A) if re.match(r"(abbrev|unfoldable) pub %s :" % re.escape(name), l))
    s = k
    while s > 0 and A[s - 1].startswith("--"): s -= 1
    e = k + 1
    while e < len(A) and A[e].strip() and not A[e].startswith(("abbrev", "unfoldable", "--", "from", "use")): e += 1
    print("\n" + "\n".join(A[s:e]))
