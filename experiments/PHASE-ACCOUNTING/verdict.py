"""Verdict of experiments/PHASE-ACCOUNTING/RULE.md (frozen).  python -I verdict.py OUT --unit-ok 0|1"""
import collections
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARMS = ('BASE', 'METER', 'BOTH')
SETS = ('dev592', 'dev83', 'sm55')


def cascade():
    spec = importlib.util.spec_from_file_location('cascade', HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py')
    C = importlib.util.module_from_spec(spec); argv = sys.argv; sys.argv = [argv[0]]
    try:
        spec.loader.exec_module(C)
    finally:
        sys.argv = argv
    return C


def load(p):
    return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def score(C, rows):
    m = C._metrics(rows)
    return m['learn_hidden'] + m['cold'] + m['l3'] + m['controls'], m['learn_wrong'] + m['exam_wrong']


def main():
    out = Path(sys.argv[1]); unit_ok = sys.argv[sys.argv.index('--unit-ok') + 1] == '1'
    C = cascade()
    streams = {a: {p.name.split('__', 1)[1][:-6]: load(p) for p in sorted((out / f'life_{a}').glob('*__*.jsonl'))} for a in ARMS}
    names = sorted(streams['BASE'])
    complete = bool(names) and all(sorted(streams[a]) == names for a in ARMS) and all(
        sum(r['kind'] == 'session' for r in streams[a][s]) == sum(r['kind'] == 'session' for r in streams['BASE'][s]) for a in ARMS for s in names)
    tot = {a: score(C, [r for s in streams[a].values() for r in s]) for a in ARMS}
    print('| lifelong stream | ' + ' | '.join(ARMS) + ' |\n|---|' + '---|' * len(ARMS))
    for s in names:
        print(f'| {s} | ' + ' | '.join('{} / {}'.format(*score(C, streams[a][s])) if s in streams[a] else 'missing' for a in ARMS) + ' |')
    print('| total | ' + ' | '.join('{} / {}'.format(*tot[a]) for a in ARMS) + ' |\n\n(hidden-valid / wrong fits)\n')
    print('| phases | ' + ' | '.join(ARMS) + ' |\n|---|' + '---|' * len(ARMS))
    lb = {a: [(r, r['libbound']) for s in streams[a].values() for r in s if r.get('libbound')] for a in ARMS}
    for title, f in (('solves with LIB-BOUND', lambda r, l: True), ('one phase (no split)', lambda r, l: l['outcome'] == 'single'),
                     ('solved in the bounded phase', lambda r, l: l['outcome'] == 'bounded'),
                     ('solved in the reserve phase', lambda r, l: l['outcome'] == 'reserve'),
                     ('unsolved, reserve phase ran', lambda r, l: not r['fit'] and bool(l['reserve_started'])),
                     ('unsolved after a split, reserve NEVER ran', lambda r, l: not r['fit'] and not l['reserve_started'] and l['outcome'] != 'single'),
                     ('bounded phase stopped at its share', lambda r, l: bool(l['bounded_exhausted']))):
        print(f'| {title} | ' + ' | '.join(str(sum(f(r, l) for r, l in lb[a])) for a in ARMS) + ' |')
    ident = [l for l in (out / 'identity.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    want = [f'{x} {s}:' for x in ('off', 'on') for s in SETS] + ['off lifelong:']
    gates = {f'rows identical to main, {w[:-1]}': any(l.startswith(w) and 'ROWS IDENTICAL' in l for l in ident) for w in want}
    gates['unit gate (regression recovered, continuity)'] = unit_ok
    gates['all streams complete in every arm'] = complete
    print()
    for k, v in gates.items(): print(f'- {k}: {"PASS" if v else "FAIL"}')
    b = tot['BASE']; ok = {}
    for a in ('METER', 'BOTH'):
        ok[a] = tot[a][0] >= b[0] and tot[a][1] <= b[1]
        print(f'- {a} vs BASE: hidden-valid {b[0]} -> {tot[a][0]}, wrong fits {b[1]} -> {tot[a][1]}: {"PASS" if ok[a] else "FAIL"}')
    passing = [a for a in ('METER', 'BOTH') if ok[a]]
    best = max(passing, key=lambda a: (tot[a][0], a == 'METER')) if passing else None
    v = 'NO VERDICT (a gate failed)' if not all(gates.values()) else f'ADOPT {best} as the lifelong default' if best else 'KEEP BOTH SWITCHES OFF'
    print(f'\nVERDICT: {v}')
    (out / 'verdict.json').write_text(json.dumps({'totals': tot, 'gates': gates, 'arms': ok, 'verdict': v}, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()
