"""The second scoreboard, "general" (docs/methodology.md, "Build phase first"): one single-shot run of any REI tree on the public coding
development split (83 MBPP+, 32 HumanEval+) and the 160 blind TYPES-1 problems. Development evidence.

    python3 -I tools/general_board.py run OUT --data DIR [--tree DIR] [--secs 10] [--workers 8] [--limit N]
    python3 -I tools/general_board.py compare OUT_A OUT_B          B against A: gained, lost, score difference
    python3 -I tools/general_board.py toy OUT [--tree DIR] [--backend python]          made-up problems with known outcomes, no data
    uv run --no-project --with pyarrow python -I tools/general_board.py extract EXT3_DATA DIR       writes DIR/public-dev.json (development rows only)

DIR holds public-dev.json, types1-A.json and types1-B.json; other hashes than SHA below are refused. Everything printed and OUT/summary.json are
counts. OUT/rows.jsonl holds ids and outcomes (no program, no value) and is for `compare`; do not commit it.

How a problem reaches REI: only its visible cases. If the tree has the TYPES-1 front door switched on (REI_TYPES=1) and the door takes the
problem, REI gets the raw values. Otherwise the format of the earlier runs: integers and flat integer lists as they are; text, lists of texts
and several arguments encoded with declared types (rei/seqtypes.py), chosen from the VISIBLE cases. Anything else is "cannot take".
Judges, always on the caller's own values: public problems by EvalPlus's own test code of that problem (its `assertion`, with the type and length
condition of evalplus/eval, and no time limit but JUDGE_S); TYPES-1 by the rule of experiments/TYPES-1/DECIMALS-RULE.md, everything else exact.
right: all cases pass. wrong: REI returned a program and it is not right. score = right - 2 x wrong. A fresh Rei per problem, so the
number of workers and the order cannot matter.
"""
import argparse
import ast
import collections
import contextlib
import copy
import hashlib
import json
import math
import os
import signal
import statistics
import sys
import time
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHA = {'public-dev.json': '9aea02edb2de595d00859471cf9ef4db455554320f0a26c9a2f814596115bf5d',
       'types1-A.json': 'c3d1733171987c8167efbcaca63b3f43338031dd4bcb7766401ccba5d4db9ceb',
       'types1-B.json': '2a04a75e0fc89841ab28a7b516c72048436c146cb3a4a431ccb7d820131c0b7d'}
SIZE = {'public-dev.json': 115, 'types1-A.json': 100, 'types1-B.json': 60}
JUDGE_S = 60


# ---- problems: {'id', 'group', 'args': [visible argument tuples], 'outs': [...], and for the judge 'test'/'entry' or 'hidden'} ------------
def untuple(v):
    if isinstance(v, dict):
        if set(v) != {'tuple'}: raise ValueError('format')
        return tuple(untuple(x) for x in v['tuple'])
    return [untuple(x) for x in v] if isinstance(v, list) else v


def types_problems(tasks, name):
    out = []
    for t in tasks:
        n = t['arity']
        cs = lambda k: [(tuple(untuple(c['input'])) if n > 1 else (untuple(c['input']),), untuple(c['output'])) for c in t[k]]  # noqa: B023,E731
        if any(len(a) != n for a, _ in cs('visible') + cs('hidden')): raise ValueError('format: arity')
        out.append({'id': f'{name}/{t["id"]}', 'group': f'{name}:{t["group"]}', 'visible': cs('visible'), 'hidden': cs('hidden')})
    return out


def literals(test):
    """(inputs, results) of an EvalPlus test string, by literal_eval; None where it computes them"""
    got = {}
    for n in ast.walk(ast.parse(test)):
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ('inputs', 'results'):
            try: got.setdefault(n.targets[0].id, ast.literal_eval(n.value))
            except (ValueError, TypeError): pass
    return got.get('inputs'), got.get('results')


def public_problems(rows):
    out = []
    for r in rows:
        ins, res = literals(r['test'])
        cases = [(tuple(a), y) for a, y in zip(ins, res)] if ins and res and len(ins) == len(res) else []
        out.append({'id': r['id'], 'group': r['group'], 'visible': cases[:r['n_visible']], 'hidden': cases[r['n_visible']:], 'test': r['test'], 'entry': r['entry']})
    return out


def load(data):
    probs = []
    for name, sha in SHA.items():
        b = (Path(data) / name).read_bytes()
        if hashlib.sha256(b).hexdigest() != sha: raise SystemExit(f'{name}: not the registered file')
        t = json.loads(b)
        if len(t) != SIZE[name]: raise SystemExit(f'{name}: {len(t)} problems')
        try: probs += public_problems(t) if name.startswith('public') else types_problems(t, name[6])
        except (KeyError, TypeError, ValueError) as e: raise SystemExit(f'{name}: {type(e).__name__}, not in the agreed format') from None
    return probs


# ---- judges --------------------------------------------------------------------------------------------------------------------------
def public_right(p, f):
    """EvalPlus's own test code with f as the answer"""
    tree = ast.parse(p['test']); ns = {}; loop = None
    if p['entry'] is None: loop = tree.body.pop(); entry = loop.body[0].value.args[0].func.id
    exec(compile(tree, 'evalplus', 'exec'), ns)  # noqa: S102  (the benchmark's own test code of a development problem)
    theirs = ns['assertion']

    def assertion(out, exp, atol):
        if not bool(out == exp):
            assert type(out) is type(exp)
            if isinstance(exp, (list, tuple)): assert len(out) == len(exp)
        theirs(out, exp, atol)
    ns['assertion'] = assertion; g = lambda *a: f(copy.deepcopy(a))  # noqa: E731
    if loop is None: ns['check'](g)
    else: ns[entry] = g; exec(compile(ast.Module([loop], []), 'evalplus', 'exec'), ns)  # noqa: S102
    return True


def seq(v): return isinstance(v, (list, tuple))


def decimal(vals):
    """which positions of the visible outputs are decimal: True/False, or a list of these per fixed place, or ('each', inner)"""
    if not any(map(seq, vals)): return any(type(v) is float for v in vals)
    if not all(map(seq, vals)): return False
    items = [e for v in vals for e in v]
    kinds = {'seq' if seq(e) else 'num' if type(e) in (int, float) else type(e).__name__ for e in items}
    if len(kinds) > 1 and len({len(v) for v in vals}) == 1: return [decimal([v[i] for v in vals]) for i in range(len(vals[0]))]
    return ('each', decimal(items))


def equal(a, b, d):
    if seq(b):
        if type(a) is not type(b) or len(a) != len(b): return False
        ds = d if isinstance(d, list) and len(d) == len(b) else [d[1] if isinstance(d, tuple) else False] * len(b)
        return all(map(equal, a, b, ds))
    if seq(a): return False
    if d is True:
        num = lambda v: type(v) in (int, float) and math.isfinite(v)  # noqa: E731
        return num(a) and num(b) and abs(a) <= 1e12 and abs(a - b) <= 1e-6 + 1e-7 * abs(b)
    return isinstance(a, str) == isinstance(b, str) and a == b


def right(p, f):
    if 'test' in p: return public_right(p, f)
    d = decimal([y for _, y in p['visible']])
    return all(equal(f(copy.deepcopy(x)), y, d) for x, y in p['visible'] + p['hidden'])


@contextlib.contextmanager
def limit(s):
    if not hasattr(signal, 'SIGALRM'): yield; return

    def stop(*_): raise TimeoutError
    old = signal.signal(signal.SIGALRM, stop); signal.alarm(s)
    try: yield
    finally: signal.alarm(0); signal.signal(signal.SIGALRM, old)


# ---- REI -----------------------------------------------------------------------------------------------------------------------------
def ints(v):
    """True/False as 1/0, which Python calls equal (EvalPlus passes them for whole numbers)"""
    return int(v) if type(v) is bool else [ints(e) for e in v] if isinstance(v, list) else v


def one_value(x): return x[0] if len(x) == 1 else list(x)


def prepare(p):
    """(task for Rei.solve, encode(argument tuple), decode(kernel value) or None for the front door), or None: REI cannot take it"""
    vis = p['visible']
    if not vis or not vis[0][0]: return None
    try: from rei import types1
    except ImportError: types1 = None
    if types1 is not None:
        q = {'cases': [{'input': one_value(x), 'output': y} for x, y in vis]}
        if len(vis[0][0]) > 1: q['arity'] = len(vis[0][0])
        try:
            if types1.enter(q) is not None: return q, one_value, None
        except (ValueError, TypeError): return None
    path = list(sys.path); sys.path.insert(0, str(HERE.parent / 'experiments' / 'EXT-3')); import compat_audit as C; sys.path[:] = path
    from rei import seqtypes as ST
    tier, _, _ = C.classify(vis, True)
    if tier in ('native', 'kernel-scalar'): return {'cases': [{'input': x[0], 'output': y} for x, y in vis]}, lambda x: ints(x[0]), lambda v: v
    if tier not in ('text', 'packable'): return None
    try:
        ti, to = C.seq_types(vis, None); types = {'scheme': ST.SCHEME, 'in': ST.fmt_type(ti), 'out': ST.fmt_type(to)}

        def enc(x): return ST.encode(ints(one_value(x)), ti)
        cases = [{'input': enc(x), 'output': ST.encode(y, to)} for x, y in vis]
    except (ValueError, ST.TypeErr): return None
    if not all(C.encoded_in_bounds(v) and C.json_bytes(v) <= C.MAX_BYTES for c in cases for v in c.values()): return None
    return {'cases': cases, 'types': types}, enc, lambda v: ST.decode(v, to)


def solve(p, secs):
    from rei import to_python as TP, work as W
    from rei.solver import Rei, language
    row = {'id': p['id'], 'group': p['group'], 'result': 'unanswered'}; t0 = time.perf_counter()
    task = prepare(p)
    if task is None: return dict(row, result='cannot take', wall_s=0.0)
    q, enc, dec = task
    try:
        rei = Rei(mode='single-shot'); rei._load_memory(); t0 = time.perf_counter(); meter = W.Meter()
        with language():
            with W.work_mode(meter), rei.exam(): r = rei.solve(q, secs)
            row['wall_s'] = round(time.perf_counter() - t0, 2)
            if r.get('program') is None: return row
            row['result'] = 'wrong'
            try: run = TP.load(TP.compile_result(rei, r))
            except (TP.CompileError, NotImplementedError): run = None
            try:
                with limit(JUDGE_S):
                    if run is None:                             # no Python form: REI's own check on the encoded cases decides
                        row['own_check'] = True; to = None if dec is None else q.get('types')
                        from rei import seqtypes as ST
                        out = (lambda y: ST.encode(y, ST.task_types(q)[1])) if to else (lambda y: y)
                        ok = bool(p['hidden']) and bool(r['ok']([{'input': enc(x), 'output': out(y)} for x, y in p['visible'] + p['hidden']]))
                    elif dec is None:
                        from rei import types1
                        ok = right(p, lambda x: types1.answer(rei, r, one_value(x)))
                    else: ok = right(p, lambda x: dec(run(enc(x))))
                if ok: row['result'] = 'right'
            except TimeoutError: row['judge_timeout'] = True
            except Exception: pass  # noqa: BLE001  (a failed assertion, or the program is undefined on a case)
    except Exception as e:  # noqa: BLE001
        row.update(result='unanswered', error=type(e).__name__)
    row.setdefault('wall_s', round(time.perf_counter() - t0, 2))
    return row


def start(tree, backend):
    sys.path.insert(0, str(Path(tree).resolve()))
    os.environ['REI_PORTFOLIO'] = '0'
    from rei import engine, backend as B, solver  # noqa: F401
    if Path(solver.__file__).resolve().parents[1] != Path(tree).resolve(): raise RuntimeError('another tree was imported')
    B.apply(backend); solver.warm_process(1.0)


def worker(k, probs, cfg, cpu):
    if cpu is not None: os.sched_setaffinity(0, {cpu})
    start(cfg['tree'], cfg['backend'])
    with open(Path(cfg['out']) / f'part-{k}.jsonl', 'w', encoding='utf-8', newline='\n') as f:
        for p in probs: f.write(json.dumps(solve(p, cfg['secs'])) + '\n'); f.flush()


# ---- counts --------------------------------------------------------------------------------------------------------------------------
KEYS = ('right', 'wrong', 'unanswered', 'cannot take')


def tally(rows):
    c = collections.Counter(r['result'] for r in rows); d = {k: c[k] for k in KEYS}
    d['unanswered'] += c['cannot take']                     # what REI cannot take is part of unanswered
    return {'problems': len(rows), **d, 'score': c['right'] - 2 * c['wrong'], 'wall_s': round(sum(r['wall_s'] for r in rows), 1)}


def groups(rows):
    g = {'TOTAL': rows, 'public': [r for r in rows if '+' in r['group']], 'types1': [r for r in rows if '+' not in r['group']]}
    for r in rows: g.setdefault(r['group'], []).append(r)
    return {k: v for k, v in g.items() if v}


def run(a, probs):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'rows.jsonl').exists() or list(out.glob('part-*')): raise SystemExit('OUT already holds a run')
    if a.limit: probs = probs[::max(1, len(probs) // a.limit)][:a.limit]
    n = max(1, min(a.workers, len(probs))); cpus = [None] * n
    cfg = {'out': str(out), 'tree': str(Path(a.tree).resolve()), 'secs': a.secs, 'backend': a.backend}
    try:
        sys.path.insert(0, cfg['tree']); from rei import bench; phys = [c[0] if isinstance(c, (list, tuple)) else c for c in bench.physical_cpus(bench.topology())]; sys.path.pop(0)
        if len(phys) >= n: cpus = phys[:n]
    except Exception: pass  # noqa: BLE001  (no pinning: the budget is work, not time)
    t0 = time.perf_counter(); ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(k, probs[k::n], cfg, cpus[k])) for k in range(n)]
    for p in ps: p.start()
    for p in ps: p.join()
    rows = [json.loads(l) for f in sorted(out.glob('part-*.jsonl')) for l in open(f, encoding='utf-8')]; order = {p['id']: i for i, p in enumerate(probs)}
    rows.sort(key=lambda r: order[r['id']]); done = len(rows) == len(probs) and all(p.exitcode == 0 for p in ps)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    for f in out.glob('part-*.jsonl'): f.unlink()
    s = {'complete': done, 'groups': {k: tally(v) for k, v in groups(rows).items()}, 'elapsed_s': round(time.perf_counter() - t0, 1), 'workers': n, 'pinned': cpus[0] is not None,
         'median_solve_s': round(statistics.median([r['wall_s'] for r in rows if r['result'] != 'cannot take'] or [0]), 2), 'errors': dict(collections.Counter(r['error'] for r in rows if 'error' in r)),
         'own_check': sum('own_check' in r for r in rows), 'judge_timeouts': sum('judge_timeout' in r for r in rows), 'secs': a.secs, 'backend': a.backend,
         'switches': {k: v for k, v in sorted(os.environ.items()) if k.startswith('REI_')}, 'sha256': SHA if a.cmd == 'run' else None}
    (out / 'summary.json').write_text(json.dumps(s, indent=1), encoding='utf-8')
    print(f'{"group":16}{"problems":>9}{"right":>7}{"wrong":>7}{"unansw.":>9}{"(cannot take)":>15}{"score":>7}{"wall s":>9}')
    for k, d in s['groups'].items(): print(f'{k:16}{d["problems"]:9}{d["right"]:7}{d["wrong"]:7}{d["unanswered"]:9}{d["cannot take"]:15}{d["score"]:7}{d["wall_s"]:9}')
    print(f'complete: {done}; elapsed {s["elapsed_s"]} s, {n} workers; errors {s["errors"]}; judged by own check {s["own_check"]}, judge timeouts {s["judge_timeouts"]}')
    return rows, done


def compare(a, b):
    A, B = ({r['id']: r for r in map(json.loads, open(Path(d) / 'rows.jsonl', encoding='utf-8'))} for d in (a, b))
    if A.keys() != B.keys(): raise SystemExit('the two runs hold different problems')
    res = {}
    for g, rows in groups(list(A.values())).items():
        ab = [(r['result'], B[r['id']]['result']) for r in rows]; n = lambda f: sum(map(f, ab))  # noqa: B023,E731
        sc = lambda i: sum({'right': 1, 'wrong': -2}.get(x[i], 0) for x in ab)  # noqa: B023,E731
        res[g] = {'gained': n(lambda x: x[0] != 'right' == x[1]), 'lost': n(lambda x: x[1] != 'right' == x[0]), 'new wrong': n(lambda x: x[0] != 'wrong' == x[1]),
                  'wrong gone': n(lambda x: x[1] != 'wrong' == x[0]), 'newly taken': n(lambda x: x[0] == 'cannot take' != x[1]), 'score A': sc(0), 'score B': sc(1), 'difference': sc(1) - sc(0)}
    ks = list(res['TOTAL']); print(f'{"group":16}' + ''.join(f'{k:>13}' for k in ks))
    for g, d in res.items(): print(f'{g:16}' + ''.join(f'{d[k]:13}' for k in ks))
    (Path(b) / 'compare.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    return res


def extract(src, dst):
    """development rows only: ids are chosen from the id column, then only those rows are read; prompts and solutions are left out"""
    import pyarrow.parquet as pq
    dev = lambda b, t: int(hashlib.sha256(f'EXT3-dev-v1|{b}|{t}'.encode()).hexdigest()[:12], 16) / 16 ** 12 < 0.2  # noqa: E731  (compat_audit.is_dev)
    out = []
    for b, g, cols in (('mbppplus', 'mbpp+', ['task_id', 'test', 'test_list']), ('humanevalplus', 'humaneval+', ['task_id', 'test', 'entry_point'])):
        for f in sorted((Path(src) / b).glob('*.parquet')):
            ids = [t for t in pq.read_table(f, columns=['task_id'])['task_id'].to_pylist() if dev(b, t)]
            for r in pq.read_table(f, columns=cols, filters=[('task_id', 'in', ids)]).to_pylist():
                ins, res = literals(r['test']); n = len(ins) if ins and res else 0
                out.append({'id': f'{b}/{r["task_id"]}', 'group': g, 'test': r['test'], 'entry': r.get('entry_point'),
                            'n_visible': max(1, min(len(r['test_list']) or 3 if 'test_list' in r else 3, n // 2))})       # as compat_audit
    p = Path(dst) / 'public-dev.json'; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(json.dumps(out, indent=0).encode())
    print(len(out), collections.Counter(r['group'] for r in out), hashlib.sha256(p.read_bytes()).hexdigest())


# ---- made-up problems --------------------------------------------------------------------------------------------------------------------
def toys():
    ev = ('import numpy as np\ndef is_floats(x): return isinstance(x, float)\ndef assertion(out, exp, atol):\n    if atol == 0 and is_floats(exp): atol = 1e-6\n'
          '    if out != exp and atol != 0: assert np.allclose(out, exp, rtol=1e-07, atol=atol)\n    else: assert out == exp\n')
    L = [[3, 1, 2], [5, 4], [9, 8, 7, 1], [2, 2], [6], [1, 0, 4]]
    def pub(i, args, outs, he=False):  # noqa: E306
        body = f'inputs = {args!r}\nresults = {outs!r}\nfor i, (inp, exp) in enumerate(zip(inputs, results)):\n    assertion({"candidate" if he else "g"}(*inp), exp, 0)'
        t = ev + ('def check(candidate):\n' + '\n'.join('    ' + s for s in body.split('\n')) if he else body)
        return {'id': f'toy/{i}', 'group': 'humaneval+' if he else 'mbpp+', 'test': t, 'entry': 'g' if he else None, 'n_visible': 3}
    mk = lambda i, g, n, xs, f: {'id': i, 'group': g, 'arity': n, 'visible': [{'input': x, 'output': f(x)} for x in xs[:4]], 'hidden': [{'input': x, 'output': f(x)} for x in xs[4:]]}  # noqa: E731
    P = [pub(0, [[x] for x in L], [x[::-1] for x in L]), pub(1, [[x] for x in L], [sum(x) for x in L], True),
         pub(2, [[x] for x in L], [x[::-1] for x in L[:3]] + [[0], [0], [0]]),               # the unseen cases contradict the seen ones: wrong
         pub(3, [[{'a': 1}]] * 6, [1] * 6), pub(4, [[x] for x in L], [x[0] / 4 for x in L]),
         pub(5, [[2], [3], [4], [True], [False], [7]], [3, 4, 5, 2, 1, 8])]
    T = [mk('t1', 'text', 1, ['abc', 'hello', 'xy', 'no', 'rei', ''], lambda s: s[::-1]),
         mk('t2', 'args', 2, [[x, k] for x, k in zip(L, (1, 1, 2, 1, 0, 2))], lambda x: x[0][:x[1]]),
         mk('t3', 'tuple', 1, [{'tuple': x} for x in L], lambda x: {'tuple': x['tuple'][::-1]}),
         mk('t4', 'truth_list', 1, [[True, False], [True], [False, False, True], [False], [], [True, True]], lambda x: x[::-1]), mk('t5', 'decimals', 1, L, lambda x: sum(x) / 2)]
    return public_problems(P) + types_problems(T, 'A')


def self_check():
    """the judges on made-up answers"""
    P = {p['id']: p for p in toys()}; f = lambda i, g: _ok(P[i], g)  # noqa: E731
    assert f('toy/0', lambda x: x[0][::-1]) and not f('toy/0', lambda x: x[0]) and f('toy/1', lambda x: sum(x[0])) and not f('toy/1', lambda x: 1 // 0)
    assert f('toy/4', lambda x: x[0][0] / 4 + 1e-9) and not f('toy/4', lambda x: x[0][0] / 4 + 1e-3) and not f('toy/4', lambda x: [])
    assert f('A/t3', lambda x: x[0][::-1]) and not f('A/t3', lambda x: list(x[0][::-1]))
    assert f('A/t5', lambda x: sum(x[0]) / 2 + 1e-8) and not f('A/t5', lambda x: sum(x[0]) / 2 + 1e-3) and not f('A/t5', lambda x: str(sum(x[0]) / 2))
    assert decimal([(1, 'a', .5), (2, 'b', 1)]) == [False, False, True] and equal((1, 'a', 1), (1, 'a', 1.0), [False, False, True]) and not equal(True, 1.0, True)


def judge_check(probs):
    """every judge must accept the expected answers themselves (looked up by input)"""
    n = ok = 0
    for p in probs:
        cases = p['visible'] + p['hidden']
        if not cases: continue
        n += 1; table = {repr(x): y for x, y in cases}; ok += _ok(p, lambda x: copy.deepcopy(table[repr(tuple(x))]))  # noqa: B023
    print(f'judges accept the expected answers in {ok} of {n} problems ({len(probs) - n} without readable cases)', flush=True)
    return ok


def _ok(p, g):
    try: return right(p, g)
    except Exception: return False  # noqa: BLE001


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('cmd', choices=('run', 'compare', 'toy', 'extract')); ap.add_argument('out'); ap.add_argument('other', nargs='?'); ap.add_argument('--data')
    ap.add_argument('--tree', default=str(HERE.parent)); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=8)
    ap.add_argument('--backend', default='native3', choices=('native3', 'python')); ap.add_argument('--limit', type=int, default=0)
    a = ap.parse_args()
    if a.cmd == 'extract': return extract(a.out, a.other)
    if a.cmd == 'compare': compare(a.out, a.other); return 0
    if a.cmd == 'run': probs = load(a.data); judge_check(probs); return 0 if run(a, probs)[1] else 1
    self_check(); judge_check(toys()); rows, done = run(a, toys()); got = {r['id']: r['result'] for r in rows}; print(got)     # made up, so ids may be shown
    want = {'toy/0': 'right', 'toy/1': 'right', 'toy/2': 'wrong', 'toy/5': 'right', 'A/t1': 'right'}
    bad = {k: got.get(k) for k, v in want.items() if got.get(k) != v}; print('TOY', 'OK' if done and not bad and not any('error' in r for r in rows) else f'FAILED {bad}')
    return 0 if done and not bad and not any('error' in r for r in rows) else 1


if __name__ == '__main__': sys.exit(main())
