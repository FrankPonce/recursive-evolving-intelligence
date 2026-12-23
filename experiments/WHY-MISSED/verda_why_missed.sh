#!/usr/bin/env bash
# WHY-MISSED (experiments/WHY-MISSED/PLAN.md; frozen by the commit that adds this file). Custodian diagnostic on dev592.
# The main session launches; SMOKE=1 first. Staged data, NEVER in git:
#   data/dev/S0A..S3B-io.json (or data/dev9io)   data/oracle2/families/S0..S3.json   (as ORACLE-2)
#   optional: data/why/witnesses.json ({"witnesses": {"S0:label": program}}): without it, form (a) can seldom be told from depth
# Steps (results/why-missed/): 1 build, unit gate, made-up control under both backends; 2 identity, tool off / on, 64 tasks;
#   3 default single shot, every task; 4 learning run (ONE REI ON) with and without the tool, identity, every task;
#   5 reports; 6 the kill test of step replay
# Commit only: report*.txt report*.json identity*.json verdict.json env.txt data_sha256.txt unit.log control-*.log run.log
#   (rows, traces, why-w*.jsonl, pred*.jsonl: never)
# Usage: SMOKE=1 bash experiments/WHY-MISSED/verda_why_missed.sh ; then bash experiments/WHY-MISSED/verda_why_missed.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/why-missed
if [ "${SMOKE:-0}" = 1 ]; then OUT=results/why-missed-smoke; rm -rf "$OUT"; LIM="--limit 8"; ILIM="--limit 4"; LLIM="--limit 1"; SECS=1; N=4
else LIM=""; ILIM="--limit 64"; LLIM=""; SECS=10; N=100; [ ! -e "$OUT" ] || { echo "refused: $OUT exists (one reporting run)"; exit 1; }; fi
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
quiet() { local log=$1; shift; "$@" > "$log" 2>&1 || { tail -n 40 "$log"; echo "FAILED: $log"; exit 1; }; }
for v in $(env | grep -o '^REI_[A-Z0-9_]*' || true); do unset "$v"; done
export OMP_NUM_THREADS=1 PYTHONIOENCODING=utf-8
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
FAM="$ROOT/data/oracle2/families"; WIT="$ROOT/data/why/witnesses.json"; ARM=NEW+ALL+M2r+W2
IDT="python3 -I experiments/FAILURE-PROFILER/identity.py"

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
for f in S0 S1 S2 S3; do test -f "$FAM/$f.json"; done
sha256sum "$IO"/S*-io.json "$FAM"/S?.json | tee "$OUT/data_sha256.txt"
if [ -f "$WIT" ]; then sha256sum "$WIT" | tee -a "$OUT/data_sha256.txt"; else echo "no witness file"; WIT=""; fi

step "1 build, unit gate, made-up control under python and native3"
quiet "$OUT/native_build.log" bash native/harness/build_linux.sh
quiet "$OUT/unit.log" python3 -m unittest tests.test_whymissed tests.test_observe tests.test_trace_report tests.test_oracle2 tests.test_provenance
tail -n 1 "$OUT/unit.log"
for b in python native3; do quiet "$OUT/control-$b.log" python3 -I experiments/WHY-MISSED/control.py "$OUT/ctl-$b" --backend $b --seconds 2; tail -n 1 "$OUT/control-$b.log"; done
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "workers $W"; } | tee "$OUT/env.txt"
bm() { local dest=$1; shift; quiet "$dest.log" python3 -I experiments/EXT-3/bench_mode.py "$dest" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' \
         --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" --no-compile "$@"; }
why() { export REI_WHY_FAMILIES="$FAM" REI_WHY_WITNESSES="$WIT"; }; nowhy() { unset REI_WHY_FAMILIES REI_WHY_WITNESSES REI_WHY_SPLIT || true; }

step "2 identity, tool off and on"
bm "$OUT/id_off" $ILIM; why; bm "$OUT/id_on" $ILIM; nowhy
quiet "$OUT/identity.log" $IDT "$OUT/id_off" "$OUT/id_on" --json "$OUT/identity.json"; grep rows_differing "$OUT/identity.json"

step "3 default single shot, work $SECS s, then asking"
why; bm "$OUT/ss" $LIM; nowhy
NSS=$(cat "$OUT"/ss/rows-w*.jsonl | wc -l); echo "tasks: $NSS"

step "4 learning run (ONE REI ON), without and with the tool"
lr() { local dest=$1; shift; quiet "$dest.log" env "$@" python3 -I experiments/WHY-MISSED/learn.py "$dest" --io-dir "$IO" --arms ON --budget "$SECS" --backend native3 --workers 4 $LLIM; }
lr "$OUT/learn_off" REI_WHY_OFF=1
why; lr "$OUT/learn" REI_WHY_SPLIT=$(( W > 4 ? W / 4 : 1 )); nowhy
quiet "$OUT/identity-learn.log" $IDT "$OUT/learn_off" "$OUT/learn" --json "$OUT/identity-learn.json"; grep rows_differing "$OUT/identity-learn.json"
NL=$(cat "$OUT"/learn/rows-*.jsonl | wc -l); echo "tasks: $NL"

step "5 reports"
python3 tools/why_report.py "$OUT/ss" --expected "$NSS" --json "$OUT/report-ss.json" | tee "$OUT/report-ss.txt"
python3 tools/why_report.py "$OUT/learn" --expected "$NL" --json "$OUT/report-learn.json" | tee "$OUT/report-learn.txt"
if [ "${SMOKE:-0}" != 1 ]; then python3 tools/why_report.py "$OUT/ss" "$OUT/learn" --json "$OUT/report-ss-learn.json" > "$OUT/report-ss-learn.txt"; tail -n 1 "$OUT/report-ss-learn.txt"; fi

step "6 kill test of step replay (counts only)"
quiet "$OUT/predict.log" python3 -I experiments/WHY-MISSED/predict.py "$OUT/ss" "$OUT/pred" --io-dir "$IO" --io-glob 'S[0-3][AB]-io.json' \
  --families "$FAM" --backend native3 --workers "$W" --seconds "$SECS" --n "$N"
cp "$OUT/pred/verdict.json" "$OUT/verdict.json"; cat "$OUT/verdict.json"
echo "WHY-MISSED DONE in $(( ($(date +%s) - T0) / 60 )) min"
