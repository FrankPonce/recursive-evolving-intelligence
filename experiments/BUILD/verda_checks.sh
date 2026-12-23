#!/usr/bin/env bash
# Build phase: the checks a laptop cannot run before a build becomes the default. No scoreboard here (verda_scoreboard.sh).
# Verda CPU machine with 8 vCPU or more, Ubuntu, root. The main session launches it.
# Parts, one after another: PARTS="suite legacy gate0" (all by default; on separate machines if wanted)
#   suite   every unit module, one process each, on all cores; a module that fails is run once more alone, then on today's main
#   legacy  REI_LEGACY_DEFAULTS=1 on the 724: every row must equal main's under the same switch
#   gate0   Gate 0 (determinism), smoke and then full, native3
# Archive root = the commit (git archive) plus staged data, never in git:
#   data/main-tree: git archive of origin/main, unpacked (suite, legacy); data/dev S0A..S3B-io.json (or data/dev9io); data/ext3/dev_native_all.jsonl (legacy)
# Usage (archive root): bash experiments/BUILD/verda_checks.sh      the short smoke of the same parts first, and the full run only if it passes
#   SMOKE=1: only the smoke; SMOKE=0: only the full run
# Written for 8 vCPU (uses every core there is). Result: results/checks-smoke/ and results/checks/ ; exit 0: every part passed. legacy/ holds programs: do not commit it.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"; PARTS=${PARTS:-suite legacy gate0}; MAIN="$ROOT/data/main-tree"
if [ -z "${SMOKE:-}" ]; then
  SMOKE=1 bash "$0" || { echo "SMOKE FAILED: no full run"; exit 1; }
  export SMOKE=0
fi
if [ "$SMOKE" = 1 ]; then RES="$ROOT/results/checks-smoke"; SECS=2; LIM=(--limit 32); SLIM=(6); else RES="$ROOT/results/checks"; SECS=10; LIM=(); SLIM=(); fi
[ ! -e "$RES" ] || { echo "$RES already has a run: move it away first"; exit 1; }
mkdir -p "$RES"; exec > >(tee -a "$RES/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
A=experiments/AUDIT-FIXES; G=experiments/GATE-0-determinism; N=$(nproc)
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"; DEV83="$ROOT/data/ext3/dev_native_all.jsonl"
for p in $PARTS; do
  case $p in
  suite) test -f "$MAIN/rei/solver.py" || { echo "missing data/main-tree"; exit 1; };;
  legacy) test -f "$MAIN/rei/solver.py" -a -f "$DEV83" -a -f "$IO/S0A-io.json" || { echo "missing data/main-tree, $DEV83 or $IO"; exit 1; };;
  gate0) test -f "$IO/S0A-io.json" || { echo "missing $IO/S0A-io.json"; exit 1; };;
  *) echo "unknown part $p"; exit 1;;
  esac
done
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$RES/env.txt"
[ -d native/rei_native/target/pyimport ] || bash native/harness/build_linux.sh > "$RES/native_build.log" 2>&1 || { tail -n 40 "$RES/native_build.log"; exit 1; }
if [ -d "$MAIN" ] && [ ! -d "$MAIN/native/rei_native/target/pyimport" ]; then (cd "$MAIN" && bash native/harness/build_linux.sh) > "$RES/native_build_main.log" 2>&1 || { tail -n 40 "$RES/native_build_main.log"; exit 1; }; fi
for i in 1 2 3 4 5 6; do python3 -c 'import numpy' 2>/dev/null && break; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy > "$RES/numpy.log" 2>&1 || sleep 10; done
python3 -c 'import numpy; print("numpy", numpy.__version__)' || { echo "numpy is missing"; exit 1; }
RC=0
for p in $PARTS; do
  echo "[$(mins) min] part $p"
  case $p in
  suite)
    mkdir -p "$RES/suite"; python3 experiments/NATIVE-LOOKUP/suite.py "$ROOT" "$RES/suite/suite.json" "$N" ${SLIM[@]+"${SLIM[@]}"} > "$RES/suite/suite.log" 2>&1 || { tail -n 20 "$RES/suite/suite.log"; echo "suite.py ended with an error"; }
    python3 experiments/TEXTBOOK-DEFAULT/gate.py unit "$RES/suite" build "$MAIN" || RC=1;;
  legacy)
    python3 $A/gate.py tasks "$RES/tasks" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
    for t in main build; do
      [ "$t" = main ] && tree="$MAIN" || tree="$ROOT"
      REI_LEGACY_DEFAULTS=1 PYTHONHASHSEED=0 python3 $A/unpinned.py "$tree" "$RES/legacy/$t" --tasks "$RES/tasks/all.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$N" > "$RES/legacy-$t.log" 2>&1 \
        || { tail -n 5 "$RES/legacy-$t.log"; echo "legacy $t FAILED"; exit 1; }
    done
    python3 experiments/BUILD/same_rows.py "$RES/legacy/main" "$RES/legacy/build" "$RES/tasks/all.jsonl" || RC=1;;
  gate0)
    mkdir -p "$RES/gate0"
    python3 -I $G/gate0.py "$RES/gate0/smoke" --smoke --workers "$N" --sessions 3 --io "$IO" --arms LOCAL+MEM,LOCAL+MEM+ACT --backend native3 > "$RES/gate0/smoke.log" 2>&1 || true
    tail -n 1 "$RES/gate0/smoke.log"; ok=1; grep -q "GATE 0: PASSED" "$RES/gate0/smoke.log" || { ok=0; RC=1; }
    if [ "$ok" = 1 ] && [ "$SMOKE" != 1 ]; then
      python3 -I $G/gate0.py "$RES/gate0/full" --workers "$N" --sessions 4 --io "$IO" --backend native3 > "$RES/gate0/full.log" 2>&1 || true
      tail -n 1 "$RES/gate0/full.log"; grep -q "GATE 0: PASSED" "$RES/gate0/full.log" || RC=1
    fi
    rm -rf "$RES"/gate0/*/*/ckpt;;
  esac
done
echo "CHECKS ($PARTS) DONE in $(mins) min, exit $RC"; exit "$RC"
