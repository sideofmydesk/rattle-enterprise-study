import sys, json, datetime
sys.argv=['x']; exec(open('/tmp/probe/cmp.py').read().split('random.seed')[0])
def sub(d,y):
    try: return d.replace(year=d.year-y)
    except ValueError: return d.replace(year=d.year-y,day=28)
n=t=0
d=datetime.date(2027,1,1)
while d<=datetime.date(2028,12,31):
    for y in (16,25):
        for off in (-1,0,1):
            b=sub(d,y)+datetime.timedelta(off)
            r=dict(birth=b.isoformat(),quote_date=d.isoformat(),financed=False,collision=False,comprehensive=False,deductible_cents=0,at_fault_claims=0,full_time_student=False,gpa_tenths=0,monthly=False)
            e=eng(r); s=spec(r); t+=1
            if not s['ok']: e={"ok":e["ok"]} if not e["ok"] else e
            if e!=s:
                n+=1
                if n<=20: print(json.dumps(r),"age",age(r['birth'],r['quote_date']),"\n eng",e,"\n spec",s)
    d+=datetime.timedelta(1)
print(t,"cases, mismatches",n)
