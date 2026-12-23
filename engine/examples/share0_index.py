"""SHARE-0 result check: length-indexed list-pool scans (backward.Selective index=True) on the SEL-1 removal tasks
(2026-12-03; dev). The headroom diagnostic (results/share0-headroom-2026-12-03) found 99.9 % of backward operations in
one-sided pool scans, 81 % of scan applications on list pools, and only 2.4 % of list-pool entries length-compatible.
Same tasks and deterministic tables as examples/sel1_removal.py (core Enumerator to a complete level 3).
Arms: BASE (first generation, Backward), ALL (Backward), SEL1G (Selective guard+memo), SEL1GI (+ length index),
BASE-GI (first generation, Selective guard+memo+index), SEL1G-WF (v2: witness-first order without the index).
v2 (2026-12-03, after Astra's audit): only singleton length relations index; relations keyed by implementation. Budgets 200k, 1M operations, and to exhaustion (5M / 20 s).

  python examples/share0_index.py OUT [--workers 11]
"""
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import backward, pulsar, search  # noqa: E402
from exnihilo import witnesses as W  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
import ca2_diag  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402
import sel1_removal as RM  # noqa: E402

ARMS = {'BASE': ('first', None), 'ALL': ('all', None), 'SEL1G': ('all', False), 'SEL1GI': ('all', True), 'BASE-GI': ('first', True),
        'SEL1G-WF': ('all', 'order')}  # v2 (audit): witness-first full-pool scan, separates order from indexing


def job(a):
    tid, cat, task = a; pulsar.profile('accelerated')
    first, second, _ = RM.witness_sets()
    with installed(B1.NEW_OPS), W.substrate():
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.run(60.0, max_level=3)
        tab, nums, lists = backward.build_table(e); rows = []
        for arm, (pool, index) in ARMS.items():
            ws = first if pool == 'first' else first + second
            for budget in (200_000, 1_000_000, 'exhaust'):
                ops = 5_000_000 if budget == 'exhaust' else budget; t0 = time.perf_counter()
                dl = t0 + 20.0 if budget == 'exhaust' else None
                E = (backward.Backward(tab, nums, lists, ws, ops=ops, deadline=dl) if index is None else
                     backward.Selective(tab, nums, lists, ws, ops=ops, deadline=dl, progressive=False, index=index))
                (cand, path), how = E.run(ys, 3)
                vis = cand is not None and ca2_diag.fits(cand, task['cases'])
                rows.append({'task': tid, 'category': cat, 'arm': arm, 'budget': budget, 'valid': vis and ca2_diag.fits(cand, task['hidden']),
                             'visible': vis, 'end': how, 'ops': E.ops, 'wall': round(time.perf_counter() - t0, 3),
                             'index_skipped': getattr(E, 'index_skipped', 0)})
        return rows


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
    sel, how = RM.select_tasks(); ts = {t['id']: t for t in S0.tasks_ca2((5, 6))}
    with Pool(int(opt('--workers', 11)), initializer=B1.warm, initargs=(True,)) as p:
        rows = [r for rr in p.imap_unordered(job, [(t, c, ts[t]) for t, c in sorted(sel.items())], chunksize=1) for r in rr]
    agg = {}
    groups = {'lost-backward': lambda t: sel[t] == 'lost' and how[t] == 'backward', 'lost-forward-resumed': lambda t: sel[t] == 'lost' and how[t] == 'forward-resumed',
              'gained': lambda t: sel[t] == 'gained', 'control-both': lambda t: sel[t] == 'control-both', 'control-neither': lambda t: sel[t] == 'control-neither'}
    for gname, f in groups.items():
        for arm in ARMS:
            for b in (200_000, 1_000_000, 'exhaust'):
                R = [r for r in rows if f(r['task']) and r['arm'] == arm and r['budget'] == b]
                if R: agg[f'{gname}/{arm}/{b}'] = {'n': len(R), 'valid': sum(r['valid'] for r in R), 'mean_ops': round(sum(r['ops'] for r in R) / len(R)),
                                                    'mean_wall': round(sum(r['wall'] for r in R) / len(R), 3)}
    pulsar.profile('accelerated')
    (out / 'index.json').write_text(json.dumps({'rows': rows, 'aggregate': agg, 'stamp': pulsar.stamp(budget={'backward_ops': [200000, 1000000, 'exhaust']})}, indent=1), encoding='utf-8')
    for k, v in agg.items(): print(k, v)


if __name__ == '__main__':
    main(sys.argv)
