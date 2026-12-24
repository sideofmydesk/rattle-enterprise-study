"""Named edge cases with the verdict each should get. cases.py BINARY"""
import subprocess, sys
R = b"GET / HTTP/1.1\r\n"
H = b"Host: a\r\n"
cases = [
    ("plain", R + H + b"\r\n", 0),
    ("CL only, body", R + H + b"Content-Length: 5\r\n\r\nhello", 0),
    ("TE only", R + b"Transfer-Encoding: chunked\r\n\r\n", 0),
    ("CL + TE", R + b"Content-Length: 5\r\nTransfer-Encoding: chunked\r\n\r\n", 5),
    ("TE + CL, mixed case", R + b"transfer-encoding: CHUNKED\r\nCONTENT-LENGTH: 5\r\n\r\n", 5),
    ("duplicate CL, agreeing", R + b"Content-Length: 5\r\nContent-Length: 5\r\n\r\n", 4),
    ("duplicate CL, conflicting", R + b"Content-Length: 5\r\nContent-Length: 6\r\n\r\n", 4),
    ("CL list value", R + b"Content-Length: 5, 5\r\n\r\n", 3),
    ("CL 19 digits", R + b"Content-Length: 1234567890123456789\r\n\r\n", 3),
    ("CL negative", R + b"Content-Length: -1\r\n\r\n", 3),
    ("space before colon", R + b"Content-Length : 5\r\n\r\n", 3),
    ("tab in name", R + b"Transfer-Encoding\t: chunked\r\n\r\n", 3),
    ("obs-fold", R + b"Host: a\r\n b\r\n\r\n", 3),
    ("TE gzip", R + b"Transfer-Encoding: gzip, chunked\r\n\r\n", 3),
    ("duplicate TE", R + b"Transfer-Encoding: chunked\r\nTransfer-Encoding: chunked\r\n\r\n", 6),
    ("bare LF line", R + b"Host: a\n\r\n", 1),
    ("bare CR line", R + b"Host: a\rX: b\r\n\r\n", 1),
    ("no empty line", R + H, 1),
    ("head 8192 bytes exactly", R + b"X: " + b"a" * (8192 - len(R) - 3 - 4) + b"\r\n\r\n", 0),
    ("head 8193 bytes", R + b"X: " + b"a" * (8192 - len(R) - 3 - 3) + b"\r\n\r\n", 1),
    ("99 headers + empty line (100 lines)", R + H * 99 + b"\r\n", 0),
    ("100 headers + empty line (101 lines)", R + H * 100 + b"\r\n", 1),
    ("empty request line", b"\r\n" + H + b"\r\n", 2),
    ("bare LF request line", b"GET / HTTP/1.1\n" + H + b"\r\n", 2),
    ("empty input", b"", 2),
]
bad = 0
for name, data, want in cases:
    r = subprocess.run([sys.argv[1]], input=data, capture_output=True)
    good = r.returncode == want and r.stdout == (data if want == 0 else b"")
    bad += not good
    print(f"{'ok  ' if good else 'FAIL'} {name}: got {r.returncode}, want {want}")
print(f"{len(cases)} cases, {bad} failures")
