#!/usr/bin/env bash
# LIQUID-1 P0 + P1 on a Verda CPU machine (main session launches; SMOKE=1 first). Archive root = claude/liquid-1.
# Frozen rule: experiments/LIQUID-1/PREREG.md (committed before any result). Steps (results/liquid1/):
#   1 environment: numpy + torch (CPU wheel) if missing; unit gate (tests.test_liquid)
#   2 data: gen_data.py (kinematic world + EDEN-1 planet driven by REI's own mind), process pool
#   3 train + evaluate: train.py (CfC-32/64/128, parameter-matched GRU / LSTM; baselines), numpy runtime parity and latency
#   4 summary.py: ADVANCE / DO NOT ADVANCE
# Sequential steps, no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/liquid1; [ "${SMOKE:-0}" = 1 ] && OUT=results/liquid1-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
W=$(nproc); [ "$W" -gt 16 ] && W=16
if [ "${SMOKE:-0}" = 1 ]; then GEN="--kin-train 16 --kin-val 6 --kin-test 8 --planet-train 1 --planet-test 1 --planet-acts 40"; EP="--epochs 1"
else GEN="--kin-train 800 --kin-val 120 --kin-test 240 --planet-train 6 --planet-test 3 --planet-acts 300"; EP="--epochs 12"; fi

step "0 environment"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; nproc; } | tee "$OUT/env.txt"
python3 -c "import numpy" 2>/dev/null || python3 -m pip install --user --quiet numpy
python3 -c "import torch" 2>/dev/null || python3 -m pip install --user --quiet torch --index-url https://download.pytorch.org/whl/cpu
python3 -c "import numpy, torch; print('numpy', numpy.__version__, 'torch', torch.__version__)" | tee -a "$OUT/env.txt"

step "1 unit gate"
REI_BACKEND=python python3 -m unittest tests.test_liquid > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"

step "2 data ($GEN, $W workers)"
REI_BACKEND=python python3 -I experiments/LIQUID-1/gen_data.py "$OUT/data" $GEN --workers "$W" | tail -n 5

step "3 train + evaluate ($EP)"
python3 -I experiments/LIQUID-1/train.py "$OUT/data" "$OUT/models" $EP --threads "$W" | tail -n 20

step "4 summary (frozen rule)"
python3 -I experiments/LIQUID-1/summary.py "$OUT/models" | tail -n 60
echo "LIQUID-1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
