#!/usr/bin/env bash
# META-1 v2 default confirmation (experiments/META-1/PREREG3.md; frozen before any result): the new default (META1V2 with
# the per-Rei work bank) vs the current main default (arm -noMETA1); work 10 s on dev592 / dev83 / SM55 and wall dev83 x3,
# both arms in every invocation, arm order rotated. Development
# material only. Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/meta1-default, plus staged
# data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh). Runs one after another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/meta1-default; [ "${SMOKE:-0}" = 1 ] && OUT=results/meta1-default-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2-noMETA1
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
REI_BACKEND=python python3 -m unittest tests.test_meta1 tests.test_mh2 tests.test_multihyp tests.test_neuro_c2 tests.test_profiles tests.test_sm_router tests.test_portfolio tests.test_scheduler \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 work ${SECS} s: new default vs current default on dev592, dev83, SM55 (arm order rotated)"
$BM "$OUT/work_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_dev592.log" 2>&1; tail -n 1 "$OUT/work_dev592.log"
$BM "$OUT/work_dev83" --tasks "$DEV83" --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_dev83.log" 2>&1; tail -n 1 "$OUT/work_dev83.log"
$BM "$OUT/work_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_sm55.log" 2>&1; tail -n 1 "$OUT/work_sm55.log"

step "3 wall ${SECS} s on dev83, three independent runs, both arms rotated"
for k in 1 2 3; do
  $BM "$OUT/wall_dev83_r$k" --tasks "$DEV83" --arms $ARMS --budget "wall:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/wall_dev83_r$k.log" 2>&1; tail -n 1 "$OUT/wall_dev83_r$k.log"
done

step "4 summary (frozen rule: five conditions)"
python3 -I experiments/META-1/summary_default.py "$OUT" | tee "$OUT/summary.json" | tail -n 60
echo "META-1 DEFAULT CONFIRM DONE in $(( ($(date +%s) - T0) / 60 )) min"
