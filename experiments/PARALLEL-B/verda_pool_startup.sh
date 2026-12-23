#!/usr/bin/env bash
# PARALLEL-B spawn pool, corrected parity check (replaces verda_spawn_pool.sh, whose timed first tasks included the pool's
# start-up). Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = claude/pool-startup; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh.
# Output: results/pool-startup (full) or results/pool-startup-smoke; each must not exist yet (no mixing of runs).
# Steps:
#   1 native build; unit gate
#   2 work budget, dev83, W/4 workers: spawn pool vs sequential runner, rows identical
#   3 wall budget, dev83, W/4 workers x 4 cores, seq-8192: serial, fork and spawn (pool warmed before the first timed task),
#     3 runs each, arm order rotated; medians judged
#   4 the same with a cold pool (REI_POOL_PREPARE=0), one run: solves are serial until it is ready
# Rule (fixed before results). PARITY = (a) step 2 rows identical; (b) spawn's median hidden-valid within 1 of fork's and its
#   median wrong fits at most 1 higher; (c) no spawn or cold task runs more than 1 s past the longest serial or fork task.
#   PAYS = spawn's median hidden-valid above serial's with median wrong fits not higher (reported with the time it costs).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT="$ROOT/results/pool-startup"; [ "${SMOKE:-0}" = 1 ] && OUT="$OUT-smoke"
[ ! -e "$OUT" ] || { echo "$OUT exists: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
ARM=NEW+ALL+M2r+W2; DEV83=data/ext3/dev_native_all.jsonl
LIM=""; SECS=10; RUNS=3
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 6"; SECS=2; RUNS=1; fi
for v in $(compgen -e | grep '^REI_' || true); do unset "$v"; done
export REI_LIMITS=seq-8192
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; free -g | head -2; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
env -u REI_LIMITS python3 -m unittest tests.test_pool_startup tests.test_portfolio_pool tests.test_portfolio_pool_bank tests.test_portfolio \
  tests.test_scheduler tests.test_meta1 > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
WQ=$(( W / 4 )); [ "$WQ" -ge 1 ] || WQ=1
echo "$WQ workers x 4 physical cores (of $W)"
bm() {   # bm NAME BUDGET: one bench_mode run (REI_PORTFOLIO and REI_POOL_PREPARE from the caller)
  python3 -I experiments/EXT-3/bench_mode.py "$OUT/$1" --tasks "$DEV83" --arms $ARM --budget "$2" --backend native3 \
    --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/$1.log" 2>&1
  echo "$1: $(tail -n 1 "$OUT/$1.log" | cut -c1-160)"
}

step "2 work ${SECS} s: spawn pool vs sequential runner"
REI_PORTFOLIO=seq bm work_seq "work:$SECS"
REI_PORTFOLIO=spawn bm work_spawn "work:$SECS"
grep -h "spawn pool with" "$OUT/work_spawn.log" || true
python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/work_seq" "$OUT/work_spawn" | tail -n 1 | tee "$OUT/identity.txt"

step "3 wall ${SECS} s: serial, fork, spawn (warm), $RUNS runs each"
ORDER=(0 fork spawn)
for r in $(seq 1 $RUNS); do
  for k in 0 1 2; do
    x=${ORDER[$(( (k + r - 1) % 3 ))]}
    REI_PORTFOLIO=$x bm "wall_${x/#0/serial}_$r" "wall:$SECS"
  done
done

step "4 wall ${SECS} s: cold pool"
REI_PORTFOLIO=spawn REI_POOL_PREPARE=0 bm wall_cold_1 "wall:$SECS"

step "VERDICT"
python3 -I experiments/PARALLEL-B/pool_verdict.py "$OUT" "$ARM" "$RUNS" | tee "$OUT/verdict.txt"
echo "POOL-STARTUP DONE in $(( ($(date +%s) - T0) / 60 )) min"
