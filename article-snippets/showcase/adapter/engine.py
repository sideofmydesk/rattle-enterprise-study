#!/usr/bin/env python3
"""A stand-in for the rating engine of record, behind a small JSON adapter on 127.0.0.1.
Invented rules, no real insurer. It applies rules 1-10 of specs/Lib.antt plus one more (rule 11)
that the spec leaves out. Every request is logged to requests.jsonl."""
import json, sys, time, os
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'requests.jsonl')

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
    'household': 'list of up to 2 other members of the household: {"birth": "YYYY-MM-DD", "listed": bool, "excluded": bool}; default []',
}

def quote(a):
    q = date(a['quote_date']); b = date(a['birth'])
    if b[0] > q[0]: raise ValueError('birth after quote date')
    hh = a.get('household', [])
    if len(hh) > 2: raise ValueError('at most 2 household members')
    no = {'ok': False, 'annual_cents': 0, 'installment_cents': 0}
    age = age_on(b, q)
    if age < 16: return no
    if a['financed'] and not (a['collision'] and a['comprehensive']): return no
    if a['deductible_cents'] > 100000: return no
    if a['at_fault_claims'] >= 2: return no
    # Rule 11: every other household member aged 16 or more on the quote date is listed or excluded.
    for m in hh:
        mb = date(m['birth'])
        if mb[0] <= q[0] and age_on(mb, q) >= 16 and not (m.get('listed') or m.get('excluded')): return no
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
    def do_GET(self):
        if self.path == '/':
            self._send(200, {'service': 'quote adapter (synthetic)', 'POST /quote': 'JSON object with these fields', 'fields': FIELDS})
        else: self._send(404, {'error': 'not found'})
    def do_POST(self):
        n = int(self.headers.get('Content-Length', 0)); raw = self.rfile.read(n)
        try:
            if self.path != '/quote': raise LookupError
            a = json.loads(raw); r = quote(a); code = 200
        except LookupError: r, code = {'error': 'not found'}, 404
        except Exception as e: r, code = {'error': f'{type(e).__name__}: {e}'}, 400
        with open(LOG, 'a') as f: f.write(json.dumps({'t': time.time(), 'req': raw.decode(errors='replace'), 'code': code, 'resp': r}) + '\n')
        self._send(code, r)
    def log_message(self, *a): pass

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 18090
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
