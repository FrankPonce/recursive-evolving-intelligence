"""EH2-0: oracle diagnostic for representations OUTSIDE the DSL's program space (design: docs/EVENT_HORIZON.md "EH2",
committed before this runner). Development data only (generated environments in examples/eh2_envs.py).

Per task, current Genesis (scheduled P20-50-30, selector sel1gi, the 18 first-generation witnesses), accelerated profile,
equal wall-clock 10 s unless stated, all arms in ONE shuffled pool:
  A      Genesis on raw inputs
  A3x    A at 30 s
  F      oracle E/D: Genesis searches g with cases (E(x), E(y)); the answer is D o g o E (E/D time charged)
  MACRO  A with E and D installed as ordinary operators (d_eh_enc, d_eh_dec) usable anywhere in the tree
  CONV   conventional non-oracle transform: delta coding (E: first value then successive differences; D: prefix sums)
  RAND   random bijective scramble of the same size (value bijection on [-60, 60] and a position permutation per
         length, seeded per task), searched like F
Endpoint: hidden-case validity of the raw answer; seconds to a valid answer.
Diagnostic ENC/DEC: can Genesis find E (or D) itself as a base-DSL program in 30 s (is E outside the DSL in practice?).

  python examples/eh2_oracle.py OUT [--workers 12] [--tasks 24] [--seed 1] [--smoke]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
from seed_eval import ERR  # noqa: E402
import eh2_envs as V  # noqa: E402

ARMS = ('A', 'A3x', 'F', 'MACRO', 'CONV', 'RAND')
T = 10.0


def organism(out):
    g = Genesis()
    for c in W.load_archive(): g.admit_witness(c)
    p = Path(out) / 'g_first.json'; g.save(str(p)); return str(p)


def conv_E(x):
    if not V._ints(x) or not x: raise V.Undecodable
    return [x[0]] + [b - a for a, b in zip(x, x[1:])]


def conv_D(z):
    if not V._ints(z): raise V.Undecodable
    out, s = [], 0
    for v in z: s += v; out.append(s)
    return out


def rand_coder(seed):
    R = 60; vals = list(range(-R, R + 1)); img = vals[:]; random.Random(seed).shuffle(img)
    fwd = dict(zip(vals, img)); bwd = dict(zip(img, vals)); perms = {}

    def perm(n):
        if n not in perms: p = list(range(n)); random.Random(seed * 1000 + n).shuffle(p); perms[n] = p
        return perms[n]

    def E(x):
        if not V._ints(x): raise V.Undecodable
        y = [fwd.get(v, v) for v in x]; p = perm(len(y)); return [y[i] for i in p]

    def D(z):
        if not V._ints(z): raise V.Undecodable
        p = perm(len(z)); y = [0] * len(z)
        for j, i in enumerate(p): y[i] = z[j]
        return [bwd.get(v, v) for v in y]
    return E, D


def fits(fn, cases):
    try: return all(dump(fn(c['input'])) == dump(c['output']) for c in cases)
    except ERR: return False


def reason(org, cases, secs):
    g = Genesis.load(org)
    return g.reason({'cases': cases}, seconds=secs, policy='scheduled', plan='P20-50-30', selector='sel1gi')


def coded(org, task, E, D, t0):
    """Search g on (E(x), E(y)); return a raw-level function D o g o E or None."""
    try: cases = [{'input': E(c['input']), 'output': E(c['output'])} for c in task['cases']]
    except ERR: return None
    if any(dump(D(c['input'])) != dump(o['input']) or dump(D(c['output'])) != dump(o['output']) for c, o in zip(cases, task['cases'])):
        return None  # coder does not preserve these cases
    gp = reason(org, cases, max(0.0, T - (time.perf_counter() - t0)))
    if gp is None: return None
    def fn(x):
        with W.substrate(): return D(execute(gp, E(x), {}))
    return fn


def raw_fn(p):
    def f(x):
        with W.substrate(): return execute(p, x, {})
    return f


def job(a):
    arm, task, org = a; pulsar.profile('accelerated'); t0 = time.perf_counter(); fn = None
    env = task['env']; _, E, D, _ = V.ENVS[env]
    if arm in ('A', 'A3x'):
        p = reason(org, task['cases'], 30.0 if arm == 'A3x' else T); fn = p and raw_fn(p)
    elif arm == 'F': fn = coded(org, task, E, D, t0)
    elif arm == 'CONV': fn = coded(org, task, conv_E, conv_D, t0)
    elif arm == 'RAND':
        rE, rD = rand_coder(sum(map(ord, task['id'])) * 7919)
        fn = coded(org, task, rE, rD, t0)
    elif arm == 'MACRO':
        ops = {'d_eh_enc': (('list',), 'list', E), 'd_eh_dec': (('list',), 'list', D)}
        with installed(ops):
            p = reason(org, task['cases'], T)
            if p is not None:
                with W.substrate(): ok = fits(lambda x: execute(p, x, {}), task['hidden'])
                return row(arm, task, True, ok, t0, p)
    elif arm in ('ENC', 'DEC'):
        f = E if arm == 'ENC' else D
        cases = [{'input': c['input'], 'output': E(c['input'])} for c in task['cases']]
        hidden = [{'input': c['input'], 'output': E(c['input'])} for c in task['hidden']]
        if arm == 'DEC':
            cases = [{'input': c['output'], 'output': c['input']} for c in cases]; hidden = [{'input': c['output'], 'output': c['input']} for c in hidden]
        p = reason(org, cases, 30.0)
        ok = p is not None and fits(raw_fn(p), hidden)
        return row(arm, task, p is not None, ok, t0, p)
    ok = fn is not None and fits(fn, task['hidden'])
    return row(arm, task, fn is not None, ok, t0, None)


def gen_env(a):
    env, n, seed, attempts = a
    with W.substrate(): return V.generate(env, n, seed, attempts=attempts)


def row(arm, task, solved, valid, t0, p):
    return {'arm': arm, 'task': task['id'], 'env': task['env'], 'g_size': task['g_size'], 'solved': bool(solved), 'valid': bool(valid),
            'seconds': round(time.perf_counter() - t0, 3), 'program': p, 'worker_profile': pulsar.profile()}


def summarize(rows, tasks):
    by = {}
    for r in rows:
        if r['arm'] in ARMS: by.setdefault(r['task'], {})[r['arm']] = r
    envs = sorted({t['env'] for t in tasks}); S = {}
    for scope in envs + ['all']:
        ids = [t for t in by if scope == 'all' or by[t]['A']['env'] == scope]
        s = {a: sum(by[t][a]['valid'] for t in ids) for a in ARMS}; s['of'] = len(ids)
        for a in ARMS[1:]:
            s[f'{a}-A'] = {'gained': sum(by[t][a]['valid'] and not by[t]['A']['valid'] for t in ids),
                           'lost': sum(by[t]['A']['valid'] and not by[t][a]['valid'] for t in ids)}
        both = [t for t in ids if by[t]['A']['valid'] and by[t]['F']['valid']]
        if both:
            ta = sum(by[t]['A']['seconds'] for t in both) / len(both); tf = sum(by[t]['F']['seconds'] for t in both) / len(both)
            s['paired_time_A_F'] = {'n': len(both), 'A': round(ta, 3), 'F': round(tf, 3), 'ratio': round(ta / max(tf, 1e-3), 1)}
        S[scope] = s
    return S


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); smoke = '--smoke' in argv
    n = int(opt('--tasks', 2 if smoke else 24)); seed = int(opt('--seed', 1)); org = organism(out); tasks = []; gen = {}
    with Pool(len(V.ENVS)) as p:
        for env, (ts, tried) in zip(V.ENVS, p.map(gen_env, [(e, n, seed, 5000 if smoke else 600000) for e in V.ENVS])):
            tasks += ts; gen[env] = {'tasks': len(ts), 'sampled': tried}
    (out / 'tasks.json').write_text(json.dumps(tasks, indent=0), encoding='utf-8')
    global T
    if smoke: T = 2.0
    jobs = [(a, t, org) for a in ARMS for t in tasks]
    firsts = {}
    for t in tasks: firsts.setdefault(t['env'], t)
    jobs += [(a, t, org) for t in firsts.values() for a in ('ENC', 'DEC')]
    random.Random(11).shuffle(jobs)
    import prop1b_discover as B1
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(int(opt('--workers', 12))) as p: rows = p.map(job, jobs, chunksize=1)
    pulsar.profile('accelerated')
    res = {'status': 'development (EH2-0 oracle diagnostic; generated environments)', 'generation': gen, 'seconds': T,
           'summary': summarize(rows, tasks), 'enc_dec_in_dsl': [{k: r[k] for k in ('arm', 'env', 'valid', 'program')} for r in rows if r['arm'] in ('ENC', 'DEC')],
           'cpu_load_percent_start_end': [load0, B1.machine_load()], 'wall': round(time.perf_counter() - t0, 1),
           'worker_profiles': sorted({r['worker_profile'] for r in rows}), 'stamp': pulsar.stamp(seed, {'wall_seconds': T})}
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps(res['summary']['all'], indent=1)); print(json.dumps(res['enc_dec_in_dsl'])); print(res['cpu_load_percent_start_end'], res['wall'])


if __name__ == '__main__':
    main(sys.argv)
