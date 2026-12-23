#!/usr/bin/env bash
# TYPES-1, the one check of steps 1 and 2 (CHECK-PLAN.md). The main session launches it on a 16 vCPU machine; SMOKE=1 first.
# TASKS = the custodian's file A (required unless SMOKE=1), TASKS_SHA = its SHA-256 (required with it).
# 0 data; 1 native build; 2 unit gate; 3 the 724 single shot, REI_TYPES=0 and 1; 4 one lifelong stream, both; 5 the new-kind tasks, both; 6 verdict.
# Decimals (REI_TYPES_DECIMALS) stay off throughout.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}; TASKS="${TASKS:-}"; TASKS_SHA="${TASKS_SHA:-}"
STREAM="S0-S3:XYZW"; ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/types1-smoke"; SECS=1; SESS=2; ORDERS="XYZW,ZWXY"; SM=(--smoke); LIM=(--limit 20)
else
  : "${TASKS:?set TASKS to the custodian file A}"; : "${TASKS_SHA:?set TASKS_SHA to its SHA-256}"
  OUT="$ROOT/results/types1"; SECS=10; SESS=8; SM=(); LIM=()
fi
[ ! -e "$OUT" ] || { echo "$OUT exists (one run)"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
V="python3 -I experiments/TYPES-1/verdict.py"

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f data/ext3/dev_native_all.jsonl; test -f rei/types1.py
if [ "$SMOKE" = 1 ]; then TASKS="$OUT/made_up.json"; python3 experiments/TYPES-1/made_up.py --export "$TASKS"
else echo "$TASKS_SHA  $TASKS" | sha256sum -c - > /dev/null || { echo "TASKS is not the pinned file"; exit 1; }; fi
python3 -I experiments/TYPES-1/run.py --validate "$TASKS"
$V selftest > "$OUT/selftest.json" || { cat "$OUT/selftest.json"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name' || true; nproc; python3 --version; } | tee "$OUT/env.txt"

step "1 native build"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }

step "2 unit gate (stops on failure)"
python3 -c 'import numpy' 2>/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get install -y -qq python3-numpy > /dev/null 2>&1 \
  || python3 -m pip install -q --break-system-packages numpy > /dev/null 2>&1 || true; }
for m in test_types1 test_decimals test_native_run test_seq_limits test_to_python test_work; do      # one process each; test_types1 has the forked workers
  python3 -m unittest "tests.$m" > "$OUT/unit_first_$m.log" 2>&1 || { tail -n 30 "$OUT/unit_first_$m.log"; echo "UNIT GATE FAILED ($m alone): no arm runs"; exit 1; }
done
if [ "$SMOKE" != 1 ]; then
  GATE_ARGS=(); python3 -c 'import numpy' 2>/dev/null || GATE_ARGS+=(--no-numpy)
  git -C "$ROOT" rev-parse --is-inside-work-tree > /dev/null 2>&1 || GATE_ARGS+=(--no-git)
  python3 -I experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$OUT/unit_suite.json" "$(nproc)" > "$OUT/unit_suite.log" 2>&1 || true
  python3 -I experiments/ONE-MEM/unit_gate_modules.py "$OUT/unit_suite.json" ${GATE_ARGS[@]+"${GATE_ARGS[@]}"} > "$OUT/unit_gate.json" \
    || { cat "$OUT/unit_gate.json"; echo "UNIT GATE FAILED: no arm runs"; exit 1; }
fi
echo "unit gate passed"

W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
bench() { local n=$1 t=$2 on=$3; REI_TYPES=$on python3 experiments/EXT-3/bench_mode.py "$OUT/$n" --tasks "$t" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" \
    --backend native3 --workers "$W" --no-compile > "$OUT/$n.log" 2>&1 || { tail -n 15 "$OUT/$n.log"; exit 1; }; tail -n 1 "$OUT/$n.log" | cut -c1-200; }

step "3 the 724 single shot at work ${SECS} s, switch off and on"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$ROOT/data/ext3/dev_native_all.jsonl" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
python3 -I experiments/TYPES-1/enter.py "$OUT/tasks/all.jsonl" "$OUT/enter.json"
bench single_off "$OUT/tasks/all.jsonl" 0
bench single_on "$OUT/tasks/all.jsonl" 1
$V single "$OUT/single_off" "$OUT/single_on" --apart "$OUT/enter.json" | tee "$OUT/check_single.json"
N=$($V subset "$OUT/tasks/all.jsonl" "$OUT/check_single.json" "$OUT/differing.jsonl")
if [ "$N" != 0 ]; then echo "$N rows differ: the switch off once more on these"; bench single_again "$OUT/differing.jsonl" 0; fi

step "4 lifelong, the stream $STREAM, today's default (ONE with memory), switch off and on"
PIDS=(); NAMES=()
for on in 0 1; do
  n=stream_$([ "$on" = 0 ] && echo off || echo on)
  REI_TYPES=$on python3 -I experiments/ONE-MEM/run.py "$OUT/$n" --io "$IO" --arms ONE-MEM --streams "$STREAM" --orders "$ORDERS" --backend native3 \
    --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"} > "$OUT/$n.log" 2>&1 & PIDS+=($!); NAMES+=("$n")
done
FAILED=0
for i in "${!PIDS[@]}"; do          # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "${NAMES[$i]} done"; else echo "${NAMES[$i]} FAILED"; tail -n 20 "$OUT/${NAMES[$i]}.log"; FAILED=1; fi
done
[ "$FAILED" = 0 ] || exit 1
$V stream "$OUT/stream_off" "$OUT/stream_on" | tee "$OUT/check_stream.json"

step "5 the new-kind tasks at ${SECS} s, switch off and on"
for a in off on; do python3 -I experiments/TYPES-1/run.py "$OUT/new_$a" --tasks "$TASKS" --arm "$a" --secs "$SECS" --workers "$W" ${LIM[@]+"${LIM[@]}"} | tail -n 1; done

step "6 verdict"
$V final "$OUT"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
