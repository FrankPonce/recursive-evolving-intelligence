#!/usr/bin/env bash
# META-1 Stage A (+ Stage B offline) (experiments/META-1/PREREG.md; rule frozen before any data). Generated tasks only for
# the decisions; dev material is read ONLY as VISIBLE cases for the exclusion filter (TEACH's rule). Main session launches on
# a Verda CPU machine; SMOKE=1 first. Archive root = claude/meta-1, plus staged data (as experiments/SEQ-DEFAULT/
# verda_seq_screen.sh): data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl, experiments/SM-0/dev.
# Runs one after another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/meta1-a; [ "${SMOKE:-0}" = 1 ] && OUT=results/meta1-a-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"
ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2-noMH2V,NEW+ALL+M2r+W2-preNC2,NEW+ALL+M2r+W2-noSPEC
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
BUDGETS="10 10.5 11 11.5 12 13"; GEN="--teach-per-family 4 --nc2 220 --sm 32"
if [ "${SMOKE:-0}" = 1 ]; then BUDGETS="10 12"; GEN="--teach-per-family 1 --nc2 12 --sm 2"; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data (dev VISIBLE cases for the exclusion filter only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_v7 tests.test_work > "$OUT/unit_core.log" 2>&1 || { tail -n 30 "$OUT/unit_core.log"; exit 1; }
tail -n 1 "$OUT/unit_core.log"
REI_BACKEND=python python3 -m unittest tests.test_neuro_c2 tests.test_mh2 tests.test_profiles tests.test_sm_router tests.test_portfolio tests.test_scheduler \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 generated tasks (TEACH seed 1, NC2-style programs, SM-0 random machines; dev-visible exclusion)"
python3 -I experiments/META-1/gen_tasks.py "$OUT/tasks.jsonl" --dev "$IO/S*-io.json" "$DEV83" "$SM/SM0-*-io.json" $GEN
cat "$OUT/tasks.jsonl.report.json"

step "3 paired outcomes: every arm at every work budget ($BUDGETS)"
for B in $BUDGETS; do
  $BM "$OUT/work_$B" --tasks "$OUT/tasks.jsonl" --arms $ARMS --budget "work:$B" --backend native3 --workers "$W" --arm-order rotate \
    > "$OUT/work_$B.log" 2>&1; tail -n 1 "$OUT/work_$B.log" | cut -c1-400
done

step "4 Stage A (headroom, decision) and Stage B (predictor, offline gate): frozen rule"
python3 -I experiments/META-1/analyze.py "$OUT" "$OUT/tasks.jsonl" "$OUT/analysis.json" | tail -n 60
echo "META-1 STAGE A/B DONE in $(( ($(date +%s) - T0) / 60 )) min"
