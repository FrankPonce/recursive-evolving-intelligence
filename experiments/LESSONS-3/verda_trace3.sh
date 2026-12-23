#!/usr/bin/env bash
# LESSONS-3 trace (experiments/LESSONS-3/RESULT.md; descriptive, after the result). Replays the SEEDED+H chains of ls3c
# with a per-step trace; the replay check compares counts with experiments/LESSONS-3/results/run1/rows.jsonl. The main session launches
# on Verda (4 to 8 CPUs). MATERIAL=the same staged directory as the 80 of ls3c. WORKERS=N optional (results unchanged).
# Commit only: trace-summary.json trace.jsonl (ids, flags, counts) env.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-3-trace
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
: "${MATERIAL:?set MATERIAL to the staged directory of ls2}"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MATERIAL"; } > "$OUT/env.txt"
step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_lessons3 tests.test_trace2 tests.test_trace3 tests.test_verda_scripts_parse tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
step "2 traced replay of SEEDED+H"
python3 experiments/LESSONS-3/trace3.py run --material "$MATERIAL" --out "$OUT" --workers "$W" > "$OUT/trace.log" 2>&1 || { echo "FAILED: trace: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/trace.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/trace.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/trace.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
