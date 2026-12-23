#!/usr/bin/env bash
# PEER-METER: the merged default against the measured rows (check_default.py). Development material only. The main session launches it.
# Archive root = claude/peer-share-default plus staged data (as verda_peer_meter.sh): data/dev S0A..S3B-io.json, data/ext3/dev_native_all.jsonl.
# REF  = the measured run (rei-build/pm2/out/results/peer-meter): ss_B/rows-w*.jsonl and life_B/FIXED__S0-S3_XYZW.jsonl are enough
# BASE = unpacked main before this merge (git archive 175ee49), for the legacy comparison
# Usage: SMOKE=1 REF=... BASE=... bash experiments/PEER-METER/verda_check_default.sh ; then without SMOKE
# The smoke uses the full work budget on 24 tasks and one lifelong session, so it already compares real rows.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
: "${REF:?REF=/path/to/results/peer-meter is required}" "${BASE:?BASE=/path/to/unpacked main 175ee49 is required}"
REF="$(cd "$REF" && pwd)"; BASE="$(cd "$BASE" && pwd)"; SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then OUT="$ROOT/results/peer-default-smoke"; GLIM=(--limit 24); SESSIONS=1; FLAG=(--smoke)
else OUT="$ROOT/results/peer-default"; GLIM=(); SESSIONS=8; FLAG=(); fi
[ ! -e "$OUT" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED OMP_NUM_THREADS OMP_THREAD_LIMIT || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
DEV83="$ROOT/data/ext3/dev_native_all.jsonl"; ARM=NEW+ALL+M2r+W2; ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$REF"/ss_B/rows-w*.jsonl > /dev/null; test -f "$REF/life_B/FIXED__S0-S3_XYZW.jsonl"
grep -q PEER_SHARE_DEFAULT rei/defaults.py; ! grep -q PEER_SHARE "$BASE/rei/defaults.py"
sha256sum "$IO"/S*-io.json "$DEV83" > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$OUT/env.txt"

step "1 native builds and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
(cd "$BASE" && bash native/harness/build_linux.sh > "$OUT/native_build_base.log" 2>&1) || { tail -n 40 "$OUT/native_build_base.log"; exit 1; }
UNIT_OK=1
python3 -m unittest tests.test_peer_share_default tests.test_peer_meter tests.test_provenance tests.test_records tests.test_profiles \
  tests.test_exam_independence > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"; [ "$UNIT_OK" = 1 ] || { grep -E -A12 '^(FAIL|ERROR)' "$OUT/unit.log" | head -n 60; echo "UNIT GATE FAILED"; exit 1; }

step "2 single shot and one lifelong stream, work 10 s"
python3 experiments/AUDIT-FIXES/gate.py tasks "$OUT/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${GLIM[@]+"${GLIM[@]}"}
ss() {   # ss TREE NAME [VAR=VALUE]     work budgets: no result depends on time, so runs may share cores
  env ${3:+"$3"} python3 experiments/AUDIT-FIXES/unpinned.py "$1" "$OUT/$2" --tasks "$OUT/tasks/all.jsonl" --arms $ARM --budget work:10 \
    --backend native3 --workers 8 --no-compile > "$OUT/$2.log" 2>&1 || { echo "$2 FAILED"; tail -n 15 "$OUT/$2.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] $2: $(tail -n 1 "$OUT/$2.log" | cut -c1-160)"
}
life() {
  python3 -I experiments/MBX-A0-S0-diagnostics/cascade.py "$OUT/life_DEFAULT" run --arms FIXED --io "$IO" --sets DEV --streams S0-S3:XYZW \
    --orders "$ORDERS" --backend native3 --secs 10 --sessions "$SESSIONS" --workers 1 > "$OUT/life_DEFAULT.log" 2>&1 || { echo "life_DEFAULT FAILED"; tail -n 15 "$OUT/life_DEFAULT.log"; return 1; }
  echo "[$(( ($(date +%s) - T0) / 60 )) min] life_DEFAULT done"
}
PIDS=(); FAILED=0                                   # waits name their PIDs: the tee above never exits by itself
life & LIFE=$!
ss "$ROOT" ss_DEFAULT & PIDS+=($!)
ss "$ROOT" ss_LEGACY REI_LEGACY_DEFAULTS=1 & PIDS+=($!)
for p in "${PIDS[@]}"; do wait "$p" || FAILED=1; done
ss "$BASE" ss_LEGACY_BASE REI_LEGACY_DEFAULTS=1 || FAILED=1
wait "$LIFE" || FAILED=1
[ "$FAILED" = 0 ] || { echo "a run failed (see above)"; exit 1; }

step "3 comparison"
RC=0; python3 experiments/PEER-METER/check_default.py "$OUT" --ref "$REF" --unit-ok "$UNIT_OK" ${FLAG[@]+"${FLAG[@]}"} > "$OUT/check.md" || RC=$?
cat "$OUT/check.md"
echo "PEER-DEFAULT CHECK DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
