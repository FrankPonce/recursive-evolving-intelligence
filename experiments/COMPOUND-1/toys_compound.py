"""COMPOUND-1 toys (the builder's own, to test the harness only; no evidence). Two domains with the custodian's interface."""
import json

X = ['input']


def scan(x):
    o, t = [], 0
    for v in x: t += v; o.append(t)
    return o


def delta(x): return [b - a for a, b in zip(x, x[1:])]


def a1(x): return delta(scan(x)[::-1][::2])
def a2(x): return [v * v + v for v in x if v % 2 == 0]


REFS = {'P-A1': a1, 'P-B1': lambda x: sum(a1(x)) + len(x), 'P-B2': lambda x: sum(v * v for v in delta(x[::-1])), 'Q-A1': a2, 'Q-B1': lambda x: scan(a2(x))[::-1], 'Q-B2': lambda x: scan(x[::2])[::-1]}
W_A1 = ['delta', ['d_every2', ['reverse', ['d_scan', X]]]]
W_A2 = ['h_map', ['add', ['d_mul', X, X], X], ['h_filter', ['equal', ['d_mod', X, ['lit', 2]], ['lit', 0]], X]]
WIT = {'P-A1': W_A1, 'P-B1': ['add', ['sum', ['use', 'P-A1', X]], ['length', X]], 'P-B2': ['sum', ['h_map', ['d_mul', X, X], ['delta', ['reverse', X]]]],
       'Q-A1': W_A2, 'Q-B1': ['reverse', ['d_scan', ['use', 'Q-A1', X]]], 'Q-B2': ['reverse', ['d_scan', ['d_every2', X]]]}
CONCEPTS = [{'id': k, 'domain': k[0], 'batch': k[2], 'witness': w} for k, w in WIT.items()]


def _cases(sid, rng, n, exclude=()):
    seen, out = {json.dumps(x) for x in exclude}, []
    while len(out) < n:
        x = [rng.randint(-5, 20) for _ in range(rng.randint(3, 9))]
        if json.dumps(x) not in seen: seen.add(json.dumps(x)); out.append((x, REFS[sid](x)))
    return out


def draw(sid, rng): return _cases(sid, rng, 8)
def draw_hidden(sid, rng, n=32, exclude=()): return [(x, y, 'as shown') for x, y in _cases(sid, rng, n, exclude)]


def _task(i, dom, kind, concepts, f):
    import random
    rng = random.Random(i); xs = [[rng.randint(-5, 20) for _ in range(rng.randint(4, 9))] for _ in range(24)]
    return {'id': i, 'domain': dom, 'kind': kind, 'concepts': concepts, 'cases': [{'input': x, 'output': f(x)} for x in xs[:8]], 'hidden': [{'input': x, 'output': f(x)} for x in xs[8:]]}


TASKS = [_task('P-T1', 'P', 'AB', ['P-A1'], lambda x: a1(x)[::-1]), _task('P-T2', 'P', 'control', [], lambda x: x[1:]), _task('Q-T1', 'Q', 'AB', ['Q-A1', 'Q-B1'], lambda x: a2(x) + REFS['Q-B1'](x))]
