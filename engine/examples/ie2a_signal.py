"""IE-2a (oracle-labelled diagnostic, development only, deterministic): do relations beyond the two engineer-written
tests single out the TRUE encoding? Same environments, tasks and sampled candidates as IE-0 (seed 7).

Per environment: the true encoding and 200 seeded random other candidates. For each, relation counts over 8 tasks for
  base   all pairs (p, q) over the organism's level-1 programs on integer lists, plus identity
         (the diagonal (q, q) and the column (q, identity) are IE-1's `inv` and `sol`)
  kind   pairs that involve a level-1 program enumerated on lists of PAIRS (engineer's vocabulary extension)
  hand   pairs seen through three hand-written views (first components, second components, flattened)
  acq    pairs seen through the true encodings and decodings of the OTHER generated environments (label-based stand-in
         for representations an organism could have adopted there)
  unrel  pairs seen through codings of generated environments that are not in this set (seed + 1000)
A view is applied to both sides, to the left side only, or to the right side only.
Also a paired, unprofiled timing on 2 tasks: IE-1's feature code against the table (diagonal only, and all pairs).

  python examples/ie2a_signal.py OUT [--workers 12] [--envs 12] [--seed 7] [--others 200] [--no-dev]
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
import eh2_envs as V  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a1_build as B  # noqa: E402
import ie_envs as IE  # noqa: E402
import ie0_signal as S0  # noqa: E402
import ie2_table as T  # noqa: E402

N_TASKS = 8
HAND = [{'id': 'hand:firsts', 'fn': lambda z: [p[0] for p in z]}, {'id': 'hand:seconds', 'fn': lambda z: [p[1] for p in z]},
        {'id': 'hand:flat', 'fn': lambda z: [a for p in z for a in p]}]


def families(base, kindp, views):
    """{family name: (left programs, right programs)}; views: {group: [view]}."""
    b = base + [T.IDENT]; f = {'base': (b, b), 'kind': (b + kindp, b + kindp)}
    for g, vs in views.items():
        for v in vs:
            tv = T.through(v, base)
            f[f'{g}/both/{v["id"]}'] = (tv, tv); f[f'{g}/left/{v["id"]}'] = (tv, b); f[f'{g}/right/{v["id"]}'] = (b, tv)
    return f


def job(a):
    env, spec, seed, n_other, sib, unrel = a; pulsar.profile('accelerated'); t0 = time.process_time()
    if spec is not None: IE.install(spec)
    entries, _ = P.pool(env)
    if spec is None: entries = [o for o in entries if o['part'] == 'dev']
    tasks, _ = P.draw(env, entries, N_TASKS, seed, 'a'); draws = V.inputs(env, random.Random(seed * 977 + 1), 200)
    vals = [c[k] for t in tasks for c in t['cases'] + t['hidden'] for k in ('input', 'output')]
    cands, rep = B.construct(vals, draws[:100])
    for i, c in enumerate(cands): c['cid'] = f'k{i:04d}'
    true = IE.reachable(env, cands, draws); r = random.Random(seed * 31 + 7)
    others = r.sample(cands, min(n_other, len(cands))); pick = {c['cid']: c for c in others}
    if true: pick[true['cid']] = cands[int(true['cid'][1:])]
    base, removed = T.enumerate_programs('L', 1); kindp, _ = T.enumerate_programs('P', 1)
    mk = lambda tag, cs: [T.view(c, d, f'{tag}{i}{d}') for i, c in enumerate(cs) for d in ('f', 'i')]
    views = {'hand': HAND, 'acq': mk('a', [s['coding'] for s in sib if s['name'] != env]), 'unrel': mk('u', [s['coding'] for s in unrel])}
    fam = families(base, kindp, views); keys = {}; rows = []
    enc = lambda c: (lambda x, s=c['spec']: B.encode(s, x))
    with W.substrate():
        # paired timing on 2 tasks, same candidates, one after the other in this process
        sample = sorted(pick.values(), key=lambda c: c['cid'])[:60]; sig27 = S0.signatures(1); two = tasks[:2]; b = base + [T.IDENT]
        diag = {'base': {(p['id'], p['id']) for p in base} | {(p['id'], 'id') for p in base}}
        t = time.process_time(); [S0.features(sig27, two, enc(c)) for c in sample]; old = time.process_time() - t
        w = T.work(); t = time.process_time(); [T.counts(two, enc(c), {'base': (b, b)}, diag) for c in sample]; new_d = time.process_time() - t; wd = T.work() - w
        w = T.work(); t = time.process_time(); [T.counts(two, enc(c), {'base': (b, b)}) for c in sample]; new_a = time.process_time() - t; wa = T.work() - w
        timing = {'candidates': len(sample), 'tasks': 2, 'cases': sum(len(x['cases']) for x in two), 'ie1_features_ms': round(1000 * old / len(sample), 2),
                  'table_diagonal_ms': round(1000 * new_d / len(sample), 2), 'table_all_pairs_ms': round(1000 * new_a / len(sample), 2),
                  'work_diagonal': round(wd / len(sample), 1), 'work_all_pairs': round(wa / len(sample), 1), 'ie1_executions_upper': 2 * 27 * sum(len(x['cases']) for x in two)}
        raw = T.counts(tasks, lambda x: x, fam); w0 = T.work(); t1 = time.process_time()
        for cid, c in sorted(pick.items()):
            cn = T.counts(tasks, enc(c), fam)
            if cn is None: continue
            g = {}
            for k, v in T.gains(cn, raw).items(): g[keys.setdefault(k, len(keys))] = v
            rows.append({'cid': cid, 'text': B.text(c['spec']), 'depth': c['depth'], 'true': bool(true and cid == true['cid']), 'g': g})
    return {'env': env, 'procedural': spec, 'true': true, 'distinct': rep['distinct'], 'keys': [list(k) for k in keys], 'rows': rows, 'timing': timing,
            'programs': {'base': len(base), 'removed_constants': [p['id'] for p in removed], 'kind_pairs': len(kindp), 'views': {g: len(v) for g, v in views.items()}, 'families': len(fam)},
            'work_per_candidate_all_families': round((T.work() - w0) / max(1, len(pick)), 1), 'cpu_per_candidate_all_families': round((time.process_time() - t1) / max(1, len(pick)), 3),
            'cpu': round(time.process_time() - t0, 1)}


def group(key):
    f, a, b = key
    if f == 'base': return 'diag' if (a == b or b == 'id') and a != 'id' else 'offdiag'
    if f == 'kind': return 'kind' if a.startswith('P:') or b.startswith('P:') else None        # the rest duplicates `base`
    return f.split('/')[0]


def rank(rows, score):
    t = next((r for r in rows if r['true']), None)
    if t is None: return None
    s = score(t); return sum(score(r) > s for r in rows) + (sum(score(r) == s for r in rows) - 1) / 2


SETS = {'diag (IE-1 tests)': {'diag'}, 'base all pairs': {'diag', 'offdiag'}, '+ kind': {'diag', 'offdiag', 'kind'}, '+ hand': {'diag', 'offdiag', 'hand'},
        '+ acq': {'diag', 'offdiag', 'acq'}, '+ unrel': {'diag', 'offdiag', 'unrel'}, 'everything': {'diag', 'offdiag', 'kind', 'hand', 'acq', 'unrel'}}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seed = int(opt('--seed', 7)); n_env = int(opt('--envs', 12))
    def gen(s, n):
        specs, k = [], 0
        while len(specs) < n:
            e = IE.make(s, k); k += 1
            if e: specs.append(e)
        return specs
    specs = gen(seed, n_env); unrel = gen(seed + 1000, n_env)
    jobs = [(e['name'], e, seed, int(opt('--others', 200)), specs, unrel) for e in specs]
    if '--no-dev' not in argv: jobs += [(e, None, seed, int(opt('--others', 200)), specs, unrel) for e in ('bits', 'runs', 'perm', 'grid')]
    with Pool(int(opt('--workers', 12))) as p: res = p.map(job, jobs, chunksize=1)
    (out / 'relations.json').write_text(json.dumps({'environments': res}), encoding='utf-8')
    table = {}
    for r in res:
        gk = [group(k) for k in r['keys']]
        table[r['env']] = {'true_depth': (r['true'] or {}).get('depth'), 'rows': len(r['rows']), 'timing': r['timing'], 'programs': r['programs'],
                           'work_per_candidate_all_families': r['work_per_candidate_all_families'],
                           'rank': {n: rank(r['rows'], lambda x, s=s: sum(v for k, v in x['g'].items() if gk[int(k)] in s)) for n, s in SETS.items()}}
        print(r['env'].ljust(7), ' '.join(f'{n}={v}' for n, v in table[r['env']]['rank'].items()), '| ms', r['timing']['ie1_features_ms'], r['timing']['table_diagonal_ms'], r['timing']['table_all_pairs_ms'], flush=True)
    first = {n: sum(1 for e in table.values() if e['rank'][n] is not None and e['rank'][n] < 1) for n in SETS}
    top10 = {n: sum(1 for e in table.values() if e['rank'][n] is not None and e['rank'][n] < 10) for n in SETS}
    (out / 'summary.json').write_text(json.dumps({'status': 'oracle-labelled development diagnostic; ranks among the true encoding and sampled candidates', 'seed': seed,
                                                  'true_first': first, 'true_in_top10': top10, 'environments': table, 'stamp': pulsar.stamp(seed, 0)}, indent=1), encoding='utf-8')
    print('true first:', first); print('true in top 10:', top10)


if __name__ == '__main__':
    main(sys.argv)
