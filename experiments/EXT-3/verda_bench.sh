#!/usr/bin/env bash
# EXT-3 "make REI win, fairly" development run on a Verda CPU machine (main session launches). Development material only.
# Code base: branch claude/ext3-integration (main + native-factorial (native3 + the CONST-1 literal fix 8ccacfa) + MBX
# (STORE-1) + const-compose (I1, CONST-1, COMPOSE-1b) + EXT-3). Archive root = that branch, plus staged data:
#   data/ext3/dev_native_all.jsonl   77 EXT-3 dev tasks            sha256 d7df1dba...
#   data/ext3/lf_train.jsonl         89 list_functions TRAINING     sha256 cfbbdbef...
#   data/ext3/lf_eval_ids.json       list_functions EVALUATION ids (guard: never learned from)
#   data/dev9io/<S>-io.json          the 592-task integer dev material (sessions S0A..S3B; const-compose's dev9 io,
#                                    staged by the main session; development material)
# Steps (each logged to results/ext3bench/):
#   1 native build (native/harness/build_linux.sh)
#   2 STATIC COMBO SCREEN, v7 work 10 reference s, single shot, fresh state, every arm on 77 + 592 tasks:
#     B0, NEW (DECOMPOSE + STORE-1 switch), NEW+I1, NEW+P-1b, NEW+K-SABC, NEW+K-SABC+P-1b, NEW+ALL
#   3 BENCHMARK MODE, real wall clock (equal-resource track), 77 dev tasks: NEW and NEW+ALL at wall 10 s and 30 s
#   4 PRE-LEARNED LIBRARY: NEW learns dev9 families (L0 -> L3, controls last) + list_functions training, 10 s per task;
#     then NEW on the 77 dev tasks with the library: work 10 s, wall 30 s, and with relevance top-8
# Usage (archive root): bash experiments/EXT-3/verda_bench.sh        (SMOKE=1 runs every step on a few tasks)
# Next batches override (defaults = the first run): OUT_NAME, SCREEN_ARMS, WALL_ARMS, PRELEARN_ARM, e.g. the SM-1 arms:
#   OUT_NAME=ext3bench2 SCREEN_ARMS=NEW,NEW-r,NEW+M2r,NEW+M2r+K-SABC,NEW+M2r+P-1b WALL_ARMS=NEW,NEW+M2r PRELEARN_ARM=NEW+M2r \
#     bash experiments/EXT-3/verda_bench.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/${OUT_NAME:-ext3bench}; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s)
step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"
DEV=data/ext3/dev_native_all.jsonl; LFT=data/ext3/lf_train.jsonl; LFE=data/ext3/lf_eval_ids.json; IO=data/dev9io
SESS=S0A,S0B,S1A,S1B,S2A,S2B,S3A,S3B
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"

step "0 data"
echo "d7df1dbaeeab1daf4b703695735cd27c556904c8d6f211cadd2b9db11433da0a  $DEV" | sha256sum -c -
echo "cfbbdbef3f43aae228dacd2ed34346610cfa544bbec93feb2bdf2f535b3e0a9c  $LFT" | sha256sum -c -
test -f "$LFE"
for s in ${SESS//,/ }; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/*-io.json | tee "$OUT/dev9io_sha256.txt"
lscpu | grep -E 'Model name|^CPU\(s\)|Thread|Core' | tee "$OUT/cpu.txt"

step "1 native build"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -I -c "import sys; sys.path.insert(0, 'native/rei_native/target/pyimport'); import rei_native; print('rei_native ok')"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; t = bench.topology(); print(len(bench.physical_cpus(t)) or 2)")
echo "workers (one per physical core): $W"

step "2 static combo screen (v7 work 10 s)"
ARMS=${SCREEN_ARMS:-B0,NEW,NEW+I1,NEW+P-1b,NEW+K-SABC,NEW+K-SABC+P-1b,NEW+ALL}
$BM "$OUT/screen_dev77" --tasks "$DEV" --arms "$ARMS" --budget work:10 --backend native3 --workers "$W" $LIM > "$OUT/screen_dev77.log" 2>&1; tail -n 2 "$OUT/screen_dev77.log"
$BM "$OUT/screen_dev592" --io-dir "$IO" --sessions "$SESS" --arms "$ARMS" --budget work:10 --backend native3 --workers "$W" $LIM > "$OUT/screen_dev592.log" 2>&1; tail -n 2 "$OUT/screen_dev592.log"

step "3 benchmark mode, real wall clock (equal-resource track)"
for B in 10 30; do
  $BM "$OUT/bench_wall${B}" --tasks "$DEV" --arms "${WALL_ARMS:-NEW,NEW+ALL}" --budget "wall:$B" --backend native3 --workers "$W" $LIM > "$OUT/bench_wall${B}.log" 2>&1
  tail -n 2 "$OUT/bench_wall${B}.log"
done

step "4 pre-learned library (NEW; dev9 families + list_functions training; 10 s per task)"
PL=""; [ "${SMOKE:-0}" = 1 ] && PL="S0A"
PA=${PRELEARN_ARM:-NEW}
python3 -I experiments/EXT-3/prelearn.py "$OUT/prelearn_NEW.pkl" --io-dir "$IO" --sessions "${PL:-$SESS}" --tasks "$LFT" \
  --arm "$PA" --secs 10 --backend native3 --exclude-ids "$LFE" > "$OUT/prelearn_NEW.log" 2>&1
tail -n 1 "$OUT/prelearn_NEW.log"
$BM "$OUT/lib_work10" --tasks "$DEV" --arms "${PRELEARN_ARM:-NEW}" --budget work:10 --backend native3 --workers "$W" --library "$OUT/prelearn_NEW.pkl" $LIM > "$OUT/lib_work10.log" 2>&1; tail -n 2 "$OUT/lib_work10.log"
$BM "$OUT/lib_work10_rel8" --tasks "$DEV" --arms "${PRELEARN_ARM:-NEW}" --budget work:10 --backend native3 --workers "$W" --library "$OUT/prelearn_NEW.pkl" --relevance --topk 8 $LIM > "$OUT/lib_work10_rel8.log" 2>&1; tail -n 2 "$OUT/lib_work10_rel8.log"
$BM "$OUT/lib_wall30" --tasks "$DEV" --arms "${PRELEARN_ARM:-NEW}" --budget wall:30 --backend native3 --workers "$W" --library "$OUT/prelearn_NEW.pkl" $LIM > "$OUT/lib_wall30.log" 2>&1; tail -n 2 "$OUT/lib_wall30.log"

step "5 record"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; echo "python: $(python3 --version)"; cat "$OUT/cpu.txt"; } > "$OUT/env.txt"
rm -f "$OUT"/*.pkl.tmp
echo "EXT-3 BENCH RUN DONE in $(( ($(date +%s) - T0) / 60 )) min"
