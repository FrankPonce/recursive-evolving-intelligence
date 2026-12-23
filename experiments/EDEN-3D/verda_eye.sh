#!/usr/bin/env bash
# EDEN-3D: REI's eye rendered server-side on CPU (Mesa llvmpipe, Xvfb virtual display), NO spectator connected.
# Runs experiments/EDEN-3D/bench_eye.py: sizes 64, 128, 256 (square), event-driven (a frame per decision) and every-act
# sampling; renderer CPU / RSS, frame latency, host CPU, REI's vision CPU. Repo checkout on branch claude/eden3d.
#   SMOKE=1 bash experiments/EDEN-3D/verda_eye.sh      (64 only, 30 acts: a few minutes; check it runs)
#           bash experiments/EDEN-3D/verda_eye.sh      (all sizes, 200 acts each: about 20-40 minutes)
set -euo pipefail
cd "$(dirname "$0")/../.."
OUT=experiments/EDEN-3D/results/verda; mkdir -p "$OUT"
GODOT_ZIP=Godot_v4.7.2-stable_linux.x86_64.zip
export GODOT=/opt/godot/Godot_v4.7.2-stable_linux.x86_64
if [ ! -x "$GODOT" ]; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq xvfb mesa-utils libgl1-mesa-dri libglu1-mesa libxcursor1 libxinerama1 libxrandr2 libxi6 unzip >/dev/null
  sudo mkdir -p /opt/godot
  sudo curl -sSL -o /opt/godot/$GODOT_ZIP "https://github.com/godotengine/godot/releases/download/4.7.2-stable/$GODOT_ZIP"
  ( cd /opt/godot && curl -sSL https://github.com/godotengine/godot/releases/download/4.7.2-stable/SHA512-SUMS.txt \
      | grep " $GODOT_ZIP\$" | sha512sum -c - && sudo unzip -q -o $GODOT_ZIP )
fi
python3.12 -m pip install -q numpy psutil
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
{ nproc; lscpu | grep -E 'Model name'; free -g | head -2; xvfb-run -a glxinfo -B | grep -E 'renderer|version'; } > "$OUT/machine.txt" 2>&1 || true
"$GODOT" --headless --path eden/planet3d --import > "$OUT/import.log" 2>&1 || true
if [ "${SMOKE:-0}" = 1 ]; then ARGS="--sizes 64 --acts 30"; else ARGS="--sizes 64,128,256 --acts 200"; fi
xvfb-run -a -s "-screen 0 1024x768x24" python3.12 -I experiments/EDEN-3D/bench_eye.py "$OUT/bench.json" $ARGS \
  > "$OUT/bench.log" 2>&1 &
BENCH=$!
wait $BENCH || echo "bench exited $?" >> "$OUT/errors.txt"
grep -h "renderer\|OpenGL" "$OUT"/bench_eye_*.log | sort | uniq -c | head -5 >> "$OUT/machine.txt" || true
cat "$OUT/machine.txt"; grep '^{' "$OUT/bench.log" || tail -20 "$OUT/bench.log"
