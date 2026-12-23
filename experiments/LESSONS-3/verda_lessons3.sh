#!/usr/bin/env bash
# LESSONS-3 (experiments/LESSONS-3/PLAN.md; frozen with it). The main session launches on Verda; SMOKE=1 first (the
# builder's toys in experiments/LESSONS-3/toys, all arms, 2 s steps; fails unless A finds a step and B makes a round).
#   MATERIAL=the 80 fresh concepts (staged by the main session); MATERIAL40=LESSONS-2's staged 40 (development check)
#   WORKERS=N optional (more than the physical cores leaves results unchanged under work budgets)
# Commit only: results/lessons-3/{summary.json,rows.jsonl,witness.json,dev40/summary.json,dev40/rows.jsonl,env.txt,
#   data_sha256.txt,unit.log,run.log} (ids, flags, counts)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lessons-3; [ "${SMOKE:-0}" = 1 ] && OUT=results/lessons-3-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
L="python3 experiments/LESSONS-3/lessons3.py"
ARMS_ALL="HIDDEN,VISIBLE,SEEDED,SEEDED+H,SEEDED+H+A,SEEDED+H+A+B"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
if [ "${SMOKE:-0}" = 1 ]; then MAT="${MATERIAL:-experiments/LESSONS-3/toys}"; else : "${MATERIAL:?set MATERIAL to the 80 concepts}"; : "${MATERIAL40:?set MATERIAL40 to the 40 of LESSONS-2}"; MAT="$MATERIAL"; fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; nproc; python3 --version; echo "material: $MAT"; echo "material40: ${MATERIAL40:-}"; echo "smoke: ${SMOKE:-0}"; } > "$OUT/env.txt"
{ (cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum); } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_lessons3 tests.test_lessons_h tests.test_lessons2 tests.test_seeds tests.test_visible1 tests.test_smaller_lessons_kill tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"
run() { local name=$1; shift; $L "$@" > "$OUT/$name.log" 2>&1 || { echo "FAILED: $name: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/$name.log" | tail -n 1 | cut -d: -f1) $(grep -E '^(witness check failed|harness fault|smoke check failed)' "$OUT/$name.log" | tail -n 1)"; exit 1; }; grep -E '^smoke:' "$OUT/$name.log" || true; tail -n 1 "$OUT/$name.log"; }

step "2 witnesses exact on their concepts' cases"
run witness witness --material "$MAT" --out "$OUT"

if [ "${SMOKE:-0}" = 1 ]; then
  step "3 smoke: all arms on the toys"
  run lessons run --material "$MAT" --out "$OUT" --workers "$W" --arms "$ARMS_ALL" --smoke-check
else
  step "3 development check: SEEDED+H, SEEDED+H+A and SEEDED+H+A+B on LESSONS-2's 40 (spent), paired against LESSONS-2's rows"
  mkdir -p "$OUT/dev40"
  run dev40 run --material "$MATERIAL40" --out "$OUT/dev40" --workers "$W" --arms "SEEDED+H,SEEDED+H+A,SEEDED+H+A+B" --no-control \
      --merge experiments/LESSONS-2/results/run1/rows.jsonl
  step "4 LESSONS-3: all arms and the control on the 80; VISIBLE vs HIDDEN also pooled with LESSONS-2's 40"
  run lessons run --material "$MAT" --out "$OUT" --workers "$W" --arms "$ARMS_ALL" --pool-with experiments/LESSONS-2/results/run1/rows.jsonl
fi
tail -n 1 "$OUT/lessons.log" > "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
