#!/bin/bash
# CPS-FULL (ACQUIRE-1): REI's full ordinary solver on the concept-presentation tasks. DIAGNOSTIC, spent F and dev
# material; custodian material (family JSONs) is read by concept_screen_full.py only.
# Archive layout (as verda_mbx2.sh): data/a0/{DEV,F} = the local a0s0 OUT directories INCLUDING acquirability.jsonl and
# concept_screen.jsonl (from the custodian's local runs) and caps/; data/fam/{DEV,F} = family JSONs.
# Usage (archive root): bash experiments/MBX-A0-S0-diagnostics/verda_cpsfull.sh [family|first]
set -e
bash native/harness/build_linux.sh
X=experiments/MBX-A0-S0-diagnostics; B=${1:-family}; mkdir -p results/cpsfull; lscpu | grep 'Model name' > results/cpsfull/cpu.txt
L=results/cpsfull/cpsfull-$B.log
python3 -I $X/concept_screen_full.py --check "$(ls data/a0/F/caps/*__s0__*.pkl.gz | head -1)" > results/cpsfull/check.log 2>&1
tail -n 1 results/cpsfull/check.log
grep -q "concept screen full check PASSED" results/cpsfull/check.log
for M in DEV F; do
  python3 -I $X/concept_screen_full.py data/a0/$M --families data/fam/$M --base $B --workers 8 >> $L 2>&1 || echo "cpsfull $M failed" >> $L
  mkdir -p results/cpsfull/$M; cp data/a0/$M/concept_screen_full_$B* results/cpsfull/$M/ 2>/dev/null || true
done
tail -n 5 $L
