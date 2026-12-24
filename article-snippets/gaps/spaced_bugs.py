# Planted bugs in the spaced-card fix; each must be refused.
import shutil, subprocess, os
B = {
 "sp1_any_separator": ("is_digit(byte(w, p)) || (p >= 1 && is_sep(byte(w, p)) && is_digit(byte(w, p - 1)) && is_digit(byte(w, p + 1)))",
                       "is_digit(byte(w, p)) || (p >= 1 && is_sep(byte(w, p)))"),
 "sp2_luhn_counts_separators": ("spaced_luhn(w, i - l, l + r, d)", "spaced_luhn(w, i - l, l + r, l + r)"),
}
for name, (old, new) in B.items():
    d = f"gaps/bugs-spaced/{name}"
    shutil.rmtree(d, ignore_errors=True); shutil.copytree("gaps/spaced-cards", d)
    src = open(d + "/src/main.rt").read(); assert src.count(old) == 1, name
    open(d + "/src/main.rt", "w").write(src.replace(old, new))
    log = f"logs/gaps-spaced-{name}.log"
    subprocess.run(["/srv/workspaces/build-tools/tbuild.sh", log, f"//{d}:scrub"], capture_output=True)
    txt = open(log).read()
    goals = [l.strip() for l in txt.splitlines() if l.strip().startswith("goal ")]
    print(name, "REFUSED" if "exit=1" in txt.splitlines()[-1] else "BUILT", "|", "; ".join(g[:110] for g in goals[:4]))
