#!/usr/bin/env bash
# TEXT-ABILITIES (PLAN.md, approved 2026-12-22; work after the ARENA-1 match). The main session launches it on a Verda CPU machine.
#   SMOKE=1 bash experiments/TEXT-ABILITIES/verda_text.sh
#       toy pairs only, no solve of a real task. Fails on any row error and unless every gate of smoke_check.py passes: arm C runs with the
#       constant, natively, with the same programs and work as Python. With TASKS set it also checks that the file is well formed.
#   TASKS=/path/tasks.jsonl TASKS_SHA256=<hash> bash experiments/TEXT-ABILITIES/verda_text.sh
#       arms A, B, C and the frozen score. Run once. Output: results/text-abilities/
# Fetch summary.json, score.md, env.txt, run.log, rows_sha256.txt. The rows hold programs, which tell about the tasks: they go to the custodian only.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
SMOKE="${SMOKE:-0}"; OUT="$ROOT/results/text-abilities"; [ "$SMOKE" = 1 ] && OUT="$ROOT/results/text-abilities-smoke"
if [ -e "$OUT" ]; then echo "$OUT exists: move it away first (a reporting run is never repeated)"; exit 1; fi
if [ "$SMOKE" != 1 ]; then
  : "${TASKS:?TASKS=/path/to/tasks.jsonl is required}" "${TASKS_SHA256:?TASKS_SHA256 is required}"
  echo "$TASKS_SHA256  $TASKS" | sha256sum -c --status || { echo "TASKS does not have the hash TASKS_SHA256"; exit 1; }
fi
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
for v in $(compgen -e | grep '^REI_' || true); do unset "$v"; done
X=experiments/TEXT-ABILITIES; run() { python3 -I $X/run.py "$@"; }

step "1 native build and unit gate"
{ echo "repo_commit: ${REPO_COMMIT:-$(git rev-parse HEAD 2>/dev/null || echo archive)}"; lscpu | grep 'Model name'; nproc; python3 --version; echo "tasks_sha256: ${TASKS_SHA256:-none}"; } | tee "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_text_abilities tests.test_lang_str tests.test_seqtypes tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 40 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=${WORKERS:-$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")}; echo "workers: $W"

if [ "$SMOKE" = 1 ]; then
  step "2 toy pairs, arms A and C on both backends, then arm B"
  python3 -I $X/make_toys.py "$OUT/toys.jsonl"
  for b in native3 python; do for a in A C; do run "$OUT/toy_${a}_$b" --tasks "$OUT/toys.jsonl" --arm $a --secs 1 --toy --backend $b --workers "$W"; done; done
  run "$OUT/toy_B_native3" --tasks "$OUT/toys.jsonl" --arm B --from "$OUT/toy_A_native3" --secs 2 --toy --workers "$W"
  step "3 gates"
  python3 -I $X/smoke_check.py "$OUT"
  if [ -n "${TASKS:-}" ]; then step "4 the task file: form only, no solve"; run --validate "$TASKS"; fi
  echo "TEXT-ABILITIES SMOKE PASSED in $(( ($(date +%s) - T0) / 60 )) min"; exit 0
fi

step "2 the three arms"
run --validate "$TASKS"
RC=0
run "$OUT/A" --tasks "$TASKS" --arm A --workers "$W" || RC=1
[ $RC = 0 ] && { run "$OUT/B" --tasks "$TASKS" --arm B --from "$OUT/A" --workers "$W" || RC=1; }
[ $RC = 0 ] && { run "$OUT/C" --tasks "$TASKS" --arm C --workers "$W" || RC=1; }
(cd "$OUT" && sha256sum ./*/rows-w*.jsonl ./*/config.json) > "$OUT/rows_sha256.txt"
[ $RC = 0 ] || { echo "INCOMPLETE, no verdict: a row error or a missing row"; exit 1; }
step "3 the frozen score"
python3 -I $X/score.py "$TASKS" "$OUT/A" "$OUT/B" "$OUT/C" "$OUT/summary.json" | tee "$OUT/score.md"
echo "TEXT-ABILITIES DONE in $(( ($(date +%s) - T0) / 60 )) min"
