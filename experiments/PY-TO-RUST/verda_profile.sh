#!/usr/bin/env bash
# PY-TO-RUST, step 2: where the wall time goes, in the full language (experiments/PY-TO-RUST/PLAN.md). Measurement only, development
# material only. Three profiles: single shot, today's lifelong default, and ONE REI's lifelong loop
# (experiments/ONE-REI-2/run.py, arm ONE). The main session launches it on a Verda CPU machine; SMOKE=1 first, in its own folder.
# Archive root = claude/py-to-rust plus staged data (as experiments/PEER-METER/verda_check_default.sh): data/dev S0A..S3B-io.json,
# data/ext3/dev_native_all.jsonl. No BASE tree.
# Usage: SMOKE=1 bash experiments/PY-TO-RUST/verda_profile.sh ; then without SMOKE. Result: results/py-to-rust(-smoke)/profile.md, profile.json
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/py-to-rust-smoke"; SECS=1; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke)
else OUT="$ROOT/results/py-to-rust"; SECS=10; GLIM=(); SESSIONS=${SESSIONS:-4}; FLAG=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^(REI_|PYRUST_)' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; E=experiments/PY-TO-RUST
ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"

step "0 data, code, native build"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_bench tests.test_provenance tests.test_pyrust_report > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 2))")
echo "workers (pinned, one per physical core): $W"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}

# hooked NAME CMD...: the same command with the profiler in every process (no -I: it would ignore PYTHONPATH)
hooked() { local d=$1; shift; PYTHONPATH="$ROOT/$E/hook" PYRUST_OUT="$OUT/$d" "$@"; }

step "1 single shot, work ${SECS} s: plain, then profiled"
ss() {      # ss NAME PREFIX...
  local n=$1; shift
  "$@" python3 experiments/EXT-3/bench_mode.py "$OUT/$n" --tasks "$OUT/tasks/all.jsonl" --arms $ARM --budget "work:$SECS" --backend native3 \
    --workers "$W" --no-compile > "$OUT/$n.log" 2>&1 || { echo "$n FAILED"; tail -n 15 "$OUT/$n.log"; exit 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $n: $(tail -n 1 "$OUT/$n.log" | cut -c1-160)"
}
ss ss_plain env
ss ss_prof hooked prof_ss

step "2 one lifelong stream, $SESSIONS sessions: today's default and ONE REI, each plain and profiled"
life() {
  local n=$1; shift
  "$@" python3 experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/$n" run --arms FIXED --io "$IO" --sets DEV --streams S0-S3:XYZW \
    --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESSIONS" --workers 1 > "$OUT/$n.log" 2>&1 || { echo "$n FAILED"; tail -n 15 "$OUT/$n.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $n done"
}
one() {      # the same stream and sessions, the frozen runner of ONE-REI-2
  local n=$1; shift
  "$@" python3 experiments/ONE-REI-2/run.py "$OUT/$n" --io "$IO" --arms ONE --streams S0-S3:XYZW --orders "$ORDERS" --backend native3 \
    --secs "$SECS" --sessions "$SESSIONS" --workers 1 ${FLAG[@]+"${FLAG[@]}"} > "$OUT/$n.log" 2>&1 || { echo "$n FAILED"; tail -n 15 "$OUT/$n.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $n done"
}
FAILED=0                                            # waits name their PIDs: the tee above never exits by itself
life life_plain env & A=$!
life life_prof hooked prof_life & B=$!
one one_plain env & C=$!
one one_prof hooked prof_one & D=$!
for p in "$A" "$B" "$C" "$D"; do wait "$p" || FAILED=1; done
[ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }

step "3 the border, report"
python3 $E/crossing.py "$OUT/prof_ss" "$OUT/crossing.json"
RC=0
python3 $E/report.py "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/profile.md" || RC=$?
cat "$OUT/profile.md"
echo "PY-TO-RUST PROFILE DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
