#!/bin/bash
# C2-DEV on Verda (CPU.16V.64G): NATIVE-2 vs NATIVE-3 at strict matched wall clock, then under matched memory ceilings.
# Usage (archive root): bash experiments/C2-DEV/verda_c2dev.sh [DATA_DIR]   (DATA_DIR holds <NAME>-io.json, as C1's data/)
# 1. build; 2. SMOKE (about 3 min, aborts on failure): 2 sessions, 1 s, smoke subsets, both arms, native-path assertion;
# 3. FULL: (a) 7-session CTX-1 stream at 10 s, 3 replicates per arm (6 jobs, one physical core each, about 2 h);
#          (b) matched memory: the same stream under 1024 MB and 2048 MB address-space ceilings, 1 replicate per arm per
#              ceiling (4 jobs, about 2 h). Results in results/c2dev/.
set -e
D=${1:-data/dev}
bash native/harness/build_linux.sh
O=results/c2dev; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu.txt
C=experiments/C2-DEV/run.py
S=S0A:S0,S1A:S1,S2A:S2,S0B:S0,S3A:S3,S1B:S1,S2B:S2
python3 -I $C $O/smoke.json --data $D --sessions S0A:S0,S0B:S0 --secs 1 --smoke --reps 1 > $O/smoke.log 2>&1
tail -n 3 $O/smoke.log
grep -q "native-path assertion: PASSED" $O/smoke.log
echo "SMOKE PASSED"
python3 -I $C $O/matched-wall.json --data $D --sessions $S --secs 10 --reps 3 > $O/matched-wall.log 2>&1 || echo "FAILED: matched-wall" >> $O/failures.txt
python3 -I $C $O/matched-memory.json --data $D --sessions $S --secs 10 --reps 1 --mem-mb 1024,2048 > $O/matched-memory.log 2>&1 || echo "FAILED: matched-memory" >> $O/failures.txt
tail -n 4 $O/matched-wall.log; tail -n 8 $O/matched-memory.log; [ -f $O/failures.txt ] && cat $O/failures.txt || true
