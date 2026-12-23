#!/usr/bin/env bash
# ASK-1 pre-test, STEP TWO: descriptive trace job (owner request; NOT part of the frozen rule, which ran from 4515dcd).
# Same generator, so the SAME case sets as the frozen run (deterministic per concept key and set index). Records what REI
# tries with rei/observe.py at DETAILED (it changes no row; local identity check in PLAN.md's addendum) and analyses the
# traces custodian-side (analyze_traces.py: counts only). Development material only. Start it after the frozen run ends.
# Archive root = claude/ask1-pretest (e71b203 or later), staged data as verda_pretest.sh (NEVER in git):
#   data/oracle2/families/S0..S3.json, data/ask1/witnesses.json, data/dev/S*-io.json (input distribution only)
# Defaults: all 24 concepts, the 3 case sets, n in {8,32}, budgets {10,60} (stop at the first hidden-exact budget);
# override with TRACE_NS / TRACE_BUDGETS / TRACE_SETS. Estimate: worst case 12 x 3 x 2 x 70 s + E12 = about 5,500 s of work
# on 8 workers: about 15 min, plus build. Smoke (SMOKE=1): 2 concepts, 1 set, n=8, budgets 1,2; separate folder.
# Outputs (results/ask1-trace/, smoke: results/ask1-trace-smoke/): commit trace_analysis.json, search/config.json,
# search/status.json, env.txt, data_sha256.txt only. traces/** (task cases), search/rows.jsonl and logs: NEVER in git.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/ask1-trace; [ "${SMOKE:-0}" = 1 ] && OUT=results/ask1-trace-smoke
mkdir -p "$OUT/search"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
PT="python3 -I experiments/ASK1-PRETEST/pretest.py"; G=experiments/ASK1-PRETEST/groups.json
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
FAM=data/oracle2/families; WIT=data/ask1/witnesses.json
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_FAMILIES || true
if [ "${SMOKE:-0}" = 1 ]; then
  ARGS="--keys S0:c1,S0:c2 --sets 1 --ns 8 --budgets 1,2 --hidden 16"
else
  ARGS="--sets ${TRACE_SETS:-3} --ns ${TRACE_NS:-8,32} --budgets ${TRACE_BUDGETS:-10,60} --hidden 32"
fi

step "0 data (hashes only)"
for f in S0 S1 S2 S3; do test -f "$FAM/$f.json"; done
test -f "$WIT"; for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$FAM"/S?.json "$WIT" "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
REI_BACKEND=python python3 -m unittest tests.test_ask1_pretest tests.test_observe > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"

step "2 traced search (DETAILED; same case sets as the frozen run)"
# shellcheck disable=SC2086
REI_OBSERVE=DETAILED $PT search "$OUT/search" --families "$FAM" --groups "$G" --io "$IO" --traces "$OUT/traces" $ARGS > "$OUT/search.log" 2>&1
tail -n 1 "$OUT/search.log"

step "3 trace analysis (counts only)"
REI_BACKEND=python python3 -I experiments/ASK1-PRETEST/analyze_traces.py "$OUT" --groups "$G" --witnesses "$WIT" \
  --json "$OUT/trace_analysis.json" > "$OUT/trace_analysis.log" 2>&1
tail -n 12 "$OUT/trace_analysis.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
