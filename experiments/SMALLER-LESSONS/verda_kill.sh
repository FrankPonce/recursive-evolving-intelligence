#!/usr/bin/env bash
# SMALLER-LESSONS kill test (experiments/SMALLER-LESSONS/KILL-TEST.md; frozen with it). The main session launches on Verda;
# SMOKE=1 first (builder's toy concepts unless MATERIAL is set, budgets 1 s / 0.5 s / direct cap 5 s).
# Archive root = claude/smaller-lessons at the freeze commit, plus staged material, NEVER in git:
#   MATERIAL=the custodian's directory holding kill.json and its modules (default in smoke: toys)
# Steps (results/smaller-lessons/): 1 native build, unit gate; 2 witnesses exact; 3 the chains and the direct control; 4 summary
# Commit only: summary.json rows.jsonl (ids, flags, counts) witness.json env.txt data_sha256.txt unit.log run.log
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/smaller-lessons; [ "${SMOKE:-0}" = 1 ] && OUT=results/smaller-lessons-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
KT="python3 experiments/SMALLER-LESSONS/killtest.py"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND REI_RELATIVE REI_PEER_SHARE || true
if [ "${SMOKE:-0}" = 1 ]; then MAT="${MATERIAL:-toys}"; else : "${MATERIAL:?set MATERIAL to the custodian directory with kill.json}"; MAT="$MATERIAL"; fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "material: $MAT"; echo "smoke: ${SMOKE:-0} full_budgets: ${FULL_BUDGETS:-0}"; } > "$OUT/env.txt"
{ [ "$MAT" = toys ] || (cd "$MAT" && find . -type f \( -name '*.json' -o -name '*.py' \) -print0 | sort -z | xargs -0 sha256sum); } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_smaller_lessons_kill tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }   # no material involved
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"
# on failure only the exception line reaches run.log (a traceback through the custodian's module would quote its code)
run() { local name=$1; shift; $KT "$@" > "$OUT/$name.log" 2>&1 || { echo "FAILED: $name: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/$name.log" | tail -n 1 | cut -d: -f1) $(grep -E '^(witness check failed|harness fault|invalid reasons)' "$OUT/$name.log" | tail -n 2 | tr '\n' ' ')"; exit 1; }; grep -E '^invalid reasons' "$OUT/$name.log" || true; tail -n 1 "$OUT/$name.log"; }

step "2 witnesses exact on their concepts' cases"
run witness witness --material "$MAT" --out "$OUT"

KARGS=""; [ "${SMOKE:-0}" = 1 ] && [ "${FULL_BUDGETS:-0}" = 1 ] && KARGS="--secs 10 --relearn 5 --direct-cap 300"   # smoke at the frozen budgets
step "3 chains (each step 10 s + 5 s relearn, gate of 20; smoke: 1 s / 0.5 s unless FULL_BUDGETS=1) and the direct control at the chain's work"
run kill run --material "$MAT" --out "$OUT" --workers "$W" $KARGS

step "4 summary"
$KT summary --out "$OUT" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
