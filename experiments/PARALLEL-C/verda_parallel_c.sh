#!/usr/bin/env bash
# PARALLEL-C (2026-12-21): batched evaluation in the native Search (rei_native search_batch.rs; switch
# rei.native_factorial.PARALLEL_BATCH, environment REI_PARALLEL_BATCH / REI_PARALLEL_THREADS; default off). A batch of
# candidates is generated ahead, their root evaluations run in parallel on a read-only view, and the unchanged serial
# step commits them in generation order. Development material only. Main session launches on a Verda CPU machine;
# SMOKE=1 first. Archive root = claude/parallel-batch; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh.
# Steps (results/parallel-c/):
#   1 native build; 2 unit gate (incl. tests/test_parallel_batch.py) must pass
#   3 Search equivalence: batched = unbatched native (and = the Python reference, legacy run) over factorial_equiv's
#     configurations and variants, batch 32/128/512 x threads 1/4/8, both profiles, short and long inputs
#   4 throughput: candidates/s without and with batching on 1/2/4/8 threads (short and long inputs), run alone
#   5 per-task identity, work 10 s, profile arm, dev592 and dev83, legacy-256 and seq-8192, W workers (one physical core
#     each): batching on (batch 256, 2 threads forced) vs off; units, programs, outcomes must be identical
#   6 wall 10 s on dev83, W/4 workers with 4 physical cores each, batching on (4 threads) vs off, both profiles
#   VERDICT (frozen rule for turning it on by default): rows identical under the work budget (step 5, all four pairs) AND
#   in step 6, per profile, hidden-valid on >= off and wrong fits on - off <= 2.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/parallel-c; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2; H=native/harness
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
if [ "${SMOKE:-0}" = 1 ]; then ET=3; EC=500; SP=5000; else ET=30; EC=3000; SP=40000; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_PARALLEL_BATCH REI_PARALLEL_THREADS || true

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

step "3 Search equivalence (batched = unbatched)"
# Wait on these PIDs only: a bare `wait` also waits for the tee process substitution above (bash >= 5.1), which never exits.
PIDS=()
run() { out=$1; shift; (python3 -I "$@" > "$OUT/$out" 2>&1 || echo "FAILED: $out" >> "$OUT/failures.txt") & PIDS+=($!); }
rm -f "$OUT/failures.txt"
run eq-legacy.txt  $H/batch_equiv.py --limits legacy-256 --tasks $ET --cands $EC --batches 32,128,512 --threads 1,4,8 --python
run eq-seq.txt     $H/batch_equiv.py --limits seq-8192 --compact --tasks $ET --cands $EC --batches 32,128,512 --threads 1,4,8 --seed 1
wait "${PIDS[@]}"; PIDS=()
run eq-seq-long.txt $H/batch_equiv.py --limits seq-8192 --compact --seqlen 30 --tasks $(( ET / 2 + 1 )) --cands $(( EC / 3 )) --batches 64,512 --threads 4,8 --seed 2
run eq-legacy-compact.txt $H/batch_equiv.py --limits legacy-256 --compact --tasks $(( ET / 2 + 1 )) --cands $EC --batches 128 --threads 8 --seed 3
wait "${PIDS[@]}"; PIDS=()
grep -h "TOTAL batched runs\|^batches " "$OUT"/eq-*.txt | tee "$OUT/equivalence.txt"
[ -f "$OUT/failures.txt" ] && cat "$OUT/failures.txt" || true

step "4 throughput (candidates/s, alone)"
python3 -I $H/batch_equiv.py --limits seq-8192 --compact --tasks 0 --batches 256 --speed $SP --speed-threads 1,2,4,8 > "$OUT/speed-short.txt" 2>&1 || echo "FAILED: speed-short" >> "$OUT/failures.txt"
python3 -I $H/batch_equiv.py --limits seq-8192 --compact --seqlen 40 --tasks 0 --batches 256 --speed $(( SP / 2 )) --speed-threads 1,2,4,8 > "$OUT/speed-long.txt" 2>&1 || echo "FAILED: speed-long" >> "$OUT/failures.txt"
grep -h "^  \|^SPEED\|mismatching" "$OUT"/speed-*.txt | tee "$OUT/speed.txt"

step "5 per-task identity, work ${SECS} s: batching on (256, 2 threads) vs off, $W workers"
for P in legacy-256 seq-8192; do
  for st in dev592 dev83; do
    if [ $st = dev592 ]; then SRC=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'); else SRC=(--tasks "$DEV83"); fi
    REI_LIMITS=$P $BM "$OUT/off_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/off_${st}_$P.log" 2>&1; tail -n 1 "$OUT/off_${st}_$P.log"
    REI_LIMITS=$P REI_PARALLEL_BATCH=256 REI_PARALLEL_THREADS=2 $BM "$OUT/on_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/on_${st}_$P.log" 2>&1; tail -n 1 "$OUT/on_${st}_$P.log"
    echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/off_${st}_$P" "$OUT/on_${st}_$P" | tail -n 1
    python3 -I -c "import glob, json, sys; rs = [json.loads(l) for f in glob.glob(sys.argv[1] + '/rows-w*.jsonl') for l in open(f) if l.strip()]; print('  batches during solves:', sum(r.get('par_batches', 0) for r in rs), 'tasks with batches:', sum(bool(r.get('par_batches')) for r in rs), '/', len(rs))" "$OUT/on_${st}_$P"
  done
done 2>&1 | tee "$OUT/identity.txt"

step "6 wall ${SECS} s on dev83: $WQ workers x 4 cores, batching on (256, 4 threads) vs off"
for P in legacy-256 seq-8192; do
  REI_LIMITS=$P $BM "$OUT/wall_off_$P" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/wall_off_$P.log" 2>&1; tail -n 1 "$OUT/wall_off_$P.log"
  REI_LIMITS=$P REI_PARALLEL_BATCH=256 REI_PARALLEL_THREADS=4 $BM "$OUT/wall_on_$P" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/wall_on_$P.log" 2>&1; tail -n 1 "$OUT/wall_on_$P.log"
done

step "VERDICT"
python3 -I - "$OUT" "$ARM" <<'PY' | tee "$OUT/verdict.txt"
import json, sys
out, arm = sys.argv[1], sys.argv[2]
ident = open(f'{out}/identity.txt').read()
pairs = [l for l in ident.splitlines() if l.startswith(('dev592', 'dev83'))]
rows_ok = len(pairs) == 4 and all('ROWS IDENTICAL' in l for l in pairs)
ok = rows_ok
print(f'work-budget rows identical (4 pairs): {rows_ok}')
for p in ('legacy-256', 'seq-8192'):
    s = {k: json.load(open(f'{out}/wall_{k}_{p}/summary.json'))['arms'][arm] for k in ('off', 'on')}
    hv = (s['off']['hidden_valid'], s['on']['hidden_valid']); wf = (s['off']['wrong_fit'], s['on']['wrong_fit'])
    good = hv[1] >= hv[0] and wf[1] - wf[0] <= 2
    ok = ok and good
    print(f'wall {p}: hidden-valid off {hv[0]} on {hv[1]}; wrong fits off {wf[0]} on {wf[1]}; visible fit off {s["off"].get("visible_fit")} on {s["on"].get("visible_fit")} -> {"pass" if good else "FAIL"}')
print('VERDICT:', 'TURN ON BY DEFAULT (rule met)' if ok else 'KEEP OFF (rule not met)')
PY
[ -f "$OUT/failures.txt" ] && { echo "failures:"; cat "$OUT/failures.txt"; } || true
echo "PARALLEL-C DONE in $(( ($(date +%s) - T0) / 60 )) min"
