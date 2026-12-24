#!/usr/bin/env python3
"""Added latency of the request check under the Lambda .NET 8 image + RIE, 256 MB, on 127.0.0.1 only.
For each handler (Baseline, Checked, PInvoke) and CPU setting: N cold starts (fresh container, first
invoke) and W warm invokes. Records client round trip, RIE's REPORT Duration and the in-handler check time."""
import http.client, json, re, statistics as st, subprocess, sys, time
IMG = 'e5-requestcheck:1'; PORT = 9000; NAME = 'e5rc-lat'
N_COLD = int(sys.argv[1]) if len(sys.argv) > 1 else 10
N_WARM = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
CPUS = [None, '0.145']   # None: no CPU cap. 0.145 ~ 256/1769 of a vCPU, Lambda's share at 256 MB (approximation).

def sh(*a): return subprocess.run(['sudo', 'docker', *a], capture_output=True, text=True)
def event(i):
    now = int(time.time())
    body = '{"op":"quote","policy_number":%d,"amount_cents":%d}' % (10000000 + i % 1000, 1000 * (i % 97))
    return json.dumps({'claims': f'exp={now+600} nbf={now-60} iss=idp.example aud=quotes-api scope=quote:write,quote:read', 'body': body})
def start(handler, cpus):
    sh('rm', '-f', NAME)
    args = ['run', '-d', '--name', NAME, '--memory', '256m', '--memory-swap', '256m', '-e', 'AWS_LAMBDA_FUNCTION_MEMORY_SIZE=256', '-p', f'127.0.0.1:{PORT}:8080']
    if cpus: args += ['--cpus', cpus]
    r = sh(*args, IMG, f'RequestCheck::RequestCheck.Functions::{handler}'); assert r.returncode == 0, r.stderr
    for _ in range(200):   # wait for RIE to listen (the function itself starts on the first invoke)
        try:   # a GET gets an HTTP answer once RIE listens; it doesn't start the function
            c = http.client.HTTPConnection('127.0.0.1', PORT, timeout=1); c.request('GET', '/'); c.getresponse().read(); c.close(); return
        except (OSError, http.client.HTTPException): time.sleep(0.05)
    raise RuntimeError('RIE did not start')
def invoke(conn, i):
    t = time.perf_counter()
    conn.request('POST', '/2015-03-31/functions/function/invocations', body=event(i)); r = json.loads(conn.getresponse().read())
    return (time.perf_counter() - t) * 1000, r
def reports():
    log = sh('logs', NAME).stdout + sh('logs', NAME).stderr
    inits = [float(x) for x in re.findall(r'INIT REPORT\(durationMs: ([\d.]+)\)', log)]
    durs = [float(x) for x in re.findall(r'REPORT RequestId: \S+\s+(?:Init Duration: [\d.]+ ms\s+)?Duration: ([\d.]+) ms', log)]
    return inits, durs
def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))]
def summ(xs): return {'n': len(xs), 'p50': round(pct(xs, 50), 3), 'p95': round(pct(xs, 95), 3), 'p99': round(pct(xs, 99), 3), 'mean': round(st.mean(xs), 3)} if xs else None

out = {'when': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'n_cold': N_COLD, 'n_warm': N_WARM, 'runs': {}}
for cpus in CPUS:
    for h in ['Baseline', 'Checked', 'PInvoke']:
        key = f'{h}@{cpus or "nocap"}'; cold_rtt, cold_dur, cold_init, cold_check = [], [], [], []
        for k in range(N_COLD):
            start(h, cpus); conn = http.client.HTTPConnection('127.0.0.1', PORT, timeout=60)
            ms, r = invoke(conn, k); assert r.get('verdict') == 0, r
            inits, durs = reports(); cold_rtt.append(ms); cold_dur += durs[:1]; cold_init += inits[:1]; cold_check.append(r['check_us'] / 1000)
        # warm: same container as the last cold start
        rtt, chk = [], []
        for i in range(20): invoke(conn, i)
        for i in range(N_WARM):
            ms, r = invoke(conn, i); assert r.get('verdict') == 0, r; rtt.append(ms); chk.append(r['check_us'] / 1000)
        _, durs = reports()
        out['runs'][key] = {'cold_rtt_ms': summ(cold_rtt), 'cold_report_duration_ms': summ(cold_dur), 'cold_init_ms': summ(cold_init),
                            'cold_check_ms': summ(cold_check), 'warm_rtt_ms': summ(rtt), 'warm_report_duration_ms': summ(durs[-N_WARM:]),
                            'warm_check_ms': summ(chk)}
        sh('rm', '-f', NAME)
        print(key, json.dumps(out['runs'][key]), flush=True)
json.dump(out, open('/srv/workspaces/article-snippets/lambda/latency.json', 'w'), indent=1)
