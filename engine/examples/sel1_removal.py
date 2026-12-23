"""SEL-1 removal diagnostic (Astra's audit, 2026-12-02; dev): what caused the 10 fixed-time CA2 losses?

Tasks (CA2 dev families 5-6; the fixed-time run results/sel1-fixedtime-2026-12-02): the 10 tasks G-BASE solved and
G-ALL did not (7 backward, 3 resumed-forward), the 1 task G-ALL gained, 10 tasks both solved and 5 tasks neither
solved (controls, chosen with a fixed seed). No sealed data.

Deterministic: forward = core search.Enumerator run to a COMPLETE level 3 (accelerated; identical tables across arms);
backward = core backward.Backward / Selective with operation budgets. Witnesses = the saved fixed-time organisms
(first generation 15 entries; second generation 16 entries in 11 operator groups), loaded through Genesis.
Arms per task:
  BASE, ALL, SEL1G (corrected guard)                       at 200k and 1M operations, and to exhaustion (cap 5M ops / 20 s)
  ALL - group g, BASE + group g   (11 groups)              at 1M operations, loss/gain tasks only
Traces per run: valid, end (returned/budget), operations, goals, pool scans, witness applications, rejection reasons,
witness operators on the solution path, wall time. Exhaustion runs give the cost of a complete backward search,
which is what competes with resumed forward search at fixed time (starvation).

  python examples/sel1_removal.py run OUT [--workers 11]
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
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import ca2_diag  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402

FT = ROOT / 'results/sel1-fixedtime-2026-12-02'


def select_tasks():
    R = [json.loads(l) for l in (FT / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    by = {}
    for r in R:
        if r['set'] == 'CA2': by.setdefault(r['task'], {})[r['arm']] = r
    lost = sorted(t for t, v in by.items() if v['G-BASE']['valid'] and not v['G-ALL']['valid'])
    gained = sorted(t for t, v in by.items() if v['G-ALL']['valid'] and not v['G-BASE']['valid'])
    both = sorted(t for t, v in by.items() if v['G-ALL']['valid'] and v['G-BASE']['valid'])
    neither = sorted(t for t, v in by.items() if not v['G-ALL']['valid'] and not v['G-BASE']['valid'])
    rng = random.Random(42)
    sel = {t: 'lost' for t in lost}; sel.update({t: 'gained' for t in gained})
    sel.update({t: 'control-both' for t in rng.sample(both, 10)}); sel.update({t: 'control-neither' for t in rng.sample(neither, 5)})
    how = {t: by[t]['G-BASE']['how'] for t in sel}
    return sel, how


def witness_sets():
    with installed(B1.NEW_OPS):
        g1 = Genesis.load(str(FT / 'g_first.json')); g2 = Genesis.load(str(FT / 'g_both.json'))
        with W.substrate():
            first = g1._runtime_witnesses(); both = g2._runtime_witnesses()
    ids1 = {w['id'] for w in first}; second = [w for w in both if w['id'] not in ids1]
    groups = {}
    for w in second: groups.setdefault(w['op'], []).append(w)
    return first, second, groups


def run_engine(tab, nums, lists, ys, ws, ops, sel=False, seconds=None):
    t0 = time.perf_counter(); dl = None if seconds is None else t0 + seconds
    E = backward.Selective(tab, nums, lists, ws, ops=ops, deadline=dl, progressive=False) if sel else backward.Backward(tab, nums, lists, ws, ops=ops, deadline=dl)
    (cand, path), how = E.run(ys, 3)
    return cand, path, {'end': how, 'ops': E.ops, 'goals': E.goals, 'scans': E.scans, 'applications': E.applications,
                        'rejected': dict(E.rejected), 'wall': round(time.perf_counter() - t0, 3)}


def job(a):
    tid, cat, task = a; pulsar.profile('accelerated')
    first, second, groups = witness_sets(); ops_of = {w['id']: w['op'] for w in first + second}
    with installed(B1.NEW_OPS), W.substrate():
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); t0 = time.perf_counter(); lv = e.run(60.0, max_level=3)
        fwd = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], task['cases'])), None)
        tab, nums, lists = backward.build_table(e)
        base = {'task': tid, 'category': cat, 'forward_levels': lv, 'forward_wall': round(time.perf_counter() - t0, 2),
                'forward_found_by_level3': fwd is not None, 'table': len(tab)}
        rows = []
        def rec(arm, ws, ops, sel=False, seconds=None):
            cand, path, st = run_engine(tab, nums, lists, ys, ws, ops, sel, seconds)
            vis = cand is not None and ca2_diag.fits(cand, task['cases'])
            rows.append(dict(base, arm=arm, budget=ops if seconds is None else 'exhaust', valid=vis and ca2_diag.fits(cand, task['hidden']),
                             visible=vis, path_ops=[ops_of.get(i, '?') for i in path] if vis else [], **st))
        allw = first + second
        for O in (200_000, 1_000_000):
            rec('BASE', first, O); rec('ALL', allw, O); rec('SEL1G', allw, O, sel=True)
        for arm, ws, sel in (('BASE', first, False), ('ALL', allw, False), ('SEL1G', allw, True)):
            rec(arm, ws, 5_000_000, sel, seconds=20.0)
        if cat in ('lost', 'gained'):
            for g, gws in sorted(groups.items()):
                gid = {w['id'] for w in gws}
                rec(f'ALL-{g}', [w for w in allw if w['id'] not in gid], 1_000_000)
                rec(f'BASE+{g}', first + gws, 1_000_000)
        return rows


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[2]); out.mkdir(parents=True, exist_ok=True); workers = int(opt('--workers', 11))
    sel, how = select_tasks()
    ts = {t['id']: t for t in S0.tasks_ca2((5, 6))}
    jobs = [(tid, cat, ts[tid]) for tid, cat in sorted(sel.items())]
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, jobs, chunksize=1) for r in rr]
    pulsar.profile('accelerated')
    meta = {'tasks': {t: {'category': c, 'fixed_time_G-BASE_how': how[t]} for t, c in sel.items()}, 'workers': workers,
            'cpu_load_percent_start_end': [load0, B1.machine_load()], 'wall': round(time.perf_counter() - t0, 1),
            'stamp': pulsar.stamp(budget={'backward_ops': [200000, 1000000, 'exhaust 5M/20s']})}
    (out / 'rows.json').write_text(json.dumps({'meta': meta, 'rows': rows}, indent=1), encoding='utf-8')
    print('rows', len(rows), 'wall', meta['wall'])


if __name__ == '__main__':
    main(sys.argv)
