#!/usr/bin/env python3
"""Make one package per bug from showcase/quote: each is the fixed source with one change."""
import os, re, shutil, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(root, 'quote')
fixed = open(os.path.join(src, 'src/lib.rt')).read()

HELPERS_365 = '''/// Days before the first of month m in a year that is not a leap year.
#[total]
fn days_before(m: u32) -> u64
    ensures { result ≤ 334 }
{
    if m <= 1 { 0 } else if m == 2 { 31 } else if m == 3 { 59 } else if m == 4 { 90 }
    else if m == 5 { 120 } else if m == 6 { 151 } else if m == 7 { 181 } else if m == 8 { 212 }
    else if m == 9 { 243 } else if m == 10 { 273 } else if m == 11 { 304 } else { 334 }
}

/// Days from the start of year 0 to the date.
#[total]
fn day_number(d: Date) -> u64
    requires { d.year ≤ 9999 }
    ensures { result < 2 ^ 33 }
{
    let y = d.year as u64;
    let leap_days = y / 4 + y / 400 - y / 100;
    365 * y + leap_days + days_before(d.month) + d.day as u64
}

'''

def v1(s):
    # The first version: age from days / 365, no age_on helper.
    a = s.index('#[total]\nfn is_leap'); b = s.index('/// The quote:')
    s = s[:a] + HELPERS_365 + s[b:]
    return s.replace('    // Rule 1: age on the quote date.\n    let age = age_on(app.birth, app.quote_date);',
                     '    // Rule 1: age on the quote date.\n    let days = day_number(app.quote_date) - day_number(app.birth);\n    let age = (days / 365) as u32;')

def swap_surcharge(s):
    # Rule 5 applied before rule 3 (the youthful factor).
    sur = '    // Rule 5: one at-fault claim, surcharge after the discount.\n    if app.at_fault_claims == 1 {\n        premium = premium * 125 / 100;\n    }\n'
    you = '    // Rule 3: youthful under 25.\n'
    assert sur in s and you in s
    s = s.replace(sur, '')
    return s.replace(you, sur.replace('after the discount', 'applied first') + you)

BUGS = {
    'b1_days365': ('Rule 1: age is days / 365', v1),
    'b2_age_gt_16': ('Rule 2: the under-16 check rejects 16-year-olds (age > 16 to quote)',
        ('if age < 16 {', 'if age <= 16 {')),
    'b3_youthful_le_25': ('Rule 3: youthful at 25 too (age <= 25)',
        ('let youthful = age < 25;', 'let youthful = age <= 25;')),
    'b4_student_any_age': ('Rule 4: the good-student discount ignores the youthful condition',
        ('if youthful && app.full_time_student', 'if app.full_time_student')),
    'b5_surcharge_first': ('Rule 5: the surcharge is applied before the youthful factor', swap_surcharge),
    'b6_financed_or': ('Rule 6: a financed vehicle needs collision OR comprehensive',
        ('!(app.collision && app.comprehensive)', '!(app.collision || app.comprehensive)')),
    'b7_deductible_lt': ('Rule 7: a deductible of exactly $1,000 is refused (< for <=)',
        ('if app.deductible_cents > 100000 {', 'if app.deductible_cents >= 100000 {')),
    'b8_monthly_floor': ('Rule 10: the installment rounds down instead of up',
        ('(premium + 11) / 12 + 300', 'premium / 12 + 300')),
}

def apply(change, s):
    if callable(change): return change(s)
    old, new = change
    assert s.count(old) == 1, old
    return s.replace(old, new)

if __name__ == '__main__':
    for name, (desc, change) in BUGS.items():
        d = os.path.join(root, 'bugs', name)
        if os.path.exists(d): shutil.rmtree(d)
        shutil.copytree(src, d)
        s = apply(change, fixed)
        assert s != fixed
        open(os.path.join(d, 'src/lib.rt'), 'w').write(s)
        b = open(os.path.join(d, 'BUILD.bazel')).read().replace('name = "quote"', f'name = "{name}"')
        open(os.path.join(d, 'BUILD.bazel'), 'w').write(b)
        print(name, '-', desc)
