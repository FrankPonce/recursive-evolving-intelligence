#!/usr/bin/env bash
# CURRICULUM-2b (experiments/CURRICULUM-2b/PLAN.md). Launched by the main session on Verda. SMOKE=1 first: invented smoke material,
# its own folder, no number of the check. Then without SMOKE: harm check (dev592, dev83, SM55) and benefit check (48 invented problems).
# Staged outside the archive:
#   C2_STATE   folder with learned-TAUGHT.json and learned-PLACEBO.json of CURRICULUM-2's full run (they hold learned rules: not in git)
#   data/dev (or data/dev9io) S*-io.json; data/ext3/dev_native_all.jsonl; SM55 is in the repository
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/curriculum2b; LIM=0; SECS=10; LSECS=30; SM=()
D=experiments/CURRICULUM-2b; PROBLEMS=$D/problems.jsonl
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/curriculum2b-smoke; LIM=8; SECS=2; LSECS=10; SM=(--smoke); PROBLEMS=tests/data/curriculum2-problems.jsonl; fi
: "${C2_STATE:?}"
[ ! -e "$OUT/summary.json" ] && ! ls "$OUT"/*-w*.jsonl > /dev/null 2>&1 || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset OMP_NUM_THREADS || true
export LC_ALL=C REI_LIMITS=seq-8192
RUN="python3 -I $D/run.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SMIO=experiments/SM-0/dev

step "0 material"
want() { local h; h=$(sha256sum "$1" | cut -d' ' -f1); echo "$h  $(basename "$1")" | tee -a "$OUT/data_sha256.txt"; [ "$h" = "$2" ] || { echo "$1: want sha256 $2"; exit 1; }; }
: > "$OUT/data_sha256.txt"
want "$C2_STATE/learned-TAUGHT.json" 9325923ec1162c23724a01232da8b3de012ad24887b67f9cb278b695fdcf732d
want "$C2_STATE/learned-PLACEBO.json" 502a9b93de2bf4067f3e04a05788d90b59642e97c7668a2bf32f94ca3516e724
want "$DEV83" d7df1dbaeeab1daf4b703695735cd27c556904c8d6f211cadd2b9db11433da0a
want $D/problems.jsonl 2e3388303f9754cf688d26f69a8a445504d0b58f706ccc16462c749497752dad
IOSUM=(88e6da94da728dd0c6416a36a75c0bd73421d97339a0ac0cee80100ceb9924a1 83c2555f05f458c3a7de85d22785d7d5576f752b8fc2b300e9c1f5ad9c9eef18 bb806864066653d9a3f7a8f5b9101a6fabe0eb43e42850a6741ebaea4844e3c0 946ac95419f5667f0aa4215730f4ade5de8482328fb685e1d89d2305b166facc b26f4dd1fb4766c352074e381711012f4c1217de6cda2776d4ef13c1b2c88704 8322d077bd874c8c64b3192b102ffd040546dac10e9f4cdcaddcb6fffdebc5a4 b997d32e4f0ce93f783cc50dfbe830e671076b69a10a5727d931085920bc6c56 b36f3fb91b11355e486ca821dee96b8dd40e1db4ac213a988e5fdab21ffe1a6f )
i=0; for s in S0A S0B S1A S1B S2A S2B S3A S3B; do want "$IO/$s-io.json" "${IOSUM[$i]}"; i=$((i+1)); done
[ "$(cat $D/lessons/*.json | sha256sum | cut -d' ' -f1)" = 8b50f0fa5a0deef173b27c48d9fe88975d1696335aae3d07aa167e67784637fa ] || { echo "invented lessons differ"; exit 1; }
sha256sum "$SMIO"/SM0-*-io.json >> "$OUT/data_sha256.txt"
python3 $D/check_problems.py $D/problems.jsonl --syllabus $D/SYLLABUS.json > "$OUT/problems_check.log" || { tail "$OUT/problems_check.log"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || git rev-parse HEAD; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
GATE=(
  "tests.test_curriculum2b tests.test_curriculum2_format tests.test_runinfo tests.test_backend"
  "tests.test_curriculum2_learn"
  "tests.test_argcompose tests.test_cs1 tests.test_seqtypes tests.test_to_python tests.test_multihyp"
  "tests.test_lang_str tests.test_profiles tests.test_import_order tests.test_solver"
  "tests.test_exam_independence tests.test_arm_isolation tests.test_meta1"
)
PIDS=(); BAD=0
for i in "${!GATE[@]}"; do python3 -m unittest ${GATE[$i]} > "$OUT/unit-$i.log" 2>&1 & PIDS+=($!); done
for i in "${!GATE[@]}"; do      # each part is waited for by its own PID
  if wait "${PIDS[$i]}"; then grep -E "^(Ran|OK)" "$OUT/unit-$i.log"; else BAD=1; echo "unit gate part $i FAILED"; tail -n 30 "$OUT/unit-$i.log"; fi
done
[ "$BAD" = 0 ] || exit 1
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers: $W"

run() {   # name, then the command: background, waited for by its own PID
  local name=$1; shift
  "$@" > "$OUT/$name.log" 2>&1 &
  local pid=$!
  wait "$pid" || { echo "$name FAILED"; tail -n 25 "$OUT/$name.log"; exit 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $(tail -n 1 "$OUT/$name.log")"
}
step "2 the eleven invented lessons"
run learn $RUN learn "$OUT" --lessons $D/lessons --lesson-secs "$LSECS"
cat "$OUT/learn.log"
HARM=(--state-lessons "$C2_STATE/learned-TAUGHT.json" --state-placebo "$C2_STATE/learned-PLACEBO.json" --secs "$SECS" --workers "$W" --limit "$LIM" --pin)
step "3 benefit check: invented problems, work ${SECS} s"
run invented $RUN solve "$OUT" --set invented --tests "$PROBLEMS" --state-invented "$OUT/learned-INVENTED.json" --secs "$SECS" --workers "$W" --pin
step "4 harm check: SM55, dev83, dev592"
run sm55 $RUN solve "$OUT" --set sm55 --io-dir "$SMIO" --io-glob 'SM0-*-io.json' "${HARM[@]}"
run dev83 $RUN solve "$OUT" --set dev83 --tests "$DEV83" "${HARM[@]}"
run dev592 $RUN solve "$OUT" --set dev592 --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' "${HARM[@]}"
step "5 verdict"
RC=0; python3 -I $D/summary.py "$OUT" ${SM[@]+"${SM[@]}"} > "$OUT/summary.log" || RC=$?
cat "$OUT/summary.log"
[ "$RC" = 0 ] || [ "$RC" = 3 ] || exit "$RC"          # 3 = a check failed, which is a result
echo "CURRICULUM-2b DONE in $(( ($(date +%s) - T0) / 60 )) min"
