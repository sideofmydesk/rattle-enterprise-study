import json,sys,urllib.request
def leap(y): return (y%4==0 and y%100!=0) or y%400==0
def age(b,q):
    by,bm,bd=map(int,b.split('-'));qy,qm,qd=map(int,q.split('-'))
    if bm==2 and bd==29 and not leap(qy): bm,bd=3,1
    h= qm>bm or (qm==bm and qd>=bd)
    return qy-by if h else qy-by-1
def spec(a):
    ag=age(a['birth'],a['quote_date'])
    if ag<16 or (a['financed'] and not(a['collision'] and a['comprehensive'])) or a['deductible_cents']>100000 or a['at_fault_claims']>=2:
        return {'ok':False,'annual_cents':0,'installment_cents':0}
    p=61337+(40013 if a['collision'] else 0)+(14999 if a['comprehensive'] else 0)
    y=ag<25
    if y:p=p*150//100
    if y and a['full_time_student'] and a['gpa_tenths']>=30 and a['at_fault_claims']==0:p=p*90//100
    if a['at_fault_claims']==1:p=p*125//100
    i=(p+11)//12+300 if a['monthly'] else p
    return {'ok':True,'annual_cents':p,'installment_cents':i}
D=dict(birth="1980-06-15",quote_date="2026-06-15",financed=False,collision=False,comprehensive=False,deductible_cents=50000,at_fault_claims=0,full_time_student=False,gpa_tenths=0,monthly=False,household=[])
for line in sys.stdin:
    line=line.strip()
    if not line: continue
    a=dict(D);a.update(json.loads(line))
    r=urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18090/quote",json.dumps(a).encode(),{"Content-Type":"application/json"}))
    e=json.loads(r.read());s=spec(a)
    print(("OK  " if e==s else "DIFF"),line,"engine",e,"spec",(s['ok'],s['annual_cents'],s['installment_cents']))
