#!/usr/bin/env bash
# NATIVE-CORE gate: 2a + 2b + 2c together against main (rule: experiments/NATIVE-CORE/GATE.md). Development material only.
# The main session launches it on ONE Verda CPU machine with 16 vCPU = 8 physical cores, Ubuntu, root; SMOKE=1 first, in its own folder.
# Archive root = the freeze commit (git archive) plus staged data: data/dev S0A..S3B-io.json, data/ext3/dev_native_all.jsonl.
# BASE = unpacked git archive of main 16724b6, REQUIRED (rows and wall time are compared with it). The script checks its code by hash.
# Usage (archive root): SMOKE=1 BASE=/path/to/main bash experiments/NATIVE-CORE/verda_gate.sh ; then the same without SMOKE=1
# Result: results/native-core-gate(-smoke)/ verdict.md, verdict.json, wall.md, run.log. Exit 0: all identity gates passed (the verdict may still be KEEP OFF).
# No git is needed on the machine; numpy is installed here.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
: "${BASE:?BASE=/path/to/unpacked main 16724b6 is required}"; BASE="$(cd "$BASE" && pwd)"
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/native-core-gate-smoke"; SECS=1; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke); SLIM=6; ORDERS=(XYZW ZWXY); G0LIFE=(--streams 2 --sessions 4 --limit 1 --secs 1); WALLS=1
else OUT="$ROOT/results/native-core-gate"; SECS=10; GLIM=(); SESSIONS=4; FLAG=(); SLIM=0; ORDERS=(XYZW ZWXY YZWX WXYZ); G0LIFE=(--streams 8 --sessions 4 --limit 4 --secs 10); WALLS=10; fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; E=experiments/NATIVE-CORE; V="$E/gate_verdict.py"; A=experiments/AUDIT-FIXES

step "0 data, trees, native builds, numpy"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
python3 "$V" tree "$BASE" f0ea1a9e3aed5a9e5cbe071d0e60e03e6e111a0a4f5d2910e44855dd35c34b75 || { echo "BASE is not main 16724b6"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || true; echo "tree: $(python3 "$V" tree "$ROOT")"; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh) > "$OUT/native_build_main.log" 2>&1 || { tail -n 40 "$OUT/native_build_main.log"; exit 1; }
for i in 1 2 3 4 5 6; do python3 -c 'import numpy' 2>/dev/null && break; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy > "$OUT/numpy.log" 2>&1 || sleep 10; done
python3 -c 'import numpy; print("numpy", numpy.__version__)' || { tail -n 20 "$OUT/numpy.log"; echo "numpy is missing"; exit 1; }
python3 -m unittest tests.test_native_text tests.test_native_meter tests.test_native_run tests.test_old_text_writer tests.test_stage_pools tests.test_native_nc2 tests.test_relative1 \
  tests.test_runinfo tests.test_provenance > "$OUT/unit.log" 2>&1 || { grep -E -A12 '^(FAIL|ERROR)' "$OUT/unit.log" | head -n 80; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
CPUS=($(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(*bench.physical_cpus(bench.topology()))"))
echo "physical cores, first thread of each: ${CPUS[*]}"
[ "$SMOKE" = 1 ] || [ "${#CPUS[@]}" -ge 8 ] || { echo "the gate needs 8 physical cores"; exit 1; }
W=$(( ${#CPUS[@]} < 8 ? ${#CPUS[@]} : 8 ))
python3 $A/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}
echo "${ORDERS[*]}" > "$OUT/orders.txt"

# arms: M main; P this tree with the old Python code; A 2a; B 2a + 2b; N all three; C1, C2 the check runs; W = N with Rust pools under real time
tree() { if [ "$1" = M ]; then echo "$BASE"; else echo "$ROOT"; fi; }
arm() {
  case $1 in
    M) ;;
    P) echo REI_TEXT=python REI_METER=python REI_RUN=python;;
    A) echo REI_TEXT=native REI_METER=python REI_RUN=python;;
    B) echo REI_TEXT=native REI_METER=native REI_RUN=python;;
    N) echo REI_TEXT=native REI_METER=native REI_RUN=native;;
    W) echo REI_TEXT=native REI_METER=native REI_RUN=native REI_STAGE_POOLS_WALL=native;;
    C1) echo REI_TEXT=check REI_METER=check REI_RUN=python REI_TEXT_LOG="$OUT/check_text.log" REI_METER_LOG="$OUT/check_meter.log";;
    C2) echo REI_TEXT=native REI_METER=native REI_RUN=check REI_RUN_LOG="$OUT/check_run.log";;
  esac
}
failed() { echo "$1 FAILED"; tail -n 15 "$OUT/$1.log"; return 1; }
pinned() {   # pinned ARM NAME BUDGET: the 724 tasks, one worker per physical core, nothing else running
  (cd "$(tree "$1")" && env $(arm "$1") python3 -I experiments/EXT-3/bench_mode.py "$OUT/$2" --tasks "$OUT/tasks/all.jsonl" --arms $ARM --budget "$3" --backend native3 --workers "$W" --no-compile) \
    > "$OUT/$2.log" 2>&1 || { failed "$2"; exit 1; }
  echo "[$(mins) min] $2: $(tail -n 1 "$OUT/$2.log" | cut -c1-160)"
}
stream() {   # stream ARM RUN PROFILE ORDER [CPU]: one lifelong stream in one process, on one physical core if CPU is given
  local t n=life_$1_$2/$3_$4; t=$(tree "$1"); mkdir -p "$OUT/$n"; local on=(); [ -z "${5:-}" ] || on=(taskset -c "$5")
  local c=(experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/$n" run --arms FIXED --sets DEV); [ "$3" = def ] || c=(experiments/ONE-REI-2/run.py "$OUT/$n" --arms ONE)
  (cd "$t" && env $(arm "$1") ${on[@]+"${on[@]}"} python3 -I "${c[@]}" --io "$IO" --streams "S0-S3:$4" --orders "$(IFS=,; echo "${ORDERS[*]}")" --backend native3 --secs "$SECS" --sessions "$SESSIONS" --workers 1) \
    > "$OUT/$n.log" 2>&1 && ! grep -q ERROR "$OUT/$n.log" || failed "$n"
}
lives() {    # lives ARM RUN: all streams of both lifelong profiles at once, each alone on a physical core
  local pids=() i=0 o p bad=0
  for p in def one; do for o in "${ORDERS[@]}"; do stream "$1" "$2" $p "$o" "${CPUS[$(( i % ${#CPUS[@]} ))]}" & pids+=($!); i=$(( i + 1 )); done; done
  for p in "${pids[@]}"; do wait "$p" || bad=1; done                  # named PIDs: the tee above never exits by itself
  [ "$bad" = 0 ] || exit 1
  echo "[$(mins) min] life_$1_$2: ${#pids[@]} streams done"
}

step "1 single shot, work ${SECS} s: main and the three steps, three rounds, the order changed each time"
for a in M A B N; do pinned $a ss_${a}_1 "work:$SECS"; done
python3 "$V" early "$OUT" | tee "$OUT/early.md"                         # a differing row ends the job here
for a in N B A M; do pinned $a ss_${a}_2 "work:$SECS"; done
for a in A M N B; do pinned $a ss_${a}_3 "work:$SECS"; done

step "2 lifelong, today's default and ONE REI, ${#ORDERS[@]} streams each, $SESSIONS sessions: main and all three steps, three rounds"
lives M 1; lives N 1; lives N 2; lives M 2; lives M 3; lives N 3

step "3 identity runs side by side (work budgets: results do not depend on time)"
CAP=$(nproc); [ "$CAP" -ge 8 ] || CAP=8
free_ss() {  # free_ss ARM NAME WORKERS SEED TASKFILE: not pinned
  env $(arm "$1") PYTHONHASHSEED="$4" python3 $A/unpinned.py "$(tree "$1")" "$OUT/$2" --tasks "$OUT/tasks/$5.jsonl" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$3" --no-compile \
    > "$OUT/$2.log" 2>&1 || { failed "$2"; return 1; }
  echo "[$(mins) min] $2: $(tail -n 1 "$OUT/$2.log" | cut -c1-160)"
}
free_life() {  # free_life ARM NAME WORKERS SEED [--cut]
  local a=$1 n=$2 w=$3 s=$4; shift 4
  env $(arm "$a") PYTHONHASHSEED="$s" python3 "$(tree "$a")/$A/gate.py" life "$OUT/$n.jsonl" --io "$IO" "${G0LIFE[@]}" --workers "$w" "$@" > "$OUT/$n.log" 2>&1 || { failed "$n"; return 1; }
  echo "[$(mins) min] $(tail -n 1 "$OUT/$n.log")"
}
declare -A SLOTS=(); USED=0; FAILED=0
reap() { local pid=0; wait -n -p pid "${!SLOTS[@]}" || FAILED=1; USED=$(( USED - SLOTS[$pid] )); unset "SLOTS[$pid]"; }
go() { local n=$1; shift; while [ "$USED" -gt 0 ] && [ $(( USED + n )) -gt "$CAP" ]; do reap; done; "$@" & SLOTS[$!]=$n; USED=$(( USED + n )); }
go 1 free_life N g0_life_w1_h0 1 0
go 1 free_life N g0_life_w1_h1 1 1
go 1 free_ss N g0_ss_w1_h0 1 0 all
go 1 free_ss N g0_ss_w1_h1 1 1 all
for a in C1 C2 P; do for p in def one; do go 1 stream $a 1 $p "${ORDERS[0]}"; done; done
go 8 free_ss C1 ss_C1 8 0 all
go 8 free_ss C2 ss_C2 8 0 all
go 8 free_ss P ss_P 8 0 all
go 8 free_ss N g0_ss_w8_h0 8 0 all
go 8 free_ss N g0_ss_w8_h1 8 1 all
go 8 free_ss N g0_ss_rev 8 0 reversed
go 8 free_ss N g0_ss_cut_first 8 0 first
go 8 free_ss N g0_ss_cut_second 8 0 second
go 8 free_life M g0_life_M_w8_h0 8 0
go 8 free_life N g0_life_w8_h0 8 0
go 8 free_life N g0_life_w8_h1 8 1
go 8 free_life N g0_life_cut 8 0 --cut
while [ "$USED" -gt 0 ]; do reap; done
[ "$FAILED" = 0 ] || echo "a run failed (see above): the verdict will say so"

step "4 unit suites: main and this tree"
H=$(( $(nproc) / 2 )); [ "$H" -ge 1 ] || H=1; PIDS=()
python3 experiments/NATIVE-LOOKUP/suite.py "$BASE" "$OUT/suite_M.json" "$H" "$SLIM" & PIDS+=($!)
python3 experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$OUT/suite_N.json" "$H" "$SLIM" & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || { echo "a suite failed to run"; FAILED=1; }; done

step "5 verdict"
RC=0; python3 "$V" final "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"; [ "$FAILED" = 0 ] || RC=1

step "6 descriptive: $WALLS real seconds per task (the verdict above is final)"
pinned M wall_M_1 "wall:$WALLS"; pinned N wall_N_1 "wall:$WALLS"; pinned W wall_W_1 "wall:$WALLS"; pinned W wall_W_2 "wall:$WALLS"; pinned M wall_M_2 "wall:$WALLS"
PIDS=(); for s in compose neuro; do timeout 300 python3 $E/stage_times.py "$WALLS" $s > "$OUT/stage_times_$s.jsonl" 2> "$OUT/stage_times_$s.err" & PIDS+=($!); done
for p in "${PIDS[@]}"; do wait "$p" || { echo "stage_times.py failed"; tail -n 5 "$OUT"/stage_times_*.err; }; done
python3 "$V" wall "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/wall.md" || { echo "wall.md failed"; RC=1; }
cat "$OUT/wall.md"
echo "NATIVE-CORE GATE DONE in $(mins) min, exit $RC"
exit "$RC"
