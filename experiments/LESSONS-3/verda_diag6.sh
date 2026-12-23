#!/usr/bin/env bash
# LESSONS-3 diagnosis 6 (experiments/LESSONS-3/ROUTE.md; descriptive, static: no lesson is solved). Reads the witnesses,
# so it runs on Verda on the staged material. Guards: unit gate, one real target first (stops without a measurement),
# errors counted, NO MEASUREMENT exits non-zero.
# MATERIAL=the staged directory of the 80 (as for ls3c). WORKERS=N optional.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-3-diag6
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
: "${MATERIAL:?set MATERIAL to the staged directory of the 80}"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_diag6 tests.test_diag5 tests.test_trace2 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
step "2a one real target first"
python3 experiments/LESSONS-3/diag6.py run --material "$MATERIAL" --out "$OUT/first" --workers 1 --first > "$OUT/first.log" 2>&1 \
  || { echo "FIRST TARGET HOLDS NO MEASUREMENT: $(grep -E '^harness fault' "$OUT/first.log" | tail -n 1)"; head -c 600 "$OUT/first/diag6.jsonl" 2>/dev/null; exit 1; }
echo "first target measured: $(head -c 300 "$OUT/first/diag6.jsonl")"
step "2 all steps: the 33, the element steps on rows, and every kept step for comparison"
python3 experiments/LESSONS-3/diag6.py run --material "$MATERIAL" --out "$OUT" --workers "$W" > "$OUT/diag6.log" 2>&1 \
  || { echo "FAILED: diag6: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/diag6.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/diag6.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/diag6.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
