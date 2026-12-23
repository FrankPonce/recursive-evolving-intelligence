#!/usr/bin/env bash
# OBSERVATORY-1 on a Verda CPU machine (main session launches; SMOKE=1 first). Archive root = claude/observatory, plus the
# staged development data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh): data/dev/S0A..S3B-io.json (or data/dev9io),
# data/ext3/dev_native_all.jsonl. Steps (results/observatory/):
#   1 native build; unit gate (test_observe + defaults tests)
#   2 identity + overhead: dev83, work 10 s, current default arm, REI_OBSERVE = OFF / SUMMARY / DETAILED / DEEP,
#     3 interleaved repetitions each (wall judged on the median of 3); rows must be identical across levels
#   3 DETAILED traces on dev592 + dev83 (work 10 s) for the verifier ablations and the MH2V.1 audit (counts only)
#   4 summary: identity, overhead medians, ablation tops, MH2V.1 counts
# Sequential, no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/observatory; [ "${SMOKE:-0}" = 1 ] && OUT=results/observatory-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
REPS=3; [ "${SMOKE:-0}" = 1 ] && REPS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_OBSERVE || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
REI_BACKEND=python python3 -m unittest tests.test_observe tests.test_mh2 tests.test_multihyp tests.test_profiles > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers: $W"

step "2 identity + overhead on dev83 (work $SECS s; $REPS interleaved reps per level)"
for r in $(seq 1 "$REPS"); do for L in OFF SUMMARY DETAILED DEEP; do
  REI_OBSERVE=$L $BM "$OUT/ovh_${L}_r$r" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ovh_${L}_r$r.log" 2>&1
  tail -n 1 "$OUT/ovh_${L}_r$r.log"
done; done

step "3 DETAILED traces on dev592 and dev83 (work $SECS s)"
REI_OBSERVE=DETAILED $BM "$OUT/trace_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/trace_dev592.log" 2>&1; tail -n 2 "$OUT/trace_dev592.log"
REI_OBSERVE=DETAILED $BM "$OUT/trace_dev83" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/trace_dev83.log" 2>&1; tail -n 2 "$OUT/trace_dev83.log"

step "4 summary"
python3 -I experiments/OBSERVATORY/summary.py "$OUT" "$REPS" | tail -n 60
echo "OBSERVATORY DONE in $(( ($(date +%s) - T0) / 60 )) min"
