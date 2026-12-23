#!/usr/bin/env bash
# PARALLEL-ADAPTIVE (2026-12-21): REI_PARALLEL_BATCH=auto batches a native search only when its inputs average at least
# rei.native_factorial.PARALLEL_MIN_ELEMENTS (16) elements; default threads max(1, C // N) (C cores this process may use,
# N workers sharing them), never batching below 2 threads. Development material only. Main session launches on a Verda
# CPU machine; SMOKE=1 first (every heavy step scaled down). Archive root = claude/parallel-adaptive; staged data as
# experiments/SEQ-DEFAULT/verda_seq_screen.sh.
# Steps (results/parallel-adaptive/):
#   1 native build; 2 unit gate (incl. tests/test_parallel_batch.py) must pass
#   3 Search equivalence: adaptive and forced batching = unbatched native (and = Python on the legacy run), including
#     runs that switch batching on and off between slices; both profiles; short and long inputs
#   4 throughput, run alone: candidates/s off vs adaptive (interleaved) and forced batching, short and long inputs
#   5 per-task identity, work 10 s, dev592 and dev83, both profiles, W workers (one physical core each): adaptive with
#     2 threads forced (so long-input searches really batch) vs off
#   6 wall 10 s on dev83, W/4 workers x 4 physical cores, adaptive (default thread rule: 4) vs off, both profiles;
#     a profile failing (d) by exactly one task is rerun once (adaptive_verdict.py --rerun-candidate)
#   VERDICT: experiments/PARALLEL-C/adaptive_verdict.py (frozen rule (a)-(d))
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/parallel-adaptive; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2; H=native/harness
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
if [ "${SMOKE:-0}" = 1 ]; then ET=3; EC=500; SP=4000; else ET=30; EC=3000; SP=40000; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_PARALLEL_MIN_ELEMENTS REI_CPU_SHARE || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; python3 --version; } > "$OUT/env.txt"

step "1 native build"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2)
if [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
tail -n 2 "$OUT/native_build.log"

step "2 unit gate"
python3 -m unittest tests.test_parallel_batch tests.test_seq_default tests.test_seq_limits tests.test_import_order tests.test_v7 \
  tests.test_work tests.test_build_table tests.test_seqops_native tests.test_lang_str > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
WQ=$(( W / 4 )); [ "$WQ" -ge 1 ] || WQ=1
echo "workers (one per physical core): $W; wall arm: $WQ workers x 4 cores"

step "3 Search equivalence (adaptive / forced batching = unbatched)"
# Wait on these PIDs only: a bare `wait` also waits for the tee process substitution above (bash >= 5.1), which never exits.
PIDS=()
run() { out=$1; shift; (python3 -I "$@" > "$OUT/$out" 2>&1 || echo "FAILED: $out" >> "$OUT/failures.txt") & PIDS+=($!); }
rm -f "$OUT/failures.txt"
run eq-legacy.txt      $H/batch_equiv.py --limits legacy-256 --tasks $ET --cands $EC --batches auto,128 --threads 1,4,8 --python
run eq-seq.txt         $H/batch_equiv.py --limits seq-8192 --compact --tasks $ET --cands $EC --batches auto,128 --threads 1,4,8 --seed 1
wait "${PIDS[@]}"; PIDS=()
run eq-seq-long.txt    $H/batch_equiv.py --limits seq-8192 --compact --seqlen 30 --tasks $(( ET / 2 + 1 )) --cands $(( EC / 3 )) --batches auto,512 --threads 4,8 --seed 2
run eq-legacy-long.txt $H/batch_equiv.py --limits legacy-256 --compact --seqlen 8 --tasks $(( ET / 2 + 1 )) --cands $EC --batches auto --threads 4,8 --seed 3
wait "${PIDS[@]}"; PIDS=()
grep -h "TOTAL batched runs\|^batches " "$OUT"/eq-*.txt | tee "$OUT/equivalence.txt"
[ -f "$OUT/failures.txt" ] && cat "$OUT/failures.txt" || true

step "4 throughput (candidates/s, alone)"
python3 -I $H/batch_equiv.py --limits seq-8192 --compact --tasks 0 --batches 256 --speed $SP --speed-threads 2,4,8 > "$OUT/speed-short.txt" 2>&1 || echo "FAILED: speed-short" >> "$OUT/failures.txt"
python3 -I $H/batch_equiv.py --limits seq-8192 --compact --seqlen 40 --tasks 0 --batches 256 --speed $(( SP / 2 )) --speed-threads 2,4,8 > "$OUT/speed-long.txt" 2>&1 || echo "FAILED: speed-long" >> "$OUT/failures.txt"
for f in "$OUT"/speed-short.txt "$OUT"/speed-long.txt; do echo "$(basename "$f"):"; grep -h "^speed:\|^  \|^SPEED\|mismatching" "$f"; done | tee "$OUT/speed.txt"

step "5 per-task identity, work ${SECS} s: adaptive (2 threads forced) vs off, $W workers"
for P in legacy-256 seq-8192; do
  for st in dev592 dev83; do
    if [ $st = dev592 ]; then SRC=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'); else SRC=(--tasks "$DEV83"); fi
    REI_LIMITS=$P $BM "$OUT/off_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/off_${st}_$P.log" 2>&1; tail -n 1 "$OUT/off_${st}_$P.log"
    REI_LIMITS=$P REI_PARALLEL_BATCH=auto REI_PARALLEL_THREADS=2 $BM "$OUT/auto_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/auto_${st}_$P.log" 2>&1; tail -n 1 "$OUT/auto_${st}_$P.log"
    echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/off_${st}_$P" "$OUT/auto_${st}_$P" | tail -n 1
    python3 -I -c "import glob, json, sys; rs = [json.loads(l) for f in glob.glob(sys.argv[1] + '/rows-w*.jsonl') for l in open(f) if l.strip()]; ps = [r.get('par_searches') or [0, 0] for r in rs]; print('  batches:', sum(r.get('par_batches', 0) for r in rs), '; native searches', sum(p[0] for p in ps), 'batched', sum(p[1] for p in ps), '; tasks with a batched search', sum(bool(p[1]) for p in ps), '/', len(rs))" "$OUT/auto_${st}_$P"
  done
done 2>&1 | tee "$OUT/identity.txt"

step "6 wall ${SECS} s on dev83: $WQ workers x 4 cores, adaptive (default threads) vs off"
wall() {   # wall PREFIX PROFILE
  REI_LIMITS=$2 $BM "$OUT/${1}_off_$2" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/${1}_off_$2.log" 2>&1; tail -n 1 "$OUT/${1}_off_$2.log"
  REI_LIMITS=$2 REI_PARALLEL_BATCH=auto $BM "$OUT/${1}_auto_$2" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/${1}_auto_$2.log" 2>&1; tail -n 1 "$OUT/${1}_auto_$2.log"
}
for P in legacy-256 seq-8192; do wall wall $P; done
RR=$(python3 -I experiments/PARALLEL-C/adaptive_verdict.py "$OUT" "$ARM" --rerun-candidate)
if [ -n "$RR" ]; then step "6b rerun of $RR (failed (d) by exactly one task)"; wall wall_rerun "$RR"; fi

step "VERDICT"
python3 -I experiments/PARALLEL-C/adaptive_verdict.py "$OUT" "$ARM" | tee "$OUT/verdict.txt"
[ -f "$OUT/failures.txt" ] && { echo "failures:"; cat "$OUT/failures.txt"; } || true
echo "PARALLEL-ADAPTIVE DONE in $(( ($(date +%s) - T0) / 60 )) min"
