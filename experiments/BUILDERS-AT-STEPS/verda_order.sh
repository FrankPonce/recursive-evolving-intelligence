#!/usr/bin/env bash
# BUILDERS-AT-STEPS measurement 2 (PLAN.md). No reference is staged or read. Launched by the main session; SMOKE=1 first (made-up tasks only).
#   BAS_TASKS   failed_blind.jsonl from prepare.py (outside the archive)     BAS_SHA   its SHA-256 as prepare.py printed it     JOBS   workers (all cores)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
E=experiments/BUILDERS-AT-STEPS; OUT=results/builders-at-steps; JOBS=${JOBS:-$(nproc)}; EXTRA=()
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/builders-at-steps-smoke; EXTRA=(--made-up); else : "${BAS_TASKS:?}" "${BAS_SHA:?}"; fi
[ ! -e "$OUT/order.json" ] || { echo "$OUT already has a run: move it away first"; exit 1; }
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s)
for v in $(compgen -e | grep -E '^REI_' || true); do unset "$v"; done
export LC_ALL=C PYTHONHASHSEED=0 REI_LIMITS=seq-8192 OMP_NUM_THREADS=1
{ cat .git_archival.txt 2>/dev/null || git rev-parse HEAD; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
python3 -m unittest tests.test_builders_at_steps > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
if [ "${SMOKE:-0}" = 1 ]; then python3 "$E/made_up.py" "$OUT/made-up" 4; BAS_TASKS="$OUT/made-up/blind.jsonl"; BAS_SHA=$(sha256sum "$BAS_TASKS" | cut -d' ' -f1); fi
GOT=$(sha256sum "$BAS_TASKS" | cut -d' ' -f1); echo "tasks $GOT" | tee "$OUT/data_sha256.txt"
[ "$GOT" = "$BAS_SHA" ] || { echo "wrong task file"; exit 1; }
timeout 3h python3 "$E/order.py" "$OUT/order.json" --tasks "$BAS_TASKS" --workers "$JOBS" ${EXTRA[@]+"${EXTRA[@]}"}
echo "BUILDERS-AT-STEPS measurement 2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
