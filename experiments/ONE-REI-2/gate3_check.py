"""ONE-REI-2 third gate (GATE3.md): part 1 compares the unit suites of M (main) and C (the switch on that main), each run
alone, with a verbose rerun alone of every failing module; part 2 checks the switch on C.

    python3 -I experiments/ONE-REI-2/gate3_check.py OUT OR1 [--smoke]
OUT holds unit_M.log, unit_C.log, rerun_<T>_<module>.log (verbose), identity_native.json and identity_native_rows.jsonl
(plain Rei() on C), c_one/ (run.py ONE on C), identity_python.json, gate0.log, ss_C/, ss_M/. OR1: the frozen ONE-REI-2
results folder (reported comparison only). Writes OUT/gate3.json.
"""
import argparse
import json
import re
import sys
from pathlib import Path

DEFAULT_KNOWN = frozenset({'test_eden1', 'test_eden3d', 'test_liquid', 'test_paper_sources'})
KNOWN_ENV = set(DEFAULT_KNOWN)
DET_KEYS = ('kind', 'si', 'phase', 'task_id', 'units', 'fit', 'via', 'prog', 'hidden_ok', 'library_new')
SS_KEYS = ('units', 'exhausted', 'found', 'via', 'fit', 'hidden_kernel', 'program', 'error')
LINE = re.compile(r'^(FAIL|ERROR): (\S+) \(([^)]*)\)')


def norm(full):
    full = full.replace('unittest.loader._FailedTest.', 'tests.')
    return full[len('tests.'):] if full.startswith('tests.') else full


def module(tid):
    return tid.split('.')[0]


def text(p):
    return p.read_text(encoding='utf-8', errors='replace') if p.exists() else None


def failures(t):
    return {norm(m.group(3)) for m in map(LINE.match, t.splitlines()) if m} if t is not None else None


HEAD = re.compile(r'^(\S+) \((\S+)\)')
STATUS = re.compile(r'\.\.\. (ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)$')
BARE = re.compile(r'^(ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)$')


def verbose(t):
    """test id -> 'ok' / 'FAIL' / 'ERROR' / 'skipped' from a verbose unittest log. The status may end the test's own line,
    end a later line (a docstring), or stand alone on a later line (output printed during the test)."""
    out, pending = {}, None
    norm_s = lambda x: 'skipped' if x.startswith('skipped') else x
    for l in (t or '').splitlines():
        l = l.strip()
        h = HEAD.match(l)
        if h and '.' in h.group(2):
            pending = norm(h.group(2))
        if pending is None:
            continue
        m = STATUS.search(l) or BARE.match(l)
        if m:
            out[pending] = norm_s(m.group(1)); pending = None
    return out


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
    global KNOWN_ENV
    kf = out / 'known_env.txt'                         # written by the runner: only what this machine lacks
    KNOWN_ENV = ({l.strip() for l in kf.read_text(encoding='utf-8').splitlines() if l.strip()} if kf.exists() else set(DEFAULT_KNOWN))
    rep['known environment set'] = sorted(KNOWN_ENV)
    final = {}
    for T in 'MC':
        f = failures(text(out / f'unit_{T}.log'))
        if f is None:
            final[T] = None; continue
        keep, cleared, alone_only = set(), set(), set()
        for m in sorted({module(t) for t in f} - KNOWN_ENV):
            v = verbose(text(out / f'rerun_{T}_{m}.log'))
            for t in [t for t in f if module(t) == m]:
                (cleared if v.get(t) in ('ok', 'skipped') else keep).add(t)       # cleared only if THIS test passed alone
            alone_only |= {t for t, s in v.items() if s in ('FAIL', 'ERROR') and t not in f}
        keep |= {t for t in f if module(t) in KNOWN_ENV}
        final[T] = keep | alone_only
        rep['part 1'][f'suite {T}'] = {'last line': (text(out / f'unit_{T}.log') or '').strip().splitlines()[-1:],
                                       'failed in the suite': sorted(f), 'passed alone (cleared)': sorted(cleared),
                                       'failed only when run alone (counted)': sorted(alone_only), 'failing': sorted(final[T])}
    have = all(final[T] is not None for T in 'MC')
    regress = sorted(t for t in final['C'] - final['M'] if module(t) not in KNOWN_ENV) if have else None
    rep['part 1']['regressions (fail in C, not in M)'] = regress
    rep['part 1']['failures outside the known environment set (each needs a reading)'] = sorted(
        {t for T in 'MC' for t in (final.get(T) or ()) if module(t) not in KNOWN_ENV})
    p1 = have and not regress
    chk = {}
    plain, c_one = rows(out / 'identity_native_rows.jsonl'), rows(out / 'c_one' / 'ONE__S0-S3_XYZW.jsonl')
    pick = lambda rs: [{k: r.get(k) for k in DET_KEYS} for r in rs]
    chk['1 switch identity: plain Rei() on C identical to run.py ONE on C'] = bool(plain) and plain is not None and c_one is not None and pick(plain) == pick(c_one)
    rep['part 2']['switch identity'] = {'plain rows': len(plain or []), 'run.py rows': len(c_one or []),
                                        'first differing rows': [i for i, (x, y) in enumerate(zip(pick(plain or []), pick(c_one or []))) if x != y][:5]}
    froz = rows(Path(a.or1) / 'one' / 'ONE__S0-S3_XYZW.jsonl') if a.or1 != 'none' else None
    rep['part 2']['reported: run.py ONE on C against the frozen ONE arm (not a reference: RELATIVE-1 changed ONE)'] = (
        'not given' if froz is None else
        {'identical': c_one is not None and pick(froz) == pick(c_one),
         'differing rows': sum(1 for x, y in zip(pick(froz), pick(c_one or [])) if x != y)})
    idp = out / 'identity_python.json'
    chk['2 Python identity (smoke)'] = idp.exists() and json.loads(idp.read_text(encoding='utf-8')).get('identical') is True
    chk['3 Gate 0 on C'] = 'GATE 0: PASSED' in (text(out / 'gate0.log') or '')
    sc, sm = ss_rows(out / 'ss_C'), ss_rows(out / 'ss_M')
    diff = sorted(t for t in set(sc) | set(sm) if sc.get(t) != sm.get(t))
    chk['4 single shot: every row of C identical to M'] = bool(sc) and set(sc) == set(sm) and not diff
    rep['part 2']['single shot'] = {'tasks C': len(sc), 'tasks M': len(sm), 'differing tasks': len(diff)}
    rep['part 2']['checks'] = chk
    p2 = all(chk.values())
    rep['mechanical result'] = ('PASS (part 1 still needs the written readings of the failures listed)' if p1 and p2 else
                                'FAIL: ' + '; '.join([*(['part 1 regressions'] if not p1 else []), *[k for k, v in chk.items() if not v]]))
    if a.smoke:
        rep['mechanical result'] = 'SMOKE (not a result): ' + rep['mechanical result']
    (out / 'gate3.json').write_text(json.dumps(rep, indent=1), encoding='utf-8')
    print(json.dumps(rep, indent=1)); print('\nGATE3:', rep['mechanical result'])
    return 0 if p1 and p2 else 1


if __name__ == '__main__':
    sys.exit(main())
