#!/usr/bin/env bash
# TRACE-LOOP part B (experiments/TRACE-LOOP/PLAN-B.md): DETAILED traces of named configurations on dev592, then the fixed
# before/after report for named pairs. Development diagnostic; main session launches on Verda; SMOKE=1 first.
# Archive root = the commit under study (the report tools come from claude/trace-loop at the freeze), plus staged data,
# NEVER in git: data/dev/S0A..S3B-io.json (or data/dev9io).
#   RUNS="name:ARM[:VAR=VAL[;VAR=VAL]] ..."      configurations run in this archive (ARM: a bench_mode arm label).
#                                               Special variables: TL_BACKEND=python (default native3) and TL_SAMPLE=N
#                                               (a fixed hash-ordered sample of N tasks): the per-candidate columns
#                                               (prunable repeats, tried, lostfit) see Python enumerators only, so under
#                                               native3 most stages print "not visible (native)"; a Python-backend
#                                               sample pair gives them (Python and native3 give identical rows)
#   REPORTS="before,after[,FLAGS] ..."           pairs to report; FLAGS among acc=OLD/NEW (accounting pair),
#                                               rel=S1/S2 (relabeled stages), profile (profile comparison)
#   Example (first use, profiles): RUNS="ss:NEW+ALL+M2r+W2 ll:LIFELONG" REPORTS="ss,ll,profile"
#   A comparison across two commits: run this script in each archive (one RUNS entry each), then
#   python3 tools/trace_report.py DIR_A DIR_B ... on the two run directories.
# Steps (results/trace-loop/): 1 native build; unit gate (parallel); 2 identity OFF vs DETAILED on the first 64 tasks of the
#   first configuration (stop on any difference); 3 each configuration at DETAILED, work 10 s, native3; 4 each report
# Commit only: report-*.txt report-*.json identity.json env.txt data_sha256.txt unit-*.log run.log (traces, rows: never)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/trace-loop; [ "${SMOKE:-0}" = 1 ] && OUT=results/trace-loop-smoke
mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
: "${RUNS:?set RUNS}"; : "${REPORTS:?set REPORTS}"
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_VOCAB REI_COMPRESS REI_LIB_BOUND REI_REFLEX REI_ORACLE2_ARM \
  REI_ORACLE2_FAMILIES REI_OBSERVE REI_BACKEND LOO_STAGES || true
if [ "${SMOKE:-0}" = 1 ]; then LIM="--limit 8"; ILIM="--limit 4"; SECS=1; else LIM=""; ILIM="--limit 64"; SECS=10; fi

step "0 data (hashes only)"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
sha256sum "$IO"/S*-io.json | tee "$OUT/data_sha256.txt"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name' || true; python3 --version; echo "RUNS=$RUNS"; echo "REPORTS=$REPORTS"; } > "$OUT/env.txt"

step "1 native build and unit gate (parallel processes)"
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1
python3 -m unittest tests.test_trace_report > "$OUT/unit-trace.log" 2>&1 & P1=$!
python3 -m unittest tests.test_observe > "$OUT/unit-observe.log" 2>&1 & P2=$!
python3 -m unittest tests.test_provenance > "$OUT/unit-provenance.log" 2>&1 & P3=$!
RC=0; wait "$P1" || RC=1; wait "$P2" || RC=1; wait "$P3" || RC=1
tail -n 1 "$OUT"/unit-*.log
[ "$RC" = 0 ] || { echo "UNIT GATE FAILED"; tail -n 30 "$OUT"/unit-*.log; exit 1; }
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"

# name:ARM[:VAR=VAL;VAR=VAL] -> runs bench_mode with those variables exported for that run only
run_cfg() {
  local spec=$1 level=$2 dest=$3 lim=$4
  local name=${spec%%:*}; local rest=${spec#*:}; local arm=${rest%%:*}; local envs=""
  [ "$rest" != "$arm" ] && envs=${rest#*:}
  ( set -f
    IFS=';'; for kv in $envs; do [ -n "$kv" ] && export "$kv"; done; unset IFS
    local src=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json')
    if [ -n "${TL_SAMPLE:-}" ]; then
      python3 - "$IO" "$TL_SAMPLE" "$OUT/sample-$TL_SAMPLE.jsonl" <<'PY'
import hashlib, json, sys
from pathlib import Path
io, n, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
rows = []
for f in sorted(Path(io).glob('S[0-3][AB]-io.json')):
    s = f.name[:-len('-io.json')]
    for t in json.load(open(f, encoding='utf-8'))['tasks']:
        rows.append({'id': f'{s}:{t["id"]}', 'cases': t['cases'], 'hidden': t.get('hidden', [])})
rows.sort(key=lambda r: hashlib.sha256(('trace-loop-sample-v1:' + r['id']).encode()).hexdigest())
with open(out, 'w', encoding='utf-8') as fh:
    for r in sorted(rows[:n], key=lambda r: r['id']):
        fh.write(json.dumps(r) + '\n')
PY
      src=(--tasks "$OUT/sample-$TL_SAMPLE.jsonl")
    fi
    REI_OBSERVE=$level $BM "$dest" "${src[@]}" --arms "$arm" --budget "work:$SECS" \
      --backend "${TL_BACKEND:-native3}" --workers "$W" --no-compile $lim )
}

FIRST=${RUNS%% *}
step "2 identity: OFF vs DETAILED, first 64 tasks of ${FIRST%%:*}"
rm -rf "$OUT/id_off" "$OUT/id_det"
run_cfg "$FIRST" OFF "$OUT/id_off" "$ILIM" > "$OUT/id_off.log" 2>&1 || { tail -n 30 "$OUT/id_off.log"; exit 1; }
run_cfg "$FIRST" DETAILED "$OUT/id_det" "$ILIM" > "$OUT/id_det.log" 2>&1 || { tail -n 30 "$OUT/id_det.log"; exit 1; }
python3 -I experiments/FAILURE-PROFILER/identity.py "$OUT/id_off" "$OUT/id_det" --json "$OUT/identity.json" || { echo "IDENTITY FAILED: stop"; exit 1; }

step "3 configurations at DETAILED (work ${SECS} s; backend native3 unless the run sets TL_BACKEND)"
for spec in $RUNS; do
  name=${spec%%:*}; rm -rf "$OUT/run-$name"
  run_cfg "$spec" DETAILED "$OUT/run-$name" "$LIM" > "$OUT/run-$name.log" 2>&1 || { tail -n 30 "$OUT/run-$name.log"; exit 1; }
  echo "$name: $(tail -n 1 "$OUT/run-$name.log")"
done

step "4 reports (one screen each; the rest in JSON)"
for pair in $REPORTS; do
  IFS=',' read -r A B FLAGS1 FLAGS2 FLAGS3 <<< "$pair"; ARGS=()
  for fl in ${FLAGS1:-} ${FLAGS2:-} ${FLAGS3:-}; do
    case "$fl" in
      acc=*) ARGS+=(--accounting-pair "$(echo "${fl#acc=}" | tr '/' ',')");;
      rel=*) ARGS+=(--relabeled "$(echo "${fl#rel=}" | tr '/' ',')");;
      profile) ARGS+=(--profile-comparison);;
    esac
  done
  python3 tools/trace_report.py "$OUT/run-$A" "$OUT/run-$B" "${ARGS[@]}" --json "$OUT/report-$A-$B.json" > "$OUT/report-$A-$B.txt" 2>&1 \
    || { tail -n 30 "$OUT/report-$A-$B.txt"; exit 1; }
  cat "$OUT/report-$A-$B.txt"
done
echo "done in $(( ($(date +%s) - T0) / 60 )) min"
