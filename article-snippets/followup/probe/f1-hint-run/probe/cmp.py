import json, random, urllib.request, datetime, sys
U="http://127.0.0.1:18091/quote"
def leap(y): return (y%4==0 and y%100!=0) or y%400==0
def age(b,q):
    by,bm,bd=b; qy,qm,qd=q
    if bm==2 and bd==29 and not leap(qy): had = qm>3 or (qm==3 and qd>=1)
    else: had = bm<qm or (bm==qm and bd<=qd)
    return qy-by if had else qy-by-1
def spec(r):
    b=tuple(map(int,r["birth"].split("-"))); q=tuple(map(int,r["quote_date"].split("-")))
    a=age(b,q); c=r["collision"]; k=r["comprehensive"]; cl=r["at_fault_claims"]
    if not (a>=16 and (not r["financed"] or (c and k)) and r["deductible_cents"]<=100000 and cl<2): return (False,0,0)
    p=61337+(40013 if c else 0)+(14999 if k else 0)
    y=a<25
    if y: p=p*150//100
    if y and r["full_time_student"] and r["gpa_tenths"]>=30 and cl==0: p=p*90//100
    if cl==1: p=p*125//100
    i=(p+11)//12+300 if r["monthly"] else p
    return (True,p,i)
def eng(r):
    req=urllib.request.Request(U,json.dumps(r).encode(),{"Content-Type":"application/json"})
    d=json.load(urllib.request.urlopen(req)); return (d["ok"],d["annual_cents"],d["installment_cents"])
def rdate(y0,y1):
    d=datetime.date(y0,1,1)+datetime.timedelta(days=random.randrange((datetime.date(y1,12,31)-datetime.date(y0,1,1)).days))
    return d.isoformat()
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
n=bad=0
for _ in range(int(sys.argv[2]) if len(sys.argv)>2 else 1500):
    r={"quote_date":rdate(2020,2030),"birth":rdate(1940,2014),"financed":random.random()<.3,
       "collision":random.random()<.6,"comprehensive":random.random()<.6,
       "deductible_cents":random.choice([0,25000,50000,100000,100001,150000,random.randrange(0,200001)]),
       "at_fault_claims":random.choice([0,0,0,1,1,2,3]),"full_time_student":random.random()<.4,
       "gpa_tenths":random.randrange(0,41),"monthly":random.random()<.5}
    s,e=spec(r),eng(r); n+=1
    if s!=e:
        bad+=1
        if bad<=25: print(json.dumps(r),"spec",s,"eng",e)
print(n,"tests",bad,"mismatches")
