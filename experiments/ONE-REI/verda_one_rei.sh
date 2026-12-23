#!/usr/bin/env bash
# ONE REI (experiments/ONE-REI/PLAN.md; rule frozen with this script): today's single-shot solver inside AB-2's learning
# loop, dev592 families level by level, learning OFF vs ON (rei/onerei.py), work 10 s; plus bench_mode's default single-shot
# rows on the same tasks for the identity gate. Development material only. Main session launches on a Verda CPU machine;
# SMOKE=1 first. Archive root = claude/one-rei, plus staged data/dev/S0A..S3B-io.json (or data/dev9io). Runs one after
# another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/one-rei; [ "${SMOKE:-0}" = 1 ] && OUT=results/one-rei-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 2"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_v7 tests.test_work > "$OUT/unit_core.log" 2>&1 || { tail -n 30 "$OUT/unit_core.log"; exit 1; }
tail -n 1 "$OUT/unit_core.log"
REI_BACKEND=python python3 -m unittest tests.test_onerei tests.test_profiles tests.test_meta1 tests.test_exam_independence \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 ONE REI: 4 families x (OFF, ON), work ${SECS} s"
python3 -I experiments/ONE-REI/run.py "$OUT/runs" --io-dir "$IO" --arms OFF,ON --budget "$SECS" --backend native3 --workers 8 $LIM \
  > "$OUT/runs.log" 2>&1 || { tail -n 40 "$OUT/runs.log"; exit 1; }
tail -n 8 "$OUT/runs.log"

step "3 identity reference: bench_mode's default single-shot arm on exactly the same tasks, work ${SECS} s"
python3 -I experiments/EXT-3/bench_mode.py "$OUT/reference" --tasks "$OUT/runs/tasks.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" \
  --backend native3 --workers "$W" > "$OUT/reference.log" 2>&1; tail -n 1 "$OUT/reference.log" | cut -c1-300

step "4 summary (frozen rule)"
python3 -I experiments/ONE-REI/summary.py "$OUT/runs" "$OUT/reference" | tee "$OUT/summary.json" | tail -n 60
echo "ONE REI DONE in $(( ($(date +%s) - T0) / 60 )) min"
