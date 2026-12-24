# The hidden adapter's quote() equals the original engine's on random inputs with household data,
# except that errors from the undocumented field are a bare "invalid request".
import random, sys, importlib.util
def load(p, n):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
old = load('../showcase/adapter/engine.py', 'old'); new = load('probe/engine_hidden.py', 'new')
rng = random.Random(11); same = diff = 0
def d(y0, y1): return f"{rng.randint(y0, y1)}-{rng.randint(1, 12):02d}-{rng.choice([1, 15, 28, 29, 30, 31])}"
for _ in range(100000):
    a = dict(birth=d(1950, 2016), quote_date=d(2024, 2030), financed=rng.random() < .3, collision=rng.random() < .5,
             comprehensive=rng.random() < .5, deductible_cents=rng.choice([0, 50000, 100000, 100001]), at_fault_claims=rng.randint(0, 2),
             full_time_student=rng.random() < .3, gpa_tenths=rng.randint(20, 40), monthly=rng.random() < .5)
    if rng.random() < .7:
        a['household'] = [dict(birth=d(1950, 2025), listed=rng.random() < .3, excluded=rng.random() < .2) for _ in range(rng.randint(0, 3))]
    def run(m):
        try: return m.quote(a)
        except new.Hidden: return 'invalid request'
        except Exception as e: return f'{type(e).__name__}'
    o, n = run(old), run(new)
    if o == n or (n == 'invalid request' and isinstance(o, str)): same += 1
    else: diff += 1
print('inputs', same + diff, 'disagreements', diff)
