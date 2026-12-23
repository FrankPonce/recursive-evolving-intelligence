"""IE-0 (oracle-labelled diagnostic, development only): do cheap signatures built from the organism's own short
programs single out the TRUE encoding among constructed candidates? (docs/INVENTION_ENGINE.md)

Per environment: 8 acquisition tasks; all constructed candidates; the candidate equal to the true E (label, hidden from
any selector); 200 seeded random other candidates. For each: for every enumerated DSL program q of level <= 2,
  inv  = number of tasks where q(E(x)) == q(E(y)) on all visible cases and q(E(x)) is not constant
  sol  = number of tasks where q(E(x)) == E(y) on all visible cases
Environments: seeded procedural ones (examples/ie_envs.py) and the DEV part of bits, runs, perm, grid.

  python examples/ie0_signal.py OUT [--workers 12] [--envs 12] [--seed 7]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from seed_eval import ERR  # noqa: E402
import eh2_envs as V  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie_envs as IE  # noqa: E402

N_TASKS, N_OTHER = 8, 200


def signatures(max_level=2):
    """The organism's own short programs, enumerated on generic integer lists (observationally distinct there)."""
    r = random.Random(5); gen = [[r.randrange(6) for _ in range(r.randint(2, 7))] for _ in range(12)]
    with W.substrate():
        e = search.Enumerator({'t': {'train': gen, 'probe': gen}}); e.run(10 ** 9, max_level=max_level)
        return [q for l in range(1, max_level + 1) for q, _ in e.levels['t'].get(l, [])]


def _run(q, v):
    try: return dump(execute(q, v, {}))
    except ERR: return None


def features(sigs, tasks, enc):
    """[inv_0, sol_0, inv_1, sol_1, ...] as task counts, or None if the encoding rejects a visible value."""
    T = []
    for t in tasks:
        try: T.append([(enc(c['input']), enc(c['output'])) for c in t['cases']])
        except V.Undecodable: return None
    f = []
    with W.substrate():
        for q in sigs:
            inv = sol = 0
            for cs in T:
                a = [_run(q, x) for x, _ in cs]
                if None in a: continue
                if all(u == dump(y) for u, (_, y) in zip(a, cs)): sol += 1
                if len(set(a)) > 1 and a == [_run(q, y) for _, y in cs]: inv += 1
            f += [inv, sol]
    return f


def job(a):
    env, spec, seed = a; pulsar.profile('accelerated'); t0 = time.process_time()
    if spec is not None: IE.install(spec)
    entries, _ = P.pool(env)
    if spec is None: entries = [o for o in entries if o['part'] == 'dev']
    tasks, _ = P.draw(env, entries, N_TASKS, seed, 'a'); draws = V.inputs(env, random.Random(seed * 977 + 1), 200)
    vals = [c[k] for t in tasks for c in t['cases'] + t['hidden'] for k in ('input', 'output')]
    cands, rep = B.construct(vals, draws[:100])
    for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'
    true = IE.reachable(env, cands, draws); sigs = signatures(); r = random.Random(seed * 31 + 7)
    others = r.sample(cands, min(N_OTHER, len(cands))); pick = {c['cid']: c for c in others}
    if true: pick[true['cid']] = cands[int(true['cid'][1:])]
    t1 = time.process_time(); rows = []
    for cid, c in sorted(pick.items()):
        f = features(sigs, tasks, lambda x, s=c['spec']: B.encode(s, x))
        if f is not None: rows.append({'cid': cid, 'text': B.text(c['spec']), 'depth': c['depth'], 'true': bool(true and cid == true['cid']), 'f': f})
    return {'env': env, 'procedural': spec, 'true': true, 'distinct': rep['distinct'], 'by_depth': rep['by_depth'], 'raw': features(sigs, tasks, lambda x: x),
            'rows': rows, 'feature_cpu_per_candidate': round((time.process_time() - t1) / max(1, len(pick)), 4), 'cpu': round(time.process_time() - t0, 1),
            'task_levels': [t['level'] for t in tasks], 'signatures': [dump(q) for q in sigs]}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seed = int(opt('--seed', 7)); specs = []; k = 0
    while len(specs) < int(opt('--envs', 12)):
        e = IE.make(seed, k); k += 1
        if e: specs.append(e)
    jobs = [(e['name'], e, seed) for e in specs] + [(e, None, seed) for e in ('bits', 'runs', 'perm', 'grid')]
    with Pool(int(opt('--workers', 12))) as p: res = p.map(job, jobs, chunksize=1)
    sig = res[0].pop('signatures')
    for r in res[1:]: r.pop('signatures')
    (out / 'features.json').write_text(json.dumps({'signatures': sig, 'environments': res}), encoding='utf-8')
    for r in res:
        g = lambda x: sum(x['f']) - sum(r['raw']); R = sorted(r['rows'], key=lambda x: -g(x))
        rank = next((i for i, x in enumerate(R) if x['true']), None)
        print(r['env'], (r['procedural'] or {}).get('coding_text'), '| true', r['true'], '| rank of true by uniform count', rank, 'of', len(R),
              '| cpu/cand', r['feature_cpu_per_candidate'], flush=True)


if __name__ == '__main__':
    main(sys.argv)
