"""The showcase's 8 bugs, as one-line changes to the C# and Java rule (same order and names as part 2)."""
def move_surcharge(s, kw):
    sur = '        // Rule 5.\n        if (claims == 1) premium = premium * 125 / 100;\n'
    you = f'        // Rule 3.\n        {kw} youthful = age < 25;\n'
    assert sur in s and you in s
    return s.replace(sur, '').replace(you, sur + you)
def BUGS(lang):
    kw = 'bool' if lang == 'cs' else 'boolean'
    age = 'AgeOn' if lang == 'cs' else 'ageOn'; dn = 'DayNumber' if lang == 'cs' else 'dayNumber'
    return {
        'b1_days365': ('Rule 1: age is days / 365', f'long age = {age}(v[0], v[1], v[2], v[3], v[4], v[5]);',
                       f'long age = ({dn}(v[3], v[4], v[5]) - {dn}(v[0], v[1], v[2])) / 365;'),
        'b2_age_gt_16': ('Rule 2: rejects 16-year-olds', 'if (age < 16) return declined;', 'if (age <= 16) return declined;'),
        'b3_youthful_le_25': ('Rule 3: youthful at 25 too', f'{kw} youthful = age < 25;', f'{kw} youthful = age <= 25;'),
        'b4_student_any_age': ('Rule 4: discount ignores youthful', 'if (youthful && student && gpa', 'if (student && gpa'),
        'b5_surcharge_first': ('Rule 5: surcharge before the youthful factor', lambda s: move_surcharge(s, kw)),
        'b6_financed_or': ('Rule 6: collision OR comprehensive', '!(collision && comprehensive)', '!(collision || comprehensive)'),
        'b7_deductible_lt': ('Rule 7: $1,000 exactly is refused', 'if (deductible > 100000) return declined;', 'if (deductible >= 100000) return declined;'),
        'b8_monthly_floor': ('Rule 10: installment rounds down', '(premium + 11) / 12 + 300', 'premium / 12 + 300'),
    }
def apply(change, s):
    if callable(change[0]): return change[0](s)
    old, new = change; assert s.count(old) == 1, old; return s.replace(old, new)
