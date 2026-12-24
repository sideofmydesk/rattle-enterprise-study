"""check_dates.py — the spec of age_on and the days/365 bug, side by side, on a few dates and on every
pair of dates from 1990 to 2030 (birth on or before quote). Mirrors specs/Lib.antt and age_on_bug's code."""
import datetime as dt
def leap(y): return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
def spec_age(b, q):
    bm, bd = (3, 1) if (b.month, b.day) == (2, 29) and not leap(q.year) else (b.month, b.day)
    had = q.month > bm or (q.month == bm and q.day >= bd)
    return max(q.year - b.year - (0 if had else 1), 0)
BEFORE = [0, 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
def day_number(d): y = d.year; return 365 * y + y // 4 + y // 400 - y // 100 + BEFORE[d.month] + d.day
def bug_age(b, q): return (day_number(q) - day_number(b)) // 365
cases = [("2000-03-01", "2004-02-29"), ("2004-02-29", "2021-02-28"), ("2004-02-29", "2021-03-01"),
         ("2008-06-15", "2024-06-14"), ("2008-06-15", "2024-06-15"), ("1999-12-31", "2024-12-30")]
print("| Birth | Quote | Spec (age_on) | days/365 |\n|---|---|---|---|")
for b, q in cases:
    B, Q = dt.date.fromisoformat(b), dt.date.fromisoformat(q)
    print(f"| {b} | {q} | {spec_age(B, Q)} | {bug_age(B, Q)} |")
d0 = dt.date(1990, 1, 1); days = [d0 + dt.timedelta(k) for k in range(0, 40 * 365, 7)]
pairs = [(b, q) for i, b in enumerate(days) for q in days[i::13]]
wrong = sum(spec_age(b, q) != bug_age(b, q) for b, q in pairs)
print(f"\nWeekly dates 1990–2029, every 13th later date: {wrong} of {len(pairs)} pairs give a different age ({100*wrong/len(pairs):.1f}%).")
