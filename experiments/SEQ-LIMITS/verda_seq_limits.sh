#!/bin/bash
# SEQ-LIMITS (job 1): configurable sequence limits + accounting v8, heavy checks on Verda (CPU.16V.64G; 8 physical cores,
# siblings (2k, 2k+1)). Usage (archive root = claude/seq-limits tree): bash experiments/SEQ-LIMITS/verda_seq_limits.sh
# Optional: BASE=/path/to/an-unpacked-origin/main-tree (data/dev available there too) adds a session-by-session Gate 0
# comparison of origin/main against this tree under legacy-256.
#   1. build; 2. SMOKE (about 10 min): unit tests + short search equivalence under both profiles, stop on failure;
#   3. EQUIVALENCE (about 60 min): every native suite, Python = Rust, under legacy-256 and under seq-8192 (synthetic
#      inputs 40x and 400x longer for the search suites), one physical core per job;
#   4. LEGACY IDENTITY: Gate 0 (native3, full, 8 workers) under the default profile, compared with the frozen
#      gate0-v7n3 summary (and with origin/main session by session when BASE is given);
#   5. information only: Gate 0 under seq-8192 (determinism of the solver under v8; not compared with v7).
# No sealed material; Gate 0 uses data/dev (development material) as before.
set -e
bash native/harness/build_linux.sh
O=results/seq-limits; mkdir -p $O; lscpu | grep 'Model name' > $O/cpu.txt
P="python3 -I"; H=native/harness
# ---------------------------------------------------------------- smoke
python3 -m unittest tests.test_seq_limits tests.test_v7 tests.test_work tests.test_solver tests.test_native_after_work_mode tests.test_build_table > $O/smoke-tests.log 2>&1
$P $H/factorial_equiv.py --limits legacy-256 --tasks 4 --cands 1500 --seed 31 --work --exhaust --slices --kernel --lazy --compact > $O/smoke-search-legacy.log 2>&1
$P $H/factorial_equiv.py --limits seq-8192 --seqlen 40 --tasks 4 --cands 1500 --seed 31 --work --exhaust --slices --kernel --lazy --compact > $O/smoke-search-seq.log 2>&1
$P $H/fitscan_equiv.py --limits seq-8192 --tasks 4 --cands 1500 --seed 31 > $O/smoke-fitscan-seq.log 2>&1
grep -q "^OK" $O/smoke-tests.log
grep -q "mismatching 0" $O/smoke-search-legacy.log
grep -q "mismatching 0" $O/smoke-search-seq.log
grep -q "mismatching 0" $O/smoke-fitscan-seq.log
echo "SMOKE PASSED"
# ---------------------------------------------------------------- equivalence (one physical core per job)
run() { core=$1; shift; out=$1; shift; (taskset -c $core $P "$@" > $O/$out 2>&1 || echo "FAILED: $out" >> $O/failures.txt) & }
for L in legacy-256 seq-8192; do
  run 0  search-$L.txt         $H/factorial_equiv.py --limits $L --tasks 50 --cands 8000 --seed 1 --work --exhaust --slices --kernel --lazy --compact
  run 2  search-$L-long40.txt  $H/factorial_equiv.py --limits $L --seqlen 40 --tasks 40 --cands 5000 --seed 2 --work --exhaust --slices --kernel --lazy --compact
  run 4  search-$L-long400.txt $H/factorial_equiv.py --limits $L --seqlen 400 --tasks 20 --cands 2000 --seed 3 --work --exhaust --kernel --lazy --compact
  run 6  fitscan-$L.txt        $H/fitscan_equiv.py --limits $L --tasks 60 --cands 4000 --seed 1
  run 8  kernel-ext-$L.txt     $H/kernel_ext_equiv.py --limits $L --programs 4000 --seed 2
  (taskset -c 10 $P $H/deduce_equiv.py --limits $L --tasks 80 --seed 1 > $O/deduce-$L.txt 2>&1 || echo "FAILED: deduce-$L" >> $O/failures.txt
   taskset -c 10 $P $H/reach_equiv.py --limits $L --tasks 120 --seed 1 > $O/reach-$L.txt 2>&1 || echo "FAILED: reach-$L" >> $O/failures.txt) &
  (taskset -c 12 $P $H/backward_equiv.py --limits $L --tasks 40 --seed 1 > $O/backward-$L.txt 2>&1 || echo "FAILED: backward-$L" >> $O/failures.txt
   taskset -c 12 $P $H/kgsearch_equiv.py --limits $L --tasks 40 --seed 1 > $O/kgsearch-$L.txt 2>&1 || echo "FAILED: kgsearch-$L" >> $O/failures.txt) &
  run 14 enum-$L.txt           $H/enum_equiv.py --limits $L experiments/NATIVE-2-factorial/material/X1-io.json experiments/NATIVE-2-factorial/material/Y1-io.json --tasks 200 --cands 6000 --speed 20000
  wait
done
grep -H "TOTAL\|with any mismatch" $O/search-*.txt $O/fitscan-*.txt $O/kernel-ext-*.txt $O/deduce-*.txt $O/reach-*.txt $O/backward-*.txt $O/kgsearch-*.txt $O/enum-*.txt > $O/equivalence-summary.txt || true
cat $O/equivalence-summary.txt; [ -f $O/failures.txt ] && cat $O/failures.txt || true
# ---------------------------------------------------------------- legacy-256 identity (Gate 0, native3)
G=experiments/GATE-0-determinism
$P $G/gate0.py $O/gate0-legacy --workers 8 --sessions 4 --io data/dev --backend native3 > $O/gate0-legacy.log 2>&1 || true
tail -n 1 $O/gate0-legacy.log
$P experiments/SEQ-LIMITS/compare_gate0.py $G/results/gate0-v7n3/full-summary.json $O/gate0-legacy/summary.json > $O/identity-v7n3.txt 2>&1 || true
cat $O/identity-v7n3.txt
if [ -n "$BASE" ] && [ -d "$BASE" ]; then
  (cd "$BASE" && bash native/harness/build_linux.sh && $P $G/gate0.py $OLDPWD/$O/gate0-main --workers 8 --sessions 4 --io data/dev --backend native3) > $O/gate0-main.log 2>&1 || true
  $P experiments/SEQ-LIMITS/compare_gate0.py $O/gate0-main/summary.json $O/gate0-legacy/summary.json $O/gate0-main/results.json $O/gate0-legacy/results.json > $O/identity-main.txt 2>&1 || true
  cat $O/identity-main.txt
fi
# ---------------------------------------------------------------- information: Gate 0 under seq-8192 (v8)
$P $G/gate0.py $O/gate0-seq8192 --workers 8 --sessions 4 --io data/dev --backend native3 --limits seq-8192 > $O/gate0-seq8192.log 2>&1 || true
tail -n 1 $O/gate0-seq8192.log
rm -rf $O/gate0-*/*/ckpt
