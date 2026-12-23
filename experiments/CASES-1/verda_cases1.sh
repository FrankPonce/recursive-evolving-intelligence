#!/usr/bin/env bash
# CASES-1 (experiments/CASES-1/PLAN.md, frozen with it). Development check on LESSONS-3's spent 80. The main session
# launches on Verda (8 vCPU); SMOKE=1 first (the builder's toys in experiments/LESSONS-3/toys).
#   MATERIAL=the staged directory of the 80 (as for ls3c). WORKERS=N optional (results unchanged under work budgets).
# Commit only: summary.json rows.jsonl (ids, flags, counts) env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/cases-1-smoke"; MAT="${MATERIAL:-experiments/LESSONS-3/toys}"; export SMOKE=1
else OUT="$ROOT/results/cases-1"; : "${MATERIAL:?set MATERIAL to the staged directory of the 80}"; MAT="$MATERIAL"; fi
[ ! -e "$OUT" ] || { echo "$OUT exists (one run)"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MAT"; } > "$OUT/env.txt"
(cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum) > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_cases1 tests.test_diag5 tests.test_lessons3 tests.test_lessons_h tests.test_store_types tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"

step "2 both arms on every concept"
python3 experiments/CASES-1/cases1.py run --material "$MAT" --out "$OUT" --workers "$W" > "$OUT/cases1.log" 2>&1 \
  || { echo "FAILED: cases1: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/cases1.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/cases1.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/cases1.log" | tee "$OUT/summary.log"
if [ "$SMOKE" = 1 ]; then
  python3 -I -c "import json,sys; s=json.load(open('$OUT/summary.json')); n=s.get('SEEDED+H+CASES',{}).get('cases_replaced',0); print('smoke: cases replaced', n); sys.exit(0 if n else 3)"
fi
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
