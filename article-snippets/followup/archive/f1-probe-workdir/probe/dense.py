import sys, json, datetime
sys.argv=['x']; exec(open('/tmp/probe/cmp.py').read().split('random.seed')[0])
base=dict(birth='2008-06-15',quote_date='2026-06-15',financed=True,collision=True,comprehensive=True,deductible_cents=50000,at_fault_claims=0,full_time_student=True,gpa_tenths=35,monthly=True)
cases=[]
for d in range(0,100201,100): cases.append(dict(base,deductible_cents=d))
for g in range(0,61): cases.append(dict(base,gpa_tenths=g))
q=datetime.date(2026,6,15); b=datetime.date(1999,1,1)
while b<=datetime.date(2011,12,31): cases.append(dict(base,birth=b.isoformat(),at_fault_claims=(b.day%2))); b+=datetime.timedelta(1)
n=0
for r in cases:
    e=eng(r); s=spec(r)
    if not s['ok']: e={"ok":e["ok"]} if not e["ok"] else e
    if e!=s:
        n+=1
        if n<=20: print(json.dumps(r),"\n eng",e,"\n spec",s)
print(len(cases),"cases, mismatches",n)
