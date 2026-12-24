# Planted bugs in the one-pass recon; each must be refused.
import shutil, subprocess
B = {
 "op1_hash_only_no_compare": ("    same(rf, fld1(l)) && row_ok(b'P', l)\n", "    row_ok(b'P', l)\n"),
 "op2_skip_first_line": ("    let mut j: usize = 0;\n    while j < st.len() {\n        if hit_at(", "    let mut j: usize = 1;\n    while j < st.len() {\n        if hit_at("),
 "op3_offset_off_by_one": ("        o = o + e + 1;\n", "        o = o + e;\n"),
 "op4_ledger_ignores_cents": ("    same(rf, fld1(l)) && cents == cents_of(l)\n", "    same(rf, fld1(l))\n"),
}
for name, (old, new) in B.items():
    d = f"gaps/bugs-onepass/{name}"
    shutil.rmtree(d, ignore_errors=True); shutil.copytree("gaps/onepass-recon", d)
    src = open(d + "/src/main.rt").read(); assert src.count(old) == 1, name
    open(d + "/src/main.rt", "w").write(src.replace(old, new))
    log = f"logs/gaps-onepass-{name}.log"
    subprocess.run(["/srv/workspaces/build-tools/tbuild.sh", log, f"//{d}:recon"], capture_output=True)
    txt = open(log).read()
    goals = [l.strip() for l in txt.splitlines() if l.strip().startswith("goal ")]
    errs = [l.strip() for l in txt.splitlines() if l.startswith("error")]
    print(name, "REFUSED" if "exit=1" in txt.splitlines()[-1] else "BUILT", "|", "; ".join(g[:100] for g in goals[:3]) or "; ".join(e[:120] for e in errs[:2]))
