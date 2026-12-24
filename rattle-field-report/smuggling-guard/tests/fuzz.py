"""Differential test: random request heads through the binary and the oracle. fuzz.py BINARY ORACLE N SEED"""
import random, subprocess, sys
binary, oracle, n, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rng = random.Random(seed)
names = ["Content-Length", "Transfer-Encoding", "Host"] * 3 + ["Host", "Content-Length", "content-length", "CONTENT-LENGTH", "Transfer-Encoding", "transfer-encoding",
         "X-A", "Content-Length ", " Content-Length", "Transfer-Encoding\t", "Content-Lengthx", "", "Accept"]
values = ["5", " 5", " chunked", "chunked"] * 4 + ["5", " 5", "  5", "", " ", "0", "123456789012345678", "1234567890123456789", "5,5", "+5", " chunked",
          "chunked", "CHUNKED", " Chunked", "chunked, gzip", "gzip", "x", "a b"]
eols = [b"\r\n"] * 12 + [b"\n", b"\r", b"\r\r\n", b"\n\r"]
def head():
    out = rng.choice([b"GET / HTTP/1.1"] * 6 + [b"POST /x HTTP/1.1", b"", b" GET /"]) + (b"\r\n" if rng.random() < 0.9 else rng.choice(eols))
    for _ in range(rng.choice([0, 1, 2, 2, 3, 3, 4, 6, 99, 100, 101])):
        if rng.random() < 0.02:
            line = b" folded"
        elif rng.random() < 0.02:
            line = b"NoColonHere"
        else:
            line = (rng.choice(names) + ":" + rng.choice(values)).encode()
        if rng.random() < 0.02: line += b"x" * rng.choice([100, 4000, 8200])
        out += line + (b"\r\n" if rng.random() < 0.97 else rng.choice(eols))
        if len(out) > 9000: break
    if rng.random() < 0.9: out += rng.choice(eols)
    if rng.random() < 0.3: out += b"body" * rng.randint(0, 5)
    return out
bad, seen = 0, {}
for t in range(n):
    data = head()
    a = subprocess.run([binary], input=data, capture_output=True)
    b = subprocess.run([sys.executable, "-I", oracle], input=data, capture_output=True)
    seen[a.returncode] = seen.get(a.returncode, 0) + 1
    if (a.returncode, a.stdout) != (b.returncode, b.stdout):
        bad += 1
        if bad <= 3: print("MISMATCH", data[:300], a.returncode, b.returncode)
print(f"{n} random heads, {bad} mismatches; verdicts seen: {dict(sorted(seen.items()))}")
