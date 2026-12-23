#!/usr/bin/env bash
# HIDE-1 (experiments/HIDE-1/PLAN.md, frozen with it): self-made practice; can her own failed search tell what kind of piece
# is missing? The main session launches it on ONE Verda CPU machine (8 vCPU); SMOKE=1 first, in its own folder.
# Archive root = the freeze commit plus staged data (for the transfer check only): data/dev S0A..S3B-io.json (or data/dev9io),
#   data/ext3/dev_native_all.jsonl, data/oracle2_ids.json (ids only). The dev tasks stay in private-hide1/, removed at the end.
# Result: results/hide1(-smoke)/ build.json summary.json transfer.json rows.jsonl env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/hide1-smoke"; B=(--train 8 --unseen 8 --secs 1); TR=(--limit 8 --secs 1)
else OUT="$ROOT/results/hide1"; B=(); TR=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
PRIV="$ROOT/private-hide1"; rm -rf "$PRIV"; mkdir -p "$OUT" "$PRIV"
trap 'rm -rf "$ROOT/private-hide1"' EXIT
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH || true
E=experiments/HIDE-1; A=experiments/AUDIT-FIXES
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; IDS="$ROOT/data/oracle2_ids.json"

step "0 data, native build, unit tests"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
test -f "$IDS" || { echo "missing $IDS"; exit 1; }
python3 $A/gate.py tasks "$PRIV/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev > "$PRIV/tasks.log" 2>&1 || { tail -n 20 "$PRIV/tasks.log"; exit 1; }
[ "$(wc -l < "$PRIV/tasks/all.jsonl")" = 724 ] || { echo "not the 724 development tasks"; exit 1; }
sha256sum "$IO"/S*-io.json "$DEV83" "$IDS" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name' || true; nproc; python3 --version; } > "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_hide1 tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; echo "UNIT TESTS FAILED"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
W="${WORKERS:-$W}"; echo "workers: $W"

step "1 practice: generated tasks, conditions V F G T, features"
python3 $E/hide1.py build --out "$OUT" --workers "$W" ${B[@]+"${B[@]}"} > "$OUT/build.log" 2>&1 \
  || { echo "FAILED: build: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/build.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/build.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/build.log" | cut -c1-400

step "2 models and the frozen rule"
python3 $E/hide1.py fit --out "$OUT" > "$OUT/fit.log" 2>&1 || { tail -n 20 "$OUT/fit.log"; exit 1; }
python3 -I -c "import json; s=json.load(open('$OUT/summary.json')); print('verdict:', json.dumps(s['verdict'])); print('items:', s['items'])"

step "3 transfer check on ORACLE-2's dev592 failures (cannot rescue the main result)"
python3 $E/hide1.py transfer --out "$OUT" --tasks "$PRIV/tasks/all.jsonl" --oracle-ids "$IDS" --workers "$W" ${TR[@]+"${TR[@]}"} > "$OUT/transfer.log" 2>&1 \
  || { echo "FAILED: transfer: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/transfer.log" | tail -n 1 | cut -d: -f1) $(grep -E '^harness fault' "$OUT/transfer.log" | tail -n 1)"; exit 1; }
tail -n 1 "$OUT/transfer.log" | cut -c1-400
echo "HIDE-1 done in $(( ($(date +%s) - T0) / 60 )) min"
