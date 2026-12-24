#!/usr/bin/env python3
"""Summarize e1/raw.csv per PROTOCOL.md section 9. Prints Markdown tables."""
import csv, math, os, statistics as st

E1 = os.path.dirname(os.path.abspath(__file__))
rows = [r for r in csv.DictReader(open(os.path.join(E1, "raw.csv"))) if r["phase"] == "timed"]
order = list(dict.fromkeys(r["program"] for r in rows))


def q(xs):
    q1, med, q3 = st.quantiles(xs, n=4, method="inclusive")
    return dict(med=st.median(xs), iqr=q3 - q1, mn=min(xs), mx=max(xs), n=len(xs))


res = {}
for p in order:
    R = [float(r["wall_s"]) for r in rows if r["program"] == p and r["tool"] == "rattle"]
    C = [float(r["wall_s"]) for r in rows if r["program"] == p and r["tool"] == "cargo"]
    share = [float(r["proof_s"]) / float(r["wall_s"]) for r in rows if r["program"] == p and r["tool"] == "rattle"]
    res[p] = dict(r=q(R), c=q(C), ratio=st.median(R) / st.median(C), share=st.median(share),
                  proof=st.median([float(r["proof_s"]) for r in rows if r["program"] == p and r["tool"] == "rattle"]))

print("| Program | Rattle median (s) | Rattle IQR | Rattle min–max | cargo median (s) | cargo IQR | cargo min–max | Ratio | Proof-check share | n |")
print("|---|---|---|---|---|---|---|---|---|---|")
for p, v in res.items():
    r, c = v["r"], v["c"]
    print(f"| {p} | {r['med']:.2f} | {r['iqr']:.2f} | {r['mn']:.2f}–{r['mx']:.2f} | {c['med']:.3f} | {c['iqr']:.3f} | "
          f"{c['mn']:.3f}–{c['mx']:.3f} | {v['ratio']:.0f}× | {v['share']*100:.0f}% ({v['proof']:.2f} s) | {r['n']}/{c['n']} |")

ratios = [v["ratio"] for v in res.values()]
gm = math.exp(sum(map(math.log, ratios)) / len(ratios))
allR = [float(r["wall_s"]) for r in rows if r["tool"] == "rattle"]
allC = [float(r["wall_s"]) for r in rows if r["tool"] == "cargo"]
print()
print(f"OVERALL geomean ratio {gm:.1f}x; range {min(ratios):.0f}x–{max(ratios):.0f}x; "
      f"median Rattle {st.median(allR):.2f} s (n={len(allR)}), median cargo {st.median(allC):.3f} s (n={len(allC)}); "
      f"median proof share {st.median([v['share'] for v in res.values()])*100:.0f}%")
la = [float(r["loadavg1"]) for r in rows]
print(f"loadavg1 before timed runs: median {st.median(la):.2f}, max {max(la):.2f}; all ok: {all(r['ok']=='True' for r in rows)}")
