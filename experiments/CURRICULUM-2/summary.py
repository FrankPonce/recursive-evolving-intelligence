"""CURRICULUM-2 summary: the frozen decision (PLAN.md section 6), then descriptive counts. Prints no problem.

    python -I summary.py OUT [--test-name test] [--dev-name dev592]      writes OUT/summary.json
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ARMS = ('BASE', 'TAUGHT', 'PLACEBO', 'EXAMPLES')
SCALE = 1e11


def rows(out, name):
    return [json.loads(x) for f in sorted(Path(out).glob(f'{name}-w*.jsonl')) for x in f.read_text(encoding='utf-8').splitlines() if x.strip()]


def table(rs):
    out = {}
    for arm in dict.fromkeys(r['arm'] for r in rs):
        q = [r for r in rs if r['arm'] == arm]; ok = [r for r in q if r['fit'] and r['hidden']]
        cost = sorted((r['units'] or 0) / SCALE for r in ok)
        out[arm] = {'problems': len(q), 'hidden_valid': len(ok), 'wrong_fits': sum(r['fit'] and not r['hidden'] for r in q),
                    'errors': sum('error' in r for r in q), 'compile_errors': sum('compile_error' in r for r in q),
                    'compiled_disagree': sum('compiled' in r and r['compiled'] != r['hidden'] for r in q),
                    'by_kind': dict(collections.Counter(r['kind'] for r in ok)), 'via': dict(collections.Counter(r['via'] for r in ok)),
                    'solves_calling_a_procedure': sum(bool(r.get('calls')) for r in ok),
                    'procedures_used': dict(collections.Counter(c for r in ok for c in r.get('calls', []))),
                    'solved_within_reference_s': {str(s): sum(c <= s for c in cost) for s in (0.1, 0.3, 1, 3, 10)},
                    'median_reference_s_to_solve': round(cost[len(cost) // 2], 3) if cost else None}
    return out


def pairs(rs, a, b):
    """Problems both arms solve: how the cost of the solve compares."""
    by = collections.defaultdict(dict)
    for r in rs: by[r['id']][r['arm']] = r
    good = lambda r: r['fit'] and r['hidden']  # noqa: E731
    both = [(v[a]['units'] / SCALE, v[b]['units'] / SCALE) for v in by.values() if a in v and b in v and good(v[a]) and good(v[b])]
    return {'gained': sum(good(v[a]) and not good(v[b]) for v in by.values() if a in v and b in v),
            'lost': sum(good(v[b]) and not good(v[a]) for v in by.values() if a in v and b in v), 'both': len(both),
            'cheaper_by_half': sum(x <= y / 2 for x, y in both), 'dearer_by_double': sum(x >= 2 * y for x, y in both),
            'reference_s_both': [round(sum(x for x, _ in both), 2), round(sum(y for _, y in both), 2)]}


def by_part(rs):
    """Descriptive: hidden-valid counts of every arm on part of the problems, and TAUGHT against each other arm."""
    good = lambda r: r['fit'] and r['hidden']  # noqa: E731
    parts = {'compositions': lambda r: r['kind'] == 'composition', 'direct': lambda r: r['kind'] == 'direct', 'control': lambda r: r['kind'] == 'control',
             'all without window-totals': lambda r: 'window-totals' not in r['titles'],
             'compositions without window-totals': lambda r: r['kind'] == 'composition' and 'window-totals' not in r['titles']}
    out = {}
    for name, keep in parts.items():
        q = [r for r in rs if keep(r)]; n = {x: sum(r['arm'] == x and good(r) for r in q) for x in ARMS}
        out[name] = {'problems': len({r['id'] for r in q}), 'hidden_valid': n, **{f'TAUGHT - {x}': n['TAUGHT'] - n[x] for x in ('PLACEBO', 'BASE', 'EXAMPLES')},
                     'TAUGHT against PLACEBO': {k: v for k, v in pairs(q, 'TAUGHT', 'PLACEBO').items() if k in ('gained', 'lost', 'both')}}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--test-name', default='test'); ap.add_argument('--dev-name', default='dev592')
    ap.add_argument('--complete', type=int, default=80); a = ap.parse_args(argv)
    t, d = rows(a.out, a.test_name), rows(a.out, a.dev_name); T, D = table(t), table(d)
    checks = {}
    if all(x in T for x in ARMS):
        hv = {x: T[x]['hidden_valid'] for x in ARMS}; ctl = {x: T[x]['by_kind'].get('control', 0) for x in ARMS}
        checks = {'TAUGHT - BASE >= 10': hv['TAUGHT'] - hv['BASE'] >= 10, 'TAUGHT - PLACEBO >= 8': hv['TAUGHT'] - hv['PLACEBO'] >= 8,
                  'wrong fits up by at most 3': T['TAUGHT']['wrong_fits'] - T['BASE']['wrong_fits'] <= 3,
                  'controls down by at most 1': ctl['BASE'] - ctl['TAUGHT'] <= 1}
    if 'TAUGHT' in D and 'BASE' in D:
        checks['dev592 down by at most 3'] = D['BASE']['hidden_valid'] - D['TAUGHT']['hidden_valid'] <= 3
    identity = None
    if 'BASE+STAGE' in D:
        by = collections.defaultdict(dict)
        for r in d: by[r['id']][r['arm']] = tuple(r.get(k) for k in ('found', 'via', 'fit', 'hidden', 'units'))
        identity = {'compared': sum('BASE+STAGE' in v and 'BASE' in v for v in by.values()),
                    'different_outcome': sum(v['BASE'][:4] != v['BASE+STAGE'][:4] for v in by.values()), 'different_units': sum(v['BASE'][4] != v['BASE+STAGE'][4] for v in by.values())}
    integrity = {'test complete': all(T.get(x, {}).get('problems') == a.complete for x in ARMS), 'dev592 complete': all(D.get(x, {}).get('problems') == 592 for x in ('BASE', 'TAUGHT')),
                 'no solve errors': not any(v['errors'] for v in [*T.values(), *D.values()]),
                 'compiled programs agree': not any(v['compiled_disagree'] or v['compile_errors'] for v in [*T.values(), *D.values()]),
                 'BASE+STAGE same outcomes': identity is not None and identity['different_outcome'] == 0}
    lessons = {}
    for arm in ('TAUGHT', 'PLACEBO', 'EXAMPLES'):
        p = Path(a.out) / f'learned-{arm}.json'
        if p.exists():
            L = json.loads(p.read_text(encoding='utf-8'))['lessons']; q = Path(a.out) / f'fresh-{arm}.json'
            fresh = json.loads(q.read_text(encoding='utf-8')) if q.exists() else {}
            lessons[arm] = {'lessons': len(L), 'acquired_from_steps': sum(x['route'] == 'steps' for x in L), 'acquired_by_search': sum(x['route'] == 'search' for x in L),
                            'reference_s': round(sum(x['reference_s'] for x in L), 1), 'fresh_exact': sum(v['agree'] == v['inputs'] > 0 for v in fresh.values()), 'fresh': fresh,
                            'failed_sub_steps': {x['lesson']: x['provenance']['failed'] for x in L if x['provenance'] and x['provenance'].get('failed')}}
    verdict = 'INVALID' if len(checks) < 5 or not all(integrity.values()) else 'PASS' if all(checks.values()) else 'FAIL'
    s = {'verdict': verdict, 'checks': checks, 'by_part': by_part(t), 'integrity': integrity, 'identity': identity, 'lessons': lessons, 'test': T, 'dev592': D,
         'test_pairs': {x: pairs(t, 'TAUGHT', x) for x in ('BASE', 'PLACEBO', 'EXAMPLES') if x in T}, 'dev592_pairs': pairs(d, 'TAUGHT', 'BASE') if 'TAUGHT' in D else None}
    (Path(a.out) / 'summary.json').write_text(json.dumps(s, indent=1) + '\n', encoding='utf-8')
    print(json.dumps(s, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
