#!/usr/bin/env bash
# CARRY-0 (experiments/CARRY-0/PLAN.md, frozen with it): piece-first search alone with PICK6's six textbook functions as the
# entries, on the 724's tasks that PICK6 leaves without a right answer. The main session launches it on ONE Verda CPU
# machine (8 vCPU); SMOKE=1 first, in its own folder.
# Archive root = the freeze commit plus staged data, as for TEXTBOOK-3: data/dev S0A..S3B-io.json (or data/dev9io) and
#   data/ext3/dev_native_all.jsonl. The runner reads the tasks; they stay in private-carry0/, removed at the end.
# Result: results/carry0(-smoke)/ summary.json rows.jsonl (ids, flags, counts) env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/carry0-smoke"; RUN=(--limit 16 --budgets 0.2,0.4)
else OUT="$ROOT/results/carry0"; RUN=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
PRIV="$ROOT/private-carry0"; rm -rf "$PRIV"; mkdir -p "$OUT" "$PRIV"
trap 'rm -rf "$ROOT/private-carry0"' EXIT
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH || true
E=experiments/CARRY-0; A=experiments/AUDIT-FIXES
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"

step "0 data, native build, unit tests"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
python3 $A/gate.py tasks "$PRIV/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev > "$PRIV/tasks.log" 2>&1 || { tail -n 20 "$PRIV/tasks.log"; exit 1; }
[ "$(wc -l < "$PRIV/tasks/all.jsonl")" = 724 ] || { echo "not the 724 development tasks"; exit 1; }
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_carry0 tests.test_piece_first tests.test_component1 tests.test_provenance > "$OUT/unit.log" 2>&1 \
  || { tail -n 30 "$OUT/unit.log"; echo "UNIT TESTS FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"

step "1 the stage alone on the targets (two budgets, name filter as measured and fixed)"
python3 $E/carry0.py run --tasks "$PRIV/tasks/all.jsonl" --out "$OUT" --workers "$W" ${RUN[@]+"${RUN[@]}"} > "$OUT/carry0.log" 2>&1 \
  || { echo "FAILED: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/carry0.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/carry0.log" | tail -n 1)"; exit 1; }
python3 -I -c "import json; s=json.load(open('$OUT/summary.json')); print('kill:', s['kill']['verdict'], 'best net', s['kill']['best_net'], '| fix best net', s['fix_best_net'])"
echo "CARRY-0 done in $(( ($(date +%s) - T0) / 60 )) min"
