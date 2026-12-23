#!/usr/bin/env bash
# LIB-BOUND v2 (single phase when the bound cut nothing) on the CURRENT main default (experiments/LIB-1/CONFIRM-V2.md;
# rule frozen before results: CONFIRM.md's conditions, unchanged).
# Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Baseline = main 1e3e9e7 as it is (COVER-4, MH2V, TEACH, scheduler2 + portfolio on multi-core). Archive root = claude/libbound-v2,
# plus staged data: data/dev/S0A..S3B-io.json (or data/dev9io), data/ext3/dev_native_all.jsonl, experiments/SM-0/dev.
# Steps (results/lib1-v2/):
#   1 native build; unit gate (REI_BACKEND=python: libbound, store1, profiles, teach)
#   2 LIFELONG, cascade.py, 8 dev592 streams (S0-S3 x 8 orders), 8 sessions, work 10 s, native3:
#     BASE (the default), LB (--lib-bound: libbound.Config() = v2), LB_rep (the same again: determinism replicate); explicit-PID waits
#   3 SINGLE SHOT, arm NEW+ALL+M2r+W2 (the default), work 10 s: BASE vs LB (REI_LIB_BOUND=1) on dev592, dev83, SM55
#   4 verdict_confirm.py: LIB-1's rule + the added single-shot / wrong-fit conditions
# Usage (archive root): SMOKE=1 bash experiments/LIB-1/verda_lbv2.sh ; then bash experiments/LIB-1/verda_lbv2.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/lib1-v2; [ "${SMOKE:-0}" = 1 ] && OUT=results/lib1-v2-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; CASC="python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND || true
if [ "${SMOKE:-0}" = 1 ]; then
  LIM="--limit 6"; SECS=1; CSMOKE="--smoke"; STREAMS="S0-S3:XYZW"; ORDERS="XYZW"
else
  LIM=""; SECS=10; CSMOKE="--secs 10 --sessions 8"
  ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"
fi

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
UNIT_OK=1
REI_BACKEND=python python3 -m unittest tests.test_libbound tests.test_store1 tests.test_profiles tests.test_teach > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"
[ "$UNIT_OK" = 1 ] || { tail -n 40 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import libbound as L; assert L.Config().version == 2; print('libbound version', L.Config().version)"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 lifelong, cascade, streams $STREAMS: BASE, LB, LB_rep"
CW=$(( W >= 24 ? 8 : (W >= 16 ? 5 : W) )); PAR=$(( W >= 16 ? 3 : 1 ))
life() {  # life NAME [cascade flags...]
  local name=$1; shift
  $CASC "$OUT/life_$name" run --arms FIXED --io "$IO" --sets DEV --streams "$STREAMS" --orders "$ORDERS" --backend native3 \
    $CSMOKE --workers "$CW" "$@" > "$OUT/life_$name.log" 2>&1
  $CASC "$OUT/life_$name" analyze > "$OUT/life_$name/analysis.md" 2>> "$OUT/life_$name.log"
}
PIDS=()
life BASE & PIDS+=($!)
if [ "$PAR" -lt 2 ]; then wait "${PIDS[-1]}"; PIDS=(); fi
life LB --lib-bound & PIDS+=($!)
if [ "$PAR" -lt 2 ]; then wait "${PIDS[-1]}"; PIDS=(); fi
life LB_rep --lib-bound & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p"; done
for a in BASE LB LB_rep; do tail -n 2 "$OUT/life_$a.log"; done

step "3 single shot, work ${SECS} s, arm $ARM: BASE vs LB"
set -f                                              # the io-glob patterns go to bench_mode verbatim
for spec in "dev592|--io-dir $IO --io-glob S[0-3][AB]-io.json" "dev83|--tasks $DEV83" "sm55|--io-dir $SM --io-glob SM0-*-io.json"; do
  set_=${spec%%|*}; src=${spec#*|}
  # shellcheck disable=SC2086
  $BM "$OUT/ss_${set_}_BASE" $src --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ss_${set_}_BASE.log" 2>&1
  # shellcheck disable=SC2086
  REI_LIB_BOUND=1 $BM "$OUT/ss_${set_}_LB" $src --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/ss_${set_}_LB.log" 2>&1
  for a in BASE LB; do echo "$set_ $a: $(tail -n 1 "$OUT/ss_${set_}_$a.log" | cut -c1-160)"; done
done

set +f

step "4 frozen verdict (CONFIRM.md conditions, LB v2 vs BASE)"
python3 -I experiments/LIB-1/verdict_confirm.py "$OUT" --unit-ok "$UNIT_OK" | tee "$OUT/verdict.md"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
