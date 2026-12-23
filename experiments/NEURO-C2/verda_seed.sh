#!/usr/bin/env bash
# NC2 per-task seed confirmation (experiments/NEURO-C2/SEED.md; rule frozen before results). Development material only.
# The default (NC2 seeded per task) vs NEW+ALL+M2r+W2-oldNC2seed (the old order-dependent seed); work 10 s; plus the new arm
# again with half the workers (order independence, reported).
# Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/nc2-seed, plus staged data (as
# experiments/SEQ-DEFAULT/verda_seq_screen.sh): data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl,
# experiments/SM-0/dev/SM0-*-io.json (in the repository). Runs one after another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/nc2-seed; [ "${SMOKE:-0}" = 1 ] && OUT=results/nc2-seed-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2-oldNC2seed
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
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

step "2 single shot, work ${SECS} s: per-task seed vs old seed on dev592, dev83, SM55 (arm order rotated)"
$BM "$OUT/work_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_dev592.log" 2>&1; tail -n 3 "$OUT/work_dev592.log"
$BM "$OUT/work_dev83" --tasks "$DEV83" --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_dev83.log" 2>&1; tail -n 3 "$OUT/work_dev83.log"
$BM "$OUT/work_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_sm55.log" 2>&1; tail -n 3 "$OUT/work_sm55.log"

step "3 order independence: the new arm alone, half the workers (another task-to-worker assignment and order)"
W2=$(( W > 1 ? W / 2 : 1 ))
$BM "$OUT/layout2_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W2" $LIM > "$OUT/layout2_dev592.log" 2>&1; tail -n 1 "$OUT/layout2_dev592.log"
$BM "$OUT/layout2_dev83" --tasks "$DEV83" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W2" $LIM > "$OUT/layout2_dev83.log" 2>&1; tail -n 1 "$OUT/layout2_dev83.log"
$BM "$OUT/layout2_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W2" $LIM > "$OUT/layout2_sm55.log" 2>&1; tail -n 1 "$OUT/layout2_sm55.log"

step "4 summary (frozen rule)"
python3 -I experiments/NEURO-C2/seed_summary.py "$OUT" | tee "$OUT/summary.json" | tail -n 40
echo "NC2 SEED CONFIRM DONE in $(( ($(date +%s) - T0) / 60 )) min"
