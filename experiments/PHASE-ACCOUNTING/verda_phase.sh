#!/usr/bin/env bash
# Item 1, scheduler phase accounting (rule frozen before results: experiments/PHASE-ACCOUNTING/RULE.md). Development
# material only. Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Archive root = claude/phase-accounting plus staged data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh).
# BASE=/path/to/unpacked main 85a378f is REQUIRED (row identity).
# Steps (results/phase-accounting/, smoke: -smoke):
#   1 native build of both trees; unit gate (native3 and Python backends)
#   2 single shot, work 10 s, dev592 / dev83 / SM55: main vs branch (switches off) vs branch (both switches on)
#   3 lifelong, cascade, 8 dev592 streams x 8 sessions, work 10 s: BASE, METER, BOTH; plus one stream on main (identity)
#   4 verdict.py
# Usage (archive root): SMOKE=1 BASE=... bash experiments/PHASE-ACCOUNTING/verda_phase.sh ; then without SMOKE
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${BASE:?BASE=/path/to/unpacked main 85a378f is required}"; BASE="$(cd "$BASE" && pwd)"
OUT="$ROOT/results/phase-accounting"; [ "${SMOKE:-0}" = 1 ] && OUT="$ROOT/results/phase-accounting-smoke"
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
ARM=NEW+ALL+M2r+W2; CASC=experiments/MBX-A0-S0-diagnostics/cascade.py
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_LIB_BOUND REI_PORTFOLIO REI_SPECIALISTS REI_CPU_SHARE \
  REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_PHASE_METER REI_PHASE_ELIGIBLE REI_BACKEND || true
if [ "${SMOKE:-0}" = 1 ]; then
  LIM="--limit 6"; SECS=1; CARGS="--smoke"; STREAMS="S0-S3:XYZW"; ORDERS="XYZW"
else
  LIM=""; SECS=10; CARGS="--secs 10 --sessions 8"
  ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"
fi

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; python3 --version; } > "$OUT/env.txt"

step "1 native builds and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_main.log" 2>&1) || { tail -n 40 "$OUT/native_build_main.log"; exit 1; }
UNIT_OK=1
python3 -m unittest tests.test_phase_accounting tests.test_libbound tests.test_defaults_libbound tests.test_scheduler tests.test_portfolio \
  tests.test_meta1 tests.test_teach tests.test_life tests.test_work tests.test_provenance > "$OUT/unit_native.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_libbound tests.test_defaults_libbound tests.test_store1 tests.test_profiles \
  tests.test_lang_str tests.test_teach > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"
[ "$UNIT_OK" = 1 ] || { tail -n 40 "$OUT/unit_native.log" "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 single shot, work ${SECS} s: main vs branch, switches off and on"
: > "$OUT/identity.txt"
bm() {   # bm TREE NAME [task args]: one bench_mode run from TREE into OUT/NAME
  local tree=$1 name=$2; shift 2
  (cd "$tree" && python3 -I experiments/EXT-3/bench_mode.py "$OUT/$name" "$@" --arms $ARM --budget "work:$SECS" --backend native3 \
    --workers "$W" $LIM > "$OUT/$name.log" 2>&1)
  echo "$name: $(tail -n 1 "$OUT/$name.log" | cut -c1-160)"
}
for st in dev592 dev83 sm55; do
  case $st in
    dev592) SRC=(--io-dir "$ROOT/$IO" --io-glob 'S[0-3][AB]-io.json') ;;
    dev83)  SRC=(--tasks "$ROOT/$DEV83") ;;
    sm55)   SRC=(--io-dir "$ROOT/$SM" --io-glob 'SM0-*-io.json') ;;
  esac
  bm "$BASE" "ss_main_$st" "${SRC[@]}"
  bm "$ROOT" "ss_off_$st" "${SRC[@]}"
  REI_PHASE_METER=1 REI_PHASE_ELIGIBLE=1 bm "$ROOT" "ss_on_$st" "${SRC[@]}"
  for x in off on; do
    echo "$x $st: $(python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/ss_main_$st" "$OUT/ss_${x}_$st" | tail -n 1)" | tee -a "$OUT/identity.txt"
  done
done

step "3 lifelong, streams $STREAMS"
CW=$(( W >= 16 ? 8 : W )); PAR=$(( W >= 16 ? 2 : 1 ))
life() {   # life TREE NAME METER ELIGIBLE STREAMS
  (cd "$1" && REI_PHASE_METER=$3 REI_PHASE_ELIGIBLE=$4 python3 -I $CASC "$OUT/life_$2" run --arms FIXED --io "$ROOT/$IO" --sets DEV \
    --streams "$5" --orders "$ORDERS" --backend native3 $CARGS --workers "$CW" > "$OUT/life_$2.log" 2>&1)
}
# Wait on these PIDs only: a bare `wait` would also wait for the tee process substitution above, which never exits.
PIDS=(); drain() { local p; for p in "${PIDS[@]}"; do wait "$p"; done; PIDS=(); }
go() { life "$@" & PIDS+=($!); if [ "${#PIDS[@]}" -ge "$PAR" ]; then drain; fi; }
go "$ROOT" BASE 0 0 "$STREAMS"
go "$ROOT" METER 1 0 "$STREAMS"
go "$ROOT" BOTH 1 1 "$STREAMS"
go "$BASE" MAINREF 0 0 "S0-S3:XYZW"
[ "${#PIDS[@]}" -eq 0 ] || drain
for a in BASE METER BOTH MAINREF; do
  echo "life $a: $(grep -c ' ok$' "$OUT/life_$a.log" || true) streams ok, $(grep -c 'ERROR' "$OUT/life_$a.log" || true) errors"
done
REFS=("$OUT"/life_MAINREF/*__*.jsonl)
echo "off lifelong: $(python3 -I experiments/PHASE-ACCOUNTING/compare_life.py "${REFS[0]}" "$OUT/life_BASE/$(basename "${REFS[0]}")" | tail -n 1)" | tee -a "$OUT/identity.txt"

step "4 frozen verdict"
python3 -I experiments/PHASE-ACCOUNTING/verdict.py "$OUT" --unit-ok "$UNIT_OK" | tee "$OUT/verdict.md"
echo "PHASE-ACCOUNTING DONE in $(( ($(date +%s) - T0) / 60 )) min"
