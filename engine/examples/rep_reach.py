"""Expressiveness or accessibility on rep2 (design: docs/INVENTION_ENGINE.md 33.4, fixed first). Evaluator process only,
development partition only, aggregates by opaque family index; reuses rep_eval's hash-checked loading.

Usage: python examples/rep_reach.py OUT [--tasks 10] [--workers 12]
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import rep_eval as RE  # noqa: E402


def job(a):
    fi, fam, task, org, T = a
    try:
        from exnihilo.genesis import Genesis
        ref = RE._ref_rep(fam); cases = [{'input': ref.E(c['input']), 'output': ref.E(c['output'])} for c in task['cases']]
        g = Genesis.load(org); t0 = time.perf_counter()
        p = g.reason({'cases': cases}, seconds=T, policy='scheduled', plan='P20-50-30', selector='sel1gi')
        lr = getattr(g, 'last_reasoning', {}) or {}
        return {'f': fi, 'task': task['id'], 'T': T, 'solved_visible': p is not None, 'generated': lr.get('generated'), 'levels': lr.get('levels_done'),
                'wall': round(time.perf_counter() - t0, 1), 'error': False}
    except Exception:
        return {'f': fi, 'task': task['id'], 'T': T, 'error': True}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--tasks', type=int, default=10); ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    RE._quiet(); mod = RE._load(); fams = list(mod.FAMILIES)
    from exnihilo import pulsar
    import eh2a_lib as L
    from eh2_oracle import organism
    pulsar.profile('accelerated'); org = organism(out); L.install_null()
    rng = random.Random(36); jobs = []                                    # the same draw as 33.3
    for fi, f in enumerate(fams):
        enc, _ = mod.reference(f)
        for s in rng.sample(RE.DEV, a.tasks):
            try:
                t = mod.task(f, s)
                if not all(isinstance(enc(v), list) and all(type(x) is int for x in enc(v)) for c in t['cases'] for v in (c['input'], c['output'])): continue
                task = {'id': f'f{fi}:{s}', 'cases': t['cases'], 'hidden': t['hidden']}
            except Exception: continue
            for T in (10.0, 60.0): jobs.append((fi, f, task, org, T))
    random.Random(38).shuffle(jobs)
    with Pool(a.workers, initializer=RE._init) as p: rows = p.map(job, jobs, chunksize=1)
    per = {}
    for fi in range(len(fams)):
        rs = [r for r in rows if r['f'] == fi and not r['error'] and r.get('generated') is not None]
        by = {}
        for r in rs: by.setdefault(r['task'], {})[r['T']] = r
        pairs = [v for v in by.values() if 10.0 in v and 60.0 in v]
        if not pairs: per[fi] = {'tasks_measured': 0, 'errors': sum(r['f'] == fi and r['error'] for r in rows)}; continue
        m = lambda T, k: round(sum(v[T][k] for v in pairs) / len(pairs), 1)
        unsolved = [v for v in pairs if not v[10.0]['solved_visible'] and not v[60.0]['solved_visible']]   # amendment: a visible fit stops search early
        flat = sum(v[60.0]['generated'] <= v[10.0]['generated'] for v in unsolved)
        r = {'tasks_measured': len(pairs), 'generated_10s': m(10.0, 'generated'), 'generated_60s': m(60.0, 'generated'),
             'levels_10s': m(10.0, 'levels'), 'levels_60s': m(60.0, 'levels'), 'unsolved_tasks': len(unsolved), 'no_growth_10_to_60_among_unsolved': flat,
             'visible_fits_10s': sum(v[10.0]['solved_visible'] for v in pairs), 'visible_fits_60s': sum(v[60.0]['solved_visible'] for v in pairs),
             'errors': sum(r_['f'] == fi and r_['error'] for r_ in rows)}
        r['label'] = ('bounded space exhausted' if unsolved and flat >= len(unsolved) / 2 else
                      'deeper than reached' if r['levels_60s'] - r['levels_10s'] >= 1 and r['visible_fits_60s'] <= r['visible_fits_10s'] else 'neither')
        per[fi] = r
    summ = {'status': 'rep2 expressiveness vs accessibility, development partition only (33.4)', 'module_sha256': RE.EXPECTED,
            'per_family_by_index': per, 'stamp': pulsar.stamp(36, {'budgets_s': [10, 60]})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}))


if __name__ == '__main__':
    main()
