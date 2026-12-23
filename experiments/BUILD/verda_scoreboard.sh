#!/usr/bin/env bash
# Build phase (docs/methodology.md, "Build phase first"): one scoreboard run on the 724 development problems, single shot, 10 s of work.
# Verda CPU machine with 8 vCPU, Ubuntu, root. The main session launches it. Taught knowledge, development evidence.
# Archive root = the commit (git archive) plus staged data, never in git:
#   data/dev S0A..S3B-io.json (or data/dev9io); data/ext3/dev_native_all.jsonl
# Usage (archive root): SMOKE=1 bash experiments/BUILD/verda_scoreboard.sh ; then without SMOKE=1
# ARMS: <name>:<VARIABLE=VALUE,...> separated by spaces; the first is the build without the change.
# Result: results/scoreboard(-smoke)/summary.json and the table at the end. raw/ holds programs: collect it, do not commit it.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
if [ -z "${ARMS:-}" ]; then    # how many functions the picker may look at: 50 (today), then every one of volume 1, 1-2, 1-4 that takes integer lists
  ARMS="without:REI_TEXTBOOK=0"; W=REI_TEXTBOOK_PROBE=1,REI_TEXTBOOK_VOLUMES
  for p in first last; do ARMS="$ARMS first50_$p:REI_TEXTBOOK=$p,REI_TEXTBOOK_VOLUMES=1 v1_$p:REI_TEXTBOOK=$p,$W=1 v1-2_$p:REI_TEXTBOOK=$p,$W=1-2 v1-4_$p:REI_TEXTBOOK=$p,$W=1-4"; done
  for v in 1 1-4; do ARMS="$ARMS v${v}_first_second:REI_TEXTBOOK=first,$W=$v,REI_TEXTBOOK_SECOND=2"; done      # second pieces
fi
if [ "${SMOKE:-0}" = 1 ]; then RES="$ROOT/results/scoreboard-smoke"; SECS=2; LIM=(--limit 32); else RES="$ROOT/results/scoreboard"; SECS=10; LIM=(); fi
[ ! -e "$RES" ] || { echo "$RES already has a run: move it away first"; exit 1; }
mkdir -p "$RES/raw"; exec > >(tee -a "$RES/run.log") 2>&1
T0=$(date +%s); mins() { echo $(( ($(date +%s) - T0) / 60 )); }
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
unset PYTHONHASHSEED PYTHONPATH OMP_NUM_THREADS OMP_THREAD_LIMIT || true
A=experiments/AUDIT-FIXES; N=$(nproc); T="$ROOT/results/scoreboard-tasks"
IO="$ROOT/data/dev"; [ -f "$IO/S0A-io.json" ] || IO="$ROOT/data/dev9io"; DEV83="$ROOT/data/ext3/dev_native_all.jsonl"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json" || { echo "missing $IO/$s-io.json"; exit 1; }; done
test -f "$DEV83" || { echo "missing $DEV83"; exit 1; }
{ cat .git_archival.txt 2>/dev/null || true; lscpu | grep 'Model name'; nproc; python3 --version; } | tee "$RES/env.txt"
bash native/harness/build_linux.sh > "$RES/native_build.log" 2>&1 || { tail -n 40 "$RES/native_build.log"; exit 1; }
for i in 1 2 3 4 5 6; do python3 -c 'import numpy' 2>/dev/null && break; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3-numpy > "$RES/numpy.log" 2>&1 || sleep 10; done
python3 -c 'import numpy; print("numpy", numpy.__version__)' || { echo "numpy is missing"; exit 1; }
echo "[$(mins) min] tests of what the build changes, on the native backend"
REI_BACKEND=native3 python3 -W ignore -m unittest tests.test_textbook_default tests.test_textbook_kind tests.test_textbook_kinds tests.test_portfolio_pool tests.test_scoreboard > "$RES/unit.log" 2>&1 || { grep -E -A15 '^(FAIL|ERROR)' "$RES/unit.log" | head -n 80; echo "UNIT TESTS FAILED"; exit 1; }
tail -n 1 "$RES/unit.log"
echo "textbook volumes:"; python3 -m rei.textbook | tee "$RES/volumes.txt"
python3 $A/gate.py tasks "$T" --io "$IO" --dev83 "$DEV83" --sm experiments/SM-0/dev ${LIM[@]+"${LIM[@]}"}
[ "${SMOKE:-0}" = 1 ] || [ "$(wc -l < "$T/all.jsonl")" = 724 ] || { echo "not the 724 development tasks"; exit 1; }
NAMES=()
for a in $ARMS; do
  name=${a%%:*}; NAMES+=("$name"); IFS=, read -r -a vars <<< "${a#*:}"; t0=$(date +%s)
  env "${vars[@]}" PYTHONHASHSEED=0 python3 $A/unpinned.py "$ROOT" "$RES/raw/$name" --tasks "$T/all.jsonl" --arms NEW+ALL+M2r+W2 --budget "work:$SECS" --backend native3 --workers "$N" > "$RES/$name.log" 2>&1 \
    || { tail -n 5 "$RES/$name.log"; echo "$name FAILED"; exit 1; }
  echo "[$(mins) min] $name in $(( $(date +%s) - t0 )) s"
done
RC=0; python3 experiments/BUILD/scoreboard.py "$RES" "$T/all.jsonl" "$SECS" "${NAMES[@]}" || RC=1
echo "SCOREBOARD DONE in $(mins) min, exit $RC"; exit "$RC"
