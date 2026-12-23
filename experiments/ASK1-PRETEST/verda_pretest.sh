#!/usr/bin/env bash
# ASK-1 pre-test (audit O2; experiments/ASK1-PRETEST/PLAN.md; rule frozen before results). Custodian job, development /
# spent material only. Main session launches on a Verda CPU machine; SMOKE=1 first. Smoke and full write separate folders.
# Archive root = claude/ask1-pretest, plus staged data, NEVER in git:
#   data/oracle2/families/S0.json..S3.json            the dev592 families' reference concepts (custodian format)
#   data/ask1/witnesses.json                          the custodian's H12 witness programs (custodian only)
#   data/dev/S0A..S3B-io.json (or data/dev9io)        the dev592 io: ONLY the input length / value distribution is read
# Steps (results/ask1-pretest/, smoke: results/ask1-pretest-smoke/):
#   1 native build; unit gate (tests.test_ask1_pretest)
#   2 express: the H12 witnesses run on every case set + 500 extra inputs from the family's input distribution
#   3 search: per (concept, case set, n) the budgets in increasing order, stop at the first hidden-exact solve;
#     24 concepts x 3 case sets x n in {8,16,32} x budgets {10,60,180,600} reference s; one pinned worker per physical core
#   4 verdict_pretest.py (counts only)
#   5 descriptive (owner request, not in the rule): analyze_traces.py over the DETAILED traces recorded during step 3
#     (rei/observe.py; it changes no row). The raw traces in $OUT/traces contain task cases: custodian only, NEVER in git.
# Estimated full run: worst case (every H12 job runs all four budgets) 108 x 850 s + E12 jobs (mostly solved at 10 s)
# = about 94,000 s of work over 8 workers: about 3.3 h, plus about 5 min build and gate. Smoke: about 10 min.
# Usage (archive root): SMOKE=1 bash experiments/ASK1-PRETEST/verda_pretest.sh ; then bash experiments/ASK1-PRETEST/verda_pretest.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/ask1-pretest; [ "${SMOKE:-0}" = 1 ] && OUT=results/ask1-pretest-smoke
mkdir -p "$OUT/search" "$OUT/express"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
PT="python3 -I experiments/ASK1-PRETEST/pretest.py"; G=experiments/ASK1-PRETEST/groups.json
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
FAM=data/oracle2/families; WIT=data/ask1/witnesses.json
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_FAMILIES || true
if [ "${SMOKE:-0}" = 1 ]; then
  SEARCH_ARGS="--keys S0:c1,S0:c2 --sets 1 --ns 8 --budgets 1,2 --hidden 16"
else
  SEARCH_ARGS="--sets 3 --ns 8,16,32 --budgets 10,60,180,600 --hidden 32"
fi

step "0 data (hashes only)"
for f in S0 S1 S2 S3; do test -f "$FAM/$f.json"; done
test -f "$WIT"; for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$FAM"/S?.json "$WIT" "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build and unit gate"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
UNIT_OK=1
REI_BACKEND=python python3 -m unittest tests.test_ask1_pretest > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"
[ "$UNIT_OK" = 1 ] || { tail -n 30 "$OUT/unit.log"; echo "UNIT GATE FAILED"; exit 1; }

step "2 expressibility: H12 witnesses on the family input distribution"
REI_BACKEND=python $PT express "$OUT/express" --families "$FAM" --groups "$G" --witnesses "$WIT" --io "$IO" > "$OUT/express.log" 2>&1
tail -n 1 "$OUT/express.log"

step "3 search test (stop at the first hidden-exact budget per job)"
# shellcheck disable=SC2086
REI_OBSERVE=DETAILED $PT search "$OUT/search" --families "$FAM" --groups "$G" --io "$IO" --traces "$OUT/traces" $SEARCH_ARGS \
  > "$OUT/search.log" 2>&1
tail -n 1 "$OUT/search.log"

step "4 verdict (counts only)"
python3 -I experiments/ASK1-PRETEST/verdict_pretest.py "$OUT" --unit-ok "$UNIT_OK" | tee "$OUT/verdict.md"

step "5 descriptive trace analysis (counts only; not part of the rule)"
REI_BACKEND=python python3 -I experiments/ASK1-PRETEST/analyze_traces.py "$OUT" --groups "$G" --witnesses "$WIT" \
  --json "$OUT/trace_analysis.json" > "$OUT/trace_analysis.log" 2>&1 || echo "trace analysis failed (descriptive only)"
tail -n 8 "$OUT/trace_analysis.log"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
