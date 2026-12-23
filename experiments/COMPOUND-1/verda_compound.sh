#!/usr/bin/env bash
# COMPOUND-1 (experiments/COMPOUND-1/PLAN.md). CUSTODIAN RUN. The main session launches; SMOKE=1 first (the builder's toys). WORKERS=8 on 8 vCPU (work budgets).
#   MATERIAL=the custodian directory (concepts.json, concepts.py, witnesses.json, tasks.json), outside git
# The lesson procedure (seeded-h, LESSONS-3's SEEDED+H) and the picker (picker.py, 6 places) are fixed here.
# Commit only: verdict.json rows.jsonl setup.json count.log env.txt data_sha256.txt unit.log run.log   (store/: her programs, never)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; X=experiments/COMPOUND-1
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/compound-1-smoke; rm -rf "$OUT"; MAT=toys; OPT="--secs 1 --relearn 0.5"
else OUT=results/compound-1; : "${MATERIAL:?set MATERIAL to the custodian directory}"; MAT=$MATERIAL; OPT=""; [ ! -e "$OUT" ] || { echo "refused: $OUT exists (one reporting run)"; exit 1; }; fi
PROCEDURE=seeded-h
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
quiet() { local log=$1; shift; "$@" > "$log" 2>&1 || { tail -n 30 "$log"; echo "FAILED: $log"; exit 1; }; }
for v in $(env | grep -o '^REI_[A-Z0-9_]*' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
step "1 data, build, unit gate, count"
[ "$MAT" = toys ] || (cd "$MAT" && sha256sum -c "$ROOT/$X/material.sha256") || { echo "refused: not the frozen material"; exit 1; }
[ "$MAT" = toys ] || (cd "$MAT" && sha256sum concepts.json concepts.py witnesses.json tasks.json) > "$OUT/data_sha256.txt"
quiet "$OUT/native_build.log" bash native/harness/build_linux.sh
quiet "$OUT/unit.log" python3 -m unittest tests.test_compound tests.test_taught_restore tests.test_lessons_h tests.test_taught_capture tests.test_lessons3 tests.test_lessons2 tests.test_seeds tests.test_visible1 tests.test_provenance; tail -n 1 "$OUT/unit.log"
if [ "$MAT" = toys ]; then quiet "$OUT/count.log" python3 -I $X/compound.py count --material toys; else quiet "$OUT/count.log" python3 -I $X/compound.py check --material "$MAT"; tail -n 1 "$OUT/count.log"; fi
W=${WORKERS:-$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")}
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "workers $W procedure $PROCEDURE"
  echo "switches set by the runner in every arm: REI_TAUGHT_HELPERS=1 REI_TAUGHT_CAPTURE=1 REI_LIB_RESTORE=1 (in force: setup.json, rows.jsonl)"; } | tee "$OUT/env.txt"
step "2 batch A, batch B, tasks, verdict"
quiet "$OUT/run-all.log" python3 -I $X/compound.py run --material "$MAT" --out "$OUT" --workers "$W" --procedure "$PROCEDURE" $OPT
if [ "${SMOKE:-0}" = 1 ]; then python3 -I -c "import json, sys; v = json.load(open(sys.argv[1])); n = v.get('learning', {}).get('SAME vs NONE', {}).get('net', 0); print('errors', v['errors'], v['step_errors'], 'SAME above NONE by', n, v['switches'], v['backend']); sys.exit(v['verdict'] == 'INVALID' or list(v['backend']) != ['native3'] or v['step_errors'] > 0 or n < 1)" "$OUT/verdict.json"; else cat "$OUT/verdict.json"; fi
echo "COMPOUND-1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
