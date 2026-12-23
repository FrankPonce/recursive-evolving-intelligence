#!/usr/bin/env bash
# TEXTBOOK-1 (rule: experiments/TEXTBOOK-1/PLAN.md). Taught knowledge, development evidence. Development material only.
# The main session launches it on ONE Verda CPU machine with 16 vCPU, Ubuntu, root; SMOKE=1 first, in its own folder.
# Archive root = the freeze commit (git archive) plus staged data, never in git: data/dev S0A..S3B-io.json,
#   data/ext3/dev_native_all.jsonl, and the custodian's data/textbook1/ceiling.json for CEILING (checked by hash; dev592 only;
#   never opened by REI's builders).
#   Without that file CEILING is left out and the verdict says so; the full run then needs NO_CEILING=1.
# BASE = unpacked git archive of main b768838, required (off must equal it row for row). Checked by hash.
# Usage (archive root): SMOKE=1 BASE=/path/to/main bash experiments/TEXTBOOK-1/verda_textbook.sh ; then the same without SMOKE=1
# Result: results/textbook1(-smoke)/ verdict.md, verdict.json, run.log. Exit 0: every check passed (whatever the verdict says).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
: "${BASE:?BASE=/path/to/unpacked main b768838 is required}"; BASE="$(cd "$BASE" && pwd)"
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/textbook1-smoke"; SECS=2; LIM=(--limit 24); FLAG=(--smoke)
else OUT="$ROOT/results/textbook1"; SECS=10; LIM=(); FLAG=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; MARKS="$ROOT/data/textbook1/ceiling.json"; E=experiments/TEXTBOOK-1; A=experiments/AUDIT-FIXES

MARKS_SHA=5f9e47aac72afafa50f131c94d4eef189446f7a009cbd201a5f1e9d3b1c07f49

step "0 data, trees, native builds"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
RUN=(ALL50 PICK6 PLACEBO)
if [ -f "$MARKS" ]; then echo "$MARKS_SHA  $MARKS" | sha256sum -c --quiet || { echo "$MARKS is not the custodian's file"; exit 1; }; RUN+=(CEILING)
elif [ "$SMOKE" = 1 ] || [ "${NO_CEILING:-0}" = 1 ]; then echo "NOTE: no $MARKS: CEILING is left out"
else echo "missing $MARKS (NO_CEILING=1 runs without it)"; exit 1; fi
sha256sum "$IO"/S*-io.json "$DEV83" $E/textbook.py > "$OUT/data_sha256.txt"; [ ! -f "$MARKS" ] || sha256sum "$MARKS" >> "$OUT/data_sha256.txt"
python3 $E/verdict.py tree "$BASE" 6ac6ddf0ddf86b718175f7e8b135b7ec91ea87856b79a7984d097886980d80e9 || { echo "BASE is not main b768838"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh) > "$OUT/native_build_main.log" 2>&1 || { tail -n 40 "$OUT/native_build_main.log"; exit 1; }
python3 $A/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
python3 $E/verdict.py dev592 "$OUT/tasks"
[ ! -f "$MARKS" ] || python3 $E/verdict.py marks "$MARKS" "$OUT/tasks/dev592.jsonl" || exit 1

step "1 unit tests, native3 and python"
PIDS=()
for b in native3 python; do REI_BACKEND=$b python3 -m unittest tests.test_textbook > "$OUT/unit_$b.log" 2>&1 & PIDS+=($!); done
BAD=0; for p in "${PIDS[@]}"; do wait "$p" || BAD=1; done                  # named PIDs: the tee above never exits by itself
tail -n 1 "$OUT/unit_native3.log" "$OUT/unit_python.log"
[ "$BAD" = 0 ] || { grep -h -E -A15 '^(FAIL|ERROR)' "$OUT"/unit_*.log | head -n 80; echo "UNIT TESTS FAILED"; exit 1; }

step "2 the arms, work $SECS s, two runs at a time (results do not depend on time)"
W=$(( $(nproc) / 2 )); [ "$W" -ge 1 ] || W=1
run() {   # run TREE NAME TASKS SEED [VARIABLE=VALUE ...]
  local t=$1 n=$2 f=$3 s=$4; shift 4; local t0; t0=$(date +%s)
  env "$@" PYTHONHASHSEED="$s" python3 $A/unpinned.py "$t" "$OUT/$n" --tasks "$OUT/tasks/$f.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W" --no-compile \
    > "$OUT/$n.log" 2>&1 || { echo "$n FAILED"; tail -n 15 "$OUT/$n.log"; return 1; }
  echo "[$(mins) min] $n in $(( $(date +%s) - t0 )) s: $(tail -n 1 "$OUT/$n.log" | cut -c1-160)"
}
declare -A LIVE=(); FAILED=0
reap() { local pid=0; wait -n -p pid "${!LIVE[@]}" || FAILED=1; unset "LIVE[$pid]"; }
go() { while [ "${#LIVE[@]}" -ge 2 ]; do reap; done; "$@" & LIVE[$!]=1; }
go run "$BASE" MAIN all 0
go run "$ROOT" BASE all 0
for a in "${RUN[@]}"; do f=all; [ "$a" != CEILING ] || f=dev592; go run "$ROOT" "$a" "$f" 0 REI_TEXTBOOK="$a" REI_TEXTBOOK_FILE="$MARKS"; done
go run "$ROOT" PICK6_again reversed 1 REI_TEXTBOOK=PICK6
while [ "${#LIVE[@]}" -gt 0 ]; do reap; done
[ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }

step "3 verdict"
RC=0; python3 $E/verdict.py final "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "TEXTBOOK-1 DONE in $(mins) min, exit $RC"
exit "$RC"
