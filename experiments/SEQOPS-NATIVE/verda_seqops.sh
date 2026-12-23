#!/usr/bin/env bash
# SEQOPS-NATIVE (2026-12-21): lang-str's string operators in Rust (rei_native seqops.rs, Unicode tables generated from
# CPython) and the LANG-STR layer on the native ports (rei.lang_str.NATIVE_LAYER; before, a string task ran entirely on
# the Python reference path). Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = claude/seqops-native; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh. Optional
# BASE=/path/to/unpacked-origin-main adds the per-task identity check against main (step 4).
# Steps (results/seqops-native/):
#   1 Unicode tables for this Python (regenerated if its Unicode version differs from the committed tables), native build
#   2 unit gate (limits, defaults, lang-str, native seqops, P0 unit checks) must pass
#   3 equivalence: every code point and 20,000 random cases per operator group (both profiles); the forward enumerator on
#     string tasks of 40, 2,000 and 8,000 characters (native = Python reference)
#   4 per-task identity vs main (BASE), work 10 s, profile arm, dev592 and dev83, legacy-256 and seq-8192: units,
#     programs, outcomes; plus wall 10 s on dev83 (both trees; outcomes and wall seconds, informational)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/seqops-native; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2; H=native/harness
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
N=20000; [ "${SMOKE:-0}" = 1 ] && N=300
FULL="--full-unicode"; [ "${SMOKE:-0}" = 1 ] && FULL=""
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 Unicode tables and native build"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2)
echo "python unicode $PYU, committed tables $TBU"
if [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -I -c "import sys; sys.path[:0] = ['.', 'native/rei_native/target/pyimport']; import rei_native; print('rei_native unicode', rei_native.unicode_version())"

step "2 unit gate"
python3 -m unittest tests.test_seq_default tests.test_seq_limits tests.test_import_order tests.test_v7 tests.test_work \
  tests.test_build_table tests.test_seqops_native tests.test_lang_str > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "3 equivalence"
# Wait on these PIDs only: a bare `wait` also waits for the tee process substitution above (bash >= 5.1), which never exits.
PIDS=()
run() { core=$1; shift; out=$1; shift; (taskset -c $core python3 -I "$@" > "$OUT/$out" 2>&1 || echo "FAILED: $out" >> "$OUT/failures.txt") & PIDS+=($!); }
# Enum sizes: tasks / candidates / speed-check counts, scaled down under SMOKE=1.
if [ "${SMOKE:-0}" = 1 ]; then
  E40="--strings 8 --tasks 8 --cands 500 --speed 200"; E2K="--strings 3 --tasks 3 --cands 200 --speed 50"
  E8K="--strings 2 --tasks 2 --cands 100 --speed 20"; ELEG="--strings 6 --tasks 10 --cands 400 --speed 200"
else
  E40="--strings 60 --tasks 60 --cands 4000 --speed 2000"; E2K="--strings 20 --tasks 20 --cands 1500 --speed 500"
  E8K="--strings 10 --tasks 10 --cands 600 --speed 200"; ELEG="--strings 40 --tasks 80 --cands 3000 --speed 2000"
fi
rm -f "$OUT/failures.txt"
run 0 ops-seq.txt     $H/seqops_equiv.py --limits seq-8192 --n $N $FULL
run 2 ops-legacy.txt  $H/seqops_equiv.py --limits legacy-256 --n $N --seed 1 $FULL
run 4 enum-str40.txt  $H/enum_equiv.py --limits seq-8192 --strlen 40 $E40
run 6 enum-str2k.txt  $H/enum_equiv.py --limits seq-8192 --strlen 2000 $E2K
run 8 enum-str8k.txt  $H/enum_equiv.py --limits seq-8192 --strlen 8000 $E8K
run 10 enum-legacy.txt $H/enum_equiv.py --limits legacy-256 --strlen 40 $ELEG experiments/NATIVE-2-factorial/material/X1-io.json
wait "${PIDS[@]}"
grep -h "TOTAL calls\|with any mismatch" "$OUT"/ops-*.txt "$OUT"/enum-*.txt | tee "$OUT/equivalence.txt"
[ -f "$OUT/failures.txt" ] && cat "$OUT/failures.txt" || true

step "4 dev identity vs main (work ${SECS} s) and wall ${SECS} s on dev83"
for P in legacy-256 seq-8192; do
  REI_LIMITS=$P $BM "$OUT/dev_dev592_$P" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/dev_dev592_$P.log" 2>&1; tail -n 1 "$OUT/dev_dev592_$P.log"
  REI_LIMITS=$P $BM "$OUT/dev_dev83_$P" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/dev_dev83_$P.log" 2>&1; tail -n 1 "$OUT/dev_dev83_$P.log"
done
$BM "$OUT/wall_dev83" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/wall_dev83.log" 2>&1; tail -n 1 "$OUT/wall_dev83.log"
if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then
  (cd "$BASE" && bash native/harness/build_linux.sh > /dev/null 2>&1)
  for P in legacy-256 seq-8192; do
    (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_dev592_$P" --io-dir "$ROOT/$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_dev592_$P.log" 2>&1)
    (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_dev83_$P" --tasks "$ROOT/$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_dev83_$P.log" 2>&1)
    for st in dev592 dev83; do
      echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/main_${st}_$P" "$OUT/dev_${st}_$P" | tail -n 1
    done
  done 2>&1 | tee "$OUT/identity.txt"
  (cd "$BASE" && python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_wall_dev83" --tasks "$ROOT/$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_wall_dev83.log" 2>&1)
  echo "wall dev83 main: $(tail -n 1 "$OUT/main_wall_dev83.log")"
  echo "wall dev83 this: $(tail -n 1 "$OUT/wall_dev83.log")"
else
  echo "BASE not set: identity step skipped"
fi
echo "SEQOPS-NATIVE DONE in $(( ($(date +%s) - T0) / 60 )) min"
