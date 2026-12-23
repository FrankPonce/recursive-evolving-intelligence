#!/usr/bin/env bash
# SMALLER-LESSONS diagnosis (experiments/SMALLER-LESSONS/DIAGNOSIS.md; descriptive, after the frozen kill test). The main
# session launches on Verda; SMOKE=1 first (builder's toys unless MATERIAL is set; budgets 1 s / 2 s).
#   MATERIAL=the custodian directory (concepts.json, concepts.py, witnesses.json); RUN1=run 1's rows.jsonl (optional,
#   default experiments/SMALLER-LESSONS/results/run1/rows.jsonl) for the replay check
# Commit only: diag-summary.json steps.jsonl replay.jsonl (ids, flags, counts) env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/smaller-lessons-diag; [ "${SMOKE:-0}" = 1 ] && OUT=results/smaller-lessons-diag-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
D="python3 experiments/SMALLER-LESSONS/diag.py"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
if [ "${SMOKE:-0}" = 1 ]; then MAT="${MATERIAL:-toys}"; R1=""; else : "${MATERIAL:?set MATERIAL to the custodian directory}"; MAT="$MATERIAL"; R1="--run1 ${RUN1:-experiments/SMALLER-LESSONS/results/run1/rows.jsonl}"; fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "material: $MAT"; echo "smoke: ${SMOKE:-0}"; } > "$OUT/env.txt"
{ [ "$MAT" = toys ] || (cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum); } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_smaller_lessons_kill tests.test_smaller_lessons_diag tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 replay of run 1 and the 2 x 2 cells for every step not kept"
$D run --material "$MAT" --out "$OUT" --workers "$W" $R1 ${INNER_ONLY:+--inner-only} > "$OUT/diag.log" 2>&1 || { echo "FAILED: diag: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/diag.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/diag.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/diag.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
