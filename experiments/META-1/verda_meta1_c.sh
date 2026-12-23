#!/usr/bin/env bash
# META-1 Stage C (experiments/META-1/PREREG.md; frozen before any META-1 data): the learned MH2 policy (extra META1,
# rei/meta1_mh2_policy.json) at its matched budget B_L vs the fixed policy (the default) at 10 s on dev; equal total work
# (work 10 s vs work B_L on dev592 / dev83 / SM55) and equal latency (wall dev83, 3 interleaved runs each). Development
# material only. Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/meta-1c, plus staged
# data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh). Runs one after another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/meta1-c; [ "${SMOKE:-0}" = 1 ] && OUT=results/meta1-c-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; FIXED=NEW+ALL+M2r+W2; LEARNED=NEW+ALL+M2r+W2+META1
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
BL=$(python3 -I -c "import json; print(json.load(open('rei/meta1_mh2_policy.json'))['budget'])")
LSECS=$(python3 -I -c "print(round($SECS * $BL / 10, 6))")
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"
echo "matched budget B_L = $BL s; fixed ${SECS} s, learned ${LSECS} s"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_v7 tests.test_work > "$OUT/unit_core.log" 2>&1 || { tail -n 30 "$OUT/unit_core.log"; exit 1; }
tail -n 1 "$OUT/unit_core.log"
REI_BACKEND=python python3 -m unittest tests.test_meta1 tests.test_mh2 tests.test_multihyp tests.test_neuro_c2 tests.test_profiles tests.test_sm_router tests.test_portfolio tests.test_scheduler \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 equal work: fixed at work ${SECS} s, learned at work ${LSECS} s, on dev592, dev83, SM55"
for who in fixed learned; do
  if [ "$who" = fixed ]; then ARM=$FIXED; B=$SECS; else ARM=$LEARNED; B=$LSECS; fi
  $BM "$OUT/work_${who}_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$B" --backend native3 --workers "$W" $LIM > "$OUT/work_${who}_dev592.log" 2>&1; tail -n 1 "$OUT/work_${who}_dev592.log"
  $BM "$OUT/work_${who}_dev83" --tasks "$DEV83" --arms $ARM --budget "work:$B" --backend native3 --workers "$W" $LIM > "$OUT/work_${who}_dev83.log" 2>&1; tail -n 1 "$OUT/work_${who}_dev83.log"
  $BM "$OUT/work_${who}_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARM --budget "work:$B" --backend native3 --workers "$W" $LIM > "$OUT/work_${who}_sm55.log" 2>&1; tail -n 1 "$OUT/work_${who}_sm55.log"
done

step "3 equal latency: wall dev83, fixed ${SECS} s vs learned ${LSECS} s, interleaved F L L F F L"
for spec in fixed:1 learned:1 learned:2 fixed:2 fixed:3 learned:3; do
  who=${spec%%:*}; k=${spec##*:}
  if [ "$who" = fixed ]; then ARM=$FIXED; B=$SECS; else ARM=$LEARNED; B=$LSECS; fi
  $BM "$OUT/wall_${who}_r$k" --tasks "$DEV83" --arms $ARM --budget "wall:$B" --backend native3 --workers "$W" $LIM > "$OUT/wall_${who}_r$k.log" 2>&1; tail -n 1 "$OUT/wall_${who}_r$k.log"
done

step "4 summary (frozen rule: six conditions)"
python3 -I experiments/META-1/summary_c.py "$OUT" | tee "$OUT/summary.json" | tail -n 60
echo "META-1 STAGE C DONE in $(( ($(date +%s) - T0) / 60 )) min"
