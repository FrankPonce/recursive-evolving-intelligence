#!/usr/bin/env bash
# ASK-SPEC (experiments/ASK-SPEC/PLAN.md; decision frozen before any run): derive input/output specs for the missing
# piece of every failed dev592 task from REI's own pool (observation only, own processes, after the solve run).
# Development material. Main session launches on a Verda CPU machine; SMOKE=1 first.
# Archive root = claude/ask-spec at the freeze commit, plus staged data, NEVER in git:
#   data/dev/S0A..S3B-io.json (or data/dev9io)
#   optional: results/ask-retry/base/rows-w*.jsonl (ASK-RETRY's base rows, reused if present)
# Steps (results/ask-spec/): 1 native build + unit gate; 2 base rows (reuse or run); 3 derive_run.py
# Commit only: aggregate.json summary.jsonl env.txt data_sha256.txt unit.log run.log.
# specs.jsonl goes to the custodian (CUSTODIAN.md) and is NEVER committed.
# Usage (archive root): SMOKE=1 bash experiments/ASK-SPEC/verda_ask_spec.sh ; then bash experiments/ASK-SPEC/verda_ask_spec.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/ask-spec; [ "${SMOKE:-0}" = 1 ] && OUT=results/ask-spec-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_ARM \
  REI_ORACLE2_FAMILIES REI_OBSERVE REI_BACKEND || true
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 24"; DLIM="--limit 8"; B0=1; else LIM=""; DLIM=""; B0=10; fi

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_specgap tests.test_ask_retry tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

set -f
step "2 base rows"
BASE=results/ask-retry/base
if [ "${SMOKE:-0}" = 1 ] || ! ls "$BASE"/rows-w*.jsonl > /dev/null 2>&1; then
  BASE="$OUT/base"; rm -rf "$BASE"
  $BM "$BASE" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --arms $ARM --budget "work:$B0" --backend native3 \
    --workers "$W" --no-compile $LIM > "$OUT/base.log" 2>&1
  tail -n 1 "$OUT/base.log"
else
  echo "reusing ASK-RETRY base rows: $BASE"; sha256sum "$BASE"/rows-w*.jsonl | tee -a "$OUT/data_sha256.txt"
fi

step "3 derive specs (observation only, own processes)"
python3 -I experiments/ASK-SPEC/derive_run.py "$BASE" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' --out "$OUT/derive" \
  --workers "$W" $DLIM > "$OUT/derive.log" 2>&1 || { tail -n 30 "$OUT/derive.log"; exit 1; }
set +f
cat "$OUT/derive.log" | tail -n 3
cp "$OUT/derive/aggregate.json" "$OUT/derive/summary.jsonl" "$OUT/"
echo "specs for the custodian: $OUT/derive/specs.jsonl (NEVER commit)"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
