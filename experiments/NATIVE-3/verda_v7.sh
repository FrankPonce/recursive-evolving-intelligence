#!/bin/bash
# Accounting v7 + NATIVE-3 heavy checks on Verda (CPU.16V.64G; 8 physical cores, siblings (2k, 2k+1)).
# Usage (archive root = this branch's tree): bash experiments/NATIVE-3/verda_v7.sh
# 1. build; 2. SMOKE (about 5 min): unit tests + short search / fit-scan equivalence, stop on failure;
# 3. FULL (about 60 min): every suite pinned to its own physical core, results in results/v7/.
# No sealed or development task material is used (in-repo curriculum + experiments/NATIVE-2-factorial/material).
set -e
bash native/harness/build_linux.sh
O=results/v7; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu.txt
P="python3 -I"
# ---------------------------------------------------------------- smoke
python3 -m unittest tests.test_v7 tests.test_work tests.test_solver tests.test_memo_replay > $O/smoke-tests.log 2>&1   # not -I: the archive root must stay on sys.path for tests/
$P native/harness/factorial_equiv.py --tasks 4 --cands 1500 --seed 31 --work --exhaust --slices --kernel --lazy --compact > $O/smoke-search.log 2>&1
$P native/harness/fitscan_equiv.py --tasks 4 --cands 1500 --seed 31 > $O/smoke-fitscan.log 2>&1
grep -q "^OK" $O/smoke-tests.log
grep -q "mismatching 0" $O/smoke-search.log
grep -q "mismatching 0" $O/smoke-fitscan.log
echo "SMOKE PASSED"
# ---------------------------------------------------------------- full (one physical core per job)
run() { core=$1; shift; out=$1; shift; (taskset -c $core $P "$@" > $O/$out 2>&1 || echo "FAILED: $out" >> $O/failures.txt) & }
run 2  search-deep-native3.txt  native/harness/factorial_equiv.py --tasks 70 --cands 12000 --seed 1 --work --exhaust --slices --kernel --lazy --compact
run 4  search-native2.txt       native/harness/factorial_equiv.py --tasks 40 --cands 8000 --seed 3 --work --exhaust --slices --kernel
run 6  fitscan.txt              native/harness/fitscan_equiv.py --tasks 60 --cands 4000 --seed 1
run 8  kernel-ext.txt           native/harness/kernel_ext_equiv.py --programs 4000 --seed 2
(taskset -c 0 $P native/harness/deduce_equiv.py --tasks 80 --seed 1 > $O/deduce.txt 2>&1 || echo "FAILED: deduce" >> $O/failures.txt
 taskset -c 0 $P native/harness/reach_equiv.py --tasks 120 --seed 1 > $O/reach.txt 2>&1 || echo "FAILED: reach" >> $O/failures.txt
 taskset -c 0 $P native/harness/backward_equiv.py --tasks 40 --seed 1 > $O/backward.txt 2>&1 || echo "FAILED: backward" >> $O/failures.txt
 taskset -c 0 $P native/harness/kgsearch_equiv.py --tasks 40 --seed 1 > $O/kgsearch.txt 2>&1 || echo "FAILED: kgsearch" >> $O/failures.txt
 taskset -c 0 $P native/harness/enum_equiv.py experiments/NATIVE-2-factorial/material/X1-io.json experiments/NATIVE-2-factorial/material/Y1-io.json --tasks 200 --cands 6000 --speed 60000 > $O/enum.txt 2>&1 || echo "FAILED: enum" >> $O/failures.txt) &
run 10 traj-python.json         experiments/NATIVE-2-factorial/ab.py python traj 10
run 12 traj-native2.json        experiments/NATIVE-2-factorial/ab.py kernel traj 10
run 14 traj-native3.json        experiments/NATIVE-2-factorial/ab.py native3 traj 10
wait
run 10 solves-python.json       experiments/NATIVE-2-factorial/ab.py python solves 10
run 12 solves-native2.json      experiments/NATIVE-2-factorial/ab.py kernel solves 10
run 14 solves-native3.json      experiments/NATIVE-2-factorial/ab.py native3 solves 10
run 2  speed-full.jsonl         experiments/NATIVE-2-factorial/speed.py paired --n 5000,20000,60000 --reps 3
run 4  speed-compact.jsonl      experiments/NATIVE-2-factorial/speed.py paired --n 5000,20000,60000 --reps 3 --compact
run 6  mem-full.jsonl           experiments/NATIVE-3/mem_attrib.py factorial --targets 10000,50000,100000,250000,500000,1000000
run 8  mem-compact.jsonl        experiments/NATIVE-3/mem_attrib.py factorial --compact --targets 10000,50000,100000,250000,500000,1000000
wait
grep -h "TOTAL" $O/search-*.txt $O/fitscan.txt $O/kernel-ext.txt $O/deduce.txt $O/reach.txt $O/backward.txt $O/kgsearch.txt > $O/summary.txt || true; grep -h "with any mismatch" $O/enum.txt >> $O/summary.txt || true
$P experiments/NATIVE-3/v7_summary.py $O >> $O/summary.txt 2>&1 || true
cat $O/summary.txt; [ -f $O/failures.txt ] && cat $O/failures.txt || true
