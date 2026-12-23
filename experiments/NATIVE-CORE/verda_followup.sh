#!/usr/bin/env bash
# NATIVE-CORE follow-up gate (rule: experiments/NATIVE-CORE/FOLLOWUP.md): identity and unit suites, no timing. Development material only.
# The main session launches it on ONE Verda CPU machine with 8 vCPU (more is fine), Ubuntu, root; SMOKE=1 first, in its own folder.
# Archive root = the freeze commit (git archive) plus staged data: data/dev S0A..S3B-io.json, data/ext3/dev_native_all.jsonl.
# REF = a folder with ss_M_1/ and suite_M.json from job ng1 (results/native-core-gate/), REQUIRED and checked by hash.
# Usage (archive root): SMOKE=1 REF=/path/to/ref bash experiments/NATIVE-CORE/verda_followup.sh ; then the same without SMOKE=1
# Result: results/native-core-followup(-smoke)/ followup.md, followup.json, run.log. Exit 0: pass.
# DEADLINE=1 (no REF needed) runs only the real-time check instead: 724 tasks twice at 10 real seconds with Rust pools; deadline.md. Use 16 vCPU for it.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}; DEADLINE=${DEADLINE:-0}
if [ "$DEADLINE" = 1 ]; then NAME=native-core-deadline; else NAME=native-core-followup; : "${REF:?REF=/path/to/ng1 reference folder is required}"; REF="$(cd "$REF" && pwd)"; fi
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/$NAME-smoke"; GLIM=(--limit 24); FLAG=(--smoke); SLIM=6; LIFE=(--streams 2 --sessions 4 --limit 1 --secs 1); ONE=(--secs 1 --sessions 1 --smoke); WALL=1
else OUT="$ROOT/results/$NAME"; GLIM=(); FLAG=(); SLIM=0; LIFE=(--streams 4 --sessions 4 --limit 4 --secs 10); ONE=(--secs 10 --sessions 2); WALL=10; fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; F=experiments/NATIVE-CORE/followup.py; A=experiments/AUDIT-FIXES

step "0 data, reference, native build, numpy"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
[ "$DEADLINE" = 1 ] || python3 "$F" ref "$REF" || { echo "REF does not hold the ng1 reference"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || true; echo "tree: $(python3 experiments/NATIVE-CORE/gate_verdict.py tree "$ROOT")"; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
for i in 1 2 3 4 5 6; do python3 -c 'import numpy' 2>/dev/null && break; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy > "$OUT/numpy.log" 2>&1 || sleep 10; done
python3 -c 'import numpy; print("numpy", numpy.__version__)' || { tail -n 20 "$OUT/numpy.log"; echo "numpy is missing"; exit 1; }
python3 -m unittest tests.test_bench tests.test_stage_pools tests.test_native_text tests.test_native_meter tests.test_native_run tests.test_provenance > "$OUT/unit.log" 2>&1 \
  || { grep -E -A12 '^(FAIL|ERROR)' "$OUT/unit.log" | head -n 80; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
python3 $A/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}
failed() { echo "$1 FAILED"; tail -n 15 "$OUT/$1.log"; return 1; }

if [ "$DEADLINE" = 1 ]; then
  W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(min(8, len(bench.physical_cpus(bench.topology())) or 1))")
  python3 -c "import json, sys; json.dump([1 for x in open(sys.argv[1], encoding='utf-8') if x.strip()], open(sys.argv[2], 'w'))" "$OUT/tasks/all.jsonl" "$OUT/tasks_n.json"
  step "1 $WALL real seconds per task, Rust pools, $W workers, one per physical core, twice"
  for i in 1 2; do
    REI_STAGE_POOLS_WALL=native python3 -I experiments/EXT-3/bench_mode.py "$OUT/wall_$i" --tasks "$OUT/tasks/all.jsonl" --arms $ARM --budget "wall:$WALL" --backend native3 --workers "$W" --no-compile \
      > "$OUT/wall_$i.log" 2>&1 || { failed "wall_$i"; exit 1; }
    echo "[$(mins) min] wall_$i: $(tail -n 1 "$OUT/wall_$i.log" | cut -c1-160)"
  done
  RC=0; python3 "$F" deadline "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/deadline.md" || RC=$?
  cat "$OUT/deadline.md"; echo "NATIVE-CORE DEADLINE CHECK DONE in $(mins) min, exit $RC"; exit "$RC"
fi

step "1 identity runs side by side (work budgets: results do not depend on time)"
CAP=$(nproc); [ "$CAP" -ge 8 ] || CAP=8
single() {   # single NAME WORKERS SEED TASKFILE
  PYTHONHASHSEED="$3" python3 $A/unpinned.py "$ROOT" "$OUT/$1" --tasks "$OUT/tasks/$4.jsonl" --arms $ARM --budget work:10 --backend native3 --workers "$2" --no-compile > "$OUT/$1.log" 2>&1 || { failed "$1"; return 1; }
  echo "[$(mins) min] $1: $(tail -n 1 "$OUT/$1.log" | cut -c1-160)"
}
life() {     # life NAME WORKERS SEED [--cut]
  local n=$1 w=$2 s=$3; shift 3
  PYTHONHASHSEED="$s" python3 $A/gate.py life "$OUT/$n.jsonl" --io "$IO" "${LIFE[@]}" --workers "$w" "$@" > "$OUT/$n.log" 2>&1 || { failed "$n"; return 1; }
  echo "[$(mins) min] $(tail -n 1 "$OUT/$n.log")"
}
one() {      # ONE REI with the three switches on python, then the lifelong default through the public interface, in Rust
  env REI_TEXT=python REI_METER=python REI_RUN=python python3 -I experiments/ONE-REI-2/run.py "$OUT/one_python" --arms ONE --io "$IO" --streams S0-S3:XYZW --orders XYZW --backend native3 --workers 1 "${ONE[@]}" \
    > "$OUT/one_python.log" 2>&1 || { failed one_python; return 1; }
  python3 -I experiments/ONE-REI-2/identity.py "$OUT/one_python" --io "$IO" --stream S0-S3:XYZW --orders XYZW --backend native3 "${ONE[@]}" > "$OUT/one_identity.json" 2> "$OUT/one_identity.log" || { cat "$OUT/one_identity.json"; failed one_identity; return 1; }
  echo "[$(mins) min] one: the default equals ONE REI in Python"
}
declare -A SLOTS=(); USED=0; FAILED=0
reap() { local pid=0; wait -n -p pid "${!SLOTS[@]}" || FAILED=1; USED=$(( USED - SLOTS[$pid] )); unset "SLOTS[$pid]"; }        # named PIDs: the tee above never exits by itself
go() { local n=$1; shift; while [ "$USED" -gt 0 ] && [ $(( USED + n )) -gt "$CAP" ]; do reap; done; "$@" & SLOTS[$!]=$n; USED=$(( USED + n )); }
go 8 single ss_w8_h0 8 0 all
go 1 one
go 1 single ss_w1_h1_first 1 1 first
go 2 single ss_w2_h0_second 2 0 second
go 4 life life_w4_h0 4 0
go 1 life life_w1_h1 1 1
go 4 life life_cut 4 0 --cut
go 5 single ss_rev_h1 5 1 reversed
while [ "$USED" -gt 0 ]; do reap; done
[ "$FAILED" = 0 ] || echo "a run failed (see above): the verdict will say so"

step "2 unit suites, tests and engine/tests in parallel"
python3 experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$OUT/suite.json" "$(nproc)" "$SLIM" || { echo "the suites failed to run"; FAILED=1; }

step "3 verdict"
RC=0; python3 "$F" gate "$OUT" "$REF" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/followup.md" || RC=$?
cat "$OUT/followup.md"; [ "$FAILED" = 0 ] || RC=1
echo "NATIVE-CORE FOLLOW-UP DONE in $(mins) min, exit $RC"
exit "$RC"
