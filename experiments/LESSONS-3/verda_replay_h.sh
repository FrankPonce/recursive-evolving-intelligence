#!/usr/bin/env bash
# H moved into rei/taught.py (on by default inside the hidden procedure stage). Replay check on LESSONS-2's spent 40:
#  (1) SEEDED+H with H on by default must reproduce LESSONS-3's recorded dev40 SEEDED+H rows;
#  (2) SEEDED with REI_TAUGHT_HELPERS=0 (the old behaviour) must reproduce LESSONS-2's recorded SEEDED rows.
# MATERIAL40=the staged directory of the 40 (as for ls2). WORKERS=N optional (results unchanged).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/replay-h
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE REI_TAUGHT_HELPERS || true
: "${MATERIAL40:?set MATERIAL40 to the staged directory of the 40}"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_lessons_h tests.test_lessons3 tests.test_visible1 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
L="python3 experiments/LESSONS-3/lessons3.py"; C="python3 experiments/LESSONS-3/replay_check.py"
step "2 SEEDED+H with H on by default"
mkdir -p "$OUT/h_on"; $L run --material "$MATERIAL40" --out "$OUT/h_on" --workers "$W" --arms SEEDED+H --no-control > "$OUT/h_on.log" 2>&1 || { echo "FAILED: h_on"; exit 1; }
$C "$OUT/h_on/rows.jsonl" experiments/LESSONS-3/results/run1/dev40/rows.jsonl SEEDED+H | tee "$OUT/check_h_on.json" || true
step "3 SEEDED with REI_TAUGHT_HELPERS=0 (the old behaviour)"
mkdir -p "$OUT/h_off"; REI_TAUGHT_HELPERS=0 $L run --material "$MATERIAL40" --out "$OUT/h_off" --workers "$W" --arms SEEDED --no-control > "$OUT/h_off.log" 2>&1 || { echo "FAILED: h_off"; exit 1; }
$C "$OUT/h_off/rows.jsonl" experiments/LESSONS-2/results/run1/rows.jsonl SEEDED | tee "$OUT/check_h_off.json" || true
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
