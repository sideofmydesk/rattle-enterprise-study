"""gen_guard.py OUT BODY_MB — a passing head of 99 header lines near 8 KB, then BODY_MB MiB of body."""
import sys, random
out, mb = sys.argv[1], int(sys.argv[2])
rng = random.Random(3)
head = b"POST /upload HTTP/1.1\r\nContent-Length: %d\r\n" % (mb << 20)
for i in range(98):
    head += b"X-Field-%02d: %s\r\n" % (i, bytes(rng.choice(b"abcdefghijklmnop") for _ in range(56)))
head += b"\r\n"
assert len(head) <= 8192, len(head)
with open(out, "wb") as f:
    f.write(head)
    chunk = bytes(rng.randrange(256) for _ in range(1 << 20))
    for _ in range(mb): f.write(chunk)
print(len(head), "byte head")
