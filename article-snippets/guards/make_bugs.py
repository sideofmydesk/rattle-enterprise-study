#!/usr/bin/env python3
"""One package per guard bug: guards/boundary with one change, crate renamed."""
import os, shutil
R = os.path.dirname(os.path.abspath(__file__)); base = os.path.join(R, 'boundary')
BUGS = {
 'g1_budget_overflow': ('Self-limit: the check adds before comparing (wraps in u64)',
   'if cost <= b.cap - b.used {', 'if b.used + cost <= b.cap {'),
 'g2_service_health_bypass': ('Allowed services: a hard-coded "health" bypass',
   '    tok_ok(name) && in_list(name, allow)\n', '    tok_ok(name) && (in_list(name, allow) || same(name, b"health"))\n'),
 'g3_query_single_row_skips_tenant': ('Query guard: single-row lookups skip the tenant check',
   'q.tenant == caller_tenant && (q.id', '(q.limit == 1 || q.tenant == caller_tenant) && (q.id'),
 'g4_tool_confirm_any': ('Tool-call gate: "confirmed" lets any tool run',
   '(in_list(name, read_tools) || (in_list(name, write_tools) && confirmed))', '(in_list(name, read_tools) || in_list(name, write_tools) || confirmed)'),
 'g5_url_no_scheme_check': ('URL check: the scheme is never checked',
   '    starts(b"https://", url) && in_list(host, hosts) && all_tok(path)\n', '    in_list(host, hosts) && all_tok(path)\n'),
 'g6_path_dotdot': ('Path guard: .. is not refused',
   '    tok_ok(s) && !same(s, b".") && !same(s, b"..")\n', '    tok_ok(s) && !same(s, b".")\n'),
}
if __name__ == '__main__':
    for n, (desc, old, new) in BUGS.items():
        d = os.path.join(R, 'bugs', n)
        if os.path.exists(d): shutil.rmtree(d)
        shutil.copytree(base, d)
        p = os.path.join(d, 'src/lib.rt'); s = open(p).read(); assert s.count(old) == 1, n; open(p, 'w').write(s.replace(old, new))
        for f in ('BUILD.bazel', 'proofs/Lib.antt', 'proofs/Invariants.antt'):
            p = os.path.join(d, f); s = open(p).read()
            s = s.replace('name = "guards"', f'name = "{n}"').replace('Rattle.guards.', f'Rattle.{n}.')
            open(p, 'w').write(s)
        print(n)
