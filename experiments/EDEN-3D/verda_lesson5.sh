#!/usr/bin/env bash
# EDEN-3D lesson 5 (PLAN-LESSON5.md) on a CPU-only machine prepared by verda_eye_check.sh (Godot, Xvfb, Mesa, Python).
#   SMOKE=1  bash experiments/EDEN-3D/verda_lesson5.sh     seed 901, mark C, all arms
#   CHECK=1  bash experiments/EDEN-3D/verda_lesson5.sh     view check (ring and slash apart at 2.5 m?), then difficulty check: never arm, seeds 201-208, marks A to E
#   VIEWS=1  bash experiments/EDEN-3D/verda_lesson5.sh     the view check alone (a few minutes)
#   MARK=... bash experiments/EDEN-3D/verda_lesson5.sh     the judged run: seeds 21-44, once, with the mark recorded in the plan
# JOBS (default nproc / 4, at least 1) seeds run at a time, each with its own renderer.
set -euo pipefail
cd "$(dirname "$0")/../.."
export GODOT=${GODOT:-/opt/godot/Godot_v4.7.2-stable_linux.x86_64}
[ -x "$GODOT" ] || { echo "no Godot at $GODOT: run verda_eye_check.sh first"; exit 1; }
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REI_BACKEND=python
JOBS=${JOBS:-$(( $(nproc) / 4 ))}; [ "$JOBS" -ge 1 ] || JOBS=1
"$GODOT" --headless --path eden/planet3d --import > /tmp/eden_import5.log 2>&1 || true
Xvfb :95 -screen 0 1024x768x24 > /tmp/xvfb95.log 2>&1 &
XV=$!
trap 'kill $XV 2>/dev/null || true' EXIT
export DISPLAY=:95
sleep 2

run() {   # run OUT MARK FIRST LAST [--check]
  local out=$1 mark=$2 a=$3 b=$4 flag=${5:-} s pid pids=()
  [ ! -e "$out" ] || { echo "$out exists; not run again"; exit 1; }
  mkdir -p "$out"
  for s in $(seq "$a" "$b"); do
    python3.12 -I experiments/EDEN-3D/visual_task5.py "$out/part$s" --seeds "$s-$s" --size 256 --mark "$mark" $flag > "$out/seed$s.log" 2>&1 &
    pids+=("$!")
    if [ "${#pids[@]}" -ge "$JOBS" ]; then wait "${pids[0]}" || echo "a seed exited nonzero" >> "$out/errors.txt"; pids=("${pids[@]:1}"); fi
  done
  for pid in "${pids[@]}"; do wait "$pid" || echo "a seed exited nonzero" >> "$out/errors.txt"; done
  for s in $(seq "$a" "$b"); do mv "$out/part$s/seed$s" "$out/seed$s" || echo "seed $s left no folder" >> "$out/errors.txt"; done
  python3.12 -I experiments/EDEN-3D/visual_task5.py "$out" --merge $flag | tee "$out/merge.log"
  grep -h "SCRIPT ERROR\|EYE_WATCHDOG\|EYE_POST_ERROR" "$out"/seed*/eye.log | sort | uniq -c | head -20 || true
}

views() {   # ring and slash apart at 2.5 m? (mark_views.py)
  [ ! -e $R/lesson5_views ] || { echo "$R/lesson5_views exists; not run again"; exit 1; }
  mkdir -p $R/lesson5_views
  python3.12 -I experiments/EDEN-3D/mark_views.py $R/lesson5_views > $R/lesson5_views/views.log 2>&1 &
  VPID=$!
  wait $VPID || echo "view check exited nonzero"
  tail -20 $R/lesson5_views/views.log
}

R=experiments/EDEN-3D/results
if [ "${SMOKE:-0}" = 1 ]; then run $R/lesson5_smoke C 901 901
elif [ "${VIEWS:-0}" = 1 ]; then views
elif [ "${CHECK:-0}" = 1 ]; then
  [ -e $R/lesson5_views ] || views
  for m in A B C D E; do echo "== mark $m"; run $R/lesson5_check$m $m 201 208 --check; done
else
  : "${MARK:?set MARK to the mark recorded in PLAN-LESSON5.md}"
  run $R/lesson5 "$MARK" 21 44
fi
