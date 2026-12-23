#!/usr/bin/env bash
# EDEN-3D item 3a on a CPU-only Verda machine: does REI's eye render under Mesa llvmpipe with a virtual display (Xvfb),
# and where does each frame's time go (request / handout / render / delivery timestamps, delivery v1 vs v2)?
# No learning, no viewer. Repo checkout on branch claude/eden-eye2.
#   SMOKE=1 bash experiments/EDEN-3D/verda_eye_check.sh   (v2 only, 64 px, 8 frames: a few minutes incl. setup)
#   SHARP=1 bash experiments/EDEN-3D/verda_eye_check.sh   (v2 at 256 / 512 / 768 px, with and without threaded transfers, 40
#           frames each, REI's own processing timed apart)
#   RETRY=1 bash experiments/EDEN-3D/verda_eye_check.sh   (a failed first delivery, real renderer: eye_retry_check.py, about
#           a minute after setup; prints EYE-RETRY PASS or FAIL and exits accordingly)
#           bash experiments/EDEN-3D/verda_eye_check.sh   (v1 and v2, 64 / 128 / 256 px, 40 frames each)
set -euo pipefail
cd "$(dirname "$0")/../.."
SUF=""; [ "${SMOKE:-0}" = 1 ] && SUF=_smoke; [ "${SHARP:-0}" = 1 ] && SUF=_sharp; [ "${RETRY:-0}" = 1 ] && SUF=_retry
OUT=experiments/EDEN-3D/results/verda_eye_check$SUF; mkdir -p "$OUT"
GODOT_ZIP=Godot_v4.7.2-stable_linux.x86_64.zip
export GODOT=/opt/godot/Godot_v4.7.2-stable_linux.x86_64
if [ ! -x "$GODOT" ]; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq xvfb mesa-utils libgl1-mesa-dri libglu1-mesa libxcursor1 libxinerama1 libxrandr2 libxi6 \
    libxkbcommon0 libfontconfig1 unzip >/dev/null
  sudo mkdir -p /opt/godot
  sudo curl -sSL -o /opt/godot/$GODOT_ZIP "https://github.com/godotengine/godot/releases/download/4.7.2-stable/$GODOT_ZIP"
  ( cd /opt/godot && curl -sSL https://github.com/godotengine/godot/releases/download/4.7.2-stable/SHA512-SUMS.txt \
      | grep " $GODOT_ZIP\$" | sha512sum -c - && sudo unzip -q -o $GODOT_ZIP )
fi
python3.12 -m pip install -q numpy psutil
export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
{ nproc; lscpu | grep -E 'Model name'; free -g | head -2; xvfb-run -a glxinfo -B | grep -E 'renderer|version'; } \
  > "$OUT/machine.txt" 2>&1 || true
"$GODOT" --headless --path eden/planet3d --import > "$OUT/import.log" 2>&1 || true
if [ "${RETRY:-0}" = 1 ]; then
  xvfb-run -a -s "-screen 0 1024x768x24" python3.12 -I experiments/EDEN-3D/eye_retry_check.py "$OUT" > "$OUT/eye_retry.log" 2>&1 &
  RPID=$!; RC=0
  wait $RPID || RC=$?
  grep "^normal\|^forced\|^cold\|^EYE-RETRY" "$OUT/eye_retry.log" || tail -30 "$OUT/eye_retry.log"
  grep -h "EYE_POST\|EYE_WATCHDOG\|SCRIPT ERROR\|Parse Error" "$OUT"/renderer_*.log || true
  exit $RC
fi
if [ "${SMOKE:-0}" = 1 ]; then ARGS="--delivery 2 --sizes 64 --frames 8"
elif [ "${SHARP:-0}" = 1 ]; then ARGS="--delivery 2 --threads 0,1 --sizes 256,512,768 --frames 40 --rei"; else ARGS="--delivery 1,2 --sizes 64,128,256 --frames 40"; fi
xvfb-run -a -s "-screen 0 1024x768x24" python3.12 -I experiments/EDEN-3D/eye_check.py "$OUT" $ARGS > "$OUT/eye_check.log" 2>&1 &
CHECK=$!
wait $CHECK || echo "eye_check exited $?" >> "$OUT/errors.txt"
grep -h "OpenGL API\|SCRIPT ERROR\|Parse Error\|EYE_WATCHDOG\|EYE_POST_ERROR" "$OUT"/renderer_*.log | sort | uniq -c | head -20 >> "$OUT/machine.txt" || true
cat "$OUT/machine.txt"; grep '^{' "$OUT/eye_check.log" || tail -30 "$OUT/eye_check.log"
