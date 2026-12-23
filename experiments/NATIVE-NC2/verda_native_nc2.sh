#!/usr/bin/env bash
# NATIVE-NC2 (PY-TO-RUST steps 1b and 3a; rule: experiments/NATIVE-NC2/PLAN.md). Development material only. The main
# session launches it on a Verda CPU machine with 8 physical cores; SMOKE=1 first, in its own folder.
# Archive root = the frozen commit plus staged data (as experiments/PEER-METER/verda_check_default.sh): data/dev S0A..S3B-io.json,
# data/ext3/dev_native_all.jsonl. No BASE tree: the arms are switches: P (both Python), A (REI_STAGE_POOLS=native), B (and REI_NC2=native).
# Usage: SMOKE=1 bash experiments/NATIVE-NC2/verda_native_nc2.sh ; then without SMOKE
# Result: results/native-nc2(-smoke)/verdict.md, verdict.json
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/native-nc2-smoke"; SECS=1; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke); SLIM=6
else OUT="$ROOT/results/native-nc2"; SECS=10; GLIM=(); SESSIONS=3; FLAG=(); SLIM=0; fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; E=experiments/NATIVE-NC2
ORDERS="XYZW,ZWXY,YZWX"

step "0 data, code, native build"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_stage_pools tests.test_native_nc2 tests.test_neuro_c2 tests.test_work tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 2))")
echo "workers of a single-shot run (pinned, one per physical core): $W"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}

arm() { case $1 in P) echo REI_STAGE_POOLS=python REI_NC2=python;; A) echo REI_STAGE_POOLS=native REI_NC2=python;; B) echo REI_STAGE_POOLS=native REI_NC2=native;; CHECK) echo REI_STAGE_POOLS=check REI_NC2=check;; esac; }
ss() {      # ss ARM NAME
  env $(arm "$1") REI_STAGE_POOLS_LOG="$OUT/check_pools.log" REI_NC2_LOG="$OUT/check_nc2.log" python3 -I experiments/EXT-3/bench_mode.py "$OUT/ss_$2" --tasks "$OUT/tasks/all.jsonl" --arms $ARM \
    --budget "work:$SECS" --backend native3 --workers "$W" --no-compile > "$OUT/ss_$2.log" 2>&1 || { echo "ss_$2 FAILED"; tail -n 15 "$OUT/ss_$2.log"; exit 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] ss_$2: $(tail -n 1 "$OUT/ss_$2.log" | cut -c1-160)"
}
life() {    # life ARM
  env $(arm "$1") python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/life_$1" run --arms FIXED --io "$IO" --sets DEV \
    --streams S0-S3:XYZW --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESSIONS" --workers 1 > "$OUT/life_$1.log" 2>&1 || { echo "life_$1 FAILED"; tail -n 15 "$OUT/life_$1.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] life_$1 done"
}

step "1 identity: single shot, work ${SECS} s, arms P A B and the check run, one at a time"
ss P P_1; ss A A_1; ss B B_1; ss CHECK check

step "2 identity: one lifelong stream, $SESSIONS sessions, arms P A B at once"
PIDS=(); FAILED=0                                   # waits name their PIDs: the tee above never exits by itself
for a in P A B; do life "$a" & PIDS+=($!); done
for p in "${PIDS[@]}"; do wait "$p" || FAILED=1; done
[ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }
python3 $E/verdict.py "$OUT" --identity ${FLAG[@]+"${FLAG[@]}"} | tee "$OUT/identity.md"          # exit 1 stops the job when neither step is identical

step "3 timing: two more runs per arm"
ss B B_2; ss A A_2; ss P P_2; ss A A_3; ss P P_3; ss B B_3

step "4 unit suites in the three arms"
N=$(nproc); H=$(( N > 5 ? N / 3 : 1 )); PIDS=()
for a in P A B; do python3 $E/suite.py "$a" "$ROOT" "$OUT/suite_$a.json" "$H" "$SLIM" & PIDS+=($!); done
for p in "${PIDS[@]}"; do wait "$p" || FAILED=1; done
[ "$FAILED" = 0 ] || { echo "a suite failed to run"; exit 1; }

step "5 verdict"
RC=0; python3 $E/verdict.py "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "NATIVE-NC2 DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
