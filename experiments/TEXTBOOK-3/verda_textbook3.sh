#!/usr/bin/env bash
# TEXTBOOK-3 (rule: experiments/TEXTBOOK-3/PLAN.md): the textbook after REI's ordinary stages. Taught knowledge, development evidence.
# The main session launches it on ONE Verda CPU machine with 8 vCPU (up to 32 work), Ubuntu, root; SMOKE=1 first, in its own folder.
# Archive root = the freeze commit (git archive) plus staged data, never in git:
#   data/dev S0A..S3B-io.json (or data/dev9io) and data/ext3/dev_native_all.jsonl: the development tasks, as for TEXTBOOK-1
#   data/fam: the 16 files F0A-io.json .. F7B-io.json at any depth, as for TEXTBOOK-2 (checked by hash; spent; REI's builders never open them)
#   Nothing else, and no second tree.
# Usage (archive root): SMOKE=1 bash experiments/TEXTBOOK-3/verda_textbook3.sh ; then the same without SMOKE=1
# Result: results/textbook3(-smoke)/ verdict.md, verdict.json, dev/ f/ timed/ (ids, flags, counts, properties), dev-raw/, run.log. The F tasks, their raw
#   rows and logs stay in private-textbook3/ on the machine, which is removed at the end: collect only results/.
# Exit 0: every check passed, whatever the verdict says.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/textbook3-smoke"; SECS=2; LATE=1.6; LIM=(--limit 32); EVERY=4; FLAG=(--smoke)
else OUT="$ROOT/results/textbook3"; SECS=10; LATE=8; LIM=(); EVERY=6; FLAG=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
PRIV="$ROOT/private-textbook3"; rm -rf "$ROOT/private-textbook3"; mkdir -p "$OUT/dev-raw" "$PRIV/f"
trap 'rm -rf "$ROOT/private-textbook3"' EXIT
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }; step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(mins) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
E=experiments/TEXTBOOK-3; A=experiments/AUDIT-FIXES; RAW="$OUT/dev-raw"
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"

step "0 code, data, native build, unit tests"
python3 $E/check.py code
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
python3 $A/gate.py tasks "$RAW/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
python3 $E/check.py sample "$RAW/tasks/reversed.jsonl" "$RAW/tasks/again.jsonl" 4
python3 $E/check.py sample "$RAW/tasks/all.jsonl" "$RAW/tasks/timed.jsonl" "$EVERY"
python3 experiments/TEXTBOOK-2/confirm.py stage data/fam "$PRIV/f/tasks" ${LIM[@]+"${LIM[@]}"}
if [ "$SMOKE" != 1 ]; then [ "$(wc -l < "$RAW/tasks/all.jsonl")" = 724 ] || { echo "not the 724 development tasks"; exit 1; }; fi
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
PIDS=()
for t in test_textbook test_textbook3 test_textbook3_check; do REI_BACKEND=native3 python3 -W ignore -m unittest "tests.$t" > "$OUT/unit_$t.log" 2>&1 & PIDS+=($!); done
BAD=0; for p in "${PIDS[@]}"; do wait "$p" || BAD=1; done                  # named PIDs: the tee above never exits by itself
grep -h -E '^(Ran|OK|FAILED)' "$OUT"/unit_*.log
[ "$BAD" = 0 ] || { grep -h -E -A15 '^(FAIL|ERROR)' "$OUT"/unit_*.log | head -n 80; echo "UNIT TESTS FAILED"; exit 1; }

step "1 BASE, PICK6, LAST on both sets, work $SECS s, two runs at a time (results do not depend on time)"
W=$(( $(nproc) / 2 )); [ "$W" -ge 1 ] || W=1
run() {   # run FOLDER NAME TASKS SEED [VARIABLE=VALUE ...]
  local d=$1 n=$2 f=$3 s=$4; shift 4; local t0; t0=$(date +%s)
  env "$@" PYTHONHASHSEED="$s" python3 $A/unpinned.py "$ROOT" "$d/$n" --tasks "$d/tasks/$f.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$W" --no-compile \
    > "$d/$n.log" 2>&1 || { echo "$n FAILED: $(grep -oE '^[A-Za-z_.]*(Error|Exception|Interrupt)' "$d/$n.log" | tail -n 1)"; return 1; }
  echo "[$(mins) min] $(basename "$d") $n in $(( $(date +%s) - t0 )) s"
}
declare -A LIVE=(); FAILED=0
reap() { local pid=0; wait -n -p pid "${!LIVE[@]}" || FAILED=1; unset "LIVE[$pid]"; }
go() { while [ "${#LIVE[@]}" -ge 2 ]; do reap; done; "$@" & LIVE[$!]=1; }
all() { while [ "${#LIVE[@]}" -gt 0 ]; do reap; done; [ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }; }
P6=(REI_TEXTBOOK=PICK6 REI_TEXTBOOK_PLACE=first); LA=(REI_TEXTBOOK=PICK6 REI_TEXTBOOK_PLACE=last)
for d in "$RAW" "$PRIV/f"; do
  go run "$d" PICK6 all 0 "${P6[@]}"
  go run "$d" LAST all 0 "${LA[@]}"
  go run "$d" BASE all 0
  go run "$d" LAST_again again 1 "${LA[@]}"
done
all

step "2 where the time goes: one run at a time, clocks inside, then one call from Rust into Python"
for a in BASE PICK6 LAST; do
  case $a in BASE) V=();; PICK6) V=("${P6[@]}" REI_TEXTBOOK_TIMES=1);; LAST) V=("${LA[@]}" REI_TEXTBOOK_TIMES=1);; esac
  mkdir -p "$OUT/timed-raw/tasks"; cp "$RAW/tasks/timed.jsonl" "$OUT/timed-raw/tasks/"
  go run "$OUT/timed-raw" "$a" timed 0 ${V[@]+"${V[@]}"}; all
  python3 $E/check.py strip "$OUT/timed-raw" "$RAW/tasks/timed.jsonl" "$a" "$OUT/timed"
done
python3 $E/check.py handover | tail -n 1 | tee "$OUT/handover.json"

step "3 verdict"
part() {  # part FOLDER SET: the checks that need the raw rows, then the stripped rows
  local d=$1 s=$2 id=true eq=true a
  python3 $E/check.py identity "$d" BASE LAST --late "$LATE" >&2 || id=false
  python3 $E/check.py same "$d" LAST LAST_again >&2 || eq=false
  for a in BASE PICK6 LAST; do python3 $E/check.py strip "$d" "$d/tasks/all.jsonl" "$a" "$OUT/$s" >&2; done
  echo "\"$s\": {\"tasks\": $(wc -l < "$d/tasks/all.jsonl"), \"identity\": $id, \"repeat\": $eq}"
}
DEV=$(part "$RAW" dev); FAM=$(part "$PRIV/f" f); echo "{$DEV, $FAM}" > "$OUT/checks.json"
RC=0; python3 $E/check.py final "$OUT" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "TEXTBOOK-3 DONE in $(mins) min, exit $RC"
exit "$RC"
