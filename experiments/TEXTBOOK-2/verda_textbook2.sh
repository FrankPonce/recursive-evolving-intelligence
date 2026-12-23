#!/usr/bin/env bash
# TEXTBOOK-2 (rule: experiments/TEXTBOOK-2/PLAN.md): TEXTBOOK-1's PICK6, unchanged, on CTX-1b's F0-F7. Spent custodian material.
# The main session launches it on ONE Verda CPU machine with 8 to 32 vCPU, Ubuntu, root; SMOKE=1 first, in its own folder.
# Archive root = the freeze commit (git archive) plus data/fam: the 16 files F0A-io.json .. F7B-io.json (at any depth; checked by hash).
#   REI's builders never open them. Nothing else to stage; no second tree.
# Usage (archive root): SMOKE=1 bash experiments/TEXTBOOK-2/verda_textbook2.sh ; then the same without SMOKE=1
# Result: results/textbook2(-smoke)/ verdict.md, verdict.json, <arm>.jsonl (ids, flags, counts), run.log. Tasks, raw rows and the
#   runs' own logs stay in private-textbook2/ on the machine, which is removed at the end: collect only results/.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/textbook2-smoke"; SECS=2; LIM=(--limit 32); FLAG=(--smoke)
else OUT="$ROOT/results/textbook2"; SECS=10; LIM=(); FLAG=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
PRIV="$ROOT/private-textbook2"; rm -rf "$ROOT/private-textbook2"; mkdir -p "$OUT" "$PRIV"
trap 'rm -rf "$ROOT/private-textbook2"' EXIT
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
E=experiments/TEXTBOOK-2

step "0 code, data, native build, unit tests"
python3 $E/confirm.py code
python3 $E/confirm.py stage data/fam "$PRIV/tasks" ${LIM[@]+"${LIM[@]}"}
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
REI_BACKEND=native3 python3 -W ignore -m unittest tests.test_textbook tests.test_textbook2 > "$OUT/unit.log" 2>&1 || { grep -E -A15 '^(FAIL|ERROR)' "$OUT/unit.log" | head -n 60; echo "UNIT TESTS FAILED"; exit 1; }
grep -E '^(Ran|OK)' "$OUT/unit.log"

step "1 BASE, PICK6, PLACEBO, work $SECS s, two runs at a time (results do not depend on time)"
W=$(( $(nproc) / 2 )); [ "$W" -ge 1 ] || W=1
run() {   # run NAME TASKS SEED [VARIABLE=VALUE ...]
  local n=$1 f=$2 s=$3; shift 3; local t0; t0=$(date +%s)
  env "$@" PYTHONHASHSEED="$s" python3 experiments/AUDIT-FIXES/unpinned.py "$ROOT" "$PRIV/$n" --tasks "$PRIV/tasks/$f.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W" --no-compile \
    > "$PRIV/$n.log" 2>&1 || { echo "$n FAILED: $(grep -oE '^[A-Za-z_.]*(Error|Exception|Interrupt)' "$PRIV/$n.log" | tail -n 1)"; return 1; }
  echo "[$(mins) min] $n in $(( $(date +%s) - t0 )) s"
}
declare -A LIVE=(); FAILED=0
reap() { local pid=0; wait -n -p pid "${!LIVE[@]}" || FAILED=1; unset "LIVE[$pid]"; }
go() { while [ "${#LIVE[@]}" -ge 2 ]; do reap; done; "$@" & LIVE[$!]=1; }
go run PICK6 all 0 REI_TEXTBOOK=PICK6
go run PLACEBO all 0 REI_TEXTBOOK=PLACEBO
go run BASE all 0
go run PICK6_again again 1 REI_TEXTBOOK=PICK6
while [ "${#LIVE[@]}" -gt 0 ]; do reap; done                                # named PIDs: the tee above never exits by itself
[ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }

step "2 verdict"
EQ=true; python3 $E/confirm.py same "$PRIV" PICK6 PICK6_again || EQ=false
echo "{\"tasks\": $(wc -l < "$PRIV/tasks/all.jsonl"), \"repeat_equal\": $EQ}" > "$OUT/checks.json"
for a in BASE PICK6 PLACEBO; do python3 $E/confirm.py strip "$PRIV" "$a" "$OUT"; done
RC=0; python3 $E/confirm.py final "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "TEXTBOOK-2 DONE in $(mins) min, exit $RC"
exit "$RC"
