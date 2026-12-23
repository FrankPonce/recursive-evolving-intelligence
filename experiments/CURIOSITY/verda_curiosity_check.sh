#!/usr/bin/env bash
# CURIOSITY first check (experiments/CURIOSITY/PLAN.md section 2; stop rule frozen with this script): does the graded
# progress signal move over repeated tries of the same practice topics? Two shards (TEACH generator seeds 2 and 3), 4 rounds,
# work 10 s per solve, ONE REI's learner. Dev material is read ONLY as visible cases for TEACH's exclusion filter. Main session
# launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/curiosity, plus staged data/dev/S0A..S3B-io.json (or
# data/dev9io). Runs one after another: no background jobs, no `wait`. Expected under 30 minutes.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/curiosity-check; [ "${SMOKE:-0}" = 1 ] && OUT=results/curiosity-check-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
ARGS="--per-family 3 --rounds 4 --budget 10"
[ "${SMOKE:-0}" = 1 ] && ARGS="--per-family 1 --rounds 2 --budget 1 --limit-topics 3"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data (dev VISIBLE cases for the exclusion filter only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_v7 tests.test_work > "$OUT/unit_core.log" 2>&1 || { tail -n 30 "$OUT/unit_core.log"; exit 1; }
tail -n 1 "$OUT/unit_core.log"
REI_BACKEND=python python3 -m unittest tests.test_curiosity tests.test_onerei tests.test_exam_independence \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"

step "2 the check: 2 shards x rounds"
python3 -I experiments/CURIOSITY/check.py "$OUT/check" --dev "$IO/S*-io.json" --shards 2,3 $ARGS --backend native3 \
  > "$OUT/check.log" 2>&1 || { tail -n 40 "$OUT/check.log"; exit 1; }
tail -n 4 "$OUT/check.log" | cut -c1-400

step "3 summary (frozen stop rule)"
python3 -I experiments/CURIOSITY/check_summary.py "$OUT/check" | tee "$OUT/summary.json" | tail -n 40
echo "CURIOSITY CHECK DONE in $(( ($(date +%s) - T0) / 60 )) min"
