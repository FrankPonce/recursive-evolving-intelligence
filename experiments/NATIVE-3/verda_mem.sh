#!/bin/bash
# The memory jobs of verda_v7.sh only (rerun after speed.py's peak_ws became Linux-aware).
# Usage (archive root = this branch's tree): bash experiments/NATIVE-3/verda_mem.sh   -> results/v7/mem-*.jsonl
# A 30-second smoke first (stop on failure), then both attributions, each on its own physical core (about 10-20 min).
set -e
bash native/harness/build_linux.sh
O=results/v7; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu-mem.txt
P="python3 -I"
rm -f $O/failures-mem.txt
$P experiments/NATIVE-3/mem_attrib.py factorial --compact --targets 2000 > $O/smoke-mem.log 2>&1
grep -q '"process_bytes_per_retained"' $O/smoke-mem.log
echo "SMOKE PASSED"
run() { core=$1; shift; out=$1; shift; (taskset -c $core $P "$@" > $O/$out 2>&1 || echo "FAILED: $out" >> $O/failures-mem.txt) & }
run 2  mem-full.jsonl     experiments/NATIVE-3/mem_attrib.py factorial --targets 10000,50000,100000,250000,500000,1000000
run 4  mem-compact.jsonl  experiments/NATIVE-3/mem_attrib.py factorial --compact --targets 10000,50000,100000,250000,500000,1000000
wait
tail -n 1 $O/mem-full.jsonl $O/mem-compact.jsonl
[ -f $O/failures-mem.txt ] && cat $O/failures-mem.txt || true
