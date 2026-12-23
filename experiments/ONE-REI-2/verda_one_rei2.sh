#!/usr/bin/env bash
# ONE-REI-2 (rule frozen before results: experiments/ONE-REI-2/PLAN.md). Development material only. The main session
# launches it on a Verda CPU machine (CPU-TURIN.32V.128G planned); SMOKE=1 first, in its own folder.
# Archive root = claude/one-rei-2 plus staged data: data/dev (or data/dev9io) S0A..S3B-io.json.
# Optional: REF=/path/to/PEER-METER results/peer-meter/life_B (reported only: does LL reproduce PEER-METER's arm B rows).
# Usage (archive root): SMOKE=1 bash experiments/ONE-REI-2/verda_one_rei2.sh ; then without SMOKE
# Steps: 0 data and code; 1 native build and the related unit tests (blocking); 2 everything in parallel: the full unit
# suite, LL (cascade FIXED, 8 streams), ONE and ONE-OFF (run.py, 16 streams), and the determinism reruns of stream
# S0-S3:XYZW for all three arms in separate processes; 3 verdict. Unit gate: experiments/ONE-REI-2/unit_gate.py (known
# environment failures on Verda: no numpy, no git history in the archive).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE=${SMOKE:-0}
if [ "$SMOKE" = 1 ]; then
  OUT="$ROOT/results/one-rei2-smoke"; SECS=1; SESS=2; ORDERS="XYZW,ZWXY"; SM=(--smoke); NS=2
else
  OUT="$ROOT/results/one-rei2"; SECS=10; SESS=8; ORDERS="XYZW,ZWXY,YZWX,WXYZ,WZYX,YXWZ,ZYXW,XWZY"; SM=(); NS=8
fi
STREAMS="S0-S3:${ORDERS//,/,S0-S3:}"; DET="S0-S3:XYZW"
[ ! -e "$OUT/verdict.md" ] && [ ! -e "$OUT/ll" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED || true
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"
E=experiments/ONE-REI-2; CASC=experiments/MBX-A0-S0-diagnostics/cascade.py

step "0 data and code"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json > "$OUT/data_sha256.txt"
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; free -g | sed -n 2p; python3 --version; } | tee "$OUT/env.txt"

step "1 native build and related unit tests"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_onerei tests.test_one_rei2 tests.test_exam_independence > "$OUT/unit_related.log" 2>&1 \
  || { tail -n 40 "$OUT/unit_related.log"; echo "RELATED UNIT TESTS FAILED"; exit 1; }
echo "related: $(tail -n 1 "$OUT/unit_related.log")"

step "2 runs in parallel, work ${SECS} s, ${SESS} sessions (charged work decides; processes may share cores)"
PIDS=(); NAMES=()
launch() { local name=$1; shift; "$@" > "$OUT/$name.log" 2>&1 & PIDS+=($!); NAMES+=("$name"); echo "started $name (pid $!)"; }
launch unit_full python3 -m unittest discover -s tests
launch ll python3 -I $CASC "$OUT/ll" run --arms FIXED --io "$IO" --sets DEV --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers "$NS" ${SM[@]+"${SM[@]}"}
launch one python3 -I $E/run.py "$OUT/one" --io "$IO" --arms ONE,ONE-OFF --streams "$STREAMS" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers $(( 2 * NS )) ${SM[@]+"${SM[@]}"}
launch ll_det python3 -I $CASC "$OUT/ll_det" run --arms FIXED --io "$IO" --sets DEV --streams "$DET" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"}
launch one_det python3 -I $E/run.py "$OUT/one_det" --io "$IO" --arms ONE,ONE-OFF --streams "$DET" --orders "$ORDERS" \
  --backend native3 --secs "$SECS" --sessions "$SESS" --workers 1 ${SM[@]+"${SM[@]}"}
FAILED=0; UNIT_OK=1
for i in "${!PIDS[@]}"; do          # explicit PIDs: the tee above never exits by itself
  if wait "${PIDS[$i]}"; then echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} done"
  else
    echo "[$(( ($(date +%s) - T0) / 60 )) min] ${NAMES[$i]} FAILED"; tail -n 20 "$OUT/${NAMES[$i]}.log"
    if [ "${NAMES[$i]}" = unit_full ]; then python3 -I $E/unit_gate.py "$OUT/unit_full.log" || UNIT_OK=0; else FAILED=1; fi
  fi
done
echo "full unit suite: $(tail -n 1 "$OUT/unit_full.log")"
for r in ll one ll_det one_det; do grep -q ERROR "$OUT/$r.log" && { echo "$r has errors"; FAILED=1; } || true; done
[ "$FAILED" = 0 ] || { echo "a run failed: no verdict"; exit 1; }

step "3 verdict"
REFARG=(); [ -n "${REF:-}" ] && REFARG=(--ref "$REF")
RC=0; python3 -I $E/verdict.py --ll "$OUT/ll" --one "$OUT/one" --ll-det "$OUT/ll_det" --one-det "$OUT/one_det" \
  --unit-ok "$UNIT_OK" --n-streams "$NS" --n-sessions "$SESS" --out "$OUT/verdict.json" ${REFARG[@]+"${REFARG[@]}"} > "$OUT/verdict.md" || RC=$?
tail -n 3 "$OUT/verdict.md"
echo "ONE-REI-2 DONE in $(( ($(date +%s) - T0) / 60 )) min, exit $RC"
exit "$RC"
