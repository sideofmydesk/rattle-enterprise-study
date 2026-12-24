"""Named cases with the verdict and classes each should get. cases.py BINARY"""
import subprocess, sys
L = b"L A1 100\nL A2 250\nL A3 999\n"
cases = [
    ("all match", L + b"P A1 100\nP A2 250\nP A3 999\nT 3 1349\n", 0, "MMM"),
    ("cents differ -> flagged", L + b"P A1 100\nP A2 251\nT 2 351\n", 0, "MF"),
    ("unknown ref -> flagged", L + b"P A9 100\nT 1 100\n", 0, "F"),
    ("duplicate ref -> both flagged", L + b"P A1 100\nP A1 100\nT 2 200\n", 0, "FF"),
    ("malformed row -> rejected, counted, no cents", L + b"P A1 100\nP A2 x\nT 2 100\n", 0, "MR"),
    ("rejected row with bad ref", L + b"P A\"1 100\nT 1 0\n", 0, "R"),
    ("count mismatch", L + b"P A1 100\nT 2 100\n", 2, "M"),
    ("cents mismatch", L + b"P A1 100\nT 1 101\n", 3, "M"),
    ("no rows", L + b"T 0 0\n", 0, ""),
    ("no ledger", b"P A1 100\nT 1 100\n", 0, "F"),
    ("overflow", b"P A1 18446744073709551609\nP A2 18446744073709551609\nT 2 0\n", 4, "FF"),
    ("largest readable total", b"P A1 18446744073709551600\nP A2 9\nT 2 18446744073709551609\n", 0, "FF"),
    ("total 2^64-1 isn't readable (parse limit) -> structure", b"P A1 18446744073709551609\nP A2 6\nT 2 18446744073709551615\n", 1, None),
    ("number too large -> rejected", b"P A1 99999999999999999999\nT 1 0\n", 0, "R"),
    ("no trailer", L + b"P A1 100\n", 1, None),
    ("two trailers", L + b"P A1 100\nT 1 100\nT 1 100\n", 1, None),
    ("line after trailer", L + b"P A1 100\nT 1 100\nP A2 250\n", 1, None),
    ("trailer without LF", L + b"P A1 100\nT 1 100", 1, None),
    ("ledger line after a row", L + b"P A1 100\nL A4 1\nT 1 100\n", 1, None),
    ("malformed ledger line", b"L A1\n" + b"P A1 100\nT 1 100\n", 1, None),
    ("trailer with extra field", L + b"P A1 100\nT 1 100 x\n", 1, None),
    ("empty input", b"", 1, None),
    ("CRLF rows -> rejected", L + b"P A1 100\r\nT 1 0\n", 0, "R"),
]
bad = 0
for name, data, want, cls in cases:
    r = subprocess.run([sys.argv[1]], input=data, capture_output=True)
    lines = r.stdout.decode().splitlines()
    got = "".join(x.split()[1] for x in lines if x[:1].isdigit())
    good = r.returncode == want and lines[-1] == f"verdict {want}" and (cls is None or got == cls)
    bad += not good
    print(f"{'ok  ' if good else 'FAIL'} {name}: got {r.returncode} {got}, want {want} {cls}")
print(f"{len(cases)} cases, {bad} failures")
