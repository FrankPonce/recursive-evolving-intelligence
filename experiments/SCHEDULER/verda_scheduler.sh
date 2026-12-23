#!/usr/bin/env bash
# P2+P4 SCHEDULER (2026-12-21): the shared reasoning scheduler (rei/scheduler.py, rei/specialists.py). Baseline stages keep
# today's caps; specialists run on an explicit reallocation of share x S0 (S0 = the ORIGINAL task budget) taken from the
# baseline's tail only, after ordinary reasoning fails (or as PARALLEL-B members); the work allowance caps everything.
# Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Archive root = claude/scheduler; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh. BASE=/path/to/unpacked
# origin-main is required for the identity part of the verdict.
# Steps (results/scheduler/):
#   1 native build; 2 unit gate (incl. tests/test_scheduler.py, tests/test_portfolio.py) must pass
#   3 no specialist, work 10 s, W workers x 1 core, dev592 / dev83 / SM55, legacy-256 and seq-8192: rows vs main (BASE)
#   4 specialists through the scheduler (cond; + poly when rei.poly is present) vs none, seq-8192, W workers x 1 core,
#     dev592 / dev83 / SM55: fixed work (work 10 s) and fixed latency (wall 10 s), reported separately
#   VERDICT (frozen before results): adopt the scheduler-installed specialists ONLY if
#     (a) no specialist installed: rows identical to main on all six identity runs (step 3);
#     (b) fixed work: hidden-valid with specialists not lower on any of dev592 / dev83 / SM55, higher in total;
#     (c) fixed latency: the same test as (b) on the wall runs.
#   The rule names POLY + COND; if rei.poly is absent on this branch the run measures COND alone and says so (the POLY
#   part is then pending lang-str's migration).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/scheduler; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl; SM=experiments/SM-0/dev
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_CPU_SHARE REI_PORTFOLIO REI_SPECIALISTS || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"; ls "$SM"/SM0-*-io.json > /dev/null
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; python3 --version; } > "$OUT/env.txt"
if [ -z "${BASE:-}" ] || [ ! -d "$BASE" ]; then echo "BASE (origin-main tree) not set: the identity part (a) cannot pass"; fi

step "1 native build"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2)
if [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
tail -n 2 "$OUT/native_build.log"
if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then (cd "$BASE" && bash native/harness/build_linux.sh > /dev/null 2>&1); fi

step "2 unit gate"
python3 -m unittest tests.test_scheduler tests.test_portfolio tests.test_parallel_batch tests.test_seq_default tests.test_seq_limits \
  tests.test_import_order tests.test_v7 tests.test_work tests.test_build_table tests.test_seqops_native tests.test_lang_str tests.test_parallel > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
echo "workers (one per physical core): $W"
SPECS=cond
if python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import solver, specialists, scheduler as S; S.SPECIALIST_FACTORIES['poly']()" > /dev/null 2>&1; then SPECS=cond,poly; fi
echo "specialists measured: $SPECS" | tee "$OUT/specialists.txt"

src() {   # src SET: SRC = bench_mode task arguments (absolute paths)
  case $1 in
    dev592) SRC=(--io-dir "$ROOT/$IO" --io-glob 'S[0-3][AB]-io.json') ;;
    dev83)  SRC=(--tasks "$ROOT/$DEV83") ;;
    sm55)   SRC=(--io-dir "$ROOT/$SM" --io-glob 'SM0-*-io.json') ;;
  esac
}

step "3 no specialist, work ${SECS} s, $W workers x 1 core: rows vs main"
for P in legacy-256 seq-8192; do
  for st in dev592 dev83 sm55; do
    src $st
    REI_LIMITS=$P $BM "$OUT/none_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/none_${st}_$P.log" 2>&1; tail -n 1 "$OUT/none_${st}_$P.log"
    if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then
      (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_${st}_$P.log" 2>&1)
      echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/main_${st}_$P" "$OUT/none_${st}_$P" | tail -n 1
    fi
  done
done 2>&1 | tee "$OUT/identity.txt"

step "4 specialists ($SPECS) vs none, seq-8192, $W workers x 1 core: fixed work and fixed latency"
for kind in work wall; do
  for st in dev592 dev83 sm55; do
    src $st
    if [ $kind = work ]; then
      ln -sfn "none_${st}_seq-8192" "$OUT/base_work_$st"          # the no-specialist work run of step 3
    else
      REI_LIMITS=seq-8192 $BM "$OUT/base_wall_$st" "${SRC[@]}" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/base_wall_$st.log" 2>&1; tail -n 1 "$OUT/base_wall_$st.log"
    fi
    REI_LIMITS=seq-8192 REI_SPECIALISTS=$SPECS $BM "$OUT/spec_${kind}_$st" "${SRC[@]}" --arms $ARM --budget "$kind:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/spec_${kind}_$st.log" 2>&1; tail -n 1 "$OUT/spec_${kind}_$st.log"
    python3 -I -c "import glob, json, sys, collections; rs = [json.loads(l) for f in glob.glob(sys.argv[1] + '/rows-w*.jsonl') for l in open(f) if l.strip()]; acc = collections.Counter(e['name'] for r in rs for e in ((r.get('scheduler') or {}).get('specialists') or []) if e.get('accepted')); ran = collections.Counter(e['name'] for r in rs for e in ((r.get('scheduler') or {}).get('specialists') or [])); print('  specialists ran', dict(ran), 'accepted', dict(acc), '; displacement > 0 in', sum(((r.get('scheduler') or {}).get('displacement_s') or 0) > 0 for r in rs), 'rows')" "$OUT/spec_${kind}_$st"
  done
done

step "VERDICT"
python3 -I - "$OUT" "$ARM" <<'PY' | tee "$OUT/verdict.txt"
import json, sys
out, arm = sys.argv[1], sys.argv[2]
specs = open(f'{out}/specialists.txt').read().split(':')[-1].strip()
ident = [l for l in open(f'{out}/identity.txt').read().splitlines() if l.startswith(('dev592', 'dev83', 'sm55'))]
a = len(ident) == 6 and all('ROWS IDENTICAL' in l for l in ident)
print(f'(a) no specialist: rows identical to main on 6 runs: {a}')
ok = a
for tag, kind in (('b', 'work'), ('c', 'wall')):
    hv = {}
    for st in ('dev592', 'dev83', 'sm55'):
        b = json.load(open(f'{out}/base_{kind}_{st}/summary.json'))['arms'][arm]; s = json.load(open(f'{out}/spec_{kind}_{st}/summary.json'))['arms'][arm]
        hv[st] = (b['hidden_valid'], s['hidden_valid'], b['wrong_fit'], s['wrong_fit'])
        print(f'    {kind} {st}: hidden-valid none {hv[st][0]} specialists {hv[st][1]}; wrong fits none {hv[st][2]} specialists {hv[st][3]}')
    good = all(v[1] >= v[0] for v in hv.values()) and sum(v[1] for v in hv.values()) > sum(v[0] for v in hv.values())
    ok = ok and good
    print(f'({tag}) fixed {"work" if kind == "work" else "latency (wall)"}: not lower on any set, higher in total: {good}')
print(f'specialists measured: {specs}' + ('' if 'poly' in specs else ' (POLY absent on this branch: the POLY part of the rule is pending)'))
print('VERDICT:', 'ADOPT THE SCHEDULER-INSTALLED SPECIALISTS (rule met)' if ok else 'DO NOT ADOPT (rule not met); the scheduler stays with no specialist by default')
PY
echo "SCHEDULER DONE in $(( ($(date +%s) - T0) / 60 )) min"
