#!/usr/bin/env bash
# LIB-RESTORE (experiments/LIB-RESTORE/PLAN.md, frozen with it). The main session launches it on a 16 vCPU machine;
# SMOKE=1 first. REF = om2's results folder (its ONE arm: one/ONE__<stream>.jsonl), required unless SMOKE=1.
# Steps: 0 data; 1 native build; 2 the ONE-MEM rerun's unit gate (one process per module; stops on failure) and
#   tests/test_context in both settings;
# 3 single shot, the 724 at work 10 s, REI_LIB_RESTORE=0 and default; 4 lifelong ONE on 8 streams (default) and the
# identity stream with REI_LIB_RESTORE=0; 5 comparisons.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}; REF="${REF:-}"
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/lib-restore-smoke"; SECS=1; SESS=2; ORDERS="XYZW,ZWXY"; SM=(--smoke); NS=2; LIM=(--limit 20); UNIT=(tests.test_taught_restore)
else
  : "${REF:?set REF to the om2 results folder}"; OUT="$ROOT/results/lib-restore"; SECS=10; SESS=8
  ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; SM=(); NS=8; LIM=()
fi
STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"; DET="S0-S3:XYZW"
[ ! -e "$OUT" ] || { echo "$OUT exists (one run)"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
C="python3 -I experiments/LIB-RESTORE/compare.py"

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f data/ext3/dev_native_all.jsonl
[ "$SMOKE" = 1 ] || test -f "$REF/one/ONE__S0-S3_XYZW.jsonl"
grep -q "LIB_RESTORE" rei/solver.py || { echo "this tree lacks the fix"; exit 1; }
sha256sum "$IO"/S*-io.json data/ext3/dev_native_all.jsonl > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name' || true; nproc; python3 --version; } | tee "$OUT/env.txt"

step "1 native build"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }

step "2 unit suite alone (stops on failure), then tests/test_context in both settings"
python3 -c 'import numpy' 2>/dev/null || { export DEBIAN_FRONTEND=noninteractive; apt-get install -y -qq python3-numpy > /dev/null 2>&1 \
  || python3 -m pip install -q --break-system-packages numpy > /dev/null 2>&1 || true; }
if [ "$SMOKE" = 1 ]; then
  python3 -m unittest "${UNIT[@]}" > "$OUT/unit_full.log" 2>&1 || { tail -n 30 "$OUT/unit_full.log"; echo "UNIT GATE FAILED: no arm runs"; exit 1; }
else                                  # the ONE-MEM rerun's gate (38267b6), taken over unchanged: one process per module
  GATE_ARGS=(); python3 -c 'import numpy' 2>/dev/null || GATE_ARGS+=(--no-numpy)
  git -C "$ROOT" rev-parse --is-inside-work-tree > /dev/null 2>&1 || GATE_ARGS+=(--no-git)
  for m in test_native_run test_seq_limits test_to_python test_work; do
    python3 -m unittest "tests.$m" > "$OUT/unit_first_$m.log" 2>&1 || { tail -n 30 "$OUT/unit_first_$m.log"; echo "UNIT GATE FAILED ($m alone): no arm runs"; exit 1; }
  done
  python3 -I experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$OUT/unit_suite.json" "$(nproc)" > "$OUT/unit_suite.log" 2>&1 || true
  python3 -I experiments/ONE-MEM/unit_gate_modules.py "$OUT/unit_suite.json" ${GATE_ARGS[@]+"${GATE_ARGS[@]}"} > "$OUT/unit_gate.json" \
    || { cat "$OUT/unit_gate.json"; echo "UNIT GATE FAILED: no arm runs"; exit 1; }
fi
echo "unit gate passed"
CTX_ON=0; CTX_OFF=0
python3 -m unittest tests.test_context > "$OUT/test_context_on.log" 2>&1 && CTX_ON=1 || true
REI_LIB_RESTORE=0 python3 -m unittest tests.test_context > "$OUT/test_context_off.log" 2>&1 && CTX_OFF=1 || true
echo "test_context: default ok=$CTX_ON, REI_LIB_RESTORE=0 ok=$CTX_OFF"
if [ "$CTX_ON" = 0 ] && [ "$CTX_OFF" = 1 ]; then echo "test_context REGRESSED with the fix: no arm runs"; exit 1; fi

step "3 single shot, the 724 at work ${SECS} s, off and default"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$ROOT/data/ext3/dev_native_all.jsonl" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
for mode in off on; do
  if [ "$mode" = off ]; then export REI_LIB_RESTORE=0; else unset REI_LIB_RESTORE; fi
  python3 experiments/EXT-3/bench_mode.py "$OUT/single_$mode" --tasks "$OUT/tasks/all.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" \
    --backend native3 --workers "$W" --no-compile > "$OUT/single_$mode.log" 2>&1 || { tail -n 15 "$OUT/single_$mode.log"; exit 1; }
  tail -n 1 "$OUT/single_$mode.log" | cut -c1-200
done
unset REI_LIB_RESTORE
$C single "$OUT/single_off" "$OUT/single_on" | tee "$OUT/check_single.json" || true

step "4 lifelong ONE, 8 streams (default, restore log on) and the identity stream with REI_LIB_RESTORE=0"
mkdir -p "$OUT/restore_log"
PIDS=(); NAMES=()
launch() { local name=$1; shift; "$@" > "$OUT/$name.log" 2>&1 & PIDS+=($!); NAMES+=("$name"); echo "started $name (pid $!)"; }
launch one env REI_LIB_RESTORE_LOG="$OUT/restore_log" python3 -I experiments/ONE-MEM/run.py "$OUT/one" --io "$IO" --arms ONE \
  --streams "$STREAMS" --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESS" --workers "$NS" ${SM[@]+"${SM[@]}"}
launch gate env REI_LIB_RESTORE=0 python3 -I experiments/ONE-MEM/run.py "$OUT/gate" --io "$IO" --arms ONE \
  --streams "$DET" --orders "$ORDERS" --backend native3 --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"}
FAILED=0
for i in "${!PIDS[@]}"; do          # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} done"
  else echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} FAILED"; tail -n 20 "$OUT/${NAMES[$i]}.log"; FAILED=1; fi
done
[ "$FAILED" = 0 ] || exit 1

step "5 comparisons"
if [ "$SMOKE" = 1 ]; then
  echo "smoke: gate and life comparisons need REF; restore log lines: $(cat "$OUT"/restore_log/*.jsonl 2>/dev/null | wc -l)"
else
  $C gate "$REF/one" "$OUT/gate" "$DET" | tee "$OUT/check_gate.json" || true
  $C life "$REF/one" "$OUT/one" "$OUT/restore_log" | tee "$OUT/check_life.json" || true
fi
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
