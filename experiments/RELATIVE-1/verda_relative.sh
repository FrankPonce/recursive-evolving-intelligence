#!/usr/bin/env bash
# RELATIVE-1 (rule frozen before the build: experiments/RELATIVE-1/RULE.md). Development material only. The main session
# launches it on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# BASE=/path/to/unpacked main (the commit the branch was cut from) is REQUIRED (row identity).
# R60=/path/to/R60-io.json is staged by the main session from the custodian; without it the run is INCOMPLETE (no verdict).
# Steps (results/relative-1/, smoke: -smoke):
#   1 native build of both trees; unit gate (native3 and Python backends)
#   2 single shot, work 10 s, dev592 / dev83 / SM55: main, switch off, switch on (each its own invocation)
#   3 the 60: switch off, switch on
#   4 lifelong, cascade, 8 dev592 streams x 8 sessions: OFF, ON; one stream on main (identity)
#   5 crowding.py on the 724, switch on
#   6 verdict.py (lines 1-4 and 8; lines 5-7 come from the custodian's r60_summary.py on the rows of step 3)
# Usage (archive root): SMOKE=1 BASE=... R60=... bash experiments/RELATIVE-1/verda_relative.sh ; then without SMOKE
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${BASE:?BASE=/path/to/unpacked main is required}"; BASE="$(cd "$BASE" && pwd)"
OUT="$ROOT/results/relative-1"; [ "${SMOKE:-0}" = 1 ] && OUT="$ROOT/results/relative-1-smoke"
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
ARM=NEW+ALL+M2r+W2; CASC=experiments/MBX-A0-S0-diagnostics/cascade.py
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_LIB_BOUND REI_PORTFOLIO REI_SPECIALISTS REI_CPU_SHARE \
  REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_PHASE_METER REI_PHASE_ELIGIBLE REI_BACKEND REI_RELATIVE || true
if [ "${SMOKE:-0}" = 1 ]; then
  LIM="--limit 6"; SECS=1; CARGS="--smoke"; STREAMS="S0-S3:XYZW"; ORDERS="XYZW"
else
  LIM=""; SECS=10; CARGS="--secs 10 --sessions 8"
  ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"
fi

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
HAVE60=0; if [ -n "${R60:-}" ] && [ -f "$R60" ]; then HAVE60=1; R60DIR="$(cd "$(dirname "$R60")" && pwd)"; R60NAME="$(basename "$R60")"; fi
sha256sum "$IO"/S*-io.json "$DEV83" ${R60:+"$R60"} > "$OUT/data_sha256.txt" 2>/dev/null || true
{ echo "repo_commit: ${REPO_COMMIT:-$(git rev-parse HEAD 2>/dev/null || echo archive)}"; lscpu | grep 'Model name'; nproc; python3 --version; echo "r60_present: $HAVE60"; } > "$OUT/env.txt"

step "1 native builds and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_main.log" 2>&1) || { tail -n 40 "$OUT/native_build_main.log"; exit 1; }
UNIT_OK=1
python3 -m unittest tests.test_relative1 tests.test_solver tests.test_work tests.test_teach tests.test_life tests.test_libbound \
  tests.test_provenance > "$OUT/unit_native.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_relative1 tests.test_profiles tests.test_lang_str > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"
[ "$UNIT_OK" = 1 ] || { tail -n 40 "$OUT/unit_native.log" "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 single shot, work ${SECS} s: main, switch off, switch on"
: > "$OUT/identity.txt"
bm() {   # bm TREE NAME [task args]: one bench_mode run, ONE arm, from TREE into OUT/NAME (the caller sets REI_RELATIVE or not)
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
  REI_RELATIVE=1 bm "$ROOT" "ss_on_$st" "${SRC[@]}"
  echo "off $st: $(python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/ss_main_$st" "$OUT/ss_off_$st" | tail -n 1)" | tee -a "$OUT/identity.txt"
done

step "3 the 60 (present: $HAVE60)"
if [ "$HAVE60" = 1 ]; then
  bm "$ROOT" "ss_off_r60" --io-dir "$R60DIR" --io-glob "$R60NAME"
  REI_RELATIVE=1 bm "$ROOT" "ss_on_r60" --io-dir "$R60DIR" --io-glob "$R60NAME"
else
  echo "R60 not staged: the run is INCOMPLETE and gives no verdict"
fi

step "4 lifelong, streams $STREAMS"
CW=$(( W >= 16 ? 8 : W )); PAR=$(( W >= 16 ? 2 : 1 ))
life() {   # life TREE NAME RELATIVE STREAMS
  (cd "$1" && REI_RELATIVE=$3 python3 -I $CASC "$OUT/life_$2" run --arms FIXED --io "$ROOT/$IO" --sets DEV \
    --streams "$4" --orders "$ORDERS" --backend native3 $CARGS --workers "$CW" > "$OUT/life_$2.log" 2>&1)
}
# Wait on these PIDs only: a bare `wait` would also wait for the tee process substitution above, which never exits.
PIDS=(); drain() { local p; for p in "${PIDS[@]}"; do wait "$p"; done; PIDS=(); }
go() { life "$@" & PIDS+=($!); if [ "${#PIDS[@]}" -ge "$PAR" ]; then drain; fi; }
go "$ROOT" OFF 0 "$STREAMS"
go "$ROOT" ON 1 "$STREAMS"
go "$BASE" MAINREF 0 "S0-S3:XYZW"
[ "${#PIDS[@]}" -eq 0 ] || drain
for a in OFF ON MAINREF; do
  echo "life $a: $(grep -c ' ok$' "$OUT/life_$a.log" || true) streams ok, $(grep -c 'ERROR' "$OUT/life_$a.log" || true) errors"
done
REFS=("$OUT"/life_MAINREF/*__*.jsonl)
echo "off lifelong: $(python3 -I experiments/PHASE-ACCOUNTING/compare_life.py "${REFS[0]}" "$OUT/life_OFF/$(basename "${REFS[0]}")" | tail -n 1)" | tee -a "$OUT/identity.txt"

step "5 crowding (the 724, switch on)"
REI_RELATIVE=1 python3 -I experiments/RELATIVE-1/crowding.py "$OUT/crowding.json" --secs "$SECS" ${LIM:+--limit 6} \
  --sets "dev592|io|$ROOT/$IO|S[0-3][AB]-io.json;dev83|jsonl|$ROOT/$DEV83;sm55|io|$ROOT/$SM|SM0-*-io.json" > "$OUT/crowding.log" 2>&1 \
  || echo "crowding failed (reported only; not a gate)"
tail -n 3 "$OUT/crowding.log" | cut -c1-200

step "6 frozen verdict (lines 1-4 and 8)"
python3 -I experiments/RELATIVE-1/verdict.py "$OUT" --unit-ok "$UNIT_OK" --r60 "$HAVE60" | tee "$OUT/verdict.md"
echo "RELATIVE-1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
