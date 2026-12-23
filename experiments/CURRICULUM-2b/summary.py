"""CURRICULUM-2b summary: the frozen decision (PLAN.md section 5), then descriptive counts.

    python -I summary.py OUT [--smoke]      writes OUT/summary.json; exit 0 = both checks pass, 3 = not
"""
import argparse
import collections
import json
import sys
from pathlib import Path

SCALE = 1e11
SIZE = {'invented': 48, 'dev592': 592, 'dev83': 77, 'sm55': 55}
BOARD = {'dev592': (182, 2), 'dev83': (25, 6), 'sm55': (36, 1)}         # scoreboard of record: right, wrong
HARM = ('dev592', 'dev83', 'sm55')


def right(r): return bool(r['fit'] and r['hidden'])
def wrong(r): return bool(r['fit'] and r['hidden'] is False)          # None: a problem without hidden cases


def compare(by, arm, base, keep=lambda r: True):
    """`arm` against `base` on the problems of `by` {id: {arm: row}}. Score: extra right - 2 x extra wrong (docs/methodology.md)."""
    v = [(x[arm], x[base]) for x in by.values() if arm in x and base in x and keep(x[base])]
    dr = sum(right(a) - right(b) for a, b in v); dw = sum(wrong(a) - wrong(b) for a, b in v)
    return {'problems': len(v), 'right': [sum(right(a) for a, _ in v), sum(right(b) for _, b in v)], 'wrong': [sum(wrong(a) for a, _ in v), sum(wrong(b) for _, b in v)],
            'gained': sum(right(a) and not right(b) for a, b in v), 'lost': sum(right(b) and not right(a) for a, b in v),
            'wrong_gained': sum(wrong(a) and not wrong(b) for a, b in v), 'score': dr - 2 * dw}


def quantiles(xs):
    xs = sorted(xs)
    return {'n': len(xs), 'median': xs[len(xs) // 2], 'p90': xs[min(len(xs) - 1, int(0.9 * len(xs)))], 'max': xs[-1]} if xs else None


def decide(sets, smoke=False):
    """sets: {set: {id: {arm: row}}}. Returns (checks, comparisons)."""
    cmp_, checks = {}, {}
    for s in HARM:
        by = sets[s]; base = [x['BASE'] for x in by.values()]
        got = (sum(map(right, base)), sum(map(wrong, base)))
        if not smoke: checks[f'{s}: BASE equals the scoreboard'] = got == BOARD[s]
        same = lambda x: all(x['BASE'].get(k) == x['BASE+STAGE'].get(k) for k in ('found', 'via', 'fit', 'hidden', 'units', 'program'))  # noqa: E731
        checks[f'{s}: nothing learned changes nothing'] = all(map(same, by.values()))
        for arm in ('LESSONS', 'PLACEBO'):
            c = cmp_[f'{s}: {arm} - BASE'] = compare(by, arm, 'BASE')
            checks[f'{s}: {arm} loses at most 3'] = c['lost'] <= 3
            checks[f'{s}: {arm} scores at least -2'] = c['score'] >= -2
    for arm in ('LESSONS', 'PLACEBO'):
        cmp_[f'all three: {arm} - BASE'] = compare({(s, i): x for s in HARM for i, x in sets[s].items()}, arm, 'BASE')
    by = sets['invented']
    for a, b in (('REPAIR', 'BASE'), ('TODAY', 'BASE'), ('REPAIR', 'TODAY')):
        cmp_[f'invented: {a} - {b}'] = compare(by, a, b)
        for k in ('direct', 'twist', 'composition', 'control'): cmp_[f'invented {k}: {a} - {b}'] = compare(by, a, b, lambda r, k=k: r['kind'] == k)
    checks['invented: REPAIR - BASE scores at least +5'] = cmp_['invented: REPAIR - BASE']['score'] >= 5
    checks['invented compositions: REPAIR - TODAY scores at least -2'] = cmp_['invented composition: REPAIR - TODAY']['score'] >= -2
    return checks, cmp_


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--smoke', action='store_true'); a = ap.parse_args(argv)
    out = Path(a.out); sets, rows = {}, []
    for s in SIZE:
        sets[s] = collections.defaultdict(dict)
        for f in sorted(out.glob(f'{s}-w*.jsonl')):
            for r in map(json.loads, filter(str.strip, f.read_text(encoding='utf-8').splitlines())): sets[s][r['id']][r['arm']] = r; rows.append(r)
    want = {'invented': {'BASE', 'TODAY', 'REPAIR'}, **{s: {'BASE', 'BASE+STAGE', 'LESSONS', 'PLACEBO'} for s in HARM}}
    integrity = {'complete': all((a.smoke or len(sets[s]) == SIZE[s]) and sets[s] and all(set(x) == want[s] for x in sets[s].values()) for s in SIZE),
                 'no errors': not any('error' in r for r in rows), 'every row is single-shot': all(r['mode'] == 'single-shot' for r in rows)}
    checks, cmp_ = decide(sets, a.smoke) if integrity['complete'] else ({}, {})
    harm = all(v for k, v in checks.items() if not k.startswith('invented')); gain = all(v for k, v in checks.items() if k.startswith('invented'))
    ok = bool(checks) and all(integrity.values())
    verdict = {'harm check': 'PASS' if ok and harm else 'FAIL', 'benefit check': 'PASS' if ok and gain else 'FAIL'}
    desc = {}
    for s in SIZE:
        for arm in sorted(want[s]):
            q = [x[arm] for x in sets[s].values() if arm in x]; st = [r['stage'] for r in q if r.get('stage')]
            desc[f'{s} {arm}'] = {
                'problems': len(q), 'right': sum(map(right, q)), 'wrong': sum(map(wrong, q)), 'wall_s': round(sum(r.get('wall_s') or 0 for r in q), 1),
                'right_by_kind': dict(collections.Counter(r['kind'] for r in q if right(r))), 'right_by_via': dict(collections.Counter(r.get('via') for r in q if right(r))),
                'right_calling_a_procedure': sum(right(r) and bool(r.get('calls')) for r in q), 'compile_errors': sum('compile_error' in r for r in q),
                'compiled_disagrees': sum('compiled' in r and r['hidden'] is not None and r['compiled'] != r['hidden'] for r in q),
                'stage_ran': len(st), 'stage_spent_s': quantiles([x['spent_s'] or 0 for x in st]), 'stage_something_relevant': sum(bool(x['relevant']) for x in st),
                'relevant': dict(collections.Counter(n for x in st for n in x['relevant'])), 'stage_answers': dict(collections.Counter(x['how'] for x in st if x['how'])),
                'stage_answers_wrong': sum(wrong(r) and bool((r.get('stage') or {}).get('how')) for r in q)}
    rep = {'verdict': verdict, 'integrity': integrity, 'checks': checks, 'comparisons': cmp_, 'arms': desc}
    (out / 'summary.json').write_text(json.dumps(rep, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: rep[k] for k in ('verdict', 'integrity', 'checks', 'comparisons')}, indent=1))
    return 0 if set(verdict.values()) == {'PASS'} else 3


if __name__ == '__main__':
    sys.exit(main())
