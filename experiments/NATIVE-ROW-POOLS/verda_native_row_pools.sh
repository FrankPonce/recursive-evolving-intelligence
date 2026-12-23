#!/usr/bin/env bash
# NATIVE-ROW-POOLS (PY-TO-RUST stage 1, first half; rule: experiments/NATIVE-ROW-POOLS/PLAN.md). Development material only. The main
# session launches it on a Verda CPU machine with 8 physical cores; SMOKE=1 first, in its own folder.
# Archive root = the frozen commit plus staged data (as experiments/PEER-METER/verda_check_default.sh): data/dev S0A..S3B-io.json,
# data/ext3/dev_native_all.jsonl. No BASE tree: both arms are this tree, REI_ROW_POOLS=python or native.
# Usage: SMOKE=1 bash experiments/NATIVE-ROW-POOLS/verda_native_row_pools.sh ; then without SMOKE
# Result: results/native-row-pools(-smoke)/verdict.md, verdict.json
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/native-row-pools-smoke"; SECS=1; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke); SLIM=6
else OUT="$ROOT/results/native-row-pools"; SECS=10; GLIM=(); SESSIONS=8; FLAG=(); SLIM=0; fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; E=experiments/NATIVE-ROW-POOLS
ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"

step "0 data, code, native build"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_native_row_pools tests.test_work tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 2))")
echo "workers of a single-shot run (pinned, one per physical core): $W"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}

step "1 single shot, work ${SECS} s: python native, native python, python native, then the check"
ss() {      # ss MODE NAME
  REI_ROW_POOLS=$1 REI_ROW_POOLS_LOG="$OUT/check_ss.log" python3 -I experiments/EXT-3/bench_mode.py "$OUT/ss_$2" --tasks "$OUT/tasks/all.jsonl" --arms $ARM \
    --budget "work:$SECS" --backend native3 --workers "$W" --no-compile > "$OUT/ss_$2.log" 2>&1 || { echo "ss_$2 FAILED"; tail -n 15 "$OUT/ss_$2.log"; exit 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] ss_$2: $(tail -n 1 "$OUT/ss_$2.log" | cut -c1-160)"
}
ss python python_1; ss native native_1; ss native native_2; ss python python_2; ss python python_3; ss native native_3; ss check check

step "2 one lifelong stream, $SESSIONS sessions: three runs per arm and the check, all at once"
life() {    # life MODE NAME
  REI_ROW_POOLS=$1 REI_ROW_POOLS_LOG="$OUT/check_life.log" python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/life_$2" run --arms FIXED --io "$IO" --sets DEV \
    --streams S0-S3:XYZW --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESSIONS" --workers 1 > "$OUT/life_$2.log" 2>&1 || { echo "life_$2 FAILED"; tail -n 15 "$OUT/life_$2.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] life_$2 done"
}
PIDS=(); FAILED=0                                   # waits name their PIDs: the tee above never exits by itself
for i in 1 2 3; do life python "python_$i" & PIDS+=($!); life native "native_$i" & PIDS+=($!); done
life check check & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || FAILED=1; done
[ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }

step "3 unit suites in both modes"
N=$(nproc); H=$(( N > 3 ? N / 2 : 1 ))
python3 $E/suite.py python "$ROOT" "$OUT/suite_python.json" "$H" "$SLIM" & A=$!
python3 $E/suite.py native "$ROOT" "$OUT/suite_native.json" "$H" "$SLIM" & B=$!
wait "$A" || FAILED=1; wait "$B" || FAILED=1
[ "$FAILED" = 0 ] || { echo "a suite failed to run"; exit 1; }

step "4 verdict"
RC=0; python3 $E/verdict.py "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "NATIVE-ROW-POOLS DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
