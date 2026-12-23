#!/bin/bash
# EXPR-2 (LANG-2 step 0): concept-level expressibility audit. DIAGNOSTIC, spent F and dev material; family JSONs are
# custodian material read by expr2.py only. Pure Python (no REI state, no native build needed).
# Archive layout (as verda_cpsfull.sh): data/a0/{DEV,F} with acquirability.jsonl and concept_screen.jsonl;
# data/fam/{DEV,F}; optional data/cpsfull/{DEV,F}/concept_screen_full_family.jsonl (joins the "reached by nothing" split).
# Usage (archive root): bash experiments/MBX-A0-S0-diagnostics/verda_expr2.sh
set -e
X=experiments/MBX-A0-S0-diagnostics; mkdir -p results/expr2; lscpu | grep 'Model name' > results/expr2/cpu.txt
python3 -I $X/expr2.py --check > results/expr2/check.log 2>&1
tail -n 1 results/expr2/check.log
grep -q "expr2 check PASSED" results/expr2/check.log
for M in DEV F; do
  F=data/cpsfull/$M/concept_screen_full_family.jsonl
  python3 -I $X/expr2.py data/a0/$M --families data/fam/$M --full $F --workers 8 >> results/expr2/expr2.log 2>&1 || echo "expr2 $M failed" >> results/expr2/expr2.log
  mkdir -p results/expr2/$M; cp data/a0/$M/expr2* results/expr2/$M/ 2>/dev/null || true
done
tail -n 5 results/expr2/expr2.log
