# Plants one field-report bug in a fresh copy of each article build and captures the exact refusal.
import shutil, subprocess, json
B = [
 ("1-authz", "authz-enforcement", "authz", "visible ignores the tenant",
  "        if record.0 == caller && allowed(caller, record.1, rules) {", "        if allowed(caller, record.1, rules) {"),
 ("2-scrubber", "egress-scrubber", "scrub", "a card keeps its first 7 digits, not 6",
  "luhn_ok(w, i - l, n) && l >= 6 && l + 4 < n", "luhn_ok(w, i - l, n) && l >= 7 && l + 4 < n"),
 ("3-smuggling", "smuggling-guard", "guard", "two Content-Length headers allowed (cl >= 2 becomes cl >= 3)",
  "    } else if cl >= 2 {", "    } else if cl >= 3 {"),
 ("4-jwt", "jwt-claims-check", "jwt", "a token is accepted at exp == now (now < exp becomes now <= exp)",
  "    if !(now < exp) {", "    if !(now <= exp) {"),
 ("5-recon", "partner-file-reconciliation", "recon", "the cents total is compared with the trailer's count field",
  "    if total != num(from2(tl)) {", "    if total != num(fld1(tl)) {"),
]
out = []
for key, src, target, desc, old, new in B:
    d = f"followup/builds/bugs/{key}"
    shutil.rmtree(d, ignore_errors=True); shutil.copytree(f"builds/{src}", d)
    p = d + "/src/main.rt"; s = open(p).read(); assert s.count(old) == 1, key
    open(p, "w").write(s.replace(old, new))
    log = f"logs/f3-{key}-bug.log"
    subprocess.run(["/srv/workspaces/build-tools/tbuild.sh", log, f"//{d}:{target}"], capture_output=True)
    out.append(dict(key=key, build=src, target=target, bug=desc, old=old.strip(), new=new.strip(), log=log,
                    exit=open(log).read().strip().splitlines()[-1]))
    print(key, out[-1]["exit"])
json.dump(out, open("followup/builds/bugs.json", "w"), indent=1)
