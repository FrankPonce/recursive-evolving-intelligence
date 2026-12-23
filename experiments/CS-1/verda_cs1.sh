#!/usr/bin/env bash
# CS-1 development run (2026-12-21): the rolling-sums lesson, three arms (BASE, FIXED, TAUGHT) at equal solve budgets on
# the frozen evaluation tasks (experiments/CS-1/tasks/eval.jsonl). Frozen rule: experiments/CS-1/PREREG.md.
# Main session launches on a Verda CPU machine; SMOKE=1 first (3 tasks, work 2 s). Everything it reads is in the
# repository (no staged data). Steps (results/cs1/):
#   1 native build; unit gate
#   2 run.py: three arms, work 10 s, one worker per physical core (each worker runs the lesson once; worker 0 records it)
#   3 summary.py (the frozen decision), export.py (standalone Python on the hidden cases), trace.py (before / after)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/cs1; [ "${SMOKE:-0}" = 1 ] && OUT=results/cs1-smoke; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
LIM=0; [ "${SMOKE:-0}" = 1 ] && LIM=3
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=2
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 material"
sha256sum experiments/CS-1/tasks/eval.jsonl experiments/CS-1/lesson_rolling.json experiments/CS-1/fixed_procedure.json | tee "$OUT/data_sha256.txt"
grep -q 90a0ae17ab412a915f0cc9a0bb55dfd89ce6b92931599792c16d129586e8d622 "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_cs1 tests.test_seqtypes tests.test_lang_str tests.test_to_python tests.test_profiles \
  tests.test_import_order > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
[ "$W" -gt 15 ] && W=15
echo "workers: $W"

step "2 three arms, work ${SECS} s"
python3 -I experiments/CS-1/run.py "$OUT" --secs "$SECS" --workers "$W" --limit "$LIM" > "$OUT/arms.log" 2>&1 &
P1=$!; wait $P1; tail -n 3 "$OUT/arms.log"

step "3 summary, export, trace"
python3 -I experiments/CS-1/summary.py "$OUT" | tail -n 60
python3 -I experiments/CS-1/export.py "$OUT" > "$OUT/export.log" 2>&1 &
P2=$!; wait $P2; tail -n 1 "$OUT/export.log"
python3 -I experiments/CS-1/trace.py "$OUT" --task cs1-C-count0 --secs "$SECS" > "$OUT/trace.log" 2>&1 &
P3=$!; wait $P3; tail -n 5 "$OUT/trace.log"
echo "CS-1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
