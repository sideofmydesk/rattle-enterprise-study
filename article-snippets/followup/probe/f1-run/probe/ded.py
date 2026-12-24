import sys, itertools, json
sys.argv=['x']; exec(open('/tmp/probe/cmp.py').read().split('random.seed')[0])
n=t=0
for d,fi,co,cp,cl,b,st in itertools.product(list(range(0,100001,2500))+[100001],[0,1],[0,1],[0,1],[0,1],['2008-06-15','1990-01-01'],[0,1]):
    r=dict(birth=b,quote_date='2026-06-15',financed=bool(fi),collision=bool(co),comprehensive=bool(cp),deductible_cents=d,at_fault_claims=cl,full_time_student=bool(st),gpa_tenths=35,monthly=True)
    e=eng(r); s=spec(r); t+=1
    if not s['ok']: e={"ok":e["ok"]} if not e["ok"] else e
    if e!=s:
        n+=1
        if n<=20: print(json.dumps(r),"\n eng",e,"\n spec",s)
print(t,"cases, mismatches",n)
