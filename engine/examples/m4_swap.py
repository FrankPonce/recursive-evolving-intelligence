"""M4 causal diagnostic (Astra): does a curriculum help by giving NEW knowledge (library) or by changing HOW knowledge is
used (grammar = learned operator prices)? Crosses library x grammar from two saved Genesis checkpoints.
Library entries keep their own entry costs; libraries are sorted canonically so enumeration ORDER cannot confound.
Arms per seed, one shuffled pool with an empty control: libX+gramX, libX+gramY, libY+gramX, libY+gramY (learned
access) and the same four under the protected portfolio.

  python examples/m4_swap.py OUT.json --dir results/m4v1-2026-12-01/seed8 --a external-r2 --b frontier-r2 --seed 8
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.genesis import Genesis, _ctx, _solve, _fits  # noqa: E402
from ca2_diag import generate  # noqa: E402


def job(a):
    arm, task, sub, macros, op_cost, seconds = a; t0 = time.perf_counter()
    with _ctx(sub):
        if arm == 'empty': p = _solve(task, [], {}, seconds)
        elif arm.endswith(':learned'): p = _solve(task, macros, op_cost, seconds)
        else:
            p = _solve(task, [], {}, 0.65 * seconds)
            if p is None: p = _solve(task, macros, op_cost, max(0.0, seconds - (time.perf_counter() - t0)))
        return arm, task['id'], p is not None and _fits(p, task['hidden'])


def main(argv):
    out = Path(argv[0]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    d = Path(opt('--dir', '')); A, B = opt('--a', 'external-r2'), opt('--b', 'frontier-r2'); seed = int(opt('--seed', 1))
    S = float(opt('--seconds', 10)); W = int(opt('--workers', 18))
    g = {k: Genesis.load(d / f'{k}.json') for k in (A, B)}; sub = g[A].state['substrate']
    lib = {k: sorted(([('list', e['body'], e['cost']) for e in g[k].state['library']]), key=lambda m: dump(m[1])) for k in (A, B)}
    gram = {k: g[k].state['op_cost'] for k in (A, B)}
    _, _, related, unrelated = generate(seed, 8, 40)
    tasks = [{'id': t['id'], 'cases': t['cases'], 'hidden': t['hidden']} for t in related + unrelated]
    jobs = [('empty', t, sub, [], {}, S) for t in tasks]
    for la in (A, B):
        for ga in (A, B):
            for mode in ('learned', 'portfolio'):
                jobs += [(f'lib={la}|gram={ga}:{mode}', t, sub, lib[la], gram[ga], S) for t in tasks]
    random.Random(seed + 5).shuffle(jobs)
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
    summ = {f'{fam}:{arm}': sum(ok for a, tid, ok in rows if a == arm and tid.startswith(fam))
            for arm in sorted({r[0] for r in rows}) for fam in ('rel', 'unr')}
    same = sorted(dump(m[1]) for m in lib[A]) == sorted(dump(m[1]) for m in lib[B])
    res = {'status': 'development diagnostic', 'seed': seed, 'a': A, 'b': B, 'same_library_membership': same, 'summary': summ,
           'rows': [{'arm': a, 'task': tid, 'ok': ok} for a, tid, ok in rows]}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print(json.dumps({k: v for k, v in res.items() if k != 'rows'}, indent=1))


if __name__ == '__main__':
    main(sys.argv[1:])
