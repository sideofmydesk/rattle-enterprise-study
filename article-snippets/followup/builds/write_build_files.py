# Writes followup/builds/<n>-<name>.md: the BUILDS.md section for that build (function, contract,
# spec excerpt, build command, verdict lines) plus one planted field-report bug and its refusal,
# copied from the bug build's log. Only the long block of known facts is collapsed, and says so.
import json, re
secs = re.split(r"(?m)^## (?=\d\. )", open("BUILDS.md").read())[1:]
WHERE = {'1-authz': 'visible', '2-scrubber': 'card_mask`, which `scrub` reaches through `masked', '3-smuggling': 'verdict', '4-jwt': 'decide', '5-recon': 'verdict'}
bugs = json.load(open("followup/builds/bugs.json"))
def refusal(log):
    lines = open(log).read().splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("error:"))
    end = next(i for i, l in enumerate(lines) if l.startswith("ERROR: Build did NOT complete"))
    out, state, skipped = [], "head", 0
    def flush(what):
        nonlocal skipped
        if skipped: out.append(f"      [… {skipped} lines: {what}; full text in {log} …]")
        skipped = 0
    for l in lines[start:end + 1]:
        if l.startswith(("INFO", "Target ", "Use --")): continue
        if l.startswith("error:"):
            flush("the suggested proof template" if state == "tmpl" else "what is known at this point"); out.append(l); state = "head"
        elif state == "head" and (re.match(r"^\s*-->", l) or re.match(r"^\s*\d*\s*\|", l)):
            out.append(l)
        elif l.startswith("    goal "):
            flush("what is known at this point"); out.append(l); state = "goals"
        elif l.startswith("    if a goal is false"):
            flush("what is known at this point"); out.append(l); state = "tmpl"
        elif l.startswith(("found ", "ERROR:")) or l == "":
            flush("the suggested proof template" if state == "tmpl" else "what is known at this point"); out.append(l)
        else:
            if state == "head": state = "ctx"
            skipped += 1
    return "\n".join(out)
for sec, b in zip(secs, bugs):
    title = sec.splitlines()[0]
    head, build = sec.split("**Build**", 1)
    n = b["key"].split("-")[0]
    bug = f"""**Planted bug** (from the field report's `planted-bugs.txt`): {b['bug']}, in `{WHERE[b['key']]}`.

```diff
- {b['old']}
+ {b['new']}
```

Built as a fresh copy at a new path, so the proof checks run again:

```
bazel build //followup/builds/bugs/{b['key']}:{b['target']}
```

The refusal as the compiler printed it (`{b['log']}`). Only the long list of known facts and the suggested proof template are collapsed, each to one marked line:

```
{refusal(b['log'])}
```

"""
    text = f"# {title}\n\nSide Of My Desk™ article snippet, build {n}. Invented rules and synthetic data. Axioms: none.\n" + head.split("\n", 1)[1] + bug + "**Build** (the correct version)" + build
    name = f"followup/builds/{b['key']}.md"
    open(name, "w").write(text.rstrip() + "\n"); print(name, len(text.splitlines()), "lines")
