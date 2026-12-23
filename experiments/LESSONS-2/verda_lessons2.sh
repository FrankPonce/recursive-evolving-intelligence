#!/usr/bin/env bash
# LESSONS-2 (experiments/LESSONS-2/PLAN.md): the SMALLER-LESSONS kill test on fresh concepts, arms HIDDEN / VISIBLE
# (/ SEEDED) and the no-lesson control. The main session launches on Verda (4 to 8 CPUs); SMOKE=1 first (builder's toys,
# all three arms, budgets 2 s / 1 s / 5 s; fails unless VISIBLE wins a toy against HIDDEN).
#   MATERIAL=the custodian directory (concepts.json, concepts.py, witnesses.json; fresh concepts from mbx)
#   ARMS=HIDDEN,VISIBLE (default) or HIDDEN,VISIBLE,SEEDED (only if SEEDED-1 was net positive)
#   WORKERS=N (optional; more than the physical cores leaves results unchanged under work budgets, only wall time changes)
# Commit only: summary.json rows.jsonl witness.json (ids, flags, counts) env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-2; [ "${SMOKE:-0}" = 1 ] && OUT=results/lessons-2-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
L="python3 experiments/LESSONS-2/lessons2.py"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
if [ "${SMOKE:-0}" = 1 ]; then MAT="${MATERIAL:-toys}"; A="${ARMS:-HIDDEN,VISIBLE,SEEDED}"; else : "${MATERIAL:?set MATERIAL to the custodian directory}"; MAT="$MATERIAL"; A="${ARMS:-HIDDEN,VISIBLE}"; fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MAT"; echo "arms: $A"; echo "smoke: ${SMOKE:-0}"; } > "$OUT/env.txt"
{ [ "$MAT" = toys ] || (cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum); } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_lessons2 tests.test_seeds tests.test_visible1 tests.test_smaller_lessons_kill tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
run() { local name=$1; shift; $L "$@" > "$OUT/$name.log" 2>&1 || { echo "FAILED: $name: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/$name.log" | tail -n 1 | cut -d: -f1) $(grep -E '^(witness check failed|harness fault|smoke check failed)' "$OUT/$name.log" | tail -n 1)"; exit 1; }; tail -n 1 "$OUT/$name.log"; }

step "2 witnesses exact on their concepts' cases"
run witness witness --material "$MAT" --out "$OUT"

step "3 chains ($A; 10 s per step + 5 s relearn, gate of 20) and the no-lesson control at the largest chain work"
run lessons run --material "$MAT" --out "$OUT" --workers "$W" --arms "$A"
tail -n 1 "$OUT/lessons.log" > "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
