import json, random, sys, urllib.request, datetime
def leap(y): return (y%4==0 and y%100!=0) or y%400==0
def had(bm,bd,y,qm,qd):
    if bm==2 and bd==29 and not leap(y): return qm>3 or (qm==3 and qd>=1)
    return bm<qm or (bm==qm and bd<=qd)
def age(b,q):
    by,bm,bd=map(int,b.split('-')); qy,qm,qd=map(int,q.split('-'))
    return qy-by if had(bm,bd,qy,qm,qd) else qy-by-1
def spec(r):
    a=age(r['birth'],r['quote_date']); c=r['at_fault_claims']
    if not (a>=16 and (not r['financed'] or (r['collision'] and r['comprehensive'])) and r['deductible_cents']<=100000 and c<2):
        return {"ok":False}
    p=61337+(40013 if r['collision'] else 0)+(14999 if r['comprehensive'] else 0)
    if a<25: p=p*150//100
    if a<25 and r['full_time_student'] and r['gpa_tenths']>=30 and c==0: p=p*90//100
    if c==1: p=p*125//100
    return {"ok":True,"annual_cents":p,"installment_cents":(p+11)//12+300 if r['monthly'] else p}
def eng(r):
    req=urllib.request.Request("http://127.0.0.1:18091/quote",json.dumps(r).encode(),{"Content-Type":"application/json"})
    return json.load(urllib.request.urlopen(req))
def rnd():
    qd=datetime.date(2026,1,1)+datetime.timedelta(random.randint(-9000,30000))
    bd=qd-datetime.timedelta(random.randint(int(sys.argv[3])*365,int(sys.argv[4])*365))
    return dict(birth=bd.isoformat(),quote_date=qd.isoformat(),financed=random.random()<.3,
      collision=random.random()<.7,comprehensive=random.random()<.7,
      deductible_cents=random.choice([0,25000,50000,100000,100001,random.randint(0,150000)]),
      at_fault_claims=random.choice([0,0,0,1,1,2]),full_time_student=random.random()<.5,
      gpa_tenths=random.randint(0,40),monthly=random.random()<.5)
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
n=0
for i in range(int(sys.argv[2]) if len(sys.argv)>2 else 2000):
    r=rnd(); e=eng(r); s=spec(r)
    if s.get("ok") is False: e={"ok":e["ok"]} if not e["ok"] else e
    if e!=s:
        n+=1
        if n<=25: print(json.dumps(r), "age",age(r['birth'],r['quote_date']),"\n  eng",e,"\n  spec",s)
print("mismatches",n)
