#!/usr/bin/env bash
# FILTER-1 replay (rules frozen before results: experiments/FILTER-1/PLAN.md). Development material only. The main session launches it
# on a Verda CPU machine; SMOKE=1 first, in its own folder. No native build: the replay records the Python reference.
# Archive root = claude/filter-1 plus staged data (as experiments/AUDIT-FIXES/verda_audit_fixes.sh): data/dev (or data/dev9io)
# S0A..S3B-io.json, data/ext3/dev_native_all.jsonl. No BASE tree is needed.
# Usage (archive root): SMOKE=1 bash experiments/FILTER-1/verda_filter1_replay.sh ; then without SMOKE
# Results: results/filter1-smoke/ and results/filter1/ (verdict.md). Exit 0 = GO, 3 = NO GO, anything else = invalid. A smoke exits 0
# when the run is valid, whatever its numbers.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/filter1-smoke"; SECS=2; GLIM=(--limit 48)
else OUT="$ROOT/results/filter1"; SECS=10; GLIM=(); fi
[ ! -e "$OUT/tasks" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; SM="$ROOT/experiments/SM-0/dev"; E=experiments/FILTER-1

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; free -g | sed -n 2p; python3 --version; } | tee "$OUT/env.txt"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm "$SM" ${GLIM[@]+"${GLIM[@]}"}
N=$(grep -c . "$OUT/tasks/all.jsonl")
[ "$SMOKE" = 1 ] || [ "$N" = 724 ] || { echo "$N tasks, 724 expected"; exit 1; }

step "1 unit gate"
PIDS=(); UNIT_OK=1
for t in Exact.test_level_two_all_arities Exact.test_level_three_and_macros Exact.test_new_operator_needs_nothing Exact.test_cap_stops_the_lookup Recording; do
  python3 -m unittest "tests.test_filter1.$t" > "$OUT/unit_$t.log" 2>&1 & PIDS+=($!)
done
python3 -m unittest tests.test_records tests.test_provenance > "$OUT/unit_records.log" 2>&1 & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || UNIT_OK=0; done
tail -qn 1 "$OUT"/unit_*.log
[ "$UNIT_OK" = 1 ] || { grep -hE -A12 '^(FAIL|ERROR)' "$OUT"/unit_*.log | head -n 60; echo "UNIT GATE FAILED"; exit 1; }

step "2 replay: $N tasks, work $SECS s, $(nproc) workers"
python3 $E/replay.py run "$OUT/rows" --tasks "$OUT/tasks/all.jsonl" --secs "$SECS" --workers "$(nproc)" > "$OUT/replay.log" 2>&1 || { tail -n 30 "$OUT/replay.log"; exit 1; }

step "3 verdict"
RC=0; python3 $E/replay.py verdict "$OUT/rows" --expect "$N" --unit-ok "$UNIT_OK" --smoke "$SMOKE" > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
if [ "$SMOKE" = 1 ] && [ "$RC" = 3 ]; then RC=0; fi
echo "FILTER-1 replay DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
