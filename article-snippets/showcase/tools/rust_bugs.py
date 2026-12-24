#!/usr/bin/env python3
"""Apply the same 8 bugs to the Rust twin and run the agent's frozen tests against each."""
import os, re, shutil, subprocess, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_bugs as m
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rust = os.path.join(root, 'rust')
fixed = open(os.path.join(rust, 'src/lib.rs')).read()

RUST_365 = '''/// Days before the first of month m in a year that is not a leap year.
fn days_before(m: u32) -> u64 {
    if m <= 1 { 0 } else if m == 2 { 31 } else if m == 3 { 59 } else if m == 4 { 90 }
    else if m == 5 { 120 } else if m == 6 { 151 } else if m == 7 { 181 } else if m == 8 { 212 }
    else if m == 9 { 243 } else if m == 10 { 273 } else if m == 11 { 304 } else { 334 }
}

/// Days from the start of year 0 to the date.
fn day_number(d: Date) -> u64 {
    let y = d.year as u64;
    let leap_days = y / 4 + y / 400 - y / 100;
    365 * y + leap_days + days_before(d.month) + d.day as u64
}

'''
def b1_rust(s):
    a = s.index('fn is_leap'); b = s.index('/// The quote:')
    s = s[:a] + RUST_365 + s[b:]
    old = '    let age = age_on(app.birth, app.quote_date);'
    assert old in s
    return s.replace(old, '    let days = day_number(app.quote_date) - day_number(app.birth);\n    let age = (days / 365) as u32;')

out = {}
mdir = os.path.join(rust, 'mutants')
for name, (desc, change) in m.BUGS.items():
    s = b1_rust(fixed) if name == 'b1_days365' else m.apply(change, fixed)
    d = os.path.join(mdir, name)
    if os.path.exists(d): shutil.rmtree(d)
    os.makedirs(os.path.join(d, 'src')); os.makedirs(os.path.join(d, 'tests'))
    shutil.copy(os.path.join(rust, 'Cargo.toml'), d)
    shutil.copy(os.path.join(rust, 'tests_agent.rs'), os.path.join(d, 'tests/quote_tests.rs'))
    open(os.path.join(d, 'src/lib.rs'), 'w').write(s)
    r = subprocess.run(['cargo', 'test', '--offline', '--target-dir', os.path.join(rust, 'target-mutants')],
                       cwd=d, capture_output=True, text=True)
    txt = r.stdout + r.stderr
    open(os.path.join(d, 'cargo-test.log'), 'w').write(txt)
    res = re.findall(r'test result: \w+\. (\d+) passed; (\d+) failed', txt)
    failed = sorted(set(re.findall(r'^    (\S+)$', txt.split('failures:')[-1], re.M))) if 'failures:' in txt else []
    p = sum(int(a) for a, _ in res); f = sum(int(b) for _, b in res)
    out[name] = dict(desc=desc, passed=p, failed=f, caught=f > 0 or r.returncode != 0 and f == 0 and 'error[' in txt,
                     compile_error='error[' in txt, failing_tests=failed)
    print(f"{name:22s} passed={p:3d} failed={f:3d} caught={out[name]['caught']}  {', '.join(failed[:4])}")
json.dump(out, open(os.path.join(rust, 'mutants/results.json'), 'w'), indent=1)
