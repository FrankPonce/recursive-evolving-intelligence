#!/usr/bin/env bash
# SEQ-DEFAULT screen (2026-12-21, owner directive: integrate the expanded capability into the default solver).
# seq-8192 (accounting v8) vs legacy-256 (v7) as REI's default, integrated single-shot profile, development material only.
# Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/seq-default, plus staged data
# (as experiments/EXT-3/verda_p0_screen.sh): data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl,
# experiments/SM-0/dev/SM0-*-io.json (in the repository).
# Steps (results/seq-default/):
#   1 native build; unit gate (limits, default selection, P0 unit checks) must pass
#   2 short-input timing: bench.probe 20k / exec_probe 40k, 3 reps per profile, one pinned core, interleaved
#   3 single shot, work 10 s, fresh state: arm NEW+ALL+M2r+W2 (= Rei(mode='single-shot')) on dev592, dev83, SM55,
#     REI_LIMITS=legacy-256 (v7) and REI_LIMITS=seq-8192 (v8)
#   4 wall 10 s on dev83, same arm, both profiles
#   5 summary.py: the frozen KEEP / REVERT rule
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/seq-default; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
REPS=3; [ "${SMOKE:-0}" = 1 ] && REPS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_seq_default tests.test_seq_limits tests.test_import_order tests.test_v7 tests.test_work \
  tests.test_build_table > "$OUT/unit_limits.log" 2>&1 || { tail -n 30 "$OUT/unit_limits.log"; exit 1; }
tail -n 1 "$OUT/unit_limits.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 short-input timing (bench.probe / exec_probe, ${REPS} reps per profile, core 2)"
rm -f "$OUT/timing.jsonl"
for r in $(seq 1 "$REPS"); do for P in legacy-256 seq-8192; do
  REI_LIMITS=$P taskset -c 2 python3 -I experiments/SEQ-DEFAULT/timing.py 1 | tail -n 1 >> "$OUT/timing.jsonl"
done; done
cat "$OUT/timing.jsonl"

step "3 single shot, work ${SECS} s"
for P in legacy-256 seq-8192; do
  REI_LIMITS=$P $BM "$OUT/work_dev592_$P" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev592_$P.log" 2>&1; tail -n 2 "$OUT/work_dev592_$P.log"
  REI_LIMITS=$P $BM "$OUT/work_dev83_$P" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_dev83_$P.log" 2>&1; tail -n 2 "$OUT/work_dev83_$P.log"
  REI_LIMITS=$P $BM "$OUT/work_sm55_$P" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/work_sm55_$P.log" 2>&1; tail -n 2 "$OUT/work_sm55_$P.log"
done

step "4 wall ${SECS} s on dev83"
for P in legacy-256 seq-8192; do
  REI_LIMITS=$P $BM "$OUT/wall_dev83_$P" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/wall_dev83_$P.log" 2>&1; tail -n 2 "$OUT/wall_dev83_$P.log"
done

step "5 summary"
python3 -I experiments/SEQ-DEFAULT/summary.py "$OUT" | tail -n 40
echo "SEQ-DEFAULT SCREEN DONE in $(( ($(date +%s) - T0) / 60 )) min"
