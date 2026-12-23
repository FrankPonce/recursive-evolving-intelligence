"""First measurement with attempt traces (design: docs/INVENTION_ENGINE.md 35.2, fixed first). DEV material only.

1. Census: EH2's DEV tasks (20 per environment, draw seed 19 as in 28) and public toy grid tasks (33.6), plain forward
   search at 10 s, traced: solved / partial fits only / nothing fitted; among unsolved tasks, how many have two kept
   programs whose masks together cover every visible case (coverage, not proof that a separating predicate exists).
2. Overhead: matched candidates (identical sequence, 20,000 candidates, traced vs plain: wall time) and matched time
   (10 s each: candidates reached), on 5 tasks per environment.

Usage: python examples/trace_census.py OUT [--secs 10] [--workers 12]
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, traces  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a_run as R  # noqa: E402

ORG = ROOT / 'lineage' / 'rei' / 'checkpoints' / '0000-e2a835446dc5fecb.json'   # the experiments' starting Genesis (read only)


def toy_tasks():
    rng = random.Random(7); xs = [[[rng.randint(0, 9) for _ in range(3)] for _ in range(4)] for _ in range(8)]
    fs = {'reverse outer': lambda x: x[::-1], 'flatten': lambda x: [b for a in x for b in a], 'reverse each row': lambda x: [r[::-1] for r in x],
          'row sums': lambda x: [sum(r) for r in x], 'sort rows': lambda x: [sorted(r) for r in x], 'first of each row': lambda x: [r[0] for r in x]}
    return [{'id': f'toy:{n}', 'env': 'toy-grid', 'cases': [{'input': x, 'output': f(x)} for x in xs], 'hidden': []} for n, f in fs.items()]


def _init(): pulsar.profile('accelerated'); L.install_null(); L.warm()


def job(a):
    kind, task, secs, cands = a
    try:
        g = Genesis.load(str(ORG))
        if kind == 'census':
            p, e = traces.search(g, task, seconds=secs); at = traces.attempt(p, e)
            at = {k: v for k, v in at.items() if k not in ('pair', 'best_partial')}; at['hidden_valid'] = p is not None and bool(task['hidden']) and L.fits(L.raw_fn(p), task['hidden'])
            return {'kind': kind, 'env': task['env'], 'task': task['id'], **at}
        traced = kind.endswith('traced'); t0 = time.perf_counter()
        p, e = traces.search(g, task, seconds=None if cands else secs, cands=cands, traced=traced)
        return {'kind': kind, 'env': task['env'], 'task': task['id'], 'generated': e.generated, 'wall': round(time.perf_counter() - t0, 3), 'found': p is not None}
    except Exception as ex:
        return {'kind': kind, 'env': task.get('env'), 'task': task.get('id'), 'error': type(ex).__name__}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--secs', type=float, default=10.0); ap.add_argument('--workers', type=int, default=12)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    _init()
    with Pool(len(R.ENVS)) as p: pools = dict(zip(R.ENVS, p.map(R.pool_job, R.ENVS)))
    tasks = []
    for e in R.ENVS:
        ts, _ = P.draw(e, [o for o in pools[e][0] if o['part'] == 'dev'], 20, 19, 'L')
        tasks += [{'id': t['id'], 'env': e, 'cases': t['cases'], 'hidden': t['hidden']} for t in ts]
    tasks += toy_tasks(); jobs = [('census', t, a.secs, None) for t in tasks]
    over = [t for e in R.ENVS for t in [x for x in tasks if x['env'] == e][:5]]
    jobs += [(k, t, a.secs, c) for t in over for k, c in (('cands-traced', 20000), ('cands-plain', 20000), ('time-traced', None), ('time-plain', None))]
    random.Random(9).shuffle(jobs)
    with Pool(a.workers, initializer=_init) as p: rows = p.map(job, jobs, chunksize=1)
    cen = [r for r in rows if r['kind'] == 'census' and 'error' not in r]; envs = sorted({r['env'] for r in cen})
    per = {}
    for e in envs:
        rs = [r for r in cen if r['env'] == e]; uns = [r for r in rs if r['outcome'] != 'solved']
        per[e] = {'tasks': len(rs), 'solved_visible': sum(r['outcome'] == 'solved' for r in rs), 'hidden_valid': sum(r['hidden_valid'] for r in rs),
                  'partial_fits_only': sum(r['outcome'] == 'partial fits only' for r in rs), 'nothing_fitted': sum(r['outcome'] == 'nothing fitted any case' for r in rs),
                  'unsolved_with_complementary_pair': sum(r['complementary_pair'] for r in uns), 'unsolved': len(uns),
                  'mean_best_cases_fitted_unsolved': round(sum(r['best_cases_fitted'] / r['n_cases'] for r in uns) / len(uns), 3) if uns else None,
                  'mask_cap_reached': sum(r['cap_reached_at'] is not None for r in rs), 'mean_masks_discarded': round(sum(r['masks_discarded'] for r in rs) / len(rs), 1),
                  'mean_new_behaviours': round(sum(r['new_behaviours'] for r in rs) / len(rs), 1)}
    ov = {}
    for t in over:
        g = {k: next((r for r in rows if r['kind'] == k and r['task'] == t['id'] and 'error' not in r), None) for k in ('cands-traced', 'cands-plain', 'time-traced', 'time-plain')}
        if all(g.values()): ov[t['id']] = {'same_sequence': g['cands-traced']['generated'] == g['cands-plain']['generated'] and g['cands-traced']['found'] == g['cands-plain']['found'],
                                           'wall_ratio_matched_candidates': round(g['cands-traced']['wall'] / max(g['cands-plain']['wall'], 1e-9), 3),
                                           'candidate_ratio_matched_time': round(g['time-traced']['generated'] / max(g['time-plain']['generated'], 1), 3)}
    vals = list(ov.values())
    summ = {'status': 'attempt-trace census and overhead, DEV and public toy tasks (35.2)', 'census': per,
            'overhead': {'tasks': len(vals), 'same_sequence_all': all(v['same_sequence'] for v in vals),
                         'median_wall_ratio_matched_candidates': sorted(v['wall_ratio_matched_candidates'] for v in vals)[len(vals) // 2] if vals else None,
                         'median_candidate_ratio_matched_time': sorted(v['candidate_ratio_matched_time'] for v in vals)[len(vals) // 2] if vals else None},
            'errors': sum('error' in r for r in rows), 'stamp': pulsar.stamp(19, {'wall_seconds': a.secs, 'mask_cap': traces.CAP})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
    print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
