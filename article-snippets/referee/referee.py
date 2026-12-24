#!/usr/bin/env python3
"""CI referee: build the C# and Java rule (fixed + the 8 showcase bugs), run each on inputs.txt, and compare
with the verified Rattle referee's output (ref.txt). Exit 1 if the fixed rule disagrees anywhere."""
import json, os, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bugs
D = os.path.dirname(os.path.abspath(__file__)); U = f'{os.getuid()}:{os.getgid()}'
def sh(cmd): return subprocess.run(cmd, shell=True, capture_output=True, text=True)
def variants(lang, src):
    s = open(src).read(); out = {'fixed': ('the rule as written', s)}
    for n, ch in bugs.BUGS(lang).items():
        desc, rest = ch[0], ch[1:]; out[n] = (desc, bugs.apply(rest, s))
    return out
res = {'inputs': sum(1 for _ in open(f'{D}/inputs.txt')), 'langs': {}}
ref = open(f'{D}/ref.txt').read().splitlines(); inputs = open(f'{D}/inputs.txt').read().splitlines()
# C#: one project dir per variant, all built in one SDK container
cs = variants('cs', f'{D}/cs/Program.cs'); vd = f'{D}/cs/variants'; shutil.rmtree(vd, ignore_errors=True)
for n, (_, s) in cs.items():
    os.makedirs(f'{vd}/{n}'); open(f'{vd}/{n}/Program.cs', 'w').write(s); shutil.copy(f'{D}/cs/Referee.csproj', f'{vd}/{n}/')
r = sh(f'sudo docker run --rm -e DOTNET_CLI_TELEMETRY_OPTOUT=1 -v {vd}:/v -w /v mcr.microsoft.com/dotnet/sdk:8.0 sh -c '
       f'\'for d in */; do (cd $d && dotnet build -c Release -o out -v q --nologo >build.log 2>&1 || echo FAIL $d); done\'')
sh(f'sudo chown -R {U} {vd}')
assert 'FAIL' not in r.stdout, r.stdout + r.stderr
# Java: one dir per variant, all compiled in one JDK container
jv = variants('java', f'{D}/java/Rule.java'); jd = f'{D}/java/variants'; shutil.rmtree(jd, ignore_errors=True)
for n, (_, s) in jv.items(): os.makedirs(f'{jd}/{n}'); open(f'{jd}/{n}/Rule.java', 'w').write(s)
r = sh(f'sudo docker run --rm -u {U} -v {jd}:/v -w /v eclipse-temurin:21-jdk sh -c \'for d in */; do javac -d $d/out $d/Rule.java || echo FAIL $d; done\'')
assert 'FAIL' not in r.stdout, r.stdout + r.stderr
def run(lang, n):
    prog = 'dotnet /app/Referee.dll' if lang == 'cs' else 'java -cp /app Rule'
    img = 'mcr.microsoft.com/dotnet/sdk:8.0' if lang == 'cs' else 'eclipse-temurin:21-jdk'
    mnt = f'{vd}/{n}/out' if lang == 'cs' else f'{jd}/{n}/out'
    inner = "s=$(date +%s%N); " + prog + "; e=$(date +%s%N); echo NS=$((e-s)) >&2"
    r = subprocess.run(['sudo', 'docker', 'run', '--rm', '-i', '-v', f'{mnt}:/app:ro', img, 'bash', '-c', inner],
                       stdin=open(f'{D}/inputs.txt'), capture_output=True, text=True)
    ns = [l for l in r.stderr.splitlines() if l.startswith('NS=')]
    return r.stdout.splitlines(), (round(int(ns[0][3:]) / 1e9, 3) if ns else None)
for lang, vs in (('cs', cs), ('java', jv)):
    res['langs'][lang] = {}
    for n, (desc, _) in vs.items():
        out, secs = run(lang, n)
        diff = [i for i, (a, b) in enumerate(zip(out, ref)) if a != b] + list(range(min(len(out), len(ref)), max(len(out), len(ref))))
        ex = None
        if diff:
            i = diff[0]; ex = {'line': i + 1, 'input': inputs[i], 'referee': ref[i], 'got': out[i] if i < len(out) else None}
        qok = sum(1 for i in diff if i < len(ref) and ref[i].startswith('1 '))
        uni = [i for i in diff if i % 2 == 0]; bnd = [i for i in diff if i % 2 == 1]   # even lines uniform, odd near a boundary
        res['langs'][lang][n] = {'desc': desc, 'disagreements': len(diff), 'uniform_half': len(uni), 'boundary_half': len(bnd),
                                 'caught_by_first_1000_uniform': any(i < 2000 for i in uni), 'of_quoted_by_referee': qok, 'first': ex, 'run_s': secs}
        print(f'{lang:4s} {n:20s} disagreements={len(diff):6d} uniform={len(uni):5d} boundary={len(bnd):5d} first1000uniform={any(i < 2000 for i in uni)} run={secs}s', flush=True)
t = time.perf_counter(); subprocess.run(f'{D}/bin/quote_ref < {D}/inputs.txt > /dev/null', shell=True); res['rattle_run_s'] = round(time.perf_counter() - t, 3)
json.dump(res, open(f'{D}/results.json', 'w'), indent=1)
bad = [l for l in res['langs'] if res['langs'][l]['fixed']['disagreements']]
print('REFEREE:', 'FAIL ' + ','.join(bad) if bad else 'PASS (fixed C# and Java agree with Rattle on every input)')
sys.exit(1 if bad else 0)
