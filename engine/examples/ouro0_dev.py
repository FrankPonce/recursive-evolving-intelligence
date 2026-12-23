"""OUROBOROS v0 development pilot and headroom check (2026-12-03; dev; PROP-1B's 11 development operators).

Purpose: before freezing the OUROBOROS v0 protocol, measure on DEVELOPMENT operators and tasks whether the evaluation
distributions have enough headroom (oracle F vs first generation A) and how the acquisition arms compare, with the
candidate frozen deployment (guarded Selective + operator length index; progressive=False).

Second-generation witness sets come from PROP-1B pilot 1 (results/prop1b-pilot1-2026-12-02/discovery.json), one per
acquisition arm, all certified-only (best_new):
  A  first generation only (no second generation)
  B  + witnesses discovered WITH first-generation acquired reasoning (COSMOS-equipped discovery: feedback)
  C  + witnesses discovered WITHOUT it (forward-only discovery, same candidate budget)
  D  + witnesses discovered without it at matched/greater compute (FWD+, 4x candidates)
  E  + witnesses discovered with SHAM first-generation witnesses in the discovery engine (sham feedback)
  F  + hand-written correct witnesses for the new operators (architectural headroom; never visible to discovery)
  G  B's second-generation witnesses WITHOUT first-generation witnesses (mediation diagnostic)
Distributions (development seeds, never used for the confirmation):
  ordinary   CA2 dev family 4 (80 tasks)                                           -> noninferiority
  new-op     PROP-1B generator f(P(x)) / f(P1(x), P2(x)), seed 790, 8 per operator  -> utility (shallow)
  mixed      new operator inside an old context: outer(f(P...)) or g(f(P...), Q), seed 791, 8 per operator
Deterministic proxy of Genesis's deployment: forward core Enumerator to a complete level 3, then backward Selective
(guard + memo + length index, unguarded only on exhaustion) with 200k operations.

  python examples/ouro0_dev.py OUT [--workers 11]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump, infer  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.memory import sham_program  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402

PILOT = ROOT / 'results/prop1b-pilot1-2026-12-02/discovery.json'
OPS = 200_000
LIST_WRAP = ['reverse', 'd_tail', 'd_init', 'sort']
ARMS = ['A', 'B', 'C', 'D', 'E', 'F', 'G']


def gen_mixed(n_per_op, seed=791, sizes=(2, 3, 4)):
    """A new operator inside an old context: list results wrapped by an old unary list operator or consed with an old
    number sub-program; number results combined with an old number sub-program (add/subtract)."""
    rng = random.Random(seed); probe = ca2_diag.inputs(random.Random(seed + 1), 12); out = []
    with installed(A3), higher_installed(HIGHER_OPS):
        def sub(kind):
            for _ in range(500):
                p = sham_program(rng, 'list', rng.choice(list(sizes)))
                try:
                    if p is not None and infer(p, 'list', {}) == kind: return p
                except B1.ERR: pass
            return None
        for op, (ins, o, _) in B1.NEW_OPS.items():
            got = 0; tries = 0
            while got < n_per_op and tries < 3000:
                tries += 1; args = [sub(k) for k in ins]
                if any(a is None for a in args): continue
                core = [op] + args
                if o == 'list':
                    p = [rng.choice(LIST_WRAP), core] if rng.random() < 0.5 else ['d_cons', sub('number'), core]
                else:
                    p = [rng.choice(['add', 'subtract']), core, sub('number')]
                if any(x is None for x in p[1:]): continue
                with installed(B1.NEW_OPS):
                    if not ca2_diag.behaves(p, probe, o): continue
                    m = ca2_diag.make_task(f'{op}:mix{got}', p, rng)
                if m: out.append(dict(m, op=op, family=op)); got += 1
    return out


def witness_sets():
    """Call OUTSIDE installed(NEW_OPS): sel1_removal.witness_sets installs the new operators itself."""
    R = json.loads(PILOT.read_text(encoding='utf-8'))['rows']
    first, _, _ = __import__('sel1_removal').witness_sets()
    new = {}
    ctx = W.substrate(); ctx.__enter__()
    for arm, src in (('B', 'COSMOS'), ('C', 'FWD'), ('D', 'FWD+'), ('E', 'SHAM')):
        ws = [w for w in B1.best_new(R, src) if w['class'] == 'certified']
        new[arm] = [dict(g, id=f'{arm}:{g["op"]}:{g["form"]}:{g["arg"]}', certified=True) for g in B1.as_gen1(ws)]
    new['F'] = [dict(w, id=f'F:{w["op"]}:{w["form"]}:{w["arg"]}', certified=True) for w in B1.oracle_W()]
    ctx.__exit__(None, None, None)
    sets = {'A': first, 'B': first + new['B'], 'C': first + new['C'], 'D': first + new['D'], 'E': first + new['E'],
            'F': first + new['F'], 'G': new['B']}
    return sets, {a: len(v) for a, v in new.items()}


def job(a):
    task, dist = a; pulsar.profile('accelerated')
    sets, _ = witness_sets()
    with installed(B1.NEW_OPS), W.substrate():
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(60.0, max_level=3)
        fwd = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], task['cases'])), None)
        base = {'task': task['id'], 'dist': dist, 'op': task.get('op'), 'forward_valid': fwd is not None and ca2_diag.fits(fwd, task['hidden'])}
        if fwd is not None: return [dict(base, arm=a, valid=base['forward_valid'], how='forward', ops=0) for a in ARMS]
        tab, nums, lists = backward.build_table(e); rows = []
        for arm in ARMS:
            t0 = time.perf_counter()
            E = backward.Selective(tab, nums, lists, sets[arm], ops=OPS, progressive=False, index=True)
            (cand, path), how = E.run(ys, 3)
            vis = cand is not None and ca2_diag.fits(cand, task['cases'])
            rows.append(dict(base, arm=arm, valid=vis and ca2_diag.fits(cand, task['hidden']), visible=vis, how='backward' if vis else how,
                             ops=E.ops, wall=round(time.perf_counter() - t0, 3), path_ops=sorted({p.split(':')[1] if ':' in p else p for p in path}) if vis else []))
        return rows


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
    ts = [(dict(t, id=t['id']), 'ordinary') for t in S0.tasks_ca2((4,))]
    ts += [(dict(t, id=f'790:{t["id"]}'), 'new-op') for t in B1.gen_tasks(8, seed=790)]
    ts += [(dict(t, id=f'791:{t["id"]}'), 'mixed') for t in gen_mixed(8)]
    _, sizes = witness_sets()
    t0 = time.perf_counter(); load0 = B1.machine_load()
    with Pool(int(opt('--workers', 11)), initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, ts, chunksize=1) for r in rr]
    S = {}
    for dist in ('ordinary', 'new-op', 'mixed'):
        R = [r for r in rows if r['dist'] == dist]; tasks = sorted({r['task'] for r in R}); by = {}
        for r in R: by.setdefault(r['task'], {})[r['arm']] = r
        need = [t for t in tasks if not by[t]['A']['forward_valid']]
        S[dist] = {'tasks': len(tasks), 'forward_valid': sum(by[t]['A']['forward_valid'] for t in tasks), 'need_backward': len(need),
                   'valid': {a: sum(by[t][a]['valid'] for t in tasks) for a in ARMS},
                   'vs_A': {a: [sum(by[t][a]['valid'] and not by[t]['A']['valid'] for t in tasks), sum(by[t]['A']['valid'] and not by[t][a]['valid'] for t in tasks)] for a in ARMS},
                   'B_vs_C': [sum(by[t]['B']['valid'] and not by[t]['C']['valid'] for t in tasks), sum(by[t]['C']['valid'] and not by[t]['B']['valid'] for t in tasks)],
                   'B_vs_D': [sum(by[t]['B']['valid'] and not by[t]['D']['valid'] for t in tasks), sum(by[t]['D']['valid'] and not by[t]['B']['valid'] for t in tasks)],
                   'oracle_headroom_F_minus_A_of_need_backward': round((sum(by[t]['F']['valid'] for t in need) - sum(by[t]['A']['valid'] for t in need)) / max(1, len(need)), 3),
                   'per_op_F_minus_A': {op: sum(by[t]['F']['valid'] - by[t]['A']['valid'] for t in tasks if by[t]['A']['op'] == op) for op in B1.NEW_OPS} if dist != 'ordinary' else None}
    pulsar.profile('accelerated')
    res = {'second_generation_sizes': sizes, 'summary': S, 'wall': round(time.perf_counter() - t0, 1), 'cpu_load_percent_start': load0,
           'stamp': pulsar.stamp(budget={'forward': 'complete level 3', 'backward_ops': OPS})}
    (out / 'pilot.json').write_text(json.dumps({'rows': rows, **res}, indent=1), encoding='utf-8')
    print(json.dumps(res['summary'], indent=1)); print('sizes', sizes, 'wall', res['wall'])


if __name__ == '__main__':
    main(sys.argv)
