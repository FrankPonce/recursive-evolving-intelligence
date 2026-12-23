#!/usr/bin/env bash
# RULE-CHECK step 1 on the 11 invented lessons, CURRICULUM-2's 16 and its 16 placebo lessons, one process per lesson. Launched by the main
# session; SMOKE=1 first (three invented lessons, little extra work, nothing staged). Prints and writes counts only: no rule, case or input.
# ONLY_INVENTED=1: the 11 invented lessons alone, nothing staged. JOBS: processes at once (default: all cores).
# Staged outside the archive, named by the environment (as for CURRICULUM-2):
#   C2_LESSONS  learner views (16 files)     C2_FULL  the full lessons, read for right / wrong counts only     C2_PLACEBO  full placebo lessons
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/rule-check; EXTRA=600; SETS=(invented lessons placebo); SYL=experiments/CURRICULUM-2/SYLLABUS.json; JOBS=${JOBS:-$(nproc)}; INV=experiments/CURRICULUM-2b/lessons
PICK=("$INV"/*.json)
if [ "${SMOKE:-0}" = 1 ]; then
  OUT=results/rule-check-smoke; EXTRA=20; SETS=(invented); PICK=("$INV"/{floor-root,halving-steps,walk-top}.json)
elif [ "${ONLY_INVENTED:-0}" = 1 ]; then OUT=results/rule-check-invented; SETS=(invented)
else : "${C2_LESSONS:?}" "${C2_FULL:?}" "${C2_PLACEBO:?}"; fi
[ ! -e "$OUT/each" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT/each"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s)
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
export LC_ALL=C REI_LIMITS=seq-8192 OMP_NUM_THREADS=1
digest() { cat "$1"/*.json | sha256sum | cut -d' ' -f1; }
want() { echo "$1 $2" | tee -a "$OUT/data_sha256.txt"; [ "$2" = "$3" ] || { echo "$1: want $3"; exit 1; }; }
if [ "${#SETS[@]}" = 3 ]; then
  want "lessons (learner view)" "$(digest "$C2_LESSONS")" bdffc989d1d868139e65bb6d4e5665f0330a1a2fd4c45f048312782fa6e0b302
  want "lessons (full)" "$(digest "$C2_FULL")" 7ecce9bf99e80c238d65df5df1a3a5adf1970c07cf0e4bac5f25cdcc1ae6c123
  want "placebo lessons" "$(digest "$C2_PLACEBO")" b1b8a27711069e09c75a09cb69a7c5add8771aba0a49c5803ebc093b4425a44d
fi
{ cat .git_archival.txt 2>/dev/null || git rev-parse HEAD; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_rule_check > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
one() {  # set, lesson id, learner folder, full folder, syllabus or -
  local sy=(); [ "$5" = - ] || sy=(--syllabus "$5")
  timeout 3h python3 -I experiments/RULE-CHECK/standing.py "$OUT/each/$1.$2.json" --lessons "$3" --full "$4" ${sy[@]+"${sy[@]}"} --extra "$EXTRA" --only "$2" \
    > "$OUT/each/$1.$2.log" 2>&1 && echo "$1 $2 done" || { echo "$1 $2 FAILED (exit $?)"; return 1; }
}
export -f one; export OUT EXTRA
list() {
  local s f
  for s in "${SETS[@]}"; do case $s in
    invented) for f in "${PICK[@]}"; do printf '%s\0' invented "$(basename "$f" .json)" "$INV" "$INV" -; done;;
    lessons) for f in "$C2_LESSONS"/*.json; do printf '%s\0' lessons "$(basename "$f" .json)" "$C2_LESSONS" "$C2_FULL" "$SYL"; done;;
    placebo) for f in "$C2_PLACEBO"/*.json; do printf '%s\0' placebo "$(basename "$f" .json)" "$C2_PLACEBO" "$C2_PLACEBO" -; done;;
  esac; done
}
BAD=0; list | xargs -0 -n 5 -P "$JOBS" bash -c 'one "$@"' _ || BAD=1
python3 -I experiments/RULE-CHECK/summary.py "$OUT/each" "$OUT/summary.json"
[ "$BAD" = 0 ] || { echo "a lesson FAILED: see $OUT/each/*.log (its finished settings are in the summary)"; exit 1; }
echo "RULE-CHECK DONE in $(( ($(date +%s) - T0) / 60 )) min"
