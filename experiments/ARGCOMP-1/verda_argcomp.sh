#!/usr/bin/env bash
# ARGCOMP-1 development run (2026-12-22): argument-preserving composition, six arms (BASE, FIXED, TAUGHT, each with and
# without +AC) at work 10 s on the frozen fresh tasks (experiments/ARGCOMP-1/tasks/eval.jsonl), plus the same arms on
# CS-1's tasks (descriptive). Frozen rule: experiments/ARGCOMP-1/PREREG.md. Main session launches on Verda; SMOKE=1 first
# (3 tasks per set, work 2 s). Reads only repository files. Steps (results/argcomp/):
#   1 native build; unit gate
#   2 run.py on the fresh tasks (six arms; one worker per physical core, at most 14)
#   3 summary.py (frozen decision), export.py (standalone Python on hidden + scaling)
#   4 run.py + summary.py on CS-1's tasks (descriptive)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/argcomp; [ "${SMOKE:-0}" = 1 ] && OUT=results/argcomp-smoke; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
LIM=0; [ "${SMOKE:-0}" = 1 ] && LIM=3
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=2
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true

step "0 material"
sha256sum experiments/ARGCOMP-1/tasks/eval.jsonl experiments/CS-1/tasks/eval.jsonl experiments/CS-1/lesson_rolling.json \
  experiments/CS-1/fixed_procedure.json | tee "$OUT/data_sha256.txt"
grep -q 76b1b16b2a2c1e1e22ba08a68ded633f557d9ce20ca605909c2fe7bf8e030c07 "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_argcompose tests.test_cs1 tests.test_seqtypes tests.test_lang_str tests.test_to_python \
  tests.test_profiles tests.test_import_order > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
[ "$W" -gt 14 ] && W=14
echo "workers: $W"

step "2 fresh tasks, six arms, work ${SECS} s"
python3 -I experiments/ARGCOMP-1/run.py "$OUT/fresh" --secs "$SECS" --workers "$W" --limit "$LIM" > "$OUT/fresh.log" 2>&1 &
P1=$!; wait $P1; tail -n 3 "$OUT/fresh.log"

step "3 summary (frozen decision) and export"
python3 -I experiments/ARGCOMP-1/summary.py "$OUT/fresh" | tail -n 70
python3 -I experiments/ARGCOMP-1/export.py "$OUT/fresh" > "$OUT/export.log" 2>&1 &
P2=$!; wait $P2; tail -n 1 "$OUT/export.log"

step "4 CS-1 tasks, six arms (descriptive)"
python3 -I experiments/ARGCOMP-1/run.py "$OUT/cs1" --tasks experiments/CS-1/tasks/eval.jsonl --secs "$SECS" --workers "$W" --limit "$LIM" > "$OUT/cs1.log" 2>&1 &
P3=$!; wait $P3; tail -n 3 "$OUT/cs1.log"
python3 -I experiments/ARGCOMP-1/summary.py "$OUT/cs1" | tail -n 40
echo "ARGCOMP-1 DONE in $(( ($(date +%s) - T0) / 60 )) min"
