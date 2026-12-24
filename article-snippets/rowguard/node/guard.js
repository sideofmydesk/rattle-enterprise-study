// Row guard bench (Edition 5, part 4), Node 22. Same requests, modes and output as Guard.java.
'use strict';
const { Client } = require('pg');
const { spawnSync } = require('child_process');
const GUARD = '/guard/guard';
const WINDOW = "SELECT tenant, resource, policy_number || '|' || holder || '|' || ssn4 || '|' || premium_cents AS p " +
  'FROM policies WHERE resource >= $1 ORDER BY resource, id LIMIT $2';

let seed = 42;   // small deterministic PRNG (mulberry32)
function rnd(n) { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) % n; }

async function input(c, q, limit, rows) {
  let s = `C ${q.tenant} ${q.role}\n`;
  for (const r of (await c.query({ text: 'SELECT resource, deny FROM acl WHERE tenant = $1', values: [q.tenant], name: 'acl' })).rows)
    s += `${r.deny ? 'D' : 'A'} ${q.tenant} ${r.resource}\n`;
  for (const r of (await c.query({ text: 'SELECT field FROM field_rules WHERE role = $1', values: [q.role], name: 'fr' })).rows)
    s += `F ${q.role} ${r.field}\n`;
  for (const r of (await c.query({ text: WINDOW, values: [q.start, limit], name: 'win' })).rows) {
    const row = `R ${r.tenant} ${r.resource} ${r.p}`; rows.push(row); s += row + '\n';
  }
  return s;
}
function guard(s) {
  const r = spawnSync(GUARD, { input: s });
  if (r.status !== 0) throw new Error('guard exit ' + r.status);   // fail closed
  return r.stdout.toString('utf8').split('\n').filter(l => l.length);
}
async function reference(c, q, limit) {
  const m = (f, col) => `CASE WHEN EXISTS (SELECT 1 FROM field_rules WHERE role = $1 AND field = ${f}) THEN ${col} ELSE regexp_replace(${col}, '.', '*', 'g') END`;
  const sql = `SELECT 'R ' || w.tenant || ' ' || w.resource || ' ' || ${m(0, 'w.policy_number')} || '|' || ${m(1, 'w.holder')} || '|' || ` +
    `${m(2, 'w.ssn4')} || '|' || ${m(3, 'w.premium_cents::text')} AS line FROM (SELECT * FROM policies WHERE resource >= $2 ORDER BY resource, id LIMIT $3) w ` +
    'WHERE w.tenant = $4 AND EXISTS (SELECT 1 FROM acl a WHERE a.tenant = w.tenant AND a.resource = w.resource AND NOT a.deny) ' +
    'AND NOT EXISTS (SELECT 1 FROM acl a WHERE a.tenant = w.tenant AND a.resource = w.resource AND a.deny) ORDER BY w.resource, w.id';
  return (await c.query(sql, [q.role, q.start, limit, q.tenant])).rows.map(r => r.line);
}
const pct = (xs, p) => { const s = [...xs].sort((a, b) => a - b); return s[Math.round(p / 100 * (s.length - 1))]; };

(async () => {
  const a = process.argv.slice(2);
  // [export] line removed: Postgres client settings with a password literal. Recreate: const c = new Client({ host, database, user, password });
  await c.connect();
  try {
    if (a[0] === 'verify') {
      const n = +a[1], limit = +a[2]; let bad = 0, fetched = 0, shown = 0;
      for (let i = 0; i < n; i++) {
        const q = { tenant: 1 + rnd(20), role: 1 + rnd(4), start: 1 + rnd(200) };
        const rows = []; const got = guard(await input(c, q, limit, rows)); const want = await reference(c, q, limit);
        fetched += rows.length; shown += got.length;
        if (JSON.stringify(got) !== JSON.stringify(want)) { bad++; if (bad <= 3) console.log('MISMATCH', q, got, want); }
      }
      console.log(JSON.stringify({ lang: 'node', verify: n, limit, mismatches: bad, rows_fetched: fetched, rows_shown: shown }));
      return;
    }
    const guarded = a[1] === 'guarded', n = +a[2], limit = +a[3]; const t = [], g = [];
    for (let i = -50; i < n; i++) {
      const q = { tenant: 1 + rnd(20), role: 1 + rnd(3), start: 1 + rnd(200) };
      const t0 = process.hrtime.bigint(); const rows = []; const s = await input(c, q, limit, rows);
      const t1 = process.hrtime.bigint(); const out = guarded ? guard(s) : rows; const t2 = process.hrtime.bigint();
      if (!out) throw new Error();
      if (i >= 0) { t.push(Number(t2 - t0) / 1e6); g.push(Number(t2 - t1) / 1e6); }
    }
    const f = x => +x.toFixed(3);
    console.log(JSON.stringify({ lang: 'node', mode: a[1], n, limit, p50: f(pct(t, 50)), p95: f(pct(t, 95)), p99: f(pct(t, 99)), guard_p50: f(pct(g, 50)), guard_p99: f(pct(g, 99)) }));
  } finally { await c.end(); }
})().catch(e => { console.error(e); process.exit(1); });
