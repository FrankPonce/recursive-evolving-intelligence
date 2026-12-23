#!/usr/bin/env bash
# COVER-4: COVER as a routed SPECIALIST (D(COVERs), D(COVER4)) plus COVER-4 universal as reference, on top of the single-shot
# default NEW+ALL+M2r+W2. Frozen specialist rule: experiments/COVER-4/RULE.md (committed before any result).
# Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = this branch (claude/sm0-state-machines-1be56b, merged with main e1d975a), plus staged data:
#   data/dev/S0A..S3B-io.json (or data/dev9io)   the 592-task integer dev material
#   data/ext3/dev_native_all.jsonl               the 83-task EXT-3 dev set
#   experiments/SM-0/dev/SM0-*-io.json           the 55 SM dev tasks (in the repository)
# Steps (results/cover2/): 0 data, 1 native build + unit gate, 2 screen (v8 work 10 s; SMOKE=1: 6 tasks, 1 s), 3 summary.
# Each bench run is started in the background and waited on by its explicit PID (no bare `wait` after the tee redirect).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/cover4; [ "${SMOKE:-0}" = 1 ] && OUT=results/cover4_smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; SECS=10; [ "${SMOKE:-0}" = 1 ] && { LIM="--limit 6"; SECS=1; }
B=NEW+ALL+M2r+W2
ARMS="$B,$B+D(COVERs),$B+D(COVER4),$B+COVER4"

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" "$SM"/SM0-*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -I -c "import sys; sys.path.insert(0, 'native/rei_native/target/pyimport'); import rei_native; print('rei_native ok')"
UNIT_OK=1
REI_BACKEND=python python3 -m unittest tests.test_import_order tests.test_profiles tests.test_induce_sm tests.test_witness \
  tests.test_induce_cond tests.test_cover tests.test_multihyp tests.test_sm_plan tests.test_sm_router > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"; echo "unit gate: $UNIT_OK"
[ "$UNIT_OK" = 1 ] || { tail -n 30 "$OUT/unit.log"; echo "UNIT GATE FAILED: screen not run"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 single-shot screen (work ${SECS} s): $ARMS"
run_set() {   # $1 = name, rest = material arguments; background + explicit PID wait
  local name=$1; shift
  $BM "$OUT/$name" "$@" --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/$name.log" 2>&1 &
  local pid=$!
  wait "$pid" || { echo "$name FAILED (exit $?)"; tail -n 20 "$OUT/$name.log"; return 1; }
  tail -n 2 "$OUT/$name.log"
}
run_set ss_dev592 --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'
run_set ss_dev83 --tasks "$DEV83"
run_set ss_sm55 --io-dir "$SM" --io-glob 'SM0-*-io.json'

step "3 summary (frozen rule: experiments/COVER-4/RULE.md)"
python3 -I experiments/COVER-4/cover4_summary.py "$OUT" --unit-ok "$UNIT_OK" | tail -n 60
echo "COVER-4 SCREEN DONE in $(( ($(date +%s) - T0) / 60 )) min"
