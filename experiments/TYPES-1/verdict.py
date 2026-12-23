"""TYPES-1: the verdict of CHECK-PLAN.md. Counts and ids only.

    python -I verdict.py single OFF_DIR ON_DIR [--apart IDS.json]     half 1, bench_mode rows; IDS: tasks that enter the front door
    python -I verdict.py stream OFF_DIR ON_DIR                       half 1, lifelong rows, file by file
    python -I verdict.py subset TASKS.jsonl CHECK.json OUT.jsonl     the differing tasks, for one more OFF run
    python -I verdict.py final OUT                                   everything together
    python -I verdict.py selftest
"""
import collections
import json
import math
import sys
from pathlib import Path

MEASURED = {'wall_s', 'cpu_s', 'rss_peak_mb'}          # clocks and the memory reading (LIB-RESTORE's lesson), not outcomes
SCORE = {'right': 1, 'none': 0, 'wrong': -2}


def lines(p): return [json.loads(l) for l in open(p, encoding='utf-8') if l.strip()]


def strip(r):
    if isinstance(r, dict): return {k: strip(v) for k, v in r.items() if k not in MEASURED}
    return [strip(v) for v in r] if isinstance(r, list) else r


def bench(d): return {(r.get('arm'), r['id']): strip(r) for f in sorted(Path(d).glob('rows-w*.jsonl')) for r in lines(f)}


def single(off, on, apart=()):
    a, b = bench(off), bench(on); diff = sorted({k[1] for k in set(a) | set(b) if a.get(k) != b.get(k)})
    return {'rows': [len(a), len(b)], 'differing': [i for i in diff if i not in apart], 'enter the front door': sorted(apart), 'of these differing': [i for i in diff if i in apart],
            'identical': bool(a) and len(a) == len(b) and not [i for i in diff if i not in apart]}


def stream(off, on):
    fa, fb = ({p.name: lines(p) for p in sorted(Path(d).glob('*__*.jsonl'))} for d in (off, on)); bad = {}
    for n in sorted(set(fa) | set(fb)):
        x, y = [strip(r) for r in fa.get(n, [])], [strip(r) for r in fb.get(n, [])]
        d = sum(p != q for p, q in zip(x, y)) + abs(len(x) - len(y))
        if d: bad[n] = d
    return {'streams': [len(fa), len(fb)], 'rows': [sum(map(len, fa.values())), sum(map(len, fb.values()))], 'differing': bad, 'identical': bool(fa) and not bad}


def outcome(r): return 'right' if r['right'] else 'wrong' if r['wrong'] else 'none'


def sign(w, l):
    """one-sided: the chance of at least w wins among w + l fair coins"""
    n = w + l
    return sum(math.comb(n, k) for k in range(w, n + 1)) / 2 ** n if n else 1.0


def kinds(off, on):
    A, B = ({r['id']: r for r in rows} for rows in (off, on))
    if set(A) != set(B) or len(A) != len(off) or len(B) != len(on) or not A: raise ValueError('the arms do not hold the same tasks')
    G = collections.defaultdict(list)
    for i in sorted(A): G[A[i]['group']].append(i)
    share = lambda f, ids: f'{sum(map(f, ids))}/{len(ids)}'  # noqa: E731
    first = {g: {'on': share(lambda i: B[i]['right'], ids), 'off': share(lambda i: A[i]['right'], ids), 'constant or identity': share(lambda i: B[i]['trivial'], ids),
                 'wrong on': share(lambda i: B[i]['wrong'], ids), 'wrong off': share(lambda i: A[i]['wrong'], ids)} for g, ids in [*sorted(G.items()), ('all', sorted(A))]}
    s = {i: SCORE[outcome(B[i])] - SCORE[outcome(A[i])] for i in A}
    w, l = sum(v > 0 for v in s.values()), sum(v < 0 for v in s.values())
    net, p = sum(s.values()), sign(w, l)
    return {'solved share per group': first, 'net': net, 'better': w, 'worse': l, 'p': round(p, 5), 'passes': net > 0 and p < 0.05,
            'better, without tasks a trivial program solves': sum(v > 0 and not B[i]['trivial'] for i, v in s.items()),
            'OFF could not read': sum('error' in r for r in off), 'ON errors': sum('error' in r for r in on), 'judges differ': sum(bool(r.get('judges_differ')) for r in on)}


def decide(h1, h2, again):
    """h1: {name: check}; again: None, or the repeat of OFF on the differing single-shot tasks (identical: OFF agrees with itself)"""
    if all(c['identical'] for c in h1.values()): one = 'passed'
    else: one = 'not decided' if again is not None and not again['identical'] else 'failed'
    v = 'ADOPT' if one == 'passed' and h2['passes'] else 'NOT DECIDED (OFF does not repeat itself)' if one == 'not decided' else 'KEEP OFF'
    return {'half 1, integer tasks identical': one, 'half 2, gain on new kinds': 'passed' if h2['passes'] else 'failed', 'verdict': v}


def again_ok(off, again):
    a, b = bench(off), bench(again)
    return {'tasks': len(b), 'identical': bool(b) and all(a.get(k) == v for k, v in b.items())}


def final(out):
    out = Path(out); rd = lambda n: json.loads((out / n).read_text(encoding='utf-8'))  # noqa: E731
    new = lambda a: [r for f in sorted((out / f'new_{a}').glob('rows-w*.jsonl')) for r in lines(f)]  # noqa: E731
    h1 = {'single shot': rd('check_single.json'), 'lifelong': rd('check_stream.json')}; h2 = kinds(new('off'), new('on'))
    again = again_ok(out / 'single_off', out / 'single_again') if (out / 'single_again').exists() else None
    print('SOLVED SHARE PER GROUP (on / off / constant or identity program):')
    for g, r in h2['solved share per group'].items(): print(f"  {g:12} {r['on']:>8} / {r['off']:>8} / {r['constant or identity']:>8}     wrong: on {r['wrong on']}, off {r['wrong off']}")
    res = {'half 2': h2, 'half 1': h1, 'OFF again on differing rows': again, **decide(h1, h2, again)}
    (out / 'verdict.json').write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8'); print(json.dumps(res, indent=1))


def selftest():
    r = lambda i, o, t=False: {'id': i, 'group': 'g', 'right': o == 'right', 'wrong': o == 'wrong', 'trivial': t}  # noqa: E731
    off = [r(i, 'none') for i in range(8)]; same = {'identical': True}; diff = {'identical': False}
    five = kinds(off, [r(i, 'right' if i < 5 else 'none', i == 0) for i in range(8)]); four = kinds(off, [r(i, 'right' if i < 4 else 'none') for i in range(8)])
    mixed = kinds(off, [r(i, 'right' if i < 6 else 'wrong') for i in range(8)])
    ok = {'five gains pass': five['passes'] and five['p'] == .03125 and five['net'] == 5, 'four do not': not four['passes'], 'six right, two wrong: net 2, not significant': mixed['net'] == 2 and not mixed['passes'],
          'trivial counted': five['solved share per group']['g']['constant or identity'] == '1/8' and five['better, without tasks a trivial program solves'] == 4,
          'adopt': decide({'a': same, 'b': same}, five, None)['verdict'] == 'ADOPT', 'one row differs': decide({'a': same, 'b': diff}, five, None)['verdict'] == 'KEEP OFF',
          'OFF repeats itself': decide({'a': diff}, five, same)['verdict'] == 'KEEP OFF', 'OFF does not': decide({'a': diff}, five, diff)['verdict'].startswith('NOT DECIDED'),
          'no gain': decide({'a': same}, four, None)['verdict'] == 'KEEP OFF', 'clocks ignored': strip({'a': 1, 'x': {'wall_s': 2}, 'rss_peak_mb': 3}) == {'a': 1, 'x': {}}}
    print(json.dumps(ok, indent=1)); return 0 if all(ok.values()) else 1


def main(a):
    if a[0] == 'selftest': return selftest()
    if a[0] == 'final': final(a[1]); return 0
    if a[0] == 'subset':
        ids = set(json.loads(Path(a[2]).read_text(encoding='utf-8'))['differing']); keep = [l for l in open(a[1], encoding='utf-8') if l.strip() and json.loads(l)['id'] in ids]
        Path(a[3]).write_text(''.join(keep), encoding='utf-8'); print(len(keep)); return 0
    r = single(a[1], a[2], json.loads(Path(a[4]).read_text(encoding='utf-8')) if a[3:4] == ['--apart'] else ()) if a[0] == 'single' else stream(a[1], a[2])
    print(json.dumps(r)); return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
