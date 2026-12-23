#!/usr/bin/env bash
# EDEN-3D lesson 2 (PLAN-LESSON2.md) on a CPU-only machine: Godot under Mesa llvmpipe on one Xvfb display, seeds side by
# side. Run verda_eye_check.sh first: it installs Godot, Xvfb, Mesa and the Python packages.
#   SMOKE=1  bash experiments/EDEN-3D/verda_lesson2.sh     seed 901 at 128 px
#   DEV=1    bash experiments/EDEN-3D/verda_lesson2.sh     seeds 101-104 at 128 and 256 px (chooses the frame size)
#   SIZE=... bash experiments/EDEN-3D/verda_lesson2.sh     the judged run: seeds 1-12, once, at the size recorded in the plan
# JOBS (default nproc / 4, at least 1) seeds run at a time, each with its own renderer.
set -euo pipefail
cd "$(dirname "$0")/../.."
export GODOT=${GODOT:-/opt/godot/Godot_v4.7.2-stable_linux.x86_64}
[ -x "$GODOT" ] || { echo "no Godot at $GODOT: run verda_eye_check.sh first"; exit 1; }
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=2 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REI_BACKEND=python
JOBS=${JOBS:-$(( $(nproc) / 4 ))}; [ "$JOBS" -ge 1 ] || JOBS=1
"$GODOT" --headless --path eden/planet3d --import > /tmp/eden_import.log 2>&1 || true
Xvfb :97 -screen 0 1024x768x24 > /tmp/xvfb97.log 2>&1 &
XV=$!
trap 'kill $XV 2>/dev/null || true' EXIT
export DISPLAY=:97
sleep 2

run() {   # run OUT SIZE FIRST LAST PORT
  local out=$1 size=$2 a=$3 b=$4 port=$5 s pid pids=()
  mkdir -p "$out"
  for s in $(seq "$a" "$b"); do
    python3.12 -I experiments/EDEN-3D/visual_task2.py "$out/part$s" --seeds "$s-$s" --size "$size" --port "$port" > "$out/seed$s.log" 2>&1 &
    pids+=("$!")
    if [ "${#pids[@]}" -ge "$JOBS" ]; then wait "${pids[0]}" || echo "a seed exited nonzero" >> "$out/errors.txt"; pids=("${pids[@]:1}"); fi
  done
  for pid in "${pids[@]}"; do wait "$pid" || echo "a seed exited nonzero" >> "$out/errors.txt"; done
  for s in $(seq "$a" "$b"); do rm -rf "$out/seed$s"; mv "$out/part$s/seed$s" "$out/seed$s" || true; done
  python3.12 -I experiments/EDEN-3D/visual_task2.py "$out" --merge | tee "$out/merge.log"
  grep -h "SCRIPT ERROR\|EYE_WATCHDOG\|EYE_POST_ERROR" "$out"/seed*/eye.log | sort | uniq -c | head -20 || true
}

R=experiments/EDEN-3D/results
if [ "${SMOKE:-0}" = 1 ]; then run $R/lesson2_smoke 128 901 901 9000
elif [ "${DEV:-0}" = 1 ]; then run $R/lesson2_dev128 128 101 104 9000; run $R/lesson2_dev256 256 101 104 9200
else
  : "${SIZE:?set SIZE to the frame size recorded in PLAN-LESSON2.md}"
  [ ! -e $R/lesson2 ] || { echo "$R/lesson2 exists: the judged run happens once"; exit 1; }
  run $R/lesson2 "$SIZE" 1 12 9000
fi
