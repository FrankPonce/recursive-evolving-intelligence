#!/usr/bin/env bash
# EDEN-3D lesson 3 (PLAN-LESSON3.md) on a CPU-only machine prepared by verda_eye_check.sh (Godot, Xvfb, Mesa, Python).
#   SMOKE=1  bash experiments/EDEN-3D/verda_lesson3.sh     seed 901 at 88 px, all arms
#   CHECK=1  bash experiments/EDEN-3D/verda_lesson3.sh     difficulty check: never arm, seeds 201-208, 76 / 88 / 100 / 112 px
#   SIZE=... bash experiments/EDEN-3D/verda_lesson3.sh     the judged run: seeds 21-44, once, at the size recorded in the plan
# JOBS (default nproc / 4, at least 1) seeds run at a time, each with its own renderer.
echo "lesson 3 is withdrawn (PLAN-LESSON3.md); use verda_lesson4.sh"; exit 1
set -euo pipefail
cd "$(dirname "$0")/../.."
export GODOT=${GODOT:-/opt/godot/Godot_v4.7.2-stable_linux.x86_64}
[ -x "$GODOT" ] || { echo "no Godot at $GODOT: run verda_eye_check.sh first"; exit 1; }
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REI_BACKEND=python
JOBS=${JOBS:-$(( $(nproc) / 4 ))}; [ "$JOBS" -ge 1 ] || JOBS=1
"$GODOT" --headless --path eden/planet3d --import > /tmp/eden_import.log 2>&1 || true
Xvfb :98 -screen 0 1024x768x24 > /tmp/xvfb98.log 2>&1 &
XV=$!
trap 'kill $XV 2>/dev/null || true' EXIT
export DISPLAY=:98
sleep 2

run() {   # run OUT SIZE FIRST LAST [--check]
  local out=$1 size=$2 a=$3 b=$4 flag=${5:-} s pid pids=()
  [ ! -e "$out" ] || { echo "$out exists; not run again"; exit 1; }
  mkdir -p "$out"
  for s in $(seq "$a" "$b"); do
    python3.12 -I experiments/EDEN-3D/visual_task3.py "$out/part$s" --seeds "$s-$s" --size "$size" $flag > "$out/seed$s.log" 2>&1 &
    pids+=("$!")
    if [ "${#pids[@]}" -ge "$JOBS" ]; then wait "${pids[0]}" || echo "a seed exited nonzero" >> "$out/errors.txt"; pids=("${pids[@]:1}"); fi
  done
  for pid in "${pids[@]}"; do wait "$pid" || echo "a seed exited nonzero" >> "$out/errors.txt"; done
  for s in $(seq "$a" "$b"); do mv "$out/part$s/seed$s" "$out/seed$s" || echo "seed $s left no folder" >> "$out/errors.txt"; done
  python3.12 -I experiments/EDEN-3D/visual_task3.py "$out" --merge $flag | tee "$out/merge.log"
  grep -h "SCRIPT ERROR\|EYE_WATCHDOG\|EYE_POST_ERROR" "$out"/seed*/eye.log | sort | uniq -c | head -20 || true
}

R=experiments/EDEN-3D/results
if [ "${SMOKE:-0}" = 1 ]; then run $R/lesson3_smoke 88 901 901
elif [ "${CHECK:-0}" = 1 ]; then for px in 76 88 100 112; do echo "== $px px"; run $R/lesson3_check$px $px 201 208 --check; done
else
  : "${SIZE:?set SIZE to the frame size recorded in PLAN-LESSON3.md}"
  run $R/lesson3 "$SIZE" 21 44
fi
