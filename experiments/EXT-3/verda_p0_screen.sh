#!/usr/bin/env bash
# PRIORITY 0 combined screen for the integrated REI (branch claude/rei-integrated). Development material only.
# Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = claude/rei-integrated, plus staged data:
#   data/dev/S0A..S3B-io.json         the 592-task integer dev material (as SM-1's screen; data/dev9io also accepted)
#   data/ext3/dev_native_all.jsonl    the EXT-3 dev file staged for the earlier benchmark-mode runs (the "83-task set")
#   experiments/SM-0/dev/SM0-*-io.json  the 55 SM dev tasks (in the repository)
# Steps (results/p0/):
#   1 native build; unit checks (profiles, compiler, lang-str, SM, store) must pass
#   2 SINGLE-SHOT screen, v7 work 10 s, single shot from a fresh state, on dev592, the 83-task set and SM55:
#     NEW+ALL (reference), NEW+ALL+M2r+W2 (= the integrated single-shot profile, Rei(mode='single-shot')),
#     + COND + MULTIHYP and + COVER + MULTIHYP (does MULTIHYP's Occam selection remove COND's / COVER's extra wrong fits
#     and keep their solves?); extras via Rei(ss_extras=...)
#   3 wall 10 s on the 83-task set: the profile, + COND + MULTIHYP, + COVER + MULTIHYP
#   4 LIFELONG interference check: cascade FIXED trajectories, 4 dev rotations, 10 s, under
#     REI_LEGACY_DEFAULTS=1 | the lifelong default (DECOMPOSE + STORE-1) | REI_PROFILE=single-shot
#   5 p0_summary.py: the per-mode verdicts (integrate what wins, revert if worse)
# P0_LIFELONG=0 skips step 4 (single-shot verdicts first); P0_SINGLESHOT=0 skips steps 2-3 (the lifelong check later).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/p0; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit checks"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -I -c "import sys; sys.path.insert(0, 'native/rei_native/target/pyimport'); import rei_native; print('rei_native ok')"
python3 -m unittest tests.test_import_order > "$OUT/import_order.log" 2>&1 || { tail -n 30 "$OUT/import_order.log"; exit 1; }
grep -h "IMPORT-ORDER\|^OK\|^Ran" "$OUT/import_order.log" | tail -n 2
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

if [ "${P0_SINGLESHOT:-1}" = 0 ]; then
  echo "P0_SINGLESHOT=0: single-shot steps skipped"
else
step "2 single-shot screen (v7 work ${SECS} s)"
ARMS=NEW+ALL,NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+COND+M,NEW+ALL+M2r+W2+COVER+M
$BM "$OUT/ss_dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ss_dev592.log" 2>&1; tail -n 2 "$OUT/ss_dev592.log"
$BM "$OUT/ss_dev83" --tasks "$DEV83" --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ss_dev83.log" 2>&1; tail -n 2 "$OUT/ss_dev83.log"
$BM "$OUT/ss_sm55" --io-dir "$SM" --io-glob 'SM0-*-io.json' --arms "$ARMS" --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ss_sm55.log" 2>&1; tail -n 2 "$OUT/ss_sm55.log"

step "3 wall ${SECS} s on the 83-task set"
$BM "$OUT/wall_dev83" --tasks "$DEV83" --arms NEW+ALL+M2r+W2,NEW+ALL+M2r+W2+COND+M,NEW+ALL+M2r+W2+COVER+M --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/wall_dev83.log" 2>&1; tail -n 2 "$OUT/wall_dev83.log"

fi
if [ "${P0_LIFELONG:-1}" = 0 ]; then
  echo "P0_LIFELONG=0: lifelong interference check skipped (single-shot verdicts only)"
else
step "4 lifelong interference check (cascade FIXED, 4 dev rotations, ${SECS} s)"
X=experiments/MBX-A0-S0-diagnostics
STREAMS="S0-S3:XYZW,S0-S3:ZWXY,S0-S3:YZWX,S0-S3:WXYZ"; ORD="--orders XYZW,ZWXY,YZWX,WXYZ"
SM_FLAG=""; [ "${SMOKE:-0}" = 1 ] && { STREAMS="S0-S3:XYZW"; ORD=""; SM_FLAG="--smoke"; }
run_life() {   # $1 = name, rest = environment assignments
  local name=$1; shift
  env "$@" python3 -I $X/cascade.py "$OUT/lifelong_$name" run --arms FIXED --io "$IO" --sets DEV --streams "$STREAMS" $ORD \
    --backend native3 --secs "$SECS" --workers "$W" $SM_FLAG > "$OUT/lifelong_$name.log" 2>&1 || echo "lifelong $name FAILED"
  tail -n 2 "$OUT/lifelong_$name.log"
}
run_life legacy REI_LEGACY_DEFAULTS=1
run_life lifelong REI_PROFILE=lifelong
run_life singleshot REI_PROFILE=single-shot
fi

step "5 summary"
python3 -I experiments/EXT-3/p0_summary.py "$OUT" | tail -n 40
echo "P0 SCREEN DONE in $(( ($(date +%s) - T0) / 60 )) min"
