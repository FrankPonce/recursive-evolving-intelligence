#!/usr/bin/env bash
# STEPPING-STONES (experiments/STEPPING-STONES/PLAN.md; frozen with the plan). Teacher parts kept after a 20-input gate, then
# the target (same gate in every arm), transfer tasks, and the 724 no-harm check. The main session launches on Verda;
# SMOKE=1 first (toy concepts, tiny budgets, a 20-task sample of each set).
# Archive root = claude/stepping-stones at the freeze commit, plus staged data, NEVER in git:
#   MATERIAL=path to the custodian's concepts.py (CONCEPTS), WITNESSES=its witnesses.json; default: toys (smoke only)
#   data/dev (or data/dev9io) S*-io.json; data/ext3/dev_native_all.jsonl (dev83); SM55 is in the repository
# Steps (results/stepping-stones/): 1 native build, unit gate; 2 parts alone (10 and 60 s); 3 lessons (arms A-D);
#   4 the 724 with each arm's kept pieces; 5 summary
# Commit only: alone-summary.json lessons-summary.json exam.json env.txt data_sha256.txt unit.log run.log
#   (lessons.jsonl and alone.jsonl hold REI's kept programs and task ids: never; exam.jsonl ids and flags: not committed)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/stepping-stones; [ "${SMOKE:-0}" = 1 ] && OUT=results/stepping-stones-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
ST="python3 experiments/STEPPING-STONES/stones.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SMIO=experiments/SM-0/dev
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND || true
if [ "${SMOKE:-0}" = 1 ]; then              # the custodian's material if given (first 3 concepts), else the toys
  MAT="${MATERIAL:-toys}"; T=8; BUD=3,10; LIM="--limit 20"; NC="--concepts 3"
else
  : "${MATERIAL:?set MATERIAL to the concepts.py of the custodian}"; MAT="$MATERIAL"; T=120; BUD=10,60; LIM=""; NC=""
fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "material: $MAT"; } > "$OUT/env.txt"
{ [ "$MAT" = toys ] || sha256sum "$MAT" "$(dirname "$MAT")/concepts.json" "${WITNESSES:-$(dirname "$MAT")/witnesses.json}"; sha256sum "$IO"/S*-io.json "$DEV83"; } > "$OUT/data_sha256.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_stepping_stones tests.test_stepping_stones_cli tests.test_provenance > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }   # no material involved
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"
# on failure only the exception line reaches run.log (a traceback through the custodian's module would quote its code)
run() { local name=$1; shift; $ST "$@" > "$OUT/$name.log" 2>&1 || { echo "FAILED: $name: $(grep -E '^[A-Za-z_.]+(Error|Exception)' "$OUT/$name.log" | tail -n 1 | cut -d: -f1) $(grep -E '^(material check failed|summary split check failed|witness check failed|material module lacks)' "$OUT/$name.log" | tail -n 1 | cut -c1-300)"; exit 1; }; tail -n 1 "$OUT/$name.log"; }

if [ "$MAT" != toys ]; then
  step "1b witnesses exact on 64 cases (transfer witnesses call the concept as @id)"
  run witness witness --material "$MAT" --witnesses "${WITNESSES:-$(dirname "$MAT")/witnesses.json}" --out "$OUT/work"
fi

step "2 each part alone ($BUD reference s)"
run alone alone --material "$MAT" --out "$OUT/work" --workers "$W" --budgets "$BUD" $NC
tail -n 1 "$OUT/alone.log" > "$OUT/alone-summary.json"

step "3 lessons: arms A, B, C, D at T = $T reference s per concept"
run lessons lessons --material "$MAT" --out "$OUT/work" --workers "$W" --T "$T" $NC
tail -n 1 "$OUT/lessons.log" > "$OUT/lessons-summary.json"

step "4 the 724 with each arm's kept pieces (BASE: none), work 10 s"
run exam exam --out "$OUT/work" --workers "$W" $LIM \
  --sets "dev592|io|$IO|S[0-3][AB]-io.json;dev83|jsonl|$DEV83;sm55|io|$SMIO|SM0-*-io.json"
cp "$OUT/work/exam.json" "$OUT/"

step "5 summary"
$ST summary --out "$OUT/work" | tee "$OUT/summary.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
