#!/usr/bin/env bash
# LESSONS-3 diagnosis 4 (experiments/LESSONS-3/PROPOSAL.md; descriptive, the 80 are spent). For the 22 gate-rejected
# first failures and the 1 not-stored step of SEEDED+H: case statistics, the gate again, logged counterexample rounds
# without the lesson search, an ambiguity probe, and the store label. REI_TAUGHT_CAPTURE=0 so the not-stored step
# fails as it did in the run (the capture fix of 2026-12-23 would store it).
# MATERIAL=the staged directory of the 80 (as for ls3c). WORKERS=N optional (results unchanged).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-3-diag4
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE REI_TAUGHT_HELPERS || true
export REI_TAUGHT_CAPTURE=0
: "${MATERIAL:?set MATERIAL to the staged directory of the 80}"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_diag4 tests.test_lessons3 tests.test_trace2 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
step "2 measure the 23 steps"
python3 experiments/LESSONS-3/diag4.py run --material "$MATERIAL" --out "$OUT" --workers "$W" > "$OUT/diag4.log" 2>&1 || { echo "FAILED: diag4: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/diag4.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/diag4.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/diag4.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
