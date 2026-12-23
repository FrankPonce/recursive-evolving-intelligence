#!/usr/bin/env bash
# CURRICULUM-2 (experiments/CURRICULUM-2/PLAN.md). Launched by the main session on Verda. SMOKE=1 first: invented lessons and problems only.
#   STAGE=slice   four lessons, learning and the fresh-input check; no test problem, no dev592
#   STAGE=full    everything (needs C2_PLACEBO and C2_TESTS)
# Staged outside the archive and named by the environment:
#   C2_LESSONS  learner views (16 files)      C2_FULL     the full lessons with the hidden rules, read by fresh.py only
#   C2_PLACEBO  full placebo lessons          C2_TESTS    the frozen problems      data/dev/S*-io.json  dev592
# Do not fetch $OUT/private (programs), the test file or C2_FULL.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/curriculum2; LIM=0; SECS=10; LSECS=30; DLIM=0
if [ "${SMOKE:-0}" = 1 ]; then
  OUT=results/curriculum2-smoke; SECS=2; LSECS=2; DLIM=8
  C2_LESSONS=experiments/CURRICULUM-2/example/lessons; C2_FULL=$C2_LESSONS; C2_PLACEBO=tests/data/curriculum2
  C2_TESTS=tests/data/curriculum2-problems.jsonl; STAGE=full
fi
case "${STAGE:?set STAGE=slice or STAGE=full}" in slice|full) ;; *) echo "bad STAGE"; exit 1;; esac
[ "$STAGE" = slice ] && OUT=$OUT-slice
: "${C2_LESSONS:?}" "${C2_FULL:?}"
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS || true
D=experiments/CURRICULUM-2; RUN="python3 -I $D/run.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io

step "0 material"
export LC_ALL=C
digest() { cat "$1"/*.json | sha256sum | cut -d' ' -f1; }     # over the files in name order
echo "lessons (learner view) $(digest "$C2_LESSONS")" | tee "$OUT/data_sha256.txt"
echo "lessons (full) $(digest "$C2_FULL")" | tee -a "$OUT/data_sha256.txt"
want() {   # name, hash found, hash in PLAN.md section 1; the smoke uses invented material
  [ "${SMOKE:-0}" = 1 ] || [ "$2" = "$3" ] || { echo "$1: sha256 $2, want $3"; exit 1; }
}
want "lessons (learner view)" "$(digest "$C2_LESSONS")" bdffc989d1d868139e65bb6d4e5665f0330a1a2fd4c45f048312782fa6e0b302
want "lessons (full)" "$(digest "$C2_FULL")" 7ecce9bf99e80c238d65df5df1a3a5adf1970c07cf0e4bac5f25cdcc1ae6c123
if [ "$STAGE" = full ]; then
  for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
  echo "placebo lessons $(digest "${C2_PLACEBO:?}")" | tee -a "$OUT/data_sha256.txt"
  sha256sum "$IO"/S*-io.json "${C2_TESTS:?}" | tee -a "$OUT/data_sha256.txt"
  want "placebo lessons" "$(digest "$C2_PLACEBO")" b1b8a27711069e09c75a09cb69a7c5add8771aba0a49c5803ebc093b4425a44d
  want "test problems" "$(sha256sum "$C2_TESTS" | cut -d' ' -f1)" 4adce7bedc46e92e65498cfa900212d017947a04eb36b22cc3a2be71bbe6da3d
fi
if [ "${SMOKE:-0}" != 1 ] && [ "$STAGE" = full ]; then
  N=$(ls "$C2_PLACEBO"/*.json | wc -l); [ "$N" = 16 ] || { echo "placebo lessons: $N, want 16"; exit 1; }
  python3 -I $D/check_lessons.py "$C2_PLACEBO"
  python3 -I $D/check_tests.py "$C2_TESTS" --syllabus $D/SYLLABUS.json
fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
GATE=(
  "tests.test_curriculum2_format tests.test_curriculum2_learn"
  "tests.test_argcompose tests.test_cs1 tests.test_seqtypes tests.test_to_python"
  "tests.test_lang_str tests.test_profiles tests.test_import_order"
  "tests.test_exam_independence tests.test_backend tests.test_runinfo tests.test_arm_isolation"
)
PIDS=(); BAD=0
for i in "${!GATE[@]}"; do
  python3 -m unittest --durations 5 ${GATE[$i]} > "$OUT/unit-$i.log" 2>&1 &
  PIDS+=($!)
done
for i in "${!GATE[@]}"; do      # every part is waited for by its own PID, so no failure is lost and none is left running
  if wait "${PIDS[$i]}"; then grep -E "^(Ran|OK)" "$OUT/unit-$i.log"; else BAD=1; echo "unit gate part $i FAILED"; tail -n 30 "$OUT/unit-$i.log"; fi
done
[ "$BAD" = 0 ] || exit 1
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers: $W"

run() {   # name, then the arguments: background and wait on its own PID
  local name=$1; shift
  "$@" > "$OUT/$name.log" 2>&1 &
  local pid=$!
  wait "$pid" || { echo "$name FAILED"; tail -n 25 "$OUT/$name.log"; exit 1; }
  tail -n 2 "$OUT/$name.log"
}
step "2 lessons"
if [ "$STAGE" = slice ]; then
  run learn $RUN learn "$OUT" --lessons "$C2_LESSONS" --lesson-secs "$LSECS" --arms TAUGHT --only count-value,running-totals,max-with-position,window-totals
  run fresh python3 -I $D/fresh.py "$C2_FULL" "$OUT/learned-TAUGHT.json"
  cat "$OUT/learn.log"; echo "CURRICULUM-2 SLICE DONE"; exit 0
fi
run learn $RUN learn "$OUT" --lessons "$C2_LESSONS" --placebo "$C2_PLACEBO" --lesson-secs "$LSECS"
for arm in TAUGHT EXAMPLES; do run fresh-$arm python3 -I $D/fresh.py "$C2_FULL" "$OUT/learned-$arm.json"; done
run fresh-PLACEBO python3 -I $D/fresh.py "$C2_PLACEBO" "$OUT/learned-PLACEBO.json"
step "3 test problems, four arms, work ${SECS} s"
run test $RUN solve "$OUT" --tests "$C2_TESTS" --name test --secs "$SECS" --workers "$W" --pin
step "4 dev592: BASE, BASE+STAGE (identity), TAUGHT"
run dev592 $RUN solve "$OUT" --io-dir "$IO" --name dev592 --secs "$SECS" --workers "$W" --arms BASE,BASE+STAGE,TAUGHT --limit "$DLIM" --pin
step "5 summary"
python3 -I $D/summary.py "$OUT" > "$OUT/summary.log"; head -n 40 "$OUT/summary.log"
echo "CURRICULUM-2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
