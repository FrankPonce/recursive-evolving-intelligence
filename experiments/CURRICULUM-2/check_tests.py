"""Check (and with --fill complete) CURRICULUM-2 test problems: see TEST_FORMAT.md. Prints ids and counts, never a problem.

    py -3.12 check_tests.py FILE --syllabus SYLLABUS.json [--fill]
"""
import argparse
import collections
import copy
import hashlib
import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from check_lessons import Bad, ARG, function, has_type, parse_type, plain  # noqa: E402

FORMAT = 'curriculum2-test-v1'
KEYS = {'format', 'id', 'kind', 'titles', 'types', 'args', 'statement', 'reference_python', 'inputs_python', 'visible_inputs'}
N_TITLES = {'direct': 1, 'composition': 2, 'control': 0}
N_VISIBLE, N_HIDDEN = 6, 25


def small(v):
    return all(small(x) for x in v) if isinstance(v, list) else abs(v) <= 10 ** 6


def complete(d, titles):
    """(visible, hidden) computed from the author's Python; raises Bad."""
    if set(d) - {'visible', 'hidden'} != KEYS: raise Bad('wrong fields')
    if d['format'] != FORMAT or d['kind'] not in N_TITLES: raise Bad('wrong format or kind')
    if len(d['titles']) != N_TITLES[d['kind']] or len(set(d['titles'])) != len(d['titles']) or not set(d['titles']) <= titles:
        raise Bad('wrong titles')
    tin, tout = parse_type(d['types']['in']), parse_type(d['types']['out'])
    multi = tin[0] == 'Pack'; n = len(tin) - 1 if multi else 1
    if len(d['args']) != n or not all(ARG.match(a) for a in d['args']): raise Bad('wrong args')
    solve = function(d['reference_python'], 'solve', n, 'reference_python')
    make = function(d['inputs_python'], 'make', 2, 'inputs_python')

    def case(x):
        x = plain(x)
        if not has_type(x, tin): raise Bad('an input does not have the declared type')
        y = plain(solve(*copy.deepcopy(x if multi else [x])))
        if not has_type(y, tout) or not small(y): raise Bad('an answer does not have the declared type or is too large')
        return {'input': x, 'output': y}
    if len(d['visible_inputs']) != N_VISIBLE: raise Bad(f'{N_VISIBLE} visible inputs')
    vis = [case(x) for x in d['visible_inputs']]
    seen = {json.dumps(c['input']) for c in vis}
    if len(seen) != N_VISIBLE: raise Bad('repeated visible input')
    if len({json.dumps(c['output']) for c in vis}) < 2: raise Bad('all visible answers are equal')
    rng = random.Random('curriculum2-' + d['id']); hid = []
    for t in range(4000):
        if len(hid) == N_HIDDEN: break
        c = case(make(rng, 1 + t % 20)); k = json.dumps(c['input'])
        if k not in seen: seen.add(k); hid.append(c)
    if len(hid) < N_HIDDEN: raise Bad('make gives too few different inputs')
    if len({json.dumps(c['output']) for c in hid}) < 2: raise Bad('all hidden answers are equal')
    return vis, hid


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file'); ap.add_argument('--syllabus', required=True); ap.add_argument('--fill', action='store_true')
    a = ap.parse_args(argv)
    p = pathlib.Path(a.file)
    titles = [x['id'] for x in json.loads(pathlib.Path(a.syllabus).read_text(encoding='utf-8'))['lessons']]
    rows = [json.loads(x) for x in p.read_text(encoding='utf-8').splitlines() if x.strip()]
    bad = 0; first = collections.Counter(); pairs = collections.Counter()
    for i, d in enumerate(rows):
        try:
            vis, hid = complete(d, set(titles))
            if a.fill: d['visible'], d['hidden'] = vis, hid
            if d.get('visible') != vis or d.get('hidden') != hid: raise Bad('cases do not agree with the Python (use --fill)')
            if d['titles']: first[d['kind'], d['titles'][0]] += 1
            if d['kind'] == 'composition': pairs[tuple(sorted(d['titles']))] += 1
        except Exception as e:  # noqa: BLE001
            bad += 1; print(f"BAD line {i + 1} ({str(d.get('id'))[:20]}): {str(e) if isinstance(e, Bad) else type(e).__name__}")
    if len({d.get('id') for d in rows}) != len(rows): bad += 1; print('BAD repeated ids')
    print('problems:', len(rows), dict(collections.Counter(d.get('kind') for d in rows)))
    for k in ('direct', 'composition'):
        short = [t for t in titles if first[k, t] < 2]
        if short: print(f'fewer than 2 {k} problems for:', ', '.join(short))
    if any(n > 1 for n in pairs.values()): print('title pairs used more than once:', sum(n > 1 for n in pairs.values()))
    if a.fill and not bad: p.write_text(''.join(json.dumps(d) + '\n' for d in rows), encoding='utf-8', newline='\n')
    print('sha256', hashlib.sha256(p.read_bytes()).hexdigest())
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
