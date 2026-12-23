#!/usr/bin/env bash
# PARALLEL-B (2026-12-21): the single-task portfolio (rei/portfolio.py; REI_PORTFOLIO=auto). REI's stages (COMPOSE,
# deduce, bidir, REI-best peers macfac / conceptgraph / decompose) run on one task at the same time, one forked process
# each; the answer is the highest-priority fitting member (never finish time); later members are cancelled once an earlier
# one fits. Wall budget: every member may use the whole time on the worker's K cores. Work budget: fixed shares, charges of
# the members up to the winner (core-count independent). One core per worker (REI_CPU_SHARE rule) = serial, unchanged.
# Development material only. Main session launches on a Verda CPU machine; SMOKE=1 first (every heavy step scaled down).
# Archive root = claude/parallel-b; staged data as experiments/SEQ-DEFAULT/verda_seq_screen.sh. BASE=/path/to/unpacked
# origin-main (e1d975a) is required for the identity part of the verdict.
# Steps (results/parallel-b/):
#   1 native build; 2 unit gate (incl. tests/test_portfolio.py, fork tests run on Linux) must pass
#   3 work 10 s, W workers x 1 core, REI_PORTFOLIO=auto (resolves to serial) vs main (BASE): rows must be identical
#   4 work 10 s on dev83, W/4 workers: forked portfolio (4 cores each) vs the sequential executor (1 core each) - the
#     portfolio's own determinism (rows must be identical; requirement, informational for the verdict)
#   5 wall 10 s on dev83 and dev592, W/4 workers x 4 cores, profile arm, seq-8192: portfolio vs serial (same layout)
#   VERDICT (frozen before results): portfolio becomes the default for multi-core layouts ONLY if
#     (i)   hidden-valid summed over dev83 + dev592 is higher with the portfolio, and not lower on either set;
#     (ii)  wrong fits are not higher on either set;
#     (iii) step 3 rows identical to main on dev592 and dev83 (legacy-256 and seq-8192);
#     (iv)  the unit gate passed (the script stops otherwise).
#   Otherwise it stays opt-in (REI_PORTFOLIO=auto), default off. REI_LEGACY_DEFAULTS=1 always keeps serial.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"; cd "$ROOT"
OUT=results/parallel-b; mkdir -p "$OUT"
exec > >(tee -a "$OUT/run.log") 2>&1
T0=$(date +%s); step() { echo; echo "=== $(date -u +%Y-%m-%dT%H:%M:%SZ) [$(( ($(date +%s) - T0) / 60 )) min] $*"; }
BM="python3 -I experiments/EXT-3/bench_mode.py"; ARM=NEW+ALL+M2r+W2
IO=data/dev; [ -f "$IO/S0A-io.json" ] || IO=data/dev9io
DEV83=data/ext3/dev_native_all.jsonl
LIM=""; [ "${SMOKE:-0}" = 1 ] && LIM="--limit 6"
SECS=10; [ "${SMOKE:-0}" = 1 ] && SECS=1
unset REI_LEGACY_DEFAULTS REI_PROFILE REI_SS_EXTRAS REI_LIMITS REI_PARALLEL_BATCH REI_PARALLEL_THREADS REI_CPU_SHARE REI_PORTFOLIO || true

step "0 data"
for s in S0A S0B S1A S1B S2A S2B S3A S3B; do test -f "$IO/$s-io.json"; done
test -f "$DEV83"
{ echo "repo_commit: $(git rev-parse HEAD 2>/dev/null || echo archive)"; lscpu | grep 'Model name'; nproc; free -g | head -2; python3 --version; } > "$OUT/env.txt"
if [ -z "${BASE:-}" ] || [ ! -d "$BASE" ]; then echo "BASE (origin-main tree) not set: the identity part (iii) cannot pass"; fi

step "1 native build"
PYU=$(python3 -I -c "import unicodedata; print(unicodedata.unidata_version)")
TBU=$(grep -o 'UNIDATA_VERSION: &str = "[^"]*"' native/rei_native/src/unicode_tables.rs | cut -d'"' -f2)
if [ "$PYU" != "$TBU" ]; then python3 -I native/rei_native/tools/gen_unicode.py; fi
bash native/harness/build_linux.sh > "$OUT/native_build.log" 2>&1 || { tail -n 40 "$OUT/native_build.log"; exit 1; }
tail -n 2 "$OUT/native_build.log"
if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then (cd "$BASE" && bash native/harness/build_linux.sh > /dev/null 2>&1); fi

step "2 unit gate"
python3 -m unittest tests.test_portfolio tests.test_parallel_batch tests.test_seq_default tests.test_seq_limits tests.test_import_order \
  tests.test_v7 tests.test_work tests.test_build_table tests.test_seqops_native tests.test_lang_str tests.test_parallel > "$OUT/unit_native.log" 2>&1 || { tail -n 30 "$OUT/unit_native.log"; exit 1; }
tail -n 1 "$OUT/unit_native.log"
REI_BACKEND=python python3 -m unittest tests.test_profiles tests.test_to_python tests.test_packing tests.test_lang_str \
  tests.test_induce_sm tests.test_witness tests.test_store1 tests.test_induce_cond tests.test_multihyp tests.test_cover > "$OUT/unit.log" 2>&1 || { tail -n 30 "$OUT/unit.log"; exit 1; }
tail -n 1 "$OUT/unit.log"
echo "unit gate passed" > "$OUT/unit_gate.txt"
W=$(python3 -I -c "import sys; sys.path.insert(0, '.'); from rei import bench; print(len(bench.physical_cpus(bench.topology())) or 2)")
WQ=$(( W / 4 )); [ "$WQ" -ge 1 ] || WQ=1
echo "workers (one per physical core): $W; portfolio layout: $WQ workers x 4 cores"

step "3 work ${SECS} s, $W workers x 1 core: REI_PORTFOLIO=auto (serial) vs main"
for P in legacy-256 seq-8192; do
  for st in dev592 dev83; do
    if [ $st = dev592 ]; then SRC=(--io-dir "$ROOT/$IO" --io-glob 'S[0-3][AB]-io.json'); else SRC=(--tasks "$ROOT/$DEV83"); fi
    REI_LIMITS=$P REI_PORTFOLIO=auto $BM "$OUT/pf_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$OUT/pf_${st}_$P.log" 2>&1; tail -n 1 "$OUT/pf_${st}_$P.log"
    if [ -n "${BASE:-}" ] && [ -d "$BASE" ]; then
      (cd "$BASE" && REI_LIMITS=$P python3 -I experiments/EXT-3/bench_mode.py "$ROOT/$OUT/main_${st}_$P" "${SRC[@]}" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$W" $LIM > "$ROOT/$OUT/main_${st}_$P.log" 2>&1)
      echo -n "$st $P: "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/main_${st}_$P" "$OUT/pf_${st}_$P" | tail -n 1
    fi
  done
done 2>&1 | tee "$OUT/identity.txt"

step "4 work ${SECS} s on dev83, $WQ workers: forked portfolio (4 cores) vs sequential executor (1 core)"
REI_LIMITS=seq-8192 REI_PORTFOLIO=fork $BM "$OUT/det_fork" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/det_fork.log" 2>&1; tail -n 1 "$OUT/det_fork.log"
REI_LIMITS=seq-8192 REI_PORTFOLIO=seq $BM "$OUT/det_seq" --tasks "$DEV83" --arms $ARM --budget "work:$SECS" --backend native3 --workers "$WQ" $LIM > "$OUT/det_seq.log" 2>&1; tail -n 1 "$OUT/det_seq.log"
echo -n "portfolio determinism (fork vs seq): "; python3 -I experiments/SEQ-MEM/compare_rows.py "$OUT/det_seq" "$OUT/det_fork" | tail -n 1 | tee "$OUT/determinism.txt"

step "5 wall ${SECS} s, $WQ workers x 4 cores, seq-8192: portfolio vs serial"
for st in dev83 dev592; do
  if [ $st = dev592 ]; then SRC=(--io-dir "$IO" --io-glob 'S[0-3][AB]-io.json'); else SRC=(--tasks "$DEV83"); fi
  REI_LIMITS=seq-8192 $BM "$OUT/wall_serial_$st" "${SRC[@]}" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/wall_serial_$st.log" 2>&1; tail -n 1 "$OUT/wall_serial_$st.log"
  REI_LIMITS=seq-8192 REI_PORTFOLIO=auto $BM "$OUT/wall_pf_$st" "${SRC[@]}" --arms $ARM --budget "wall:$SECS" --backend native3 --workers "$WQ" --cores-per-worker 4 $LIM > "$OUT/wall_pf_$st.log" 2>&1; tail -n 1 "$OUT/wall_pf_$st.log"
  python3 -I -c "import glob, json, sys, collections; rs = [json.loads(l) for f in glob.glob(sys.argv[1] + '/rows-w*.jsonl') for l in open(f) if l.strip()]; w = collections.Counter((r.get('portfolio') or {}).get('winner') for r in rs); print('  portfolio solves', sum(bool(r.get('portfolio')) for r in rs), '/', len(rs), '; winners', dict(w))" "$OUT/wall_pf_$st"
done

step "VERDICT"
python3 -I - "$OUT" "$ARM" <<'PY' | tee "$OUT/verdict.txt"
import json, os, sys
out, arm = sys.argv[1], sys.argv[2]
s = {(k, st): json.load(open(f'{out}/wall_{k}_{st}/summary.json'))['arms'][arm] for k in ('serial', 'pf') for st in ('dev83', 'dev592')}
hv = {st: (s[('serial', st)]['hidden_valid'], s[('pf', st)]['hidden_valid']) for st in ('dev83', 'dev592')}
wf = {st: (s[('serial', st)]['wrong_fit'], s[('pf', st)]['wrong_fit']) for st in ('dev83', 'dev592')}
for st in hv:
    print(f'wall {st}: hidden-valid serial {hv[st][0]} portfolio {hv[st][1]}; wrong fits serial {wf[st][0]} portfolio {wf[st][1]}')
i = sum(v[1] for v in hv.values()) > sum(v[0] for v in hv.values()) and all(v[1] >= v[0] for v in hv.values())
ii = all(v[1] <= v[0] for v in wf.values())
ident = [l for l in open(f'{out}/identity.txt').read().splitlines() if l.startswith(('dev592', 'dev83'))]
iii = len(ident) == 4 and all('ROWS IDENTICAL' in l for l in ident)
iv = os.path.exists(f'{out}/unit_gate.txt')
det = open(f'{out}/determinism.txt').read().strip() if os.path.exists(f'{out}/determinism.txt') else 'missing'
print(f'(i) hidden-valid higher in total, not lower on any set: {i}')
print(f'(ii) wrong fits not higher on any set: {ii}')
print(f'(iii) work rows (1 core per worker) identical to main on 4 runs: {iii}')
print(f'(iv) unit gate passed: {iv}')
print(f'portfolio determinism under the work budget (fork vs seq; requirement, not part of the rule): {det}')
print('VERDICT:', 'PORTFOLIO DEFAULT FOR MULTI-CORE LAYOUTS (rule met)' if (i and ii and iii and iv) else 'KEEP OPT-IN, DEFAULT OFF (rule not met)')
PY
echo "PARALLEL-B DONE in $(( ($(date +%s) - T0) / 60 )) min"
