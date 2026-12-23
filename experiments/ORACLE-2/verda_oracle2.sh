#!/usr/bin/env bash
# ORACLE-2 (experiments/ORACLE-2/PLAN.md; rule frozen before results): on today's default REI, how many failed development
# tasks become solvable with only the missing concepts? Custodian diagnostic; development / spent material only.
# Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Archive root = claude/oracle2 (main ddfa933 + ORACLE-2), plus staged data, NEVER in git:
#   data/dev/S0A..S3B-io.json (or data/dev9io)      the dev592 io (visible + hidden cases)
#   data/oracle2/families/S0.json..S3.json           the dev592 families' reference concepts (custodian format)
#   optional: data/oracle2/families/<F>.json and data/oracle2/oracle1-io/<F>-io.json for ORACLE-1's families
# Steps (results/oracle2/; only aggregates are ever committed):
#   1 native build; unit gate (tests.test_oracle2) and oracle2_check.py on SYNTHETIC families under python AND native3
#     (injection, cleanup, placebo, positive control, charging); both backends must pass and agree on the control
#   2 arms A / D / B / P (REI_ORACLE2_ARM), arm NEW+ALL+M2r+W2 (today's default), work 10 s, every task, --no-compile
#   3 verdict_oracle2.py (counts only)
# Usage (archive root): SMOKE=1 bash experiments/ORACLE-2/verda_oracle2.sh ; then bash experiments/ORACLE-2/verda_oracle2.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/oracle2; [ "${SMOKE:-0}" = 1 ] && OUT=results/oracle2-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
FAM=data/oracle2/families; O1IO=data/oracle2/oracle1-io
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_ARM || true
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 6"; SECS=1; else LIM=""; SECS=10; fi

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
for f in S0 S1 S2 S3; do test -f "$FAM/$f.json"; done
sha256sum "$IO"/S*-io.json "$FAM"/*.json | tee "$OUT/data_sha256.txt"
HAVE_O1=0
if ls "$O1IO"/*-io.json > /dev/null 2>&1; then
  HAVE_O1=1; sha256sum "$O1IO"/*-io.json | tee -a "$OUT/data_sha256.txt"
  for f in "$O1IO"/*-io.json; do b=$(basename "$f" -io.json); test -f "$FAM/$b.json" || { echo "missing family file for $b"; exit 1; }; done
fi
echo "ORACLE-1 families staged: $HAVE_O1"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; python3 --version; } > "$OUT/env.txt"

step "1 native build, unit gate, synthetic controls under python and native3"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
UNIT_OK=1
REI_BACKEND=python python3 -m unittest tests.test_oracle2 > "$OUT/unit.log" 2>&1 || UNIT_OK=0
tail -n 1 "$OUT/unit.log"
for b in python native3; do
  python3 -I experiments/ORACLE-2/oracle2_check.py --backend $b --json "$OUT/check_$b.json" > "$OUT/check_$b.log" 2>&1 || UNIT_OK=0
  tail -n 1 "$OUT/check_$b.log"
done
python3 -I -c "
import json, sys
a, b = (json.load(open('$OUT/check_%s.json' % k)) for k in ('python', 'native3'))
same = all(a['positive_detail'][arm][f] == b['positive_detail'][arm][f] for arm in ('A', 'D') for f in ('found', 'hidden_ok'))
print('controls agree across backends:', same); sys.exit(0 if same else 1)" || UNIT_OK=0
[ "$UNIT_OK" = 1 ] || { tail -n 30 "$OUT"/unit.log "$OUT"/check_*.log; echo "UNIT GATE / CONTROLS FAILED"; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

step "2 arms A / D / B / P, work ${SECS} s, arm $ARM"
export REI_ORACLE2_FAMILIES="$ROOT/$FAM"
set -f                                              # the io-glob patterns go to bench_mode verbatim
SETS="dev592|--io-dir $IO --io-glob S[0-3][AB]-io.json"
[ "$HAVE_O1" = 1 ] && SETS="$SETS;oracle1|--io-dir $O1IO --io-glob *-io.json"
IFS=';' read -ra SPECS <<< "$SETS"
for spec in "${SPECS[@]}"; do
  set_=${spec%%|*}; src=${spec#*|}
  for a in A D B P; do
    # shellcheck disable=SC2086
    REI_ORACLE2_ARM=$a $BM "$OUT/ss_${set_}_$a" $src --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" --no-compile $LIM \
      > "$OUT/ss_${set_}_$a.log" 2>&1
    echo "$set_ $a: $(tail -n 1 "$OUT/ss_${set_}_$a.log" | cut -c1-160)"
  done
done
set +f

step "3 frozen verdict (counts only)"
python3 -I experiments/ORACLE-2/verdict_oracle2.py "$OUT" "$FAM" --unit-ok "$UNIT_OK" | tee "$OUT/verdict.md"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
