#!/usr/bin/env bash
# LESSONS-3 diagnosis 5 (experiments/LESSONS-3/PROPOSAL.md, Diagnosis 5; descriptive, the 80 are spent). The 22 gate-rejected
# steps and the 1 not-stored step of SEEDED+H: the corrected reach probe (visible plus teacher pool inputs), direct
# solver tests on 8 original, 8 and 16 pool cases, a soundness check of exact, and the store probe. The replay must
# match the recorded run, so the later store and library fixes are off: REI_TAUGHT_CAPTURE=0, REI_LIB_RESTORE=0.
# MATERIAL=the staged directory of the 80 (as for ls3c). WORKERS=N optional (results unchanged).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-3-diag5
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE REI_TAUGHT_HELPERS REI_TAUGHT_CAPTURE REI_LIB_RESTORE || true
export REI_TAUGHT_CAPTURE=0 REI_LIB_RESTORE=0
: "${MATERIAL:?set MATERIAL to the staged directory of the 80}"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_diag5 tests.test_diag4 tests.test_lessons3 tests.test_trace2 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
step "2a one real target step first; the job stops if it holds no measurement"
python3 experiments/LESSONS-3/diag5.py run --material "$MATERIAL" --out "$OUT/first" --workers 1 --first > "$OUT/first.log" 2>&1 \
  || { echo "FIRST TARGET HOLDS NO MEASUREMENT: $(grep -E '^harness fault' "$OUT/first.log" | tail -n 1)"; head -c 600 "$OUT/first/diag5.jsonl" 2>/dev/null; exit 1; }
echo "first target measured: $(head -c 300 "$OUT/first/diag5.jsonl")"

step "2 measure the 23 steps again (diag5)"
python3 experiments/LESSONS-3/diag5.py run --material "$MATERIAL" --out "$OUT" --workers "$W" > "$OUT/diag5.log" 2>&1 || { echo "FAILED: diag5: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/diag5.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/diag5.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/diag5.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
