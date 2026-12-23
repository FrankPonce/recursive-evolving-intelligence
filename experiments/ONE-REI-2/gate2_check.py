"""ONE-REI-2 follow-up gate (GATE2.md): checks part 1 (unit suites in trees A, B, C, with one rerun of each failing module
alone) and part 2 (identity, one ONE stream, Python identity, Gate 0, single-shot rows of C against M).

    python3 -I experiments/ONE-REI-2/gate2_check.py OUT OR1 [--smoke]
OUT: the gate's output folder (unit_A.log, unit_B.log, unit_C.log, rerun_<T>_<module>.log, identity_native.json,
c_one/, identity_python.json, gate0.log, ss_C/, ss_M/). OR1: the frozen run's results folder (one/ONE__S0-S3_XYZW.jsonl).
Writes OUT/gate2.json and prints the mechanical result and the failures that need a reading.
"""
import argparse
import json
import re
import sys
from pathlib import Path

KNOWN_ENV = {'test_eden1', 'test_eden3d', 'test_liquid', 'test_paper_sources'}
DET_KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')
SS_KEYS = ('units', 'exhausted', 'found', 'via', 'fit', 'hidden_kernel', 'program', 'error')
LINE = re.compile(r'^(FAIL|ERROR): (\S+) \(([^)]*)\)')


def failures(log):
    """test ids that failed or errored in a unittest log: 'module.Class.test' (import failures: 'module')"""
    out = set()
    if not log.exists():
        return None
    for l in log.read_text(encoding='utf-8', errors='replace').splitlines():
        m = LINE.match(l)
        if m:
            full = m.group(3).replace('unittest.loader._FailedTest.', 'tests.')
            out.add(full[len('tests.'):] if full.startswith('tests.') else full)
    return out


def module(tid):
    return tid.split('.')[0]


def ok_tail(log):
    t = log.read_text(encoding='utf-8', errors='replace').strip().splitlines() if log.exists() else []
    return t[-1] if t else ''


def rows(p):
    if not p.exists():
        return None
    with open(p, encoding='utf-8') as fh:
        return [json.loads(l) for l in fh if l.strip()]


def ss_rows(d):
    out = {}
    for p in sorted(Path(d).glob('rows-w*.jsonl')):
        for r in rows(p) or []:
            if 'id' in r:
                out[r['id']] = {k: r.get(k) for k in SS_KEYS}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('or1'); ap.add_argument('--smoke', action='store_true')
    a = ap.parse_args(argv); out = Path(a.out); rep = {'part 1': {}, 'part 2': {}}
    # ---- part 1 -------------------------------------------------------------------------------------------------------
    final, raw = {}, {}
    for T in 'ABC':
        f = failures(out / f'unit_{T}.log')
        raw[T] = sorted(f) if f is not None else None
        if f is None:
            final[T] = None; continue
        keep = set()
        for t in f:
            m = module(t)
            if m in KNOWN_ENV:
                keep.add(t); continue
            rl = out / f'rerun_{T}_{m}.log'
            if not ok_tail(rl).startswith('OK'):              # cleared only by a rerun alone that ends in OK
                keep.add(t)
        final[T] = keep
        rep['part 1'][f'suite {T}'] = {'last line': ok_tail(out / f'unit_{T}.log'), 'failed in the suite': sorted(f),
                                       'failing after the rerun alone': sorted(keep),
                                       'cleared by the rerun alone': sorted(f - keep)}
    have = all(final[T] is not None for T in 'ABC')
    # known environment modules (no numpy, no git history) fail for the machine, with ids that can differ between trees
    regress = {T: sorted(t for t in final[T] - final['A'] if module(t) not in KNOWN_ENV) for T in 'BC'} if have else None
    outside = sorted({t for T in 'ABC' if final.get(T) for t in final[T] if module(t) not in KNOWN_ENV})
    rep['part 1']['regressions (fail in B or C, not in A)'] = regress
    rep['part 1']['failures outside the known environment set, after reruns (each needs a reading)'] = outside
    p1 = have and not regress['B'] and not regress['C']
    # ---- part 2 -------------------------------------------------------------------------------------------------------
    chk = {}
    idn = out / 'identity_native.json'
    chk['1 native identity (plain Rei() vs the frozen ONE rows)'] = idn.exists() and json.loads(idn.read_text(encoding='utf-8')).get('identical') is True
    ref = rows(Path(a.or1) / 'one' / 'ONE__S0-S3_XYZW.jsonl'); mine = rows(out / 'c_one' / 'ONE__S0-S3_XYZW.jsonl')
    pick = lambda rs: [{k: r.get(k) for k in DET_KEYS} for r in rs]
    same = ref is not None and mine is not None and pick(ref) == pick(mine)
    if a.smoke and ref is not None and mine is not None:          # smoke: fewer sessions and smoke tasks, so only a schema check
        same = bool(mine)
    chk['2 one lifelong stream: run.py ONE on C identical to the frozen ONE arm'] = same
    rep['part 2']['stream rows'] = {'frozen': len(ref or []), 'C': len(mine or []),
                                    'first differing rows': [i for i, (x, y) in enumerate(zip(pick(ref or []), pick(mine or []))) if x != y][:5]}
    idp = out / 'identity_python.json'
    chk['3 Python identity (smoke)'] = idp.exists() and json.loads(idp.read_text(encoding='utf-8')).get('identical') is True
    g0 = (out / 'gate0.log').read_text(encoding='utf-8', errors='replace') if (out / 'gate0.log').exists() else ''
    chk['4 Gate 0 on C'] = 'GATE 0: PASSED' in g0
    sc, sm = ss_rows(out / 'ss_C'), ss_rows(out / 'ss_M')
    diff = sorted(t for t in set(sc) | set(sm) if sc.get(t) != sm.get(t))
    chk['5 single shot: every row of C identical to M'] = bool(sc) and set(sc) == set(sm) and not diff
    rep['part 2']['single shot'] = {'tasks C': len(sc), 'tasks M': len(sm), 'differing tasks': len(diff)}
    rep['part 2']['checks'] = chk
    p2 = all(chk.values())
    rep['mechanical result'] = ('PASS (part 1 still needs the written readings of the failures listed)' if p1 and p2 else
                                'FAIL: ' + '; '.join([*(['part 1 regressions'] if not p1 else []), *[k for k, v in chk.items() if not v]]))
    if a.smoke:
        rep['mechanical result'] = 'SMOKE (not a result): ' + rep['mechanical result']
    (out / 'gate2.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep, indent=1))
    print('\nGATE2:', rep['mechanical result'])
    return 0 if p1 and p2 else 1


if __name__ == '__main__':
    sys.exit(main())
