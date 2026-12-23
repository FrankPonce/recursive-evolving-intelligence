#!/usr/bin/env bash
# GUIDE-2b (experiments/GUIDE-2b/PLAN.md; frozen with the plan before any result): the merged ranker run of the SMALL-GUIDE
# bake-off, protocol v4. M3 = work until the target is built, guide time charged in native candidates; bar 5x on test.
# Generated worlds only: no dev592, dev83, SM55, concept, custodian or sealed material. The main session launches it on a
# Verda CPU machine (32 physical cores); SMOKE=1 first.
# Archive root = claude/guide-2b at the freeze commit. No data staging: worlds are generated; the realism set is regenerated
# from experiments/TEACH (committed rows + families.py).
# SMOKE=1: the smoke salt (never the run's worlds), full caps, 24 worlds; prints counts, timings and a projection of the
#   full run's CPU time, never M3, a choice or a verdict.
# Commit only: offline.json choice.json constants.json records.json (info) realism.json overlap-*.json smoke.json tree_n.json
#   env.txt unit-*.log run.log (records, models, replay rows: never; they hold task-derived values)
# Usage (archive root): SMOKE=1 bash experiments/GUIDE-2b/verda_guide2b.sh ; then bash experiments/GUIDE-2b/verda_guide2b.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/guide-2b; [ "${SMOKE:-0}" = 1 ] && OUT=results/guide-2b-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
G="python3 experiments/GUIDE-2b/guide2b.py"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_OBSERVE REI_BACKEND \
  GUIDE2B_CAPS GUIDE2B_SALT GUIDE2B_WORLDS GUIDE2B_SMOKE_WORLDS || true
if [ "${SMOKE:-0}" = 1 ]; then
  export GUIDE2B_SALT=guide-2b-smoke-v1 GUIDE2B_WORLDS=24 GUIDE2B_SMOKE_WORLDS=4
fi
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; gcc --version | head -n 1; } > "$OUT/env.txt"

step "1 native builds, then the unit gate (parallel processes; the kernel equality test is required)"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
gcc -O2 -shared -fPIC -o experiments/GUIDE-2b/_featk_native.so experiments/GUIDE-2b/featk.c
export GUIDE2B_REQUIRE_KERNEL=1
python3 -m unittest tests.test_guide2b > "$OUT/unit-guide2b.log" 2>&1 & P1=$!
python3 -m unittest tests.test_guide2b_kernel > "$OUT/unit-kernel.log" 2>&1 & P2=$!
python3 -m unittest tests.test_small_guide_split tests.test_small_guide_arms tests.test_small_guide_replay > "$OUT/unit-small-guide.log" 2>&1 & P3=$!
python3 -m unittest tests.test_provenance > "$OUT/unit-provenance.log" 2>&1 & P4=$!
RC=0; wait "$P1" || RC=1; wait "$P2" || RC=1; wait "$P3" || RC=1; wait "$P4" || RC=1
tail -n 1 "$OUT"/unit-*.log
[ "$RC" = 0 ] || { echo "UNIT GATE FAILED"; tail -n 30 "$OUT"/unit-*.log; exit 1; }
W=$(python3 -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"
run() { local name=$1; shift; $G "$@" --out "$OUT/work" > "$OUT/$name.log" 2>&1 || { tail -n 30 "$OUT/$name.log"; exit 1; }; }

if [ "${SMOKE:-0}" = 1 ]; then
  step "S1 smoke records: completed levels, g, right steps per decision, overlap, heap = replay (both vocabularies)"
  run smoke smoke --workers "$W"; tail -n 1 "$OUT/smoke.log"; cp "$OUT/work/smoke.json" "$OUT/"
fi

step "2 records (two vocabularies; g reported only)"
run records records --workers "$W"; tail -n 1 "$OUT/records.log"

step "3 operator cards"
run cards cards; tail -n 1 "$OUT/cards.log"

step "4 train (train decisions, held-out operators dropped; z-scales, log Z; tree size on val decision ranking)"
run train train; tail -n 1 "$OUT/train.log"; cp "$OUT/work/tree_n.json" "$OUT/"

step "5 constants on this machine, W processes at once (the replay's load), median of 3 each (before any choice on val)"
run constants constants --workers "$W"; cat "$OUT/constants.log"; cp "$OUT/work/constants.json" "$OUT/"

step "6 val replay (every variant) and choices"
run replay-val replay --part val --workers "$W"; tail -n 1 "$OUT/replay-val.log"
run choose choose
if [ "${SMOKE:-0}" != 1 ]; then cat "$OUT/choose.log"; fi
cp "$OUT/work/choice.json" "$OUT/work/overlap-val.json" "$OUT/" 2>/dev/null || true

step "7 test and new_ops (opened once), then the realism set (opened once; not in the smoke)"
run replay-test replay --part test --workers "$W"; tail -n 1 "$OUT/replay-test.log"
run replay-new_ops replay --part new_ops --workers "$W"; tail -n 1 "$OUT/replay-new_ops.log"
if [ "${SMOKE:-0}" != 1 ]; then                      # the realism set is opened once: never in the smoke
  run realism realism --workers "$W"; tail -n 1 "$OUT/realism.log"; cp "$OUT/work/realism.json" "$OUT/"
  run replay-realism replay --part realism --workers "$W"; tail -n 1 "$OUT/replay-realism.log"
fi
cp "$OUT"/work/overlap-*.json "$OUT/"

if [ "${SMOKE:-0}" = 1 ]; then
  rm -f "$OUT/choice.json"
  step "S2 projection of the full run (CPU seconds per target from this smoke; 300 worlds, $W workers)"
  python3 - "$OUT" "$W" <<'PY'
import json, sys
out, w = sys.argv[1], int(sys.argv[2])
full = {'val': 300 * 0.2 * 4, 'test': 300 * 0.3 * 8, 'new_ops': 300 * 0.3 * 4}
tot = 0.0
for part, n in full.items():
    last = [l for l in open(f'{out}/replay-{part}.log', encoding='utf-8') if l.startswith('{')][-1]
    r = json.loads(last); per = r['cpu_s'] / max(1, r['targets']); tot += per * n
    print(part, 'smoke targets', r['targets'], 'cpu s per target', round(per, 1), 'full targets (at most)', int(n))
rec = json.load(open(f'{out}/work/records.json', encoding='utf-8'))['info']
print('records: python s per candidate', rec['python_s_per_candidate'], 'flagged share', round(rec['flagged_share'], 3))
print('projected replay wall time on', w, 'workers: about', round(tot / w / 60), 'min (records, cards, train, constants and realism extra)')
PY
  echo "smoke done in $(( ($(date +%s) - T0) / 60 )) min (no M3, no choice, no verdict printed)"
  exit 0
fi

step "8 summary (frozen bar: 5x on test, better than G2 and FREQ; g reported only)"
run summary summary; cat "$OUT/summary.log"
cp "$OUT/work/offline.json" "$OUT/"
python3 -c "import json; d = json.load(open('$OUT/work/records.json')); json.dump(d['info'], open('$OUT/records.json', 'w'), indent=1)"
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
