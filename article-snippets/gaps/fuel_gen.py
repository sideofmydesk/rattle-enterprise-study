# Writes gaps/fuel-recon/proofs/Fuel.antt: for each fuel-bounded walk in recon's spec, that one more
# unit of fuel past the length changes nothing (-more), and so any more fuel changes nothing (-enough).
# walk: (name, args before the list, list var, args after the list, fuel last)
W = [
 ("run_len",     ["k"],          "r", []),
 ("lines_n",     [],             "s", []),
 ("all_ok_n",    ["k"],          "s", []),
 ("cents_n",     [],             "s", []),
 ("ref_count_n", ["ref"],        "s", []),
 ("in_ledger_n", ["ref", "c"],   "s", []),
 ("classes_n",   [],             "s", ["prows", "led"]),
]
TY = {"k": "ℕ", "c": "ℕ", "ref": "List ℕ", "prows": "List ℕ", "led": "List ℕ"}
def binders(vs): return " ".join(f"({v} : {TY[v]})" for v in vs)
def call(f, pre, x, post, n): return " ".join([f] + pre + [x] + post + [n])
out = ["""-- Step budgets (Edition 5 gap fix). Every walk in the spec takes a count n that bounds the lines it
-- looks at, and the spec says "it is always called with length + 1, which is enough". These lemmas
-- prove that sentence: past the length, one more unit of fuel gives the same answer (-more), and so
-- does any amount more (-enough).

from Rattle.recon.specs use all_ok_n, cents_n, classes_n, has, in_ledger_n, index_of, lines_n, past, ref_count_n, run_len
from Prim.Native.Nat use suc, zero
from RattleGenerated.Prelude use Bool, List, length, refl, true, ℕ, ◌+◌, ◌<◌, ◌≡◌
from native.List use drop, length-drop

pub past-shorter : (b : ℕ) (xs : List ℕ) → has b xs ≡ true → length (past b xs) < length xs
past-shorter b xs h = grind (h, length-drop (suc (index_of b xs)) xs)
"""]
for f, pre, x, post in W:
    bs = binders(pre); bp = binders(post)
    p = " ".join(pre); q = " ".join(post)
    pv = (p + " " if p else ""); qv = (" " + q if q else "")
    ps = lambda xx, nn: call(f, pre, xx, post, nn)
    L = "(suc (length " + x + "))"; LM = "(suc (length " + x + ") + m)"; PX = "(past 10 " + x + ")"
    out.append(f"""
pub {f}-more : (n : ℕ) {bs} ({x} : List ℕ) {bp} → length {x} < n → {ps(x,'n')} ≡ {ps(x,'(suc n)')}
{f}-more zero {pv}{x}{qv} h = absurd omega
{f}-more (suc n) {pv}{x}{qv} h =
  let ih : has 10 {x} ≡ true → {ps(PX,'n')} ≡ {ps(PX,'(suc n)')}
         = λ hh. {f}-more n {pv}(past 10 {x}){qv} (omega (past-shorter 10 {x} hh)) in
  grind (ih)

pub {f}-enough : (m : ℕ) {bs} ({x} : List ℕ) {bp} → {ps(x, L)} ≡ {ps(x, LM)}
{f}-enough zero {pv}{x}{qv} =
  let z : suc (length {x}) + 0 ≡ suc (length {x}) = omega in grind_qf only (z)
{f}-enough (suc m) {pv}{x}{qv} =
  let e : suc (length {x}) + suc m ≡ suc (suc (length {x}) + m) = omega in
  grind (e, {f}-enough m {pv}{x}{qv}, {f}-more (suc (length {x}) + m) {pv}{x}{qv} (omega))
""")
open("gaps/fuel-recon/proofs/Fuel.antt", "w").write("".join(out))
