#!/usr/bin/env bash
# FAILURE-PROFILER (experiments/FAILURE-PROFILER/PLAN.md; labels frozen before any dev592 trace is read): why REI fails on
# dev592 at work 10 s, from her own traces. Development diagnostic. Main session launches on a Verda CPU machine;
# SMOKE=1 first (every heavy step scaled down, separate folder).
# Archive root = claude/failure-profiler at the freeze commit, plus staged data, NEVER in git:
#   data/dev/S0A..S3B-io.json (or data/dev9io)            dev592 io (visible + hidden cases)
#   ORACLE-2 is NOT staged: after the freeze the main session gives two task-id lists; agreement.py compares them with
#   labels.jsonl (task ids and labels only), outside this script.
# Steps (results/failure-profiler/; only aggregates are ever committed):
#   1 native build; unit gate (failure profiler, observe, provenance)
#   2 planted validation: planted tasks through bench_mode (native3, DETAILED, same arm and budget); stop on any miss
#   3 native identity + overhead: first 64 dev592 tasks with REI_OBSERVE=OFF and DETAILED; stop on any row difference
#   4 dev592, every task, arm NEW+ALL+M2r+W2, work 10 s, native3, REI_OBSERVE=DETAILED, --no-compile
#   5 profiler.py -> profile.json (counts only), labels.jsonl (task ids and labels only)
# Usage (archive root): SMOKE=1 bash experiments/FAILURE-PROFILER/verda_profiler.sh ; then bash experiments/FAILURE-PROFILER/verda_profiler.sh
# Commit only: profile.json labels.jsonl planted.json identity.json env.txt data_sha256.txt unit.log run.log
# (traces, rows, other logs: never)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/failure-profiler; [ "${SMOKE:-0}" = 1 ] && OUT=results/failure-profiler-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2; FP=experiments/FAILURE-PROFILER
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_ARM \
  REI_ORACLE2_FAMILIES REI_OBSERVE REI_BACKEND || true
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 8"; ILIM="--limit 4"; SECS=1; else LIM=""; ILIM="--limit 64"; SECS=10; fi

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_failure_profiler tests.test_observe tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 planted validation (native3, DETAILED, work ${SECS} s)"
rm -rf "$OUT/planted_io" "$OUT/planted"
python3 -I $FP/planted.py write "$OUT/planted_io"
REI_OBSERVE=DETAILED $BM "$OUT/planted" --io-dir "$OUT/planted_io" --io-glob 'P0-io.json' --arms $ARM --budget "work:$SECS" \
  --backend native3 --workers 2 --no-compile > "$OUT/planted.log" 2>&1
tail -n 1 "$OUT/planted.log"
if [ "${SMOKE:-0}" = 1 ]; then
  python3 -I $FP/planted.py check "$OUT/planted" "$OUT/planted_io" "$OUT/planted.json" || echo "SMOKE: planted labels at ${SECS} s differ (expected at a tiny budget; the full run stops here)"
else
  python3 -I $FP/planted.py check "$OUT/planted" "$OUT/planted_io" "$OUT/planted.json" || { echo "PLANTED CHECK FAILED: stop before reading dev592"; exit 1; }
fi

step "3 native identity and overhead (OFF vs DETAILED)"
set -f
rm -rf "$OUT/id_off" "$OUT/id_det"
$BM "$OUT/id_off" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" \
  --no-compile $ILIM > "$OUT/id_off.log" 2>&1
REI_OBSERVE=DETAILED $BM "$OUT/id_det" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" \
  --backend native3 --workers "$W" --no-compile $ILIM > "$OUT/id_det.log" 2>&1
set +f
python3 -I $FP/identity.py "$OUT/id_off" "$OUT/id_det" --json "$OUT/identity.json" || { echo "IDENTITY FAILED: stop"; exit 1; }

step "4 dev592, work ${SECS} s, DETAILED"
set -f
rm -rf "$OUT/dev592"
REI_OBSERVE=DETAILED $BM "$OUT/dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$SECS" \
  --backend native3 --workers "$W" --no-compile $LIM > "$OUT/dev592.log" 2>&1
set +f
tail -n 1 "$OUT/dev592.log"

step "5 profile (counts only)"
set -f
python3 -I $FP/profiler.py "$OUT/dev592" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arm $ARM \
  --json "$OUT/profile.json" --labels "$OUT/labels.jsonl" > "$OUT/profile.log" 2>&1 || { tail -n 30 "$OUT/profile.log"; exit 1; }
set +f
cat "$OUT/profile.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
