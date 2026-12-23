#!/usr/bin/env bash
# P4 TEACH on Verda (experiments/TEACH/PREREG.md, frozen 4f06a27). Development material only; never sealed material.
# Main session launches on a Verda CPU machine (CPU-TURIN.32V.128G: 16 workers, one per physical core); SMOKE=1 first.
# Archive root = claude/teach-p4, plus staged data (as experiments/EXT-3/verda_p0_screen.sh):
#   data/dev/S0A..S3B-io.json (dev592), data/ext3/dev_native_all.jsonl (dev83), experiments/SM-0/dev (SM55, in the repo)
# Steps (results/teach/):
#   1 native build; unit gate (tests.test_teach, tests.test_replay, profile/store tests) must pass
#   2 generate teaching tasks (55 families x PER instances), drop every task whose function reproduces all VISIBLE
#     outputs of any dev592 / dev83 / SM55 task
#   3 DREAM-1 batch from REI's living lineage (her own programs; same exclusion at distillation)
#   4 extended-compute self-solving: single-shot REI, budgets 10, 60, 180 reference s, kept only if valid on the
#     generated hidden cases
#   5 distill -> results/teach/store.json (provenance inside)
#   6 single-shot, work 10 s, arm NEW+ALL+M2r+W2: BASE, TAUGHT, TAUGHT+M on dev592, dev83, SM55
#   7 lifelong, work 10 s: BASE and TAUGHT over the 8 dev592 session streams (run concurrently, explicit PIDs)
#   8 verdict.py: the frozen default-on rule
# Expected (full): about 30 CPU-h, about 2-2.5 h wall on 32 vCPU (step 4 about 1.3 h, steps 6-7 about 1 h).
# SMOKE=1: 2 instances per family, 60 tasks solved at budgets 1,3; eval --limit 6 at 1 s; about 10-15 min.
# RESUME=1: eval-only from a fetched run (stage results/teach/tasks.jsonl, results/teach/solve/rows-w*.jsonl and, if
#   present, results/teach/dream/): skips steps 2-4, distills the existing rows, then runs steps 5-8 (about 1 h; with
#   SMOKE=1 the evaluation steps are scaled as above). The evaluation uses the archive's current single-shot default.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/teach; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2-noTEACH; X=experiments/TEACH   # TEACH ships by default: BASE = the profile without it; TAUGHT adds --taught
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
SESS=S0A,S0B,S1A,S1B,S2A,S2B,S3A,S3B
if [ "${SMOKE:-0}" = 1 ]; then PER=2; TLIM="--limit 60"; BUD=1,3; DREAMS=200; LIM="--limit 6"; SECS=1
else PER=40; TLIM=""; BUD=10,60,180; DREAMS=2000; LIM=""; SECS=10; fi
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS || true
DEVS=(--dev "$IO/S*-io.json" --dev "$DEV83" --dev "$SM/SM0-*-io.json")

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2 || true)
if [ -n "$TBU" ] && [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -I -c "import sys; sys.path.insert(0, 'native/rei_native/target/pyimport'); import rei_native; print('rei_native ok')"
REI_BACKEND=python python3 -m unittest tests.test_teach tests.test_replay tests.test_profiles tests.test_store1 > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

if [ "${RESUME:-0}" = 1 ]; then
  # Eval-only resume from a fetched, possibly cut-short run: results/teach/tasks.jsonl and results/teach/solve/rows-w*.jsonl
  # must be staged in the archive. Generation and self-solving are skipped; distillation uses the rows that exist (a row
  # cut off mid-write is skipped and counted as bad_rows). Earlier evaluation outputs are moved aside, never mixed in.
  step "2-4 RESUME: generation and self-solving skipped; using the staged rows"
  test -f "$OUT/tasks.jsonl" || { echo "RESUME=1 needs $OUT/tasks.jsonl"; exit 1; }
  ls "$OUT"/solve/rows-w*.jsonl > /dev/null 2>&1 || { echo "RESUME=1 needs $OUT/solve/rows-w*.jsonl"; exit 1; }
  echo "tasks generated: $(wc -l < "$OUT/tasks.jsonl")  solve rows: $(cat "$OUT"/solve/rows-w*.jsonl | wc -l)"
  STALE="$OUT/stale-$(date -u +%Y%m%dT%H%M%SZ)"; mkdir -p "$STALE"
  for d in "$OUT"/ss_* "$OUT"/ll_* "$OUT"/store.json "$OUT"/verdict.json; do [ -e "$d" ] && mv "$d" "$STALE"/; done
  if [ ! -f "$OUT/dream/lineage-s0/records.jsonl" ]; then
    python3 -I experiments/DREAM-1/run.py "$OUT/dream" --source lineage --seeds 0 --dreams $DREAMS --depth3 --workers 1 | tail -n 1
  fi
else
step "2 teaching tasks (per family $PER) with evaluation-visible exclusion"
python3 -I $X/pipeline.py gen "$OUT/tasks.jsonl" --per-family $PER --seed 0 "${DEVS[@]}"

step "3 DREAM-1 batch from the living lineage"
python3 -I experiments/DREAM-1/run.py "$OUT/dream" --source lineage --seeds 0 --dreams $DREAMS --depth3 --workers 1 | tail -n 1

step "4 extended-compute self-solving (budgets $BUD)"
python3 -I $X/teach_solve.py "$OUT/solve" --tasks "$OUT/tasks.jsonl" --budgets $BUD --workers "$W" $TLIM | tail -n 1
fi

step "5 distill"
python3 -I $X/pipeline.py distill "$OUT/store.json" --rows "$OUT/solve" --tasks "$OUT/tasks.jsonl" --dream "$OUT/dream/lineage-s0" "${DEVS[@]}"

step "6 single-shot work ${SECS} s: BASE, TAUGHT, TAUGHT+M on dev592, dev83, SM55"
for A in BASE TAUGHT TAUGHT+M; do
  T=""; [ "$A" = TAUGHT ] && T="--taught $OUT/store.json"; [ "$A" = TAUGHT+M ] && T="--taught $OUT/store.json --taught-memories"
  $BM "$OUT/ss_${A}_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM $T > "$OUT/ss_${A}_dev592.log" 2>&1; tail -n 2 "$OUT/ss_${A}_dev592.log"
  $BM "$OUT/ss_${A}_dev83" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM $T > "$OUT/ss_${A}_dev83.log" 2>&1; tail -n 2 "$OUT/ss_${A}_dev83.log"
  $BM "$OUT/ss_${A}_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM $T > "$OUT/ss_${A}_sm55.log" 2>&1; tail -n 2 "$OUT/ss_${A}_sm55.log"
done

step "7 lifelong work ${SECS} s: BASE and TAUGHT, 8 dev592 streams each (concurrent)"
python3 -I $X/lifelong.py "$OUT/ll_BASE" --io-dir "$IO" --sessions $SESS --secs $SECS --workers 8 $LIM > "$OUT/ll_BASE.log" 2>&1 &
P1=$!
python3 -I $X/lifelong.py "$OUT/ll_TAUGHT" --io-dir "$IO" --sessions $SESS --secs $SECS --workers 8 --taught "$OUT/store.json" $LIM > "$OUT/ll_TAUGHT.log" 2>&1 &
P2=$!
S1=0; S2=0; wait $P1 || S1=$?; wait $P2 || S2=$?
tail -n 1 "$OUT/ll_BASE.log"; tail -n 1 "$OUT/ll_TAUGHT.log"
[ "$S1" = 0 ] && [ "$S2" = 0 ] || { echo "lifelong failed: $S1 $S2"; exit 1; }

step "8 verdict (frozen rule, PREREG section 4)"
python3 -I $X/verdict.py "$OUT"
step "done"
