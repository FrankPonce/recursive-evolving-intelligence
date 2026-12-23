#!/usr/bin/env bash
# P2+P4 SCHEDULER, rebuilt on main bac4afe (single-shot default = profile + D_COVER4 + MH2V; 2026-12-21). Three parts:
#  - the shared reasoning scheduler (rei/scheduler.py, rei/specialists.py): baseline stages keep today's caps; specialists
#    run on an explicit reallocation of share x S0 from the baseline's tail, after ordinary reasoning fails;
#  - the PARALLEL-B portfolio with a selector (rei/portfolio.py): with MH2V installed every member's fitting candidate goes
#    to MH2's grouping and the verifier rerank (incumbent = the highest-priority baseline fit); work-budget results stay
#    independent of the core count;
#  - COMPASS-1 value pool (rei/value_pool.py, native pool.rs): batched property signatures for learned scorers.
# Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Archive root = claude/scheduler2; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh. BASE=/path/to/unpacked
# origin-main (bac4afe) is required for the identity parts.
# Steps (results/scheduler2/):
#   1 native build; 2 unit gate must pass
#   3 no specialist, work 10 s, W workers x 1 core, dev592 / dev83 / SM55, legacy-256 and seq-8192: rows vs main (BASE)
#   4 specialists (cond; + poly when rei.poly is present) vs none, seq-8192, W workers x 1 core: fixed work (work 10 s)
#     and fixed latency (wall 10 s), reported separately
#   5 portfolio with the selector vs serial, wall 10 s, W/4 workers x 4 cores, seq-8192, dev83 and dev592; plus the
#     portfolio's work-budget determinism on dev83 (forked x 4 cores vs sequential x 1 core, same worker count)
#   VERDICTS (frozen before results)
#   SCHEDULER: adopt the scheduler-installed specialists ONLY if
#     (a) no specialist installed: rows identical to main on all six step-3 runs;
#     (b) fixed work: hidden-valid with specialists not lower on any of dev592 / dev83 / SM55, higher in total;
#     (c) fixed latency: the same test on the wall runs.
#     The rule names POLY + COND; without rei.poly the run measures COND alone and says so.
#   PORTFOLIO (the PARALLEL-B rule, unchanged): default for multi-core layouts ONLY if (i) hidden-valid summed over dev83 +
#     dev592 is higher with the portfolio and not lower on either set; (ii) wrong fits not higher on either set; (iii) the
#     step-3 identity holds (work rows with 1 core per worker = main: the portfolio resolves to serial there); (iv) the
#     unit gate passed. Otherwise it stays opt-in (REI_PORTFOLIO=auto).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/scheduler2; mkdir -p "$OUT"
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
python3 -m unittest tests.test_scheduler tests.test_portfolio tests.test_value_pool tests.test_multihyp tests.test_parallel_batch tests.test_seq_default tests.test_seq_limits \
  tests.test_import_order tests.test_v7 tests.test_work tests.test_build_table tests.test_seqops_native tests.test_lang_str tests.test_parallel > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
echo "unit gate passed" > "$OUT/unit_gate.txt"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
WQ=$(( W / 4 )); [ "$WQ" -ge 1 ] || WQ=1
echo "workers (one per physical core): $W; portfolio layout: $WQ workers x 4 cores"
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

step "5 portfolio with the selector vs serial, wall ${SECS} s, $WQ workers x 4 cores, seq-8192"
for st in dev83 dev592; do
  src $st
  REI_LIMITS=seq-8192 $BM "$OUT/pfwall_serial_$st" "${SRC[@]}" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/pfwall_serial_$st.log" 2>&1; tail -n 1 "$OUT/pfwall_serial_$st.log"
  REI_LIMITS=seq-8192 REI_PORTFOLIO=auto $BM "$OUT/pfwall_pf_$st" "${SRC[@]}" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/pfwall_pf_$st.log" 2>&1; tail -n 1 "$OUT/pfwall_pf_$st.log"
  python3 -I -c "import glob, json, sys, collections; rs = [json.loads(l) for f in glob.glob(sys.argv[1] + '/rows-w*.jsonl') for l in open(f) if l.strip()]; w = collections.Counter((r.get('portfolio') or {}).get('winner') for r in rs); print('  portfolio solves', sum(bool(r.get('portfolio')) for r in rs), '/', len(rs), '; selected', sum(bool((r.get('portfolio') or {}).get('selected')) for r in rs), '; replaced by the selector', sum(str(r.get('via') or '').startswith('multihyp:') for r in rs), '; winners', dict(w))" "$OUT/pfwall_pf_$st"
done
src dev83
REI_LIMITS=seq-8192 REI_PORTFOLIO=fork $BM "$OUT/det_fork" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/det_fork.log" 2>&1; tail -n 1 "$OUT/det_fork.log"
REI_LIMITS=seq-8192 REI_PORTFOLIO=seq $BM "$OUT/det_seq" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" $LIM > "$OUT/det_seq.log" 2>&1; tail -n 1 "$OUT/det_seq.log"
echo -n "portfolio determinism (fork vs seq, work budget): "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/det_seq" "$OUT/det_fork" | tail -n 1 | tee "$OUT/determinism.txt"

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
print('SCHEDULER VERDICT:', 'ADOPT THE SCHEDULER-INSTALLED SPECIALISTS (rule met)' if ok else 'DO NOT ADOPT (rule not met); the scheduler stays with no specialist by default')
import os
p = {(k, st): json.load(open(f'{out}/pfwall_{k}_{st}/summary.json'))['arms'][arm] for k in ('serial', 'pf') for st in ('dev83', 'dev592')}
hv = {st: (p[('serial', st)]['hidden_valid'], p[('pf', st)]['hidden_valid']) for st in ('dev83', 'dev592')}
wf = {st: (p[('serial', st)]['wrong_fit'], p[('pf', st)]['wrong_fit']) for st in ('dev83', 'dev592')}
for st in hv:
    print(f'    portfolio wall {st}: hidden-valid serial {hv[st][0]} portfolio {hv[st][1]}; wrong fits serial {wf[st][0]} portfolio {wf[st][1]}')
i = sum(v[1] for v in hv.values()) > sum(v[0] for v in hv.values()) and all(v[1] >= v[0] for v in hv.values())
ii = all(v[1] <= v[0] for v in wf.values())
iv = os.path.exists(f'{out}/unit_gate.txt')
det = open(f'{out}/determinism.txt').read().strip() if os.path.exists(f'{out}/determinism.txt') else 'missing'
print(f'(i) hidden-valid higher in total, not lower on any set: {i}; (ii) wrong fits not higher on any set: {ii}; (iii) identity: {a}; (iv) unit gate: {iv}')
print(f'portfolio determinism under the work budget (fork vs seq; requirement): {det}')
print('PORTFOLIO VERDICT:', 'PORTFOLIO (WITH THE SELECTOR) DEFAULT FOR MULTI-CORE LAYOUTS (rule met)' if (i and ii and a and iv) else 'KEEP OPT-IN, DEFAULT OFF (rule not met)')
PY
echo "SCHEDULER2 DONE in $(( ($(date +%s) - T0) / 60 )) min"
