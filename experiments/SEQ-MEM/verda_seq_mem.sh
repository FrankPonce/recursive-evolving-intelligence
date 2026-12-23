#!/usr/bin/env bash
# SEQ-MEM (2026-12-21): memory under seq-8192 (REI's default since 39ecef6) and the compact-storage decision, plus the
# short-input timing after the exact speed fixes (inlined v8 element charge; O(n) d_scan). Development material only.
# Main session launches on a Verda CPU machine; SMOKE=1 first. Archive root = claude/seq-mem, plus staged data as
# experiments/SEQ-DEFAULT/verda_seq_screen.sh (data/dev or data/dev9io, data/ext3/dev_native_all.jsonl).
# Optional BASE=/path/to/unpacked-origin-main (with the same staged data paths reachable from here) adds step 4b.
# Steps (results/seq-mem/):
#   1 native build; unit gate (both commands of the SEQ-DEFAULT screen) must pass
#   2 short-input timing: bench.probe 20k / exec_probe 40k, 5 reps per profile, interleaved, core 2
#   3 stress: mem_seq.py, inputs of 8..8,192 elements, native and Python forward search, 10 s each, core 2
#   4 dev runs: bench_mode work 10 s, profile arm, dev592 and dev83, legacy-256 vs seq-8192 (worker peak RSS)
#   5 mem_summary.py: the frozen decision rule (COMPACT NEEDED / DEFER)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/seq-mem; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
REPS=5; [ "${SMOKE:-0}" = 1 ] && REPS=1
LENS=8,64,256,1024,4096,8192; [ "${SMOKE:-0}" = 1 ] && LENS=8,8192
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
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

step "2 short-input timing (${REPS} reps per profile, core 2)"
rm -f "$OUT/timing.jsonl"
for r in $(seq 1 "$REPS"); do for P in legacy-256 seq-8192; do
  REI_LIMITS=$P taskset -c 2 python3 -I experiments/SEQ-DEFAULT/timing.py 1 | tail -n 1 >> "$OUT/timing.jsonl"
done; done
cat "$OUT/timing.jsonl"

step "3 stress (lengths $LENS, ${SECS} s each, core 2)"
rm -f "$OUT/stress.jsonl"
taskset -c 2 python3 -I experiments/SEQ-MEM/mem_seq.py "$OUT/stress.jsonl" --lengths "$LENS" --secs "$SECS" --engines native,python

step "4 dev runs (work ${SECS} s, peak RSS)"
for P in legacy-256 seq-8192; do
  REI_LIMITS=$P $BM "$OUT/dev_dev592_$P" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/dev_dev592_$P.log" 2>&1; tail -n 1 "$OUT/dev_dev592_$P.log"
  REI_LIMITS=$P $BM "$OUT/dev_dev83_$P" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/dev_dev83_$P.log" 2>&1; tail -n 1 "$OUT/dev_dev83_$P.log"
done

step "4b dev identity vs main (legacy-256 and seq-8192, same worker count; BASE=<unpacked origin/main tree>)"
if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then
  (cd "$BASE" && bash native/harness/build_linux.sh > /dev/null 2>&1)
  for P in legacy-256 seq-8192; do
    (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_dev592_$P" --io-dir "$ROOT/$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_dev592_$P.log" 2>&1)
    (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_dev83_$P" --tasks "$ROOT/$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_dev83_$P.log" 2>&1)
    for st in dev592 dev83; do
      echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/main_${st}_$P" "$OUT/dev_${st}_$P" | tail -n 1
    done
  done 2>&1 | tee "$OUT/identity.txt"
else
  echo "BASE not set: identity step skipped"
fi

step "5 summary"
python3 -I experiments/SEQ-MEM/mem_summary.py "$OUT" | tail -n 60
echo "SEQ-MEM DONE in $(( ($(date +%s) - T0) / 60 )) min"
