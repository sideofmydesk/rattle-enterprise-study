import sys, json, itertools, datetime
sys.path.insert(0,'/tmp/probe')
exec(open('/tmp/probe/cmp.py').read().split("random.seed")[0])
base={"financed":False,"collision":True,"comprehensive":True,"deductible_cents":50000,"at_fault_claims":0,"full_time_student":True,"gpa_tenths":30,"monthly":True}
bad=n=0
cases=[]
# Feb 29 births, quote dates around Feb28/Mar1, ages 15-26
for by in [1996,2000,2004,2008,2010]:
  for qy in range(by+14,by+28):
    for qd in ["02-27","02-28","02-29","03-01","03-02"]:
      try: datetime.date.fromisoformat(f"{qy}-{qd}")
      except: continue
      cases.append({"birth":f"{by}-02-29","quote_date":f"{qy}-{qd}"})
# birthdays around quote date for ages 15..26
for a in range(14,28):
  for bd in ["06-14","06-15","06-16","02-28","03-01","12-31","01-01"]:
    cases.append({"birth":f"{2026-a}-{bd}","quote_date":"2026-06-15"})
for dd in range(99990,100011): cases.append({"birth":"1980-01-01","quote_date":"2026-06-15","deductible_cents":dd})
for c in cases:
  for cl in [0,1]:
    r=dict(base); r.update(c); r["at_fault_claims"]=cl
    s,e=spec(r),eng(r); n+=1
    if s!=e:
      bad+=1
      if bad<=30: print(json.dumps(c),cl,"spec",s,"eng",e)
print(n,bad)
