"""Verdict of experiments/RELATIVE-1/RULE.md, lines 1 to 4 and 8 (frozen).  python -I verdict.py OUT --unit-ok 0|1 --r60 0|1
Lines 5 to 7 (the 60) are computed by the custodian with the key: r60_summary.py. Totals only.
    python -I verdict.py selftest"""
import collections
import glob
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETS = ('dev592', 'dev83', 'sm55')
NEED_TOTAL, SET_FLOOR, LIFE_FLOOR = 5, -2, 0


def rows(d):
    R = {}
    for f in sorted(glob.glob(str(Path(d) / 'rows-*.jsonl'))):
        for l in open(f, encoding='utf-8'):
            if l.strip():
                r = json.loads(l); R[r['id']] = r
    return R


def right(r):
    return r.get('hidden_kernel') is True


def wrong(r):
    return r.get('fit') is True and r.get('hidden_kernel') is False


def compare(off, on):
    """Totals of one set: score = (right on - right off) - 2 x (wrong on - wrong off); opened, lost, new wrong; lost by stage."""
    ids = sorted(set(off) & set(on))
    ro = sum(right(off[i]) for i in ids); rn = sum(right(on[i]) for i in ids)
    wo = sum(wrong(off[i]) for i in ids); wn = sum(wrong(on[i]) for i in ids)
    lost = [i for i in ids if right(off[i]) and not right(on[i])]
    return {'tasks': len(ids), 'same task ids': set(off) == set(on), 'right': [ro, rn], 'wrong': [wo, wn],
            'opened': sum(right(on[i]) and not right(off[i]) for i in ids), 'lost': len(lost),
            'new wrong': sum(wrong(on[i]) and not wrong(off[i]) for i in ids),
            'lost, by the stage that solved it with the switch off': dict(collections.Counter(str(off[i].get('via')).split(':')[-1] for i in lost)),
            'score': (rn - ro) - 2 * (wn - wo)}


def cascade():
    spec = importlib.util.spec_from_file_location('cascade', HERE.parent / 'MBX-A0-S0-diagnostics' / 'cascade.py')
    C = importlib.util.module_from_spec(spec); argv = sys.argv; sys.argv = [argv[0]]
    try:
        spec.loader.exec_module(C)
    finally:
        sys.argv = argv
    return C


def life_score(C, rs):
    m = C._metrics(rs)
    return m['learn_hidden'] + m['cold'] + m['l3'] + m['controls'], m['learn_wrong'] + m['exam_wrong']


def decide(sets, life, gates):
    total = sum(s['score'] for s in sets.values()); low = min(s['score'] for s in sets.values()) if sets else None
    lines = {'1 total score on the 724 at least +5': total >= NEED_TOTAL,
             '2 no set below -2': low is not None and low >= SET_FLOOR,
             '3 lifelong score at least 0': life is not None and life['score'] >= LIFE_FLOOR}
    if not all(gates.values()):
        v = 'NO VERDICT (a gate failed or the run is incomplete)'
    elif all(lines.values()):
        v = 'LINES 1-4 AND 8 PASS: the verdict now depends on the 60 (lines 5-7, custodian)'
    else:
        v = 'KEEP OFF'
    return {'total score': total, 'lowest set score': low, 'lines': lines, 'gates': gates, 'verdict': v}


def main():
    out = Path(sys.argv[1]); unit_ok = sys.argv[sys.argv.index('--unit-ok') + 1] == '1'; r60 = sys.argv[sys.argv.index('--r60') + 1] == '1'
    sets = {s: compare(rows(out / f'ss_off_{s}'), rows(out / f'ss_on_{s}')) for s in SETS}
    C = cascade(); life = None
    load = lambda p: [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]   # noqa: E731
    st = {a: {p.name.split('__', 1)[1][:-6]: load(p) for p in sorted((out / f'life_{a}').glob('*__*.jsonl'))} for a in ('OFF', 'ON')}
    names = sorted(st['OFF'])
    complete = bool(names) and sorted(st['ON']) == names and all(
        sum(r['kind'] == 'session' for r in st['ON'][s]) == sum(r['kind'] == 'session' for r in st['OFF'][s]) for s in names)
    if complete:
        o = life_score(C, [r for s in st['OFF'].values() for r in s]); n = life_score(C, [r for s in st['ON'].values() for r in s])
        life = {'hidden-valid': [o[0], n[0]], 'wrong fits': [o[1], n[1]], 'score': (n[0] - o[0]) - 2 * (n[1] - o[1]),
                'streams': {s: ['{} / {}'.format(*life_score(C, st[a][s])) for a in ('OFF', 'ON')] for s in names}}
    ident = [l for l in (out / 'identity.txt').read_text(encoding='utf-8').splitlines() if l.strip()]
    want = [f'off {s}:' for s in SETS] + ['off lifelong:']
    gates = {f'4 rows identical to main, {w[:-1]}': any(l.startswith(w) and 'ROWS IDENTICAL' in l for l in ident) for w in want}
    gates['8 unit gate'] = unit_ok
    gates['all streams complete in both arms'] = complete
    gates['every set has the same task ids in both arms'] = all(s['same task ids'] and s['tasks'] > 0 for s in sets.values())
    gates['the 60 were run (lines 5-7 can be computed)'] = r60
    res = {'sets [off, on]': sets, 'lifelong [off, on]': life, **decide(sets, life, gates)}
    try:
        res['crowding'] = json.loads((out / 'crowding.json').read_text(encoding='utf-8'))
    except Exception:  # noqa: BLE001  (reported only; not a gate)
        res['crowding'] = 'missing'
    text = json.dumps(res, indent=1); print(text)
    (out / 'verdict.json').write_text(text + '\n', encoding='utf-8')


def selftest():
    r = lambda hk, fit=True: {'hidden_kernel': hk, 'fit': fit, 'via': 'x:deduce'}   # noqa: E731
    off = {'a': r(True), 'b': r(None, False), 'c': r(None, False), 'd': r(True), 'e': r(False)}
    on = {'a': r(True), 'b': r(True), 'c': r(False), 'd': r(None, False), 'e': r(False)}
    c = compare(off, on)
    ok = {'opened 1, lost 1, new wrong 1': (c['opened'], c['lost'], c['new wrong']) == (1, 1, 1),
          'score is 0 - 2': c['score'] == -2, 'lost stage named': c['lost, by the stage that solved it with the switch off'] == {'deduce': 1}}
    g = {'x': True}
    ok['pass'] = decide({'s': {'score': 6}, 't': {'score': -1}}, {'score': 0}, g)['verdict'].startswith('LINES 1-4')
    ok['total too low'] = decide({'s': {'score': 4}}, {'score': 0}, g)['verdict'] == 'KEEP OFF'
    ok['a set too low'] = decide({'s': {'score': 9}, 't': {'score': -3}}, {'score': 3}, g)['verdict'] == 'KEEP OFF'
    ok['lifelong negative'] = decide({'s': {'score': 9}}, {'score': -1}, g)['verdict'] == 'KEEP OFF'
    ok['gate'] = decide({'s': {'score': 9}}, {'score': 1}, {'x': False})['verdict'].startswith('NO VERDICT')
    print(json.dumps({'selftest': ok, 'passed': all(ok.values())}, indent=1)); sys.exit(0 if all(ok.values()) else 1)


if __name__ == '__main__':
    selftest() if sys.argv[1:2] == ['selftest'] else main()
