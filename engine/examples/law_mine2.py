"""Fresh acquisition material (docs/INVENTION_ENGINE.md section 51): Ruler-style law mining (a reproduction, as OB2)
generalised from unary chains to typed terms over REI's substrate, in four families.

  python examples/law_mine2.py OUT_DIR [--families NUM,LIST2,COND,HO] [--cap 6] [--seed 5100]

Terms are built bottom-up by size from one representative per behaviour class; a candidate law rewrites a
non-representative term to its class representative (strictly smaller). Validation as OB2: empirical on 300 random
inputs, certified also exhaustively on small flat, pair and nested lists; errors are behaviour. Only certified laws are
kept. A family's laws must contain one of its signature operators on the left-hand side.
"""
import argparse
import itertools
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from exnihilo import cosmos, folds, pulsar  # noqa: E402
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.genesis import _ctx  # noqa: E402

X = ['input']
NUM_BASE = ['sum', 'length', 'd_head', 'd_last', 'd_max', 'd_min', 'd_k0', 'd_k1', 'd_k2']
FAMILIES = {
    'NUM': {'ops': NUM_BASE + ['add', 'subtract', 'd_mul', 'd_mod', 'abs'], 'sig': {'add', 'subtract', 'd_mul', 'd_mod', 'abs'}},
    'LIST2': {'ops': ['concat', 'intersect', 'zip', 'd_take', 'd_drop', 'd_cons', 'd_snoc', 'reverse', 'sort', 'unique', 'd_tail', 'd_init',
                      'd_single', 'd_k0', 'd_k1', 'length'], 'sig': {'concat', 'intersect', 'zip', 'd_take', 'd_drop', 'd_cons', 'd_snoc'}},
    'COND': {'ops': ['d_ifn', 'd_ifl', 'equal', 'd_gt', 'd_even', 'sum', 'length', 'd_head', 'd_max', 'add', 'd_k0', 'd_k1', 'reverse', 'sort', 'd_tail'],
             'sig': {'d_ifn', 'd_ifl', 'equal', 'd_gt', 'd_even'}},
    'HO': {'ops': ['h_map', 'h_filter', 'e_fold0', 'e_reduce', 'e_scan0', 'reverse', 'sort', 'unique', 'd_tail', 'd_init', 'sum', 'length', 'd_max'],
           'sig': {'h_map', 'h_filter', 'e_fold0', 'e_reduce', 'e_scan0'}},
}
HD, LS, K1, K2 = ['d_head', X], ['d_last', X], ['d_k1', X], ['d_k2', X]
BODIES = {'h_map': [['abs', X], ['add', X, X], ['d_mul', X, X], ['add', X, K1], ['subtract', X, K1]],
          'h_filter': [['d_even', X], ['d_gt', X, K2]],
          'e_fold0': [['add', HD, LS], ['d_mul', HD, LS], ['d_max', X], ['add', HD, K1]]}
BODIES['e_reduce'] = BODIES['e_scan0'] = BODIES['e_fold0']
LAW_KINDS = ('list', 'number')


def inputs(seed):
    rng = random.Random(seed)
    def flat(): return [rng.randrange(10) for _ in range(rng.randint(0, 7))]
    def pairs(): return [[rng.randrange(10), rng.randrange(10)] for _ in range(rng.randint(0, 5))]
    def nested(): return [flat()[:rng.randint(0, 4)] for _ in range(rng.randint(0, 4))]
    return flat, pairs, nested


def cvec(t, xs):
    out = []
    for x in xs:
        try: out.append(execute(t, x, {}))
        except Exception as e: out.append('!ERR:' + type(e).__name__)
    return dump(out)


def mine(fam, cap, seed):
    t0 = time.process_time(); spec = FAMILIES[fam]; flat, pairs, nested = inputs(seed)
    probe = [g() for g in (flat, flat, flat, pairs, nested) for _ in range(8)] + [[], [0], [5, 5]]
    sigs = {}
    for op in spec['ops']:
        if op in cosmos.HIGHER: fin, fout, args, out, _ = cosmos.HIGHER[op]; sigs[op] = ('H', tuple(args), out)
        else: args, out, _ = cosmos.OPS[op]; sigs[op] = ('O', tuple(args), out)
    emp = [g() for g in (flat, flat, pairs, nested) for _ in range(75)]
    small = [list(p) for n in range(0, 5) for p in itertools.product(range(4), repeat=n)]
    small += [[list(a) for a in pp] for n in range(0, 3) for pp in itertools.product(itertools.product(range(3), repeat=2), repeat=n)]
    small += [[list(a) for a in pp] for n in range(0, 3) for pp in itertools.product([(), (0,), (1,), (0, 1), (2, 0, 1)], repeat=n)]
    reps = {1: [(X, 'list')]}; classes = {cvec(X, probe): X}; cert = []; n_emp = n_val = 0; per_size = {}; rng = random.Random(seed + 1)
    for s in range(2, cap + 1):
        new = []; cands = []
        for op, (h, args, out) in sigs.items():
            bodies = BODIES[op] if h == 'H' else [None]
            for b in bodies:
                room = s - 1 - (cosmos.size(b) if b else 0)
                if room < len(args): continue
                for split in (c for c in itertools.product(range(1, room + 1), repeat=len(args)) if sum(c) == room):
                    pools = [[t for t, k in reps.get(n, []) if a in ('*', k)] for n, a in zip(split, args)]
                    for combo in itertools.product(*pools):
                        t = [op] + ([b] if b else []) + [list(c) for c in combo]
                        try: k = cosmos.infer(t, 'list', {})
                        except Exception: continue
                        c = cvec(t, probe)
                        if all(isinstance(v, str) and v.startswith('!ERR') for v in json.loads(c)): continue   # always fails: useless
                        if c in classes:
                            r = classes[c]
                            if k in LAW_KINDS and cosmos.size(r) < cosmos.size(t) and any(o in spec['sig'] for o in _ops(t)): cands.append((t, r))
                        else: classes[c] = t; new.append((t, k))
        reps[s] = new; rng.shuffle(cands); cands = cands[:3000]; n_val += len(cands)     # validate at most 3,000 per size
        for l, r in cands:
            if cvec(l, emp) == cvec(r, emp):
                n_emp += 1
                if cvec(l, small) == cvec(r, small): cert.append([l, r])
        per_size[s] = {'reps': len(new), 'validated': len(cands), 'certified_so_far': len(cert)}
        if len(cert) >= 400: break                                            # the smallest size giving 400 certified laws
    return {'family': fam, 'seed': seed, 'cap': cap, 'max_size_reached': max(reps), 'per_size': per_size, 'classes': len(classes),
            'candidates_validated': n_val, 'empirical': n_emp, 'certified': cert, 'cpu': round(time.process_time() - t0, 1),
            'bodies': {k: v for k, v in BODIES.items() if k in spec['ops']}}


def _ops(t):
    out = [t[0]]
    for c in t[1:]:
        if isinstance(c, list) and c and isinstance(c[0], str): out += _ops(c)
    return out


def _job(a):
    fam, cap, seed = a
    from exnihilo.lineage import Lineage
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).current()
    with _ctx(g.state['substrate']), folds.installed(): return mine(fam, cap, seed)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--families', default='NUM,LIST2,COND,HO')
    ap.add_argument('--cap', type=int, default=6); ap.add_argument('--seed', type=int, default=5100); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); fams = a.families.split(',')
    with Pool(len(fams)) as p: res = p.map(_job, [(f, a.cap, a.seed + i * 10) for i, f in enumerate(fams)])
    for r in res:
        (out / f"{r['family']}.json").write_text(json.dumps(r))
        print(r['family'], 'max size', r['max_size_reached'], 'classes', r['classes'], 'validated', r['candidates_validated'],
              'empirical', r['empirical'], 'certified', len(r['certified']), 'cpu', r['cpu'], r['per_size'], flush=True)


if __name__ == '__main__':
    main()
