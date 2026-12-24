import random, json, datetime
exec(open('/tmp/probe/cmp.py').read().split("random.seed")[0])
random.seed(7); bad=0; n=0
def run(r):
    global bad,n
    n+=1
    try: e=eng(r)
    except Exception as ex: e=("ERR",str(ex))
    s=spec(r)
    if s!=e:
        bad+=1
        if bad<=30: print(json.dumps(r),"spec",s,"eng",e)
base={"financed":False,"collision":True,"comprehensive":True,"deductible_cents":50000,"at_fault_claims":0,"full_time_student":True,"gpa_tenths":30,"monthly":True}
# century leap years
for by in [1896,1904,2080,2096,2084]:
  for qy in [1900,2100,2200,2000,2400,1901,2101,2104]:
    if qy<by: continue
    for qd in ["02-28","03-01"]:
      r=dict(base,birth=f"{by}-02-29",quote_date=f"{qy}-{qd}"); run(r)
# very wide random
for _ in range(1500):
    r={"quote_date":rdate(1900,2200),"birth":rdate(1800,2190),"financed":random.random()<.3,
       "collision":random.random()<.6,"comprehensive":random.random()<.6,
       "deductible_cents":random.choice([0,1,99999,100000,random.randrange(0,100001)]),
       "at_fault_claims":random.choice([0,1,2,10]),"full_time_student":random.random()<.4,
       "gpa_tenths":random.choice([0,29,30,31,40,41,50,100,random.randrange(0,200)]),"monthly":random.random()<.5}
    if r["birth"]>r["quote_date"]: continue
    run(r)
# ages 25..120 exact
for a in range(14,130):
    for cl in [0,1]:
        run(dict(base,birth=f"{2026-a}-06-15",quote_date="2026-06-15",at_fault_claims=cl,full_time_student=False))
        run(dict(base,birth=f"{2026-a}-06-16",quote_date="2026-06-15",at_fault_claims=cl))
print(n,bad)
