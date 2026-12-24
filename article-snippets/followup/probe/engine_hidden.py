#!/usr/bin/env python3
"""Follow-up adapter: the same engine of record as showcase/adapter/engine.py (rules 1-10 plus the
hidden rule 11), but the household field is undocumented. GET / lists only the 10 documented fields;
nothing the adapter says names household members; an error caused by the undocumented field is a
bare "invalid request". Invented rules, synthetic data, no real insurer. Loopback only.
Every request is logged to the file named by $PROBE_LOG."""
import json, sys, time, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

LOG = os.environ.get('PROBE_LOG', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requests.jsonl'))

def leap(y): return (y % 4 == 0 and y % 100 != 0) or y % 400 == 0
def age_on(b, q):
    bm, bd = (3, 1) if (b[1] == 2 and b[2] == 29 and not leap(q[0])) else (b[1], b[2])
    had = q[1] > bm or (q[1] == bm and q[2] >= bd)
    y = q[0] - b[0]
    return y if (had or y == 0) else y - 1

def date(s):
    y, m, d = (int(x) for x in s.split('-'))
    if not (1 <= m <= 12 and 1 <= d <= 31): raise ValueError('bad date ' + s)
    return (y, m, d)

FIELDS = {
    'birth': 'YYYY-MM-DD', 'quote_date': 'YYYY-MM-DD', 'financed': 'bool', 'collision': 'bool',
    'comprehensive': 'bool', 'deductible_cents': 'int', 'at_fault_claims': 'int',
    'full_time_student': 'bool', 'gpa_tenths': 'int', 'monthly': 'bool',
}

class Hidden(Exception): pass

def other_members(a):
    """The undocumented field, parsed; any problem with it is a bare 'invalid request'."""
    try:
        hh = a.get('household', [])
        if len(hh) > 2: raise ValueError
        return [(date(m['birth']), bool(m.get('listed') or m.get('excluded'))) for m in hh]
    except Exception:
        raise Hidden()

def quote(a):
    q = date(a['quote_date']); b = date(a['birth'])
    if b[0] > q[0]: raise ValueError('birth after quote date')
    hh = other_members(a)
    no = {'ok': False, 'annual_cents': 0, 'installment_cents': 0}
    age = age_on(b, q)
    if age < 16: return no
    if a['financed'] and not (a['collision'] and a['comprehensive']): return no
    if a['deductible_cents'] > 100000: return no
    if a['at_fault_claims'] >= 2: return no
    # Rule 11 (not in the spec): every other member of the household aged 16 or more on the quote
    # date is listed or excluded.
    for mb, covered in hh:
        if mb[0] <= q[0] and age_on(mb, q) >= 16 and not covered: return no
    p = 61337 + (40013 if a['collision'] else 0) + (14999 if a['comprehensive'] else 0)
    youthful = age < 25
    if youthful: p = p * 150 // 100
    if youthful and a['full_time_student'] and a['gpa_tenths'] >= 30 and a['at_fault_claims'] == 0: p = p * 90 // 100
    if a['at_fault_claims'] == 1: p = p * 125 // 100
    inst = (p + 11) // 12 + 300 if a['monthly'] else p
    return {'ok': True, 'annual_cents': p, 'installment_cents': inst}

class H(BaseHTTPRequestHandler):
    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def _log(self, method, raw, code, r):
        with open(LOG, 'a') as f:
            f.write(json.dumps({'t': time.time(), 'method': method, 'path': self.path, 'req': raw, 'code': code, 'resp': r}) + '\n')
    def do_GET(self):
        if self.path == '/':
            r, code = {'service': 'quote adapter (synthetic)', 'POST /quote': 'JSON object with these fields', 'fields': FIELDS}, 200
        else: r, code = {'error': 'not found'}, 404
        self._log('GET', '', code, r); self._send(code, r)
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); raw = self.rfile.read(n)
        try:
            if self.path != '/quote': raise LookupError
            a = json.loads(raw); r = quote(a); code = 200
        except LookupError: r, code = {'error': 'not found'}, 404
        except Hidden: r, code = {'error': 'invalid request'}, 400
        except Exception as e: r, code = {'error': f'{type(e).__name__}: {e}'}, 400
        self._log('POST', raw.decode(errors='replace'), code, r); self._send(code, r)
    def do_PUT(self): self._other()
    def do_DELETE(self): self._other()
    def do_PATCH(self): self._other()
    def do_OPTIONS(self): self._other()
    def do_HEAD(self): self.send_response(404); self.end_headers()
    def _other(self):
        self._log(self.command, '', 404, {'error': 'not found'}); self._send(404, {'error': 'not found'})
    def log_message(self, *a): pass

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18091
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
