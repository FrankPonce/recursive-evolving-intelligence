#!/usr/bin/env bash
# SEEDED-1 (experiments/SMALLER-LESSONS/SEEDED-1.md; development check; rei.seeds and rei.taught.visible are OFF by default).
# The main session launches on Verda (4 to 8 CPUs); SMOKE=1 first (builder's toys: seeding must keep a seed and build the two-call toy root;
# budgets 1 s / 5 s). MATERIAL=the custodian directory (same as sl1, sd1, sd3).
# Commit only: seed1-summary.json seed1.jsonl (ids, flags, counts) env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/seeded-1; [ "${SMOKE:-0}" = 1 ] && OUT=results/seeded-1-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
V="python3 experiments/SMALLER-LESSONS/seed1.py"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
if [ "${SMOKE:-0}" = 1 ]; then MAT="${MATERIAL:-toys}"; else : "${MATERIAL:?set MATERIAL to the custodian directory}"; MAT="$MATERIAL"; fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MAT"; echo "smoke: ${SMOKE:-0}"; } > "$OUT/env.txt"
{ [ "$MAT" = toys ] || (cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum); } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_seeds tests.test_visible1 tests.test_smaller_lessons_kill tests.test_smaller_lessons_diag tests.test_smaller_lessons_diag2 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
# WORKERS: more processes than physical cores leave results unchanged (work budgets charge work, not wall time; each cell
# is its own process), only wall time changes; default one per physical core
W="${WORKERS:-$W}"
echo "workers: $W"

step "2 replay of run 1, then F10 F60 (seeding off) and S10 S60 (on) for the 59 steps"
$V run --material "$MAT" --out "$OUT" --workers "$W" > "$OUT/seed1.log" 2>&1 || { echo "FAILED: seed1: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/seed1.log" | tail -n 1 | cut -d: -f1) $(grep -E '^(harness fault|smoke check failed)' "$OUT/seed1.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/seed1.log" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
