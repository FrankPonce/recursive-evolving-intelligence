#!/usr/bin/env bash
# P1 CANDIDATES screen (run 1: PREREG.md; run 2 (default, RUN=2): PREREG2.md; rules frozen before results). Development material only.
# Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/candidates-p1, plus staged data (as
# experiments/SEQ-DEFAULT/verda_seq_screen.sh): data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl,
# experiments/SM-0/dev/SM0-*-io.json (in the repository). Sets run one after another (no background jobs, no `wait`).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
RUN=${RUN:-2}; OUT=results/candidates-p1-run$RUN; [ "${SMOKE:-0}" = 1 ] && OUT=results/candidates-p1-run$RUN-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARMS=NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+MH2,NEW+ALL+M2r+W2+MH2V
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
REI_BACKEND=python python3 -m unittest tests.test_mh2 tests.test_multihyp tests.test_profiles tests.test_const_compose \
  > "$OUT/unit_mh2.log" 2>&1 || { tail -n 30 "$OUT/unit_mh2.log"; exit 1; }
tail -n 1 "$OUT/unit_mh2.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 single shot, work ${SECS} s: B, MH2, MH2V on dev592, dev83, SM55"
$BM "$OUT/work_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev592.log" 2>&1; tail -n 3 "$OUT/work_dev592.log"
$BM "$OUT/work_dev83" --tasks "$DEV83" --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev83.log" 2>&1; tail -n 3 "$OUT/work_dev83.log"
$BM "$OUT/work_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARMS --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_sm55.log" 2>&1; tail -n 3 "$OUT/work_sm55.log"

step "3 summary (frozen rule, oracle ceiling, diversity)"
PRIMARY=""; [ "$RUN" = 2 ] && PRIMARY=MH2V          # PREREG2.md: MH2V is the only adoptable arm in run 2
python3 -I experiments/CANDIDATES-P1/summary.py "$OUT" $PRIMARY | tee "$OUT/summary.json" | tail -n 60
echo "CANDIDATES-P1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
