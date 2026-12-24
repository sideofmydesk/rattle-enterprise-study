#!/usr/bin/env python3
"""Write showcase/SHOWCASE.md and showcase/refusals/*.txt from the sources and build logs."""
import json, os, re, subprocess, sys
R = '/srv/workspaces/article-snippets'; S = f'{R}/showcase'; L = f'{R}/logs/showcase'
sys.path.insert(0, f'{S}/tools'); import make_bugs as m

def errblock(name):
    t = open(f'{L}/{name}.log').read()
    a = t.index('\nerror'); b = t.index('ERROR: Build did NOT complete successfully')
    return '\n'.join(l for l in t[a+1:b].splitlines() if not l.startswith(('INFO:', '[', 'ERROR:', 'Target ', 'Use --'))).rstrip()
def endline(name): return [l for l in open(f'{L}/{name}.log') if l.startswith('=== END')][-1].strip()
def verdict(name): return ''.join(l for l in open(f'{L}/{name}.log') if re.match(r'INFO: (\d+ processes|Build completed)', l)).rstrip()
def goals(name): return re.findall(r'^ *goal ([^,]+), line (\d+)', open(f'{L}/{name}.log').read(), re.M)
def first_cex(name):
    t = errblock(name); i = t.find('The hypotheses hold, and the goal fails')
    return t[i:].split('\n')[0:3] if i >= 0 else []
def diff(a, b):
    return subprocess.run(['diff', '-u', '--label', 'fixed', '--label', 'bug', a, b], capture_output=True, text=True).stdout
def code(lang, s): return f'```{lang}\n{s.rstrip()}\n```\n'

os.makedirs(f'{S}/refusals', exist_ok=True)
for n in list(m.BUGS) + ['quote_v2_oldcode']:
    open(f'{S}/refusals/{n}.txt', 'w').write(errblock(n) + '\n')

spec = open(f'{S}/quote/specs/Lib.antt').read()
src = open(f'{S}/quote/src/lib.rt').read()
v1 = open(f'{S}/bugs/b1_days365/src/lib.rt').read()
rust = json.load(open(f'{S}/rust/mutants/results.json'))
ntests = open(f'{S}/rust/tests_agent.rs').read().count('#[test]')

o = []
w = o.append
w('# Showcase: one `quote()`, ten rules that depend on each other\n')
w('Everything here is invented: the rules, the rates and the data. No real insurer, rate or regulation is involved. No axioms are used. Every claim below comes from a build log in `logs/showcase/` (START/END, exit code and wall time) or a run transcript in `showcase/agent/`.\n')
w('## The rules and how they depend on each other\n')
w('| # | Rule | Depends on |\n|---|---|---|\n'
  '| 1 | Age in whole years on the quote date; a Feb 29 birthday counts on Mar 1 in a year that is not a leap year | — |\n'
  '| 2 | Under 16: no quote | 1 |\n'
  '| 3 | Under 25 is youthful: ×150/100 | 1, 9 |\n'
  '| 4 | Good-student discount ×90/100: youthful, full-time student, GPA ≥ 3.0, no at-fault claims; after rule 3 | 3, 8 (claims), 9 |\n'
  '| 5 | Surcharge ×125/100 for exactly one at-fault claim; after rule 4 | 4, 8, 9 |\n'
  '| 6 | Financed vehicle needs collision **and** comprehensive, or no quote | 9 (coverages price in) |\n'
  '| 7 | Deductible at most $1,000 (100000 cents), or no quote | — |\n'
  '| 8 | Two or more at-fault claims: no quote | 5 |\n'
  '| 9 | Premium in whole cents: 61337 base, +40013 collision, +14999 comprehensive; each factor rounds down | 3, 4, 5 order |\n'
  '| 10 | Monthly plan: ⌈annual / 12⌉ + 300 cents per installment; paid in full, one installment = annual | 9 |\n')
w('The rates are odd on purpose. With round rates (60000, 40000, 15000) every factor divides exactly, so the order of the factors and "rounds down" never change the answer, and rule 9 would be untestable. With these rates, applying the surcharge before the youthful factor moves the premium by 1 cent for two of the four coverage mixes.\n')
w('The household rule ("household members 16+ listed or excluded") is left out on purpose. It comes back in the last section.\n')
w('## Spec\n')
w('`showcase/quote/specs/Lib.antt`:\n'); w(code('', spec))
w('## Contract\n')
c = src[src.index('/// The quote:'):src.index('{\n    let declined')]
w('The contract says the quote is given **if and only if** every rule holds, and that the premium and the installment are exactly what the spec says:\n')
w(code('rust', c))
w('## First version: age from days / 365\n')
w('The first version computes the age as days between the dates divided by 365 (`showcase/bugs/b1_days365`). This is the only difference from the fixed version:\n')
w(code('diff', diff(f'{S}/quote/src/lib.rt', f'{S}/bugs/b1_days365/src/lib.rt')))
w(f'**Refusal** (`bazel build //showcase/bugs/b1_days365:b1_days365`; {endline("b1_days365")}). There are four goals:\n')
w('\n'.join(f'- `{g}`, line {ln}' for g, ln in goals('b1_days365')) + '\n')
w('- `overflow_sub-days`: if the birth date is later in the year than the quote date, the subtraction goes below zero.\n'
  '- `returns-then-age-lt16`: days/365 can put the age below 16 when the spec age is 16, so a driver the spec quotes is turned away.\n'
  '- `returns` and `returns-clause-unnamed-2`: the quoted branch, where both `ok` and the premium (youthful at 24 vs 25) are wrong.\n')
w('The first 60 lines of the exact output are below. The whole block (167 lines) is in `showcase/refusals/b1_days365.txt`.\n')
w(code('', '\n'.join(errblock('b1_days365').splitlines()[:60]) + '\n…'))
w('## Fix and proof\n')
w('The fix replaces days/365 with `age_on`, which is proved against `specs.age_on` (Feb 29 → Mar 1 included):\n')
w(code('rust', src[src.index('/// Rule 1:'):src.index('/// The quote:')]))
w(f'**Proof** (`bazel build //showcase/quote:quote`; {endline("quote")}). This was a real check: the theorem actions ran in the sandbox, not from the cache.\n')
w(code('', verdict('quote')))
w('Full fixed source: `showcase/quote/src/lib.rt`.\n')
w('## Seven more bugs\n')
w('Each bug is the fixed source with one change (`showcase/tools/make_bugs.py`). Every one is refused. The goal named is the clause that fails. Exact outputs are in `showcase/refusals/<bug>.txt`.\n')
w('| Bug | Change | Refused at goal(s) | Build |\n|---|---|---|---|\n')
for n, (desc, ch) in m.BUGS.items():
    if n == 'b1_days365': continue
    chs = 'surcharge block moved before the youthful factor' if callable(ch) else f'`{ch[0]}` → `{ch[1]}`'
    gs = '; '.join(f'`{g}` (line {ln})' for g, ln in goals(n))
    e = endline(n).split()[-2:]
    w(f'| {n} — {desc} | {chs} | {gs} | {" ".join(e)} |\n')
w('\nGoal names: `returns-then-…` is a "no quote" early return that the spec says should have quoted. `returns` is the `ok` clause on the quoted path. `returns-clause-unnamed-2` is the premium clause and `-3` the installment clause.\n')
w('Example: the counterexample for b5 (surcharge before the youthful factor), first lines:\n')
w(code('', '\n'.join(first_cex('b5_surcharge_first'))))
w('## Rust with unit tests, against the same 8 bugs\n')
w(f'`showcase/rust/` is a line-for-line Rust twin of the fixed `quote()`. To keep me from writing tests aimed at bugs I already knew, a Claude agent wrote the tests: opus, as Unix user `rattleagent`, firewall on, logged in `rattle-study/logs/claude-runs.tsv` as run `e5-rusttests`. It saw only the Rust crate and the ten rules, never the bugs. It had no shell, so it couldn\'t run cargo. It wrote **{ntests} tests**, and all {ntests} pass on the fixed code. The same 8 bugs were then applied to the Rust twin (`showcase/tools/rust_bugs.py`) and the frozen tests run against each:\n')
w('| Bug | Tests failing (of %d) | Caught | Failing tests (first 3) |\n|---|---|---|---|\n' % ntests)
for n, r in rust.items():
    w(f'| {n} | {r["failed"]} | {"yes" if r["caught"] else "**no**"} | {", ".join("`"+t.split("::")[-1]+"`" for t in r["failing_tests"][:3])} |\n')
w(f'\nResult: the agent\'s tests caught **all 8** bugs, and so did the proof. The difference shows in how narrowly some were caught. b4 (discount at any age) was caught by 1 test of {ntests}, and b5 (surcharge order, a 1-cent difference on two coverage mixes) by 2. If either test had been left out, that bug would ship. The proof doesn\'t depend on someone thinking of the right example: it covers every input the `requires` allow. The tests also did something the proof can\'t. They pin concrete numbers (157070 vs 157071) that a reader can check by hand against the rules, and the spec itself could be wrong.\n')
w('Fairness note: this test writer was a strong one. It worked out boundaries to the day and Feb 29 cases. Weaker suites would catch fewer bugs, but none was run here, so this note gives no number.\n')
w('## A Claude agent probes a 127.0.0.1 adapter for the missing rule\n')
w('`showcase/adapter/engine.py` stands in for the "rating engine of record". It is a small JSON adapter on **127.0.0.1:18090 only**. It applies rules 1–10 plus an 11th rule that the spec leaves out (household members). A differential check against the Rust twin on 200,000 random applications with an empty household found 0 mismatches, so rules 1–10 agree.\n')
w('The probe agent (run `e5-probe`) was also opus, Unix user `rattleagent`, firewall on: it can reach loopback and the Anthropic API, nothing else. It got the spec, the proved code and the adapter\'s address, and was asked to find any rule the engine applies that the spec lacks, working by experiment. Prompt: `showcase/agent/probe-prompt.txt`.\n')
fnd = open(f'{S}/agent/probe-FINDINGS.md').read()
nreq = sum(1 for _ in open(f'{S}/adapter/requests.jsonl'))
w(f'It took 9 turns and 76 s, and sent {nreq} requests to the adapter (`showcase/adapter/requests.jsonl`). It found the rule exactly: a household member aged 16 or older on the quote date, neither listed nor excluded, means no quote. It also found the day-exact boundary (2010-06-15 vs 2010-06-16 for a 2026-06-15 quote), the Feb 29 case (2084-02-29 on 2100-02-28 vs 2100-03-01), and that the rule never changes the price. It proposed a spec addition and marked it unchecked. Its whole report is in `showcase/agent/probe-FINDINGS.md`. The key table:\n')
i = fnd.index('### Minimal pairs'); j = fnd.index('**Member\'s age follows rule 1')
w(fnd[i:j].replace('### Minimal pairs', '**Minimal pairs (from the agent\'s report):**'))
w('## Adding rule 11: the old code fails\n')
v2spec = open(f'{S}/v2/quote_v2/specs/Lib.antt').read()
k = v2spec.index('-- Rule 11, one member'); k2 = v2spec.index('-- Rule 9: the base')
w('Spec v2 (`showcase/v2/*/specs/Lib.antt`) takes the agent\'s rule, and its guard for a member born after the quote year. `Application` gets `member1` and `member2` (`Member {present, birth, listed, excluded}`), and the `ok` clause gets the household flag:\n')
w(code('', v2spec[k:k2]))
w(f'**Old code, new spec** (`//showcase/v2/quote_v2_oldcode`; the body is unchanged, only the types and the contract are new; {endline("quote_v2_oldcode")}):\n')
w(code('', '\n'.join(errblock('quote_v2_oldcode').splitlines()[:5] + ['    …'] + [l for l in errblock('quote_v2_oldcode').splitlines() if l.lstrip().startswith('goal ')])))
w('The quoted path (`returns`, line 138) promises `ok = true` but the spec now says no quote when a member blocks. The full output is in `showcase/refusals/quote_v2_oldcode.txt`.\n')
v2src = open(f'{S}/v2/quote_v2/src/lib.rt').read()
w('**The fix**, with the new code added:\n')
w(code('rust', v2src[v2src.index('/// Rule 11 for one member'):v2src.index('/// The quote:')] + '\n// in quote(), after rule 8:\n' + v2src[v2src.index('    // Rule 11: household'):v2src.index('    // Rule 9: the premium')]))
w(f'**Proof** (`//showcase/v2/quote_v2`; {endline("quote_v2")}):\n')
w(code('', verdict('quote_v2')))
w('## What this shows, and what it doesn\'t\n')
w('- The proof catches all 8 bugs, at the exact clause, with a counterexample. It needs no test data.\n'
  '- A careful agent-written test suite also caught all 8 here. Two of them were caught by only 1 or 2 tests.\n'
  '- Neither the proof nor the tests can find a rule that is missing from the spec. Probing the system of record did: an agent found it in 76 s. Once the rule was in the spec, the proof refused the old code.\n'
  '- The spec is the thing to review. Everything above is only as right as `Lib.antt`.\n')
w('\nAxioms: none. Data: synthetic. Network: the adapter listened on 127.0.0.1 only and was stopped after the probe.\n')
open(f'{S}/SHOWCASE.md', 'w').write(''.join(o))
print('written', len(''.join(o)))
