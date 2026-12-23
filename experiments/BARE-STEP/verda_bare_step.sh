#!/usr/bin/env bash
# BARE-STEP (experiments/BARE-STEP/PLAN.md; frozen by the commit that adds this file). The main session launches; SMOKE=1 first.
# Archive root = claude/bare-vs-step, plus ONE staged file, NEVER in git: data/bare-step/tasks.jsonl (made by the custodian, mbx).
# Commit only: summary.json data_sha256.txt env.txt run.log   (rows hold programs, tasks hold cases: never)
# About 10 min on 8 physical cores plus the build; smoke about 1 min plus the build. No unit suite, no background jobs.
# Usage: SMOKE=1 bash experiments/BARE-STEP/verda_bare_step.sh ; then bash experiments/BARE-STEP/verda_bare_step.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/bare-step; SECS=10; LIM=""; FLAG=""
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/bare-step-smoke; SECS=1; LIM="--limit 24"; FLAG="--smoke"; rm -rf "$OUT"
else [ ! -e "$OUT" ] || { echo "refused: $OUT exists (one reporting run)"; exit 1; }; fi
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(env | grep -o '^REI_[A-Z0-9_]*' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
TASKS=data/bare-step/tasks.jsonl

step "0 data (hash and counts only)"
test -f "$TASKS"; sha256sum "$TASKS" | tee "$OUT/data_sha256.txt"; echo "tasks: $(wc -l < "$TASKS")"

step "1 native build"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; echo "BUILD FAILED"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "workers $W"; } | tee "$OUT/env.txt"

step "2 solve, work $SECS s, today's default single shot"
# shellcheck disable=SC2086
python3 -I experiments/EXT-3/bench_mode.py "$OUT/run" --tasks "$TASKS" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 \
  --workers "$W" --no-compile $LIM > "$OUT/solve.log" 2>&1 || { tail -n 40 "$OUT/solve.log" | cut -c1-300; echo "SOLVE FAILED"; exit 1; }

step "3 score (totals only)"
# shellcheck disable=SC2086
python3 -I experiments/BARE-STEP/score.py "$OUT/run" "$TASKS" "$OUT/summary.json" $FLAG
echo "BARE-STEP DONE in $(( ($(date +%s) - T0) / 60 )) min"
