#!/usr/bin/env bash
# PEER-METER (rule frozen before results: experiments/PEER-METER/PLAN.md). Development material only. The main session launches it
# on a Verda CPU machine; SMOKE=1 first, in its own folder.
# Archive root = claude/peer-meter plus staged data (as experiments/AUDIT-FIXES/verda_audit_fixes.sh): data/dev (or data/dev9io)
# S0A..S3B-io.json, data/ext3/dev_native_all.jsonl. BASE = unpacked claude/audit-candidate a1f43ba (git archive), REQUIRED.
# Usage (archive root): SMOKE=1 BASE=... bash experiments/PEER-METER/verda_peer_meter.sh ; then without SMOKE
# Steps: 1 builds and unit gate; 2 single shot OFF / A / B / C / BASE and the reversed-order repeats; 3 lifelong, only for arms that pass
# the single-shot part (the smoke runs all); 4 verdict. Results: results/peer-meter-smoke/ and results/peer-meter/ (verdict.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${BASE:?BASE=/path/to/unpacked claude/audit-candidate a1f43ba is required}"; BASE="$(cd "$BASE" && pwd)"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/peer-meter-smoke"; SECS=1; GLIM=(--limit 24); FORCE=(--force); CARGS=(--smoke); ORDERS=XYZW; STREAMS="S0-S3:XYZW"
else
  OUT="$ROOT/results/peer-meter"; SECS=10; GLIM=(); FORCE=(); CARGS=(--secs 10 --sessions 8)
  ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"
fi
[ ! -e "$OUT/verdict.md" ] && [ ! -e "$OUT/tasks" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; SM="$ROOT/experiments/SM-0/dev"; ARM=NEW+ALL+M2r+W2; E=experiments/PEER-METER
CASC=experiments/MBX-A0-S0-diagnostics/cascade.py

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
grep -q PEER_SHARE engine/exnihilo/reasoning.py
if grep -q PEER_SHARE "$BASE/engine/exnihilo/reasoning.py" || ! grep -q BANK_ATTRS "$BASE/rei/solver.py"; then echo "BASE is not a1f43ba"; exit 1; fi
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; free -g | sed -n 2p; python3 --version; } | tee "$OUT/env.txt"

step "1 native builds and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_base.log" 2>&1) || { tail -n 40 "$OUT/native_build_base.log"; exit 1; }
PIDS=(); UNIT_OK=1
python3 -m unittest tests.test_peer_meter tests.test_provenance tests.test_records tests.test_runinfo > "$OUT/unit_peer.log" 2>&1 & PIDS+=($!)
python3 -m unittest tests.test_exam_independence tests.test_v7 tests.test_work tests.test_phase_accounting > "$OUT/unit_work.log" 2>&1 & PIDS+=($!)
python3 -m unittest tests.test_scheduler tests.test_portfolio tests.test_observe tests.test_arm_isolation tests.test_profiles tests.test_solver > "$OUT/unit_rest.log" 2>&1 & PIDS+=($!)
python3 -I native/harness/kgsearch_equiv.py --tasks 12 > "$OUT/unit_kgsearch.log" 2>&1 & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || UNIT_OK=0; done
for f in peer work rest kgsearch; do echo "$f: $(tail -n 1 "$OUT/unit_$f.log")"; done
grep -q 'mismatching 0;' "$OUT/unit_kgsearch.log" || UNIT_OK=0
[ "$UNIT_OK" = 1 ] || { grep -hE -A12 '^(FAIL|ERROR|MISMATCH)' "$OUT"/unit_*.log | head -n 60; echo "UNIT GATE FAILED"; exit 1; }
CAP=$(nproc); [ "$CAP" -ge 8 ] || CAP=8

step "2 single shot, work ${SECS} s (slots: $CAP)"
# Work budgets: no result depends on time, so runs may share cores.
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm "$SM" ${GLIM[@]+"${GLIM[@]}"}
ss() {   # ss TREE NAME SHARE WORKERS TASKFILE OBSERVE
  REI_PEER_SHARE=$3 REI_OBSERVE=$6 python3 experiments/AUDIT-FIXES/unpinned.py "$1" "$OUT/$2" --tasks "$OUT/tasks/$5.jsonl" --arms $ARM \
    --budget "work:$SECS" --backend native3 --workers "$4" --no-compile > "$OUT/$2.log" 2>&1 || { echo "$2 FAILED"; tail -n 15 "$OUT/$2.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $2: $(tail -n 1 "$OUT/$2.log" | cut -c1-160)"
}
# Slots: a run starts when its worker count fits under CAP. Waits name their PIDs: the tee above never exits by itself.
declare -A SLOTS=(); USED=0; FAILED=0
reap() { local pid=0; wait -n -p pid "${!SLOTS[@]}" || FAILED=1; USED=$(( USED - SLOTS[$pid] )); unset "SLOTS[$pid]"; }
go() { local n=$1; shift; while [ "$USED" -gt 0 ] && [ $(( USED + n )) -gt "$CAP" ]; do reap; done; "$@" & SLOTS[$!]=$n; USED=$(( USED + n )); }
drain() { while [ "$USED" -gt 0 ]; do reap; done; [ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }; }
go 8 ss "$ROOT" ss_OFF "" 8 all DETAILED
go 8 ss "$ROOT" ss_A A 8 all DETAILED
go 8 ss "$ROOT" ss_B B 8 all DETAILED
go 8 ss "$ROOT" ss_C C 8 all DETAILED
go 8 ss "$BASE" ss_BASE "" 8 all OFF
go 5 ss "$ROOT" ss_OFF_rev "" 5 reversed OFF
go 5 ss "$ROOT" ss_A_rev A 5 reversed OFF
go 5 ss "$ROOT" ss_B_rev B 5 reversed OFF
go 5 ss "$ROOT" ss_C_rev C 5 reversed OFF
drain
NEED=$(python3 $E/verdict.py part1 "$OUT" ${FORCE[@]+"${FORCE[@]}"})
echo "arms that go on to the lifelong part: ${NEED:-none}"

step "3 lifelong"
life() {   # life TREE NAME SHARE STREAMS
  (cd "$1" && REI_PEER_SHARE=$3 python3 -I $CASC "$OUT/life_$2" run --arms FIXED --io "$IO" --sets DEV --streams "$4" --orders "$ORDERS" \
    --backend native3 "${CARGS[@]}" --workers 8 > "$OUT/life_$2.log" 2>&1) || { echo "life_$2 FAILED"; tail -n 15 "$OUT/life_$2.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] life_$2: $(grep -c ' ok$' "$OUT/life_$2.log" || true) streams ok, $(grep -c ERROR "$OUT/life_$2.log" || true) errors"
}
if [ -n "$NEED" ]; then
  go 8 life "$ROOT" OFF "" "$STREAMS"
  for a in $NEED; do go 8 life "$ROOT" "$a" "$a" "$STREAMS"; done
  go 1 life "$BASE" BASE "" "S0-S3:XYZW"
  drain
fi

step "4 verdict"
RC=0; python3 $E/verdict.py final "$OUT" --unit-ok "$UNIT_OK" > "$OUT/verdict.md" || RC=$?
cat "$OUT/verdict.md"
echo "PEER-METER DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
