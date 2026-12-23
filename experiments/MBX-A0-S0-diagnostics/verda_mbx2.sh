#!/bin/bash
# MBX diagnostics, second wave (code: the MBX session's cascade.py / analyst.py / analyze.py; DIAGNOSTIC, spent F and
# dev material). Archive layout: data/dev (dev io), data/io (spent F io), data/a0/{DEV,F} (A0 outputs incl. captures),
# data/fam/{DEV,F} (family JSONs: custodian material, used by analyst.py only).
# Usage (archive root): bash experiments/MBX-A0-S0-diagnostics/verda_mbx2.sh cascade-DEV | cascade-F | arm-DEV ARM | arm-F ARM | analyst
set -e
bash native/harness/build_linux.sh
export DEBIAN_FRONTEND=noninteractive
for i in $(seq 1 30); do apt-get install -y -qq python3-numpy > /dev/null 2>&1 && break; sleep 10; done
X=experiments/MBX-A0-S0-diagnostics; mkdir -p results/mbx2; lscpu | grep 'Model name' > results/mbx2/cpu-$1.txt
if [ "$1" = cascade-DEV ] || [ "$1" = cascade-F ]; then
  if [ "$1" = cascade-DEV ]; then S="--io data/dev --sets DEV --streams S0-S3:XYZW"; O=results/mbx2/cascade-DEV
  else S="--io data/io --sets F --streams F0-F3:XYZW,F4-F7:XYZW"; O=results/mbx2/cascade-F; fi
  L=results/mbx2/$1.log
  python3 -I $X/cascade.py $O run --arms FIXED,ORACLE,FIXED7 $S --secs 10 > $L 2>&1
  python3 -I $X/cascade.py $O run --arms FIXEDM --match $O $S --secs 10 >> $L 2>&1
  python3 -I $X/cascade.py $O analyze > $O/analysis.md 2>> $L
  tail -n 5 $L
elif [ "$1" = arm-DEV ] || [ "$1" = arm-F ]; then
  # one extra cascade arm ($2, e.g. DECOMPL) into its own OUT; merged into the main cascade OUT for analysis afterwards
  if [ "$1" = arm-DEV ]; then S="--io data/dev --sets DEV --streams S0-S3:XYZW"; else S="--io data/io --sets F --streams F0-F3:XYZW,F4-F7:XYZW"; fi
  O=results/mbx2/$1-$2; L=results/mbx2/$1-$2.log
  python3 -I $X/cascade.py $O run --arms $2 $S --secs 10 > $L 2>&1
  tail -n 5 $L
else
  L=results/mbx2/analyst.log
  python3 -I $X/analyst_check.py "$(ls data/a0/DEV/caps/*.pkl.gz | head -1)" > results/mbx2/analyst_check.log 2>&1
  tail -n 1 results/mbx2/analyst_check.log
  grep -q "ANALYST CHECK: PASSED" results/mbx2/analyst_check.log
  for M in DEV F; do
    python3 -I $X/analyst.py data/a0/$M --families data/fam/$M --workers 8 >> $L 2>&1 || echo "analyst $M failed" >> $L
    python3 -I $X/analyze.py data/a0/$M > data/a0/$M/analysis.md 2>> $L || true
    mkdir -p results/mbx2/a0-$M; cp data/a0/$M/*.json data/a0/$M/*.jsonl data/a0/$M/*.md results/mbx2/a0-$M/ 2>/dev/null || true
  done
  tail -n 5 $L
fi
