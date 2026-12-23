#!/usr/bin/env bash
# SUPERSEDED by verda_pool_startup.sh: here the first timed task of every bench worker includes the pool start-up (12-13 s).
# PARALLEL-B spawn pool (2026-12-21): the portfolio without fork (rei/portfolio_pool.py: warm subprocess workers replaying
# the outermost solve up to their member). On Linux REI_PORTFOLIO=spawn forces the pool, so it can be compared with the fork
# executor on the same machine. Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = claude/portfolio-spawn; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh.
# Steps (results/spawn-pool/):
#   1 native build; 2 unit gate (incl. tests/test_portfolio_pool.py) must pass
#   3 work 10 s on dev83, W/4 workers: spawn pool (4 cores each) vs sequential runner (same worker count): rows identical
#   4 wall 10 s on dev83, W/4 workers x 4 cores, seq-8192: fork and spawn, 3 runs each, interleaved; median hidden-valid
#     and wrong fits per executor, and the mean wall seconds per task (the pool's replay overhead)
#   PARITY (reported, not an adoption rule): work rows identical; spawn's median hidden-valid within 1 of fork's and its
#   median wrong fits not higher by more than 1.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/spawn-pool; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=2
RUNS=3; [ "${SMOKE:-0}" = 1 ] && RUNS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_CPU_SHARE REI_PORTFOLIO REI_SPECIALISTS || true

step "0 data"
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; free -g | head -2; python3 --version; } > "$OUT/env.txt"

step "1 native build"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2)
if [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
tail -n 2 "$OUT/native_build.log"

step "2 unit gate"
python3 -m unittest tests.test_portfolio_pool tests.test_portfolio tests.test_scheduler tests.test_value_pool tests.test_multihyp \
  tests.test_import_order tests.test_v7 tests.test_work > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
WQ=$(( W / 4 )); [ "$WQ" -ge 1 ] || WQ=1
echo "workers (one per physical core): $W; portfolio layout: $WQ workers x 4 cores"

step "3 work ${SECS} s on dev83, $WQ workers: spawn pool vs sequential runner"
REI_LIMITS=seq-8192 REI_PORTFOLIO=spawn $BM "$OUT/work_spawn" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/work_spawn.log" 2>&1; tail -n 1 "$OUT/work_spawn.log"
REI_LIMITS=seq-8192 REI_PORTFOLIO=seq $BM "$OUT/work_seq" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" $LIM > "$OUT/work_seq.log" 2>&1; tail -n 1 "$OUT/work_seq.log"
echo -n "work-budget identity (spawn vs seq): "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/work_seq" "$OUT/work_spawn" | tail -n 1 | tee "$OUT/identity.txt"

step "4 wall ${SECS} s on dev83, $WQ workers x 4 cores: fork and spawn, $RUNS runs each"
for r in $(seq 1 $RUNS); do
  for ex in fork spawn; do
    REI_LIMITS=seq-8192 REI_PORTFOLIO=$ex $BM "$OUT/wall_${ex}_$r" --tasks "$DEV83" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/wall_${ex}_$r.log" 2>&1; tail -n 1 "$OUT/wall_${ex}_$r.log"
  done
done

step "PARITY"
python3 -I - "$OUT" "$ARM" "$RUNS" <<'PY' | tee "$OUT/parity.txt"
import glob, json, statistics, sys
out, arm, runs = sys.argv[1], sys.argv[2], int(sys.argv[3])
med = {}
for ex in ('fork', 'spawn'):
    hv, wf, ws = [], [], []
    for r in range(1, runs + 1):
        s = json.load(open(f'{out}/wall_{ex}_{r}/summary.json'))['arms'][arm]
        rows = [json.loads(l) for f in glob.glob(f'{out}/wall_{ex}_{r}/rows-w*.jsonl') for l in open(f) if l.strip()]
        hv.append(s['hidden_valid']); wf.append(s['wrong_fit']); ws.append(statistics.mean(x.get('wall_s') or 0 for x in rows) if rows else 0)
    med[ex] = (statistics.median(hv), statistics.median(wf))
    print(f'{ex}: hidden-valid {hv} (median {med[ex][0]}), wrong fits {wf} (median {med[ex][1]}), mean wall s per task {[round(x, 2) for x in ws]}')
ident = open(f'{out}/identity.txt').read().strip()
print(f'work-budget identity: {ident}')
ok = 'ROWS IDENTICAL' in ident and abs(med['spawn'][0] - med['fork'][0]) <= 1 and med['spawn'][1] - med['fork'][1] <= 1
print('PARITY:', 'YES' if ok else 'NO')
PY
echo "SPAWN-POOL DONE in $(( ($(date +%s) - T0) / 60 )) min"
