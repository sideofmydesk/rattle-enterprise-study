import sys, itertools, json
sys.argv=['x']; exec(open('/tmp/probe/cmp.py').read().split('random.seed')[0])
births=['2010-06-15','2008-06-15','2005-06-15','2001-06-16','2001-06-15','1990-01-01','1950-01-01']
n=t=0
for b,fi,co,cp,cl,st,g,m in itertools.product(births,[0,1],[0,1],[0,1],[0,1],[0,1],[0,29,30,31,40,1000],[0,1]):
    r=dict(birth=b,quote_date='2026-06-15',financed=bool(fi),collision=bool(co),comprehensive=bool(cp),deductible_cents=50000,at_fault_claims=cl,full_time_student=bool(st),gpa_tenths=g,monthly=bool(m))
    e=eng(r); s=spec(r); t+=1
    if not s['ok']: e={"ok":e["ok"]} if not e["ok"] else e
    if e!=s:
        n+=1
        if n<=20: print(json.dumps(r),"\n eng",e,"\n spec",s)
print(t,"cases, mismatches",n)
