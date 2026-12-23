#!/usr/bin/env bash
# COMPONENT-2 (experiments/COMPONENT-2/PLAN.md). CUSTODIAN RUN. The main session launches; SMOKE=1 first (COMPOUND-1's toys).
#   MATERIAL=COMPOUND-1's folder with 25 domains (hashes checked). WORKERS=8 on 8 vCPU (work budgets: results do not depend on it).
# Commit only: verdict.json rows.jsonl env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; X=experiments/COMPONENT-2
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/component-2-smoke; rm -rf "$OUT"; MAT=toys; OPT="--secs 2 --relearn 1"
else OUT=results/component-2; : "${MATERIAL:?set MATERIAL to the custodian folder}"; MAT=$MATERIAL; OPT=""; [ ! -e "$OUT" ] || { echo "refused: $OUT exists (one reporting run)"; exit 1; }; fi
SM=${SMOKE:-0}; unset SMOKE
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
quiet() { local log=$1; shift; "$@" > "$log" 2>&1 || { tail -n 30 "$log"; echo "FAILED: $log"; exit 1; }; }
for v in $(env | grep -o '^REI_[A-Z0-9_]*' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
step "1 data, build, unit gate"
[ "$MAT" = toys ] || (cd "$MAT" && sha256sum -c "$ROOT/experiments/COMPOUND-1/material.sha256") || { echo "refused: not the frozen material"; exit 1; }
[ "$MAT" = toys ] || (cd "$MAT" && sha256sum concepts.json concepts.py witnesses.json tasks.json) > "$OUT/data_sha256.txt"
quiet "$OUT/native_build.log" bash native/harness/build_linux.sh
quiet "$OUT/unit.log" python3 -m unittest tests.test_component2 tests.test_piece_first tests.test_component1 tests.test_lessons3 tests.test_lessons_h tests.test_store_types tests.test_provenance; tail -n 1 "$OUT/unit.log"
W=${WORKERS:-$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")}
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "workers $W"; } | tee "$OUT/env.txt"
step "2 lessons in both arms, then the control, then the verdict"
quiet "$OUT/run-all.log" python3 -I $X/comp2.py run --material "$MAT" --out "$OUT" --workers "$W" $OPT
if [ "$SM" = 1 ]; then python3 -I -c "import json, sys; v = json.load(open(sys.argv[1])); p = v.get('arms', {}).get('B', {}).get('SEEDED+H+PIECES', {}); print(v['verdict'], v['errors'], v['step_errors'], v['backend'], 'piece-first steps', p.get('pre_pieces')); sys.exit(v['verdict'] == 'INVALID' or v['step_errors'] > 0 or list(v['backend']) != ['native3'] or not p.get('pre_pieces'))" "$OUT/verdict.json"; else cat "$OUT/verdict.json"; fi
echo "COMPONENT-2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
