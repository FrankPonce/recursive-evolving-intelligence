#!/usr/bin/env bash
# NATIVE-LOOKUP (rule frozen before results: experiments/NATIVE-LOOKUP/PLAN.md). Development material only. The main session launches it
# on a Verda CPU machine; SMOKE=1 first, in its own folder.
# Archive root = claude/native-lookup plus staged data (as experiments/PEER-METER/verda_check_default.sh): data/dev S0A..S3B-io.json,
# data/ext3/dev_native_all.jsonl. BASE = unpacked main 0370e3f (git archive), REQUIRED.
# Usage: SMOKE=1 BASE=... bash experiments/NATIVE-LOOKUP/verda_native_lookup.sh ; then without SMOKE
# Steps: 1 native builds; 2 wall time, three pairs of runs, one run at a time and nothing else running; 3 counters on every task, one
# lifelong stream and both unit suites (NEW in debug mode; the lifelong stream without it); 4 verdict. results/native-lookup(-smoke)/verdict.md
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${BASE:?BASE=/path/to/unpacked main 0370e3f is required}"; BASE="$(cd "$BASE" && pwd)"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/native-lookup-smoke"; SECS=1; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke); SLIM=6
else OUT="$ROOT/results/native-lookup"; SECS=10; GLIM=(); SESSIONS=8; FLAG=(); SLIM=0; fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; E=experiments/NATIVE-LOOKUP
ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
grep -q 'class Table' engine/exnihilo/cosmos.py; if grep -q 'class Table' "$BASE/engine/exnihilo/cosmos.py" || ! test -f "$BASE/rei/relevant.py"; then echo "BASE is not main 0370e3f"; exit 1; fi
diff -r native/rei_native/src "$BASE/native/rei_native/src" > /dev/null || { echo "the native sources differ"; exit 1; }
mkdir -p "$BASE/data"; tar -C "$ROOT/data" -cf - . | tar -C "$BASE/data" --skip-old-files -xf -   # the same staged data in both trees: the same tests run or skip
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"

step "1 native builds"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_base.log" 2>&1) || { tail -n 40 "$OUT/native_build_base.log"; exit 1; }
python3 -m unittest tests.test_native_lookup tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 2))")
echo "workers of a timed run (pinned, one per physical core): $W"

step "2 wall time, work ${SECS} s: BASE NEW, NEW BASE, BASE NEW"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}
timed() {   # timed TREE NAME
  (cd "$1" && python3 -I experiments/EXT-3/bench_mode.py "$OUT/$2" --tasks "$OUT/tasks/all.jsonl" --arms $ARM --budget "work:$SECS" --backend native3 \
    --workers "$W" --no-compile > "$OUT/$2.log" 2>&1) || { echo "$2 FAILED"; tail -n 15 "$OUT/$2.log"; exit 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $2: $(tail -n 1 "$OUT/$2.log" | cut -c1-160)"
}
timed "$BASE" BASE_1; timed "$ROOT" NEW_1
timed "$ROOT" NEW_2; timed "$BASE" BASE_2
timed "$BASE" BASE_3; timed "$ROOT" NEW_3

step "3 counters, one lifelong stream, unit suites"
N=$(nproc); H=$(( N > 4 ? N / 2 - 1 : 1 ))
life() {
  (cd "$1" && python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/life_$2" run --arms FIXED --io "$IO" --sets DEV --streams S0-S3:XYZW \
    --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESSIONS" --workers 1 > "$OUT/life_$2.log" 2>&1) || { echo "life_$2 FAILED"; tail -n 15 "$OUT/life_$2.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] life_$2 done"
}
PIDS=(); FAILED=0                                   # waits name their PIDs: the tee above never exits by itself
life "$BASE" BASE & LB=$!
life "$ROOT" NEW & LN=$!
python3 $E/counters.py "$BASE" "$OUT/counters_BASE.jsonl" "$OUT/tasks/all.jsonl" "$SECS" "$H" & PIDS+=($!)
REI_KERNEL_LOOKUP=check REI_KERNEL_LOOKUP_LOG="$OUT/check_724.log" python3 $E/counters.py "$ROOT" "$OUT/counters_NEW.jsonl" "$OUT/tasks/all.jsonl" "$SECS" "$H" & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || FAILED=1; done
echo "[$(( ($(date +%s) - T0) / 60 )) min] counters done"
python3 $E/suite.py "$BASE" "$OUT/suite_BASE.json" "$H" "$SLIM" & SB=$!
python3 $E/suite.py "$ROOT" "$OUT/suite_NEW.json" "$H" "$SLIM" --check "$OUT/check_suite.log" & SN=$!
for p in "$SB" "$SN" "$LB" "$LN"; do wait "$p" || FAILED=1; done
[ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }

step "4 verdict"
RC=0; python3 $E/verdict.py "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "NATIVE-LOOKUP DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
