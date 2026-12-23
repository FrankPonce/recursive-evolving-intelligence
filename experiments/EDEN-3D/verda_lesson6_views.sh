#!/usr/bin/env bash
# EDEN-3D lesson 6, step 2: is a mark on the back hidden from the front and plain from behind? (back_view_check.py, frozen rule)
# On a CPU-only machine prepared by verda_eye_check.sh (Godot, Xvfb, Mesa, Python; its SMOKE run also warms the shader cache).
#   SMOKE=1 bash experiments/EDEN-3D/verda_lesson6_views.sh    2 start poses, 1 walk to a stone; ends with BACK-VIEW SMOKE-OK
#           bash experiments/EDEN-3D/verda_lesson6_views.sh    the check, once; ends with BACK-VIEW PASS, FAIL or VOID
# Exit: 0 pass, 1 fail, 2 void (nothing or not everything was checked), 3 not started. An existing result folder is never overwritten.
set -euo pipefail
cd "$(dirname "$0")/../.."
export GODOT=${GODOT:-/opt/godot/Godot_v4.7.2-stable_linux.x86_64}
[ -x "$GODOT" ] || { echo "no Godot at $GODOT: run SMOKE=1 verda_eye_check.sh first"; exit 3; }
R=experiments/EDEN-3D/results; FLAG=""; OUT=$R/lesson6_views
if [ "${SMOKE:-0}" = 1 ]; then OUT=${OUT}_smoke; FLAG=--smoke; fi
[ ! -e "$OUT" ] || { echo "$OUT exists; not run again"; exit 3; }
mkdir -p "$OUT"
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 REI_BACKEND=python
"$GODOT" --headless --path eden/planet3d --import > "$OUT/import.log" 2>&1 || true
git rev-parse HEAD > "$OUT/commit.txt"
xvfb-run -a -s "-screen 0 1024x768x24" python3.12 -I experiments/EDEN-3D/back_view_check.py "$OUT" $FLAG > "$OUT/check.log" 2>&1 &
PID=$!; RC=0
wait $PID || RC=$?
tail -60 "$OUT/check.log"
if grep -h "SCRIPT ERROR\|Parse Error\|EYE_WATCHDOG\|EYE_POST" "$OUT"/eye.log | sort | uniq -c | head -20 | grep .; then echo "(renderer messages above)"; fi
if grep -q "SCRIPT ERROR\|Parse Error" "$OUT"/eye.log; then echo "VOID: the renderer reported script errors"; exit 2; fi
[ -s "$OUT/back_view.json" ] || { echo "VOID: no result file"; exit 2; }
exit $RC
