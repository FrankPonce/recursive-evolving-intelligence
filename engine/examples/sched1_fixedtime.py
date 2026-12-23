"""SCHED-1: protected, exactly resumable reasoning schedules at fixed time (2026-12-02; dev, the SEL-1 loss tasks).

DEVELOPMENT data: the same tasks and saved organisms as the SEL-1 fixed-time run (CA2 dev families 5-6, NEWOP seed 779;
results/sel1-fixedtime-2026-12-02/g_first.json, g_both.json), where the 10 losses were found. Not an evaluation:
after this, the chosen schedule is frozen and evaluated on fresh families.
Arms (Genesis, 10 s, one shuffled pool, 12 workers):
  OLD-BASE / OLD-ALL        policy 'bidirectional' (W20R, non-exact resume: Enumerator.run re-creates generators)
  W20R-BASE / W20R-ALL      policy 'scheduled', plan W20R (same allocation, exact continuation)
  P235-BASE / P235-ALL      plan P20-50-30 (backward capped at 50 %, forward continuation protected)
  P235-ALL-SEL1G            plan P20-50-30 with selector 'sel1g' (corrected guard)
  P253-ALL                  plan P20-30-50
Every row records the phase log (caps and used seconds per mode), candidates generated, levels completed.

  python examples/sched1_fixedtime.py OUT [--seconds 10] [--workers 12]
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
from exnihilo.cosmos import dump, execute  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.genesis import Genesis  # noqa: E402
import prop1b_discover as B1  # noqa: E402
import sel0_selection as S0  # noqa: E402

ORG = ROOT / 'results/sel1-fixedtime-2026-12-02'
ARMS_SHARE0 = {  # SHARE-0 follow-up (--share0): the same deployment policy for both organisms
    'P235-BASE': ('g_first', 'scheduled', 'P20-50-30', 'all'), 'P235-BASE-GI': ('g_first', 'scheduled', 'P20-50-30', 'sel1gi'),
    'P235-ALL-SEL1G': ('g_both', 'scheduled', 'P20-50-30', 'sel1g'), 'P235-ALL-GI': ('g_both', 'scheduled', 'P20-50-30', 'sel1gi')}
ARMS = {  # arm: (organism, policy, plan, selector)
    'OLD-BASE': ('g_first', 'bidirectional', None, 'all'), 'OLD-ALL': ('g_both', 'bidirectional', None, 'all'),
    'W20R-BASE': ('g_first', 'scheduled', 'W20R', 'all'), 'W20R-ALL': ('g_both', 'scheduled', 'W20R', 'all'),
    'P235-BASE': ('g_first', 'scheduled', 'P20-50-30', 'all'), 'P235-ALL': ('g_both', 'scheduled', 'P20-50-30', 'all'),
    'P235-ALL-SEL1G': ('g_both', 'scheduled', 'P20-50-30', 'sel1g'), 'P253-ALL': ('g_both', 'scheduled', 'P20-30-50', 'all')}
if '--share0' in sys.argv: ARMS = ARMS_SHARE0
REF = 'P235-BASE-GI' if '--share0' in sys.argv else 'OLD-BASE'


def fits(p, cases):
    with installed(B1.NEW_OPS), W.substrate():
        try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
        except Exception: return False


def job(a):
    arm, task, seconds = a; pulsar.profile('accelerated'); org, pol, plan, sel = ARMS[arm]
    with installed(B1.NEW_OPS):
        g = Genesis.load(str(ORG / f'{org}.json')); tk = {'id': task['id'], 'cases': task['cases']}; t0 = time.perf_counter()
        kw = {'plan': plan} if plan else {}
        p = g.reason(tk, seconds=seconds, policy=pol, selector=sel, **kw); wall = time.perf_counter() - t0
        lr = getattr(g, 'last_reasoning', {})
    return {'arm': arm, 'task': task['id'], 'set': task['set'], 'solved': p is not None, 'valid': p is not None and fits(p, task['hidden']),
            'how': lr.get('how'), 'phases': lr.get('phases'), 'generated': lr.get('generated'), 'levels_done': lr.get('levels_done'),
            'backward_end': lr.get('end'), 'backward_ops': lr.get('ops'), 'wall': round(wall, 3), 'worker_profile': pulsar.profile()}


def summary(out):
    rows = [json.loads(l) for l in (Path(out) / 'rows.jsonl').read_text(encoding='utf-8').splitlines()]
    res = {}
    for st in ('NEWOP', 'CA2', 'ALLSETS'):
        R = rows if st == 'ALLSETS' else [r for r in rows if r['set'] == st]; by = {}
        for r in R: by.setdefault(r['task'], {})[r['arm']] = r
        T = {}
        for a in ARMS:
            A = [r for r in R if r['arm'] == a]
            hw = {}
            for r in A: hw[str(r['how'])] = hw.get(str(r['how']), 0) + 1
            T[a] = {'valid': sum(r['valid'] for r in A), 'visible_only': sum(r['solved'] and not r['valid'] for r in A), 'how': hw,
                    **({f'lost_vs_{REF}': sum(v[REF]['valid'] and not v[a]['valid'] for v in by.values() if a in v),
                        f'gained_vs_{REF}': sum(v[a]['valid'] and not v[REF]['valid'] for v in by.values() if a in v)}),
                    'mean_wall': round(sum(r['wall'] for r in A) / max(1, len(A)), 3)}
        T['tasks'] = len(by); res[st] = T
    (Path(out) / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); seconds = float(opt('--seconds', 10)); workers = int(opt('--workers', 12))
    ts = S0.tasks_newop(779, 8) + S0.tasks_ca2((5, 6))
    jobs = [(a, t, seconds) for a in ARMS for t in ts]; random.Random(2026).shuffle(jobs)
    load0 = B1.machine_load(); t0 = time.perf_counter()
    with Pool(workers, initializer=B1.warm, initargs=(True,)) as p: rows = p.map(job, jobs, chunksize=1)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    pulsar.profile('accelerated')
    meta = {'seconds': seconds, 'workers': workers, 'tasks': len(ts), 'cpu_load_percent_start_end': [load0, B1.machine_load()],
            'wall': round(time.perf_counter() - t0, 1), 'worker_profiles': sorted({r['worker_profile'] for r in rows}),
            'stamp': pulsar.stamp(budget={'wall_seconds': seconds})}
    (out / 'meta.json').write_text(json.dumps(meta, indent=1), encoding='utf-8')
    res = summary(out)
    print(json.dumps({st: {a: (v['valid'], v[f'lost_vs_{REF}'], v[f'gained_vs_{REF}']) for a, v in res[st].items() if a != 'tasks'} for st in res}, indent=1))
    print(meta['cpu_load_percent_start_end'], meta['wall'])


if __name__ == '__main__':
    main(sys.argv)
