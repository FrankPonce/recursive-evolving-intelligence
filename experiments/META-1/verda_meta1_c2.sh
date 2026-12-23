#!/usr/bin/env bash
# META-1 v2 (experiments/META-1/PREREG2.md; frozen before the v2 model or any v2 run): META1V2 (MH2 kept wherever
# P(replace) >= 0.05, rei/meta1_mh2_policy_v2.json) with the suite-level work pool (bonus <= 1 s from work banked against
# the fixed policy's per-task cost ledger) vs the fixed policy (the default) at 10 s; equal work on dev592 / dev83 / SM55,
# equal latency on wall dev83 (order F1 L1 L2 F2 F3 L3, the learned runs funded by F1's ledger). Development
# material only. Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/meta-1c (v2), plus staged
# data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh). Runs one after another: no background jobs, no `wait`.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/meta1-c2; [ "${SMOKE:-0}" = 1 ] && OUT=results/meta1-c2-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; FIXED=NEW+ALL+M2r+W2; LEARNED=NEW+ALL+M2r+W2+META1V2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
CAP=$(python3 -I -c "import json; print(json.load(open('rei/meta1_mh2_policy_v2.json'))['pool_cap'])")
[ "${SMOKE:-0}" = 1 ] && CAP=0.1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"
echo "fixed ${SECS} s; learned base ${SECS} s + pool (cap ${CAP} s)"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_v7 tests.test_work > "$OUT/unit_core.log" 2>&1 || { tail -n 30 "$OUT/unit_core.log"; exit 1; }
tail -n 1 "$OUT/unit_core.log"
REI_BACKEND=python python3 -m unittest tests.test_meta1 tests.test_mh2 tests.test_multihyp tests.test_neuro_c2 tests.test_profiles tests.test_sm_router tests.test_portfolio tests.test_scheduler \
  > "$OUT/unit_defaults.log" 2>&1 || { tail -n 30 "$OUT/unit_defaults.log"; exit 1; }
tail -n 1 "$OUT/unit_defaults.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 equal work: fixed at work ${SECS} s, then learned at base work ${SECS} s with the pool (ledger = the fixed run of the same set)"
for st in dev592 dev83 sm55; do
  case $st in
    dev592) SRC=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json');;
    dev83)  SRC=(--tasks "$DEV83");;
    sm55)   SRC=(--io-dir "$SM" --io-glob 'SM0-*-io.json');;
  esac
  $BM "$OUT/work_fixed_$st" "${SRC[@]}" --arms $FIXED --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/work_fixed_$st.log" 2>&1; tail -n 1 "$OUT/work_fixed_$st.log"
  $BM "$OUT/work_learned_$st" "${SRC[@]}" --arms $LEARNED --budget "work:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM \
    --pool-ledger "$OUT/work_fixed_$st" --pool-cap "$CAP" > "$OUT/work_learned_$st.log" 2>&1; tail -n 1 "$OUT/work_learned_$st.log"
done

step "3 equal latency: wall dev83 ${SECS} s, order F1 L1 L2 F2 F3 L3 (learned funded by F1's per-task wall ledger)"
for spec in fixed:1 learned:1 learned:2 fixed:2 fixed:3 learned:3; do
  who=${spec%%:*}; k=${spec##*:}
  if [ "$who" = fixed ]; then
    $BM "$OUT/wall_fixed_r$k" --tasks "$DEV83" --arms $FIXED --budget "wall:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM > "$OUT/wall_fixed_r$k.log" 2>&1
    tail -n 1 "$OUT/wall_fixed_r$k.log"
  else
    $BM "$OUT/wall_learned_r$k" --tasks "$DEV83" --arms $LEARNED --budget "wall:$SECS" --backend native3 --workers "$W" --arm-order rotate $LIM \
      --pool-ledger "$OUT/wall_fixed_r1" --pool-cap "$CAP" > "$OUT/wall_learned_r$k.log" 2>&1
    tail -n 1 "$OUT/wall_learned_r$k.log"
  fi
done

step "4 summary (frozen rule: six conditions)"
python3 -I experiments/META-1/summary_c2.py "$OUT" | tee "$OUT/summary.json" | tail -n 60
echo "META-1 V2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
