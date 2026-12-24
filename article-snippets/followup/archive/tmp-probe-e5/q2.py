import json,sys,random,urllib.request
sys.path.insert(0,'/tmp/probe'); 
from q import spec, age
random.seed(2); bad=0
for _ in range(400):
    a=dict(birth=f"{random.randint(1950,2008)}-0{random.randint(1,9)}-1{random.randint(0,9)}",quote_date=f"{random.choice([2025,2026])}-0{random.randint(1,9)}-1{random.randint(0,9)}",financed=False,collision=random.random()<.5,comprehensive=random.random()<.5,deductible_cents=50000,at_fault_claims=random.choice([0,1,2]),full_time_student=random.random()<.5,gpa_tenths=35,monthly=random.random()<.5)
    a['household']=[dict(birth=f"{random.randint(1950,2020)}-0{random.randint(1,9)}-1{random.randint(0,9)}",listed=random.random()<.5,excluded=random.random()<.5) for _ in range(random.randint(0,2))]
    s=spec(a)
    if s['ok'] and any(age(h['birth'],a['quote_date'])>=16 and not h['listed'] and not h['excluded'] for h in a['household']): s={'ok':False,'annual_cents':0,'installment_cents':0}
    e=json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:18090/quote",json.dumps(a).encode(),{"Content-Type":"application/json"})).read())
    if e!=s: bad+=1; print(a,e,s)
print("mismatches",bad)
