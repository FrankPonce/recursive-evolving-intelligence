#!/bin/bash
# LANG-2b Stage A (docs/research/lang-2b-prereg.md): CPS-FULL concept-presentation tasks, arms B0 / B1 / I1, at 1x and
# 4x (diagnostic), from same-family captured states. DIAGNOSTIC, spent F and dev material; family JSONs are custodian
# material read by concept_screen_full.py only.
# Archive layout (as verda_cpsfull.sh): data/a0/{DEV,F} with acquirability.jsonl, captures.jsonl, sample.json,
# trunk_config.json, caps/; data/fam/{DEV,F}.
# Usage (archive root): bash experiments/LANG-2b/verda_lang2b_stageA.sh [replicate]
#   replicate: the determinism replicate (prereg section 6): I1 only, both materials, fresh processes, outputs tagged
#   _rep; compare with the first run by experiments/LANG-2b/compare_runs.py
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; mkdir -p results/lang2b; lscpu | grep 'Model name' > results/lang2b/cpu.txt
L=results/lang2b/stageA.log
python3 -I $X/concept_screen_full.py --check "$(ls data/a0/F/caps/*__s0__*.pkl.gz | head -1)" > results/lang2b/check.log 2>&1
python3 -m unittest tests.test_induce >> results/lang2b/check.log 2>&1
grep -q "concept screen full check PASSED" results/lang2b/check.log
grep -q "^OK" results/lang2b/check.log
if [ "$1" = replicate ]; then ARMS="I1"; TAG="--tag rep"; L=results/lang2b/replicate.log; else ARMS="B0 B1 I1"; TAG=""; fi
for M in DEV F; do
  for A in $ARMS; do
    python3 -I $X/concept_screen_full.py data/a0/$M --families data/fam/$M --base family --arm $A --scales 1,4 --workers 8 $TAG >> $L 2>&1 || echo "stageA $M $A failed" >> $L
  done
  mkdir -p results/lang2b/$M; cp data/a0/$M/concept_screen_full_family* results/lang2b/$M/ 2>/dev/null || true
done
tail -n 5 $L
