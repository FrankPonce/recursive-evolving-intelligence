#!/usr/bin/env bash
# Audit fixes: Gate 0 on both default profiles (O9) and the scoreboard before and after the exam fix (D6). Rule: RULE.md.
# Development material only. The main session launches it on a Verda CPU machine; SMOKE=1 first, in its own folder.
# Archive root = claude/audit-fixes plus staged data (as experiments/SEQ-DEFAULT/verda_seq_screen.sh): data/dev (or
# data/dev9io) S0A..S3B-io.json, data/ext3/dev_native_all.jsonl. BASE = unpacked main af68c25 (git archive), REQUIRED.
# Usage (archive root): SMOKE=1 BASE=... bash experiments/AUDIT-FIXES/verda_audit_fixes.sh ; then without SMOKE
# Expected on Turin 16V (8 cores, 16 threads): smoke about 10 min, full about 1 to 1.5 h, most of it the lifelong gate.
#   Basis: past work-10 s runs took 430 to 950 worker-seconds for dev592, about 80 for dev83 and 60 for SM55, so one pass over
#   the 724 tasks is about 10 to 20 min on one worker; the lifelong part is an estimate only (about 600 solves per run).
# Results: results/audit-fixes-smoke/ and results/audit-fixes/ (verdict.md). A folder that already has rows is refused.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${BASE:?BASE=/path/to/unpacked main af68c25 is required}"; BASE="$(cd "$BASE" && pwd)"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/audit-fixes-smoke"; SECS=1; LIM=(--limit 6); GLIM=(--limit 16); LIFE=(--streams 2 --sessions 4 --limit 1 --secs 1); VF=(--smoke)
else
  OUT="$ROOT/results/audit-fixes"; SECS=10; LIM=(); GLIM=(); LIFE=(--streams 8 --sessions 4 --limit 4 --secs 10); VF=()
fi
[ ! -e "$OUT/verdict.md" ] && [ ! -e "$OUT/tasks" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
export REI_LIMITS=seq-8192
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; SM="$ROOT/experiments/SM-0/dev"; ARM=NEW+ALL+M2r+W2; A=experiments/AUDIT-FIXES

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
# rei/solver.py of af68c25: an archive that old does not carry its commit
echo "e340986d4d44c19b48847346fbf9244dacb8f01ff8f38db9f02c5e462bd4ac7d  $BASE/rei/solver.py" | sha256sum -c - || { echo "BASE is not main af68c25"; exit 1; }
grep -q BANK_ATTRS rei/solver.py
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt; lscpu | grep 'Model name'; nproc; free -g | sed -n 2p; python3 --version; } | tee "$OUT/env.txt"

step "1 without a build: one loud line, native tests skip with a reason"
NATIVE_TESTS="tests.test_backend tests.test_big_units tests.test_build_table tests.test_native_after_work_mode tests.test_parallel_batch tests.test_seq_limits tests.test_seqops_native tests.test_v7"
if [ ! -e native/rei_native/target/pyimport ]; then
  python3 -m unittest -v $NATIVE_TESTS > "$OUT/unit_nobuild.log" 2>&1 || { tail -n 30 "$OUT/unit_nobuild.log"; echo "TESTS FAIL WITHOUT A BUILD"; exit 1; }
  grep -c "skipped 'no native build" "$OUT/unit_nobuild.log"; tail -n 1 "$OUT/unit_nobuild.log"
else echo "already built (after the smoke): step skipped"; fi

step "2 native builds and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_base.log" 2>&1) || { tail -n 40 "$OUT/native_build_base.log"; exit 1; }
PIDS=()
python3 -m unittest $NATIVE_TESTS tests.test_runinfo > "$OUT/unit_native.log" 2>&1 & PIDS+=($!)
python3 -m unittest tests.test_exam_independence tests.test_meta1 tests.test_arm_isolation > "$OUT/unit_exam.log" 2>&1 & PIDS+=($!)
python3 -m unittest tests.test_records tests.test_phase_accounting tests.test_portfolio_pool_bank tests.test_portfolio tests.test_work tests.test_solver tests.test_provenance > "$OUT/unit_rest.log" 2>&1 & PIDS+=($!)
UNIT_OK=1; for p in "${PIDS[@]}"; do wait "$p" || UNIT_OK=0; done
for f in native exam rest; do echo "$f: $(tail -n 1 "$OUT/unit_$f.log")"; done
[ "$UNIT_OK" = 1 ] || { grep -hE -A12 '^(FAIL|ERROR)' "$OUT"/unit_*.log | head -n 60; echo "UNIT GATE FAILED"; exit 1; }
CAP=$(nproc); [ "$CAP" -ge 8 ] || CAP=8
echo "slots (one worker process each): $CAP"

step "3 all runs side by side, work ${SECS} s"
# Work budgets: no result depends on time, so runs may share cores (nothing here is a wall-clock measurement).
python3 $A/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm "$SM" ${GLIM[@]+"${GLIM[@]}"}
bench() {   # bench TREE NAME WORKERS SEED [task arguments]
  local tree=$1 name=$2 w=$3 seed=$4; shift 4
  PYTHONHASHSEED=$seed python3 $A/unpinned.py "$tree" "$OUT/$name" "$@" --arms $ARM --budget "work:$SECS" --backend native3 \
    --workers "$w" --no-compile > "$OUT/$name.log" 2>&1 || { echo "$name FAILED"; tail -n 15 "$OUT/$name.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $name: $(tail -n 1 "$OUT/$name.log" | cut -c1-160)"
}
ss() { bench "$1" "$2" "$3" "$4" --tasks "$OUT/tasks/$5.jsonl"; }              # ss TREE NAME WORKERS SEED FILE
board() { local t=$1 n=$2; shift 2; bench "$t" "$n" 8 0 "$@" ${LIM[@]+"${LIM[@]}"}; }   # board TREE NAME [task arguments]
life() {   # life NAME WORKERS SEED [--cut]
  local name=$1 w=$2 seed=$3; shift 3
  PYTHONHASHSEED=$seed python3 $A/gate.py life "$OUT/$name.jsonl" --io "$IO" "${LIFE[@]}" --workers "$w" "$@" > "$OUT/$name.log" 2>&1 \
    || { echo "$name FAILED"; tail -n 15 "$OUT/$name.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $(tail -n 1 "$OUT/$name.log")"
}
# Slots: a run starts when its worker count fits under CAP. Waits name their PIDs: the tee above never exits by itself.
declare -A SLOTS=(); USED=0; FAILED=0
reap() { local pid=0; wait -n -p pid "${!SLOTS[@]}" || FAILED=1; USED=$(( USED - SLOTS[$pid] )); unset "SLOTS[$pid]"; }
go() { local n=$1; shift; while [ "$USED" -gt 0 ] && [ $(( USED + n )) -gt "$CAP" ]; do reap; done; "$@" & SLOTS[$!]=$n; USED=$(( USED + n )); }
DEV592=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'); SM55=(--io-dir "$SM" --io-glob 'SM0-*-io.json')
# the long one-worker runs first; the 8-worker runs follow one another beside them
go 1 life life_w1_h0 1 0
go 1 life life_w1_h1 1 1
go 1 ss "$ROOT" ss_w1_h0 1 0 all
go 1 ss "$ROOT" ss_w1_h1 1 1 all
go 1 ss "$BASE" before_w1 1 0 all
go 8 board "$BASE" board_before_dev592 "${DEV592[@]}"
go 8 board "$ROOT" board_after_dev592 "${DEV592[@]}"
go 8 board "$BASE" board_before_dev83 --tasks "$DEV83"
go 8 board "$ROOT" board_after_dev83 --tasks "$DEV83"
go 8 board "$BASE" board_before_sm55 "${SM55[@]}"
go 8 board "$ROOT" board_after_sm55 "${SM55[@]}"
go 8 ss "$ROOT" ss_w8_h0 8 0 all
go 8 ss "$ROOT" ss_rev_h0 8 0 reversed
go 8 ss "$BASE" before_w8 8 0 all
go 8 life life_w8_h0 8 0
go 8 life life_w8_h1 8 1
go 8 life life_cut 8 0 --cut
go 8 ss "$ROOT" ss_w8_h1 8 1 all
go 8 ss "$ROOT" ss_cut_first 8 0 first
go 8 ss "$ROOT" ss_cut_second 8 0 second
go 4 ss "$ROOT" ss_w4_h0 4 0 all
while [ "$USED" -gt 0 ]; do reap; done
[ "$FAILED" = 0 ] || echo "a run failed (see above): the verdict will say so"

step "4 verdict"
RC=0; python3 $A/gate.py verdict "$OUT" ${VF[@]+"${VF[@]}"} || RC=$?
echo "AUDIT-FIXES DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
