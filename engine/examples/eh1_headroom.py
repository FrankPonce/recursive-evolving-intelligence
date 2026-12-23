"""EH1-0 — representational headroom on existing development panels (EVENT HORIZON oracle diagnostic; 2026-12-01).

Question (Astra): do representation changes offer substantial headroom for Genesis's enumerator, BEYOND what ordinary
macros made of the same pieces give? Oracle diagnostic: representations are taken from the task generator's reference
programs (development data, CA2 families), never discovered.

A representation here is an input encoding E (a DSL program); the organism searches g on E(x) so that g(E(x)) = y
(decoder D = identity in this first diagnostic). E is applied ONCE, at the leaves (a coordinate change), whereas a
macro made of the same E may be used anywhere in the tree (more branching). That positional restriction is the only
difference between "representation" and "macro" inside one DSL, so this diagnostic measures exactly whether a
coordinate system is worth more than the same knowledge as a free building block.

Per task (equal wall-clock T, encoding cost charged):
  plain        enumeration, no knowledge                       plain3x   plain at 3T (larger-budget reference)
  macro-task   oracle E of THIS task as a macro (cost 1)       rep-task  search g on E(x) with the same oracle E
  macro-fam    the family's K hidden concepts as macros        rep-fam   each concept tried as the coordinate system in
                                                                         turn (T/K each), no task knowledge
Oracle E of a task: the largest proper subtree s of its reference program such that every input occurrence lies
inside a copy of s (so the reference is g(s(x)) exactly). Endpoint: hidden-case validity.

  python examples/eh1_headroom.py run OUT.json [--seeds 1,2,3] [--seconds 10] [--workers 18]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import search  # noqa: E402
from exnihilo.cosmos import execute, dump, digest, size, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from seed_eval import ERR  # noqa: E402
import ca2_diag  # noqa: E402

ARMS = ('plain', 'plain3x', 'macro-task', 'rep-task', 'macro-fam', 'rep-fam')


class Found(Exception):
    pass


class Goal(search.Enumerator):
    def aim(self, ys): self.ysig = digest(ys)

    def _try(self, r, q, lvl):
        n0 = len(self.trials); super()._try(r, q, lvl)
        if len(self.trials) > n0 and self.trials[-1]['signature'] == self.ysig: raise Found(q)


def _subtrees(q):
    yield q
    for c in q[1:]:
        if isinstance(c, list): yield from _subtrees(c)


def _replace(q, s, z):
    if q == s: return z
    return [q[0]] + [_replace(c, s, z) if isinstance(c, list) else c for c in q[1:]]


def _has_input(q): return q == IDENT or any(isinstance(c, list) and _has_input(c) for c in q[1:])


def oracle_encoding(ref):
    """Largest proper subtree s (containing the input) such that ref == g(s) with every input inside a copy of s."""
    best = None
    for s in _subtrees(ref):
        if s == ref or s == IDENT or not _has_input(s): continue
        g = _replace(ref, s, ['__z__'])
        if _has_input(g): continue
        if best is None or size(s) > size(best[0]): best = (s, _replace(g, ['__z__'], IDENT))
    return best


def encode(E, xs):
    try: return [execute(E, x, {}) for x in xs]
    except ERR: return None


def attempt(task, E, macros, seconds):
    """Search g with inputs E(x) (E None = raw inputs). Returns (program on raw input or None, seconds)."""
    t0 = time.perf_counter(); xs = [c['input'] for c in task['cases']]; ys = [c['output'] for c in task['cases']]
    zs = xs if E is None else encode(E, xs)
    if zs is None: return None, time.perf_counter() - t0
    # a coordinate system that merges two inputs with different outputs cannot represent this task
    m = {}
    for z, y in zip(zs, ys):
        if m.setdefault(dump(z), dump(y)) != dump(y): return None, time.perf_counter() - t0
    uz = []; uy = []
    for z, y in zip(zs, ys):
        if dump(z) not in {dump(u) for u in uz}: uz.append(z); uy.append(y)
    if E is not None and dump(uz) == dump(uy): return E, time.perf_counter() - t0  # the encoding alone solves it
    e = Goal({'t': {'train': uz, 'probe': uz}}, [('list', b) for b in macros]); e.aim(uy)
    try:
        e.run(max(0.0, seconds - (time.perf_counter() - t0))); prog = None
    except Found as f:
        g = f.args[0]; prog = g if E is None else _replace(g, IDENT, E)
    return prog, time.perf_counter() - t0


def job(a):
    arm, task, concepts, T = a
    with installed(A3), higher_installed(HIGHER_OPS):
        t0 = time.perf_counter(); oe = oracle_encoding(task['reference']); E = oe[0] if oe else None; prog = None
        if arm == 'plain': prog, _ = attempt(task, None, [], T)
        elif arm == 'plain3x': prog, _ = attempt(task, None, [], 3 * T)
        elif arm == 'macro-task': prog, _ = attempt(task, None, [E] if E else [], T)
        elif arm == 'rep-task': prog, _ = attempt(task, E, [], T) if E else attempt(task, None, [], T)
        elif arm == 'macro-fam': prog, _ = attempt(task, None, concepts, T)
        elif arm == 'rep-fam':
            for c in concepts:
                left = T - (time.perf_counter() - t0)
                if left <= 0: break
                prog, _ = attempt(task, c, [], min(left, T / len(concepts)))
                if prog is not None: break
        ok = prog is not None and ca2_diag.fits(prog, task['hidden'])
    return {'arm': arm, 'task': task['id'], 'solved': prog is not None, 'valid': ok, 'seconds': round(time.perf_counter() - t0, 3),
            'ref_size': size(task['reference']), 'enc_size': size(E) if E else 0, 'g_size': size(oe[1]) if oe else None}


def main(argv):
    out = Path(argv[2]); opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    seeds = [int(s) for s in opt('--seeds', '1,2,3').split(',')]; T = float(opt('--seconds', 10)); W = int(opt('--workers', 18))
    jobs = []; meta = {}
    for sd in seeds:
        concepts, _, related, unrelated = ca2_diag.generate(sd, 8, 40)
        for t in related + unrelated:
            t = dict(t, id=f's{sd}:{t["id"]}'); meta[t['id']] = t['reference']
            jobs += [(a, t, concepts, T) for a in ARMS]
    random.Random(7).shuffle(jobs); t0 = time.perf_counter()
    with Pool(W) as p: rows = p.map(job, jobs, chunksize=1)
    summ = {}
    for fam in ('rel', 'unr'):
        for a in ARMS:
            R = [r for r in rows if r['arm'] == a and f':{fam}' in r['task']]
            summ[f'{fam}:{a}'] = {'valid': sum(r['valid'] for r in R), 'of': len(R), 'mean_seconds': round(sum(r['seconds'] for r in R) / len(R), 2)}
    fails = {r['task'] for r in rows if r['arm'] == 'plain' and not r['valid']}
    rescue = {a: sum(r['valid'] for r in rows if r['arm'] == a and r['task'] in fails) for a in ARMS}
    enc = [r for r in rows if r['arm'] == 'rep-task']
    res = {'status': 'development (EH1-0 oracle diagnostic, CA2 generated families)', 'seeds': seeds, 'seconds': T,
           'wall': round(time.perf_counter() - t0, 1), 'summary': summ, 'plain_failures': len(fails), 'rescued_of_plain_failures': rescue,
           'tasks_with_oracle_encoding': {fam: sum(1 for r in enc if r['enc_size'] and f':{fam}' in r['task']) for fam in ('rel', 'unr')},
           'rows': rows}
    out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    for k, v in summ.items(): print(k, v)
    print('plain failures', len(fails), 'rescued', rescue); print('with oracle encoding', res['tasks_with_oracle_encoding'])


if __name__ == '__main__':
    main(sys.argv)
