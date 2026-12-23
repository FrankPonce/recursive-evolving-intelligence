"""ONE REI runner (PLAN.md, frozen rule): each dev592 family solved level by level with today's single-shot solver,
learning OFF vs ON (rei/onerei.py). One process per (family, arm); a fresh Rei per family.

    python -I experiments/ONE-REI/run.py OUT --io-dir data/dev [--arms OFF,ON] [--budget 10] [--backend native3]
                                         [--workers 8] [--limit N]
Order within a family: levels 0, 1, 2, 3, then controls; within a level session A, then B, each in file order.
With learning ON she keeps her visible fits and consolidates after each level. Hidden cases are used only to score a
row, after its solve. Rows: OUT/rows-<family>-<arm>.jsonl; consolidations: OUT/consolidations-<family>-<arm>.jsonl.
"""
import argparse
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
FAMILIES = ('S0', 'S1', 'S2', 'S3')
LEVELS = (0, 1, 2, 3, 'control')


def streams(io_dir, limit=None):
    out = {}
    for fam in FAMILIES:
        per = {}
        for sess in ('A', 'B'):
            f = Path(io_dir) / f'{fam}{sess}-io.json'
            for t in json.loads(f.read_text(encoding='utf-8'))['tasks']:
                per.setdefault((t.get('level'), sess), []).append(
                    {'id': f'{fam}{sess}:{t["id"]}', 'level': t.get('level'), 'cases': t['cases'], 'hidden': t.get('hidden', []),
                     'src': f'{fam}{sess}'})
        seq = [t for lv in LEVELS for sess in ('A', 'B') for t in per.get((lv, sess), [])]
        out[fam] = seq if limit is None else [t for lv in LEVELS for t in [x for x in seq if x['level'] == lv][:limit]]
    return out


def job(args):
    fam, arm, tasks, cfg, out = args
    try:
        import bench_mode as BM
        BM.configure(cfg['backend'])
        from rei import solver, onerei
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        rei = Rei(); rei.mode = 'single-shot'; rei.ss_extras = ()
        L = onerei.Learner(rei, on=(arm == 'ON'))
        rows = Path(out) / f'rows-{fam}-{arm}.jsonl'; cons = Path(out) / f'consolidations-{fam}-{arm}.jsonl'
        prev = None
        with language(), open(rows, 'w', encoding='utf-8') as fr, open(cons, 'w', encoding='utf-8') as fc:
            for t in tasks:
                if prev is not None and t['level'] != prev and L.on:
                    new = L.consolidate(prev)
                    fc.write(json.dumps({'after_level': prev, 'added': new, 'library': len(rei.library), 'stored': L.stored,
                                         'translated': L.translated, 'round': rei.rounds[-1] if rei.rounds else None}) + '\n'); fc.flush()
                task = {'cases': t['cases']}
                row = {'arm': arm, 'family': fam, 'id': t['id'], 'level': t['level'], 'src': t['src']}
                w0 = time.perf_counter()
                meter = W.Meter()
                try:
                    with W.work_mode(meter), rei.exam():
                        r, rec = L.solve(task, cfg['seconds'])
                    row['units'] = sum(s.get('units') or 0 for s in meter.solves)             # as bench_mode counts a solve
                    row['units_outside_solves'] = meter.units() - row['units']                  # ON: the eligibility check, charged
                    row['solves'] = len(meter.solves)
                    row['exhausted'] = any(s.get('exhausted') for s in meter.solves)
                    p = r.get('program')
                    row.update(found=p is not None, via=r.get('via'), onerei=rec)
                    if p is not None:
                        row['fit'] = bool(r['ok'](t['cases']))
                        row['hidden_kernel'] = bool(r['ok'](t['hidden'])) if t['hidden'] else None   # scoring only
                        row['program'] = json.dumps(p)
                        if row['fit']:
                            L.learn(task, p)                       # her own visible fit; never the hidden result
                except Exception as e:  # noqa: BLE001
                    row.update(error=f'{type(e).__name__}: {e}', found=False)
                row['wall_s'] = round(time.perf_counter() - w0, 3)
                fr.write(json.dumps(row) + '\n'); fr.flush()
                prev = t['level']
            fc.write(json.dumps({'final': True, 'items': L.items, 'stored': L.stored, 'translated': L.translated}) + '\n')
        return {'family': fam, 'arm': arm, 'tasks': len(tasks)}
    except BaseException:  # noqa: BLE001
        return {'family': fam, 'arm': arm, 'error': traceback.format_exc()[-3000:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io-dir', required=True); ap.add_argument('--arms', default='OFF,ON')
    ap.add_argument('--budget', type=float, default=10.0); ap.add_argument('--backend', default='native3')
    ap.add_argument('--workers', type=int, default=8); ap.add_argument('--limit', type=int)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    S = streams(a.io_dir, a.limit)
    cfg = {'seconds': a.budget, 'backend': a.backend}
    from rei import work
    (out / 'config.json').write_text(json.dumps({'arms': a.arms.split(','), 'budget': ['work', a.budget], 'backend': a.backend,
                                                 'families': {f: len(v) for f, v in S.items()}, 'limit': a.limit,
                                                 'accounting': work.ACCOUNTING_VERSION, 'started': time.time()}, indent=1),
                                     encoding='utf-8')
    with open(out / 'tasks.jsonl', 'w', encoding='utf-8') as f:     # the exact task set, for bench_mode's identity reference
        for fam in FAMILIES:                                       # (contains task inputs: never committed)
            for t in S[fam]:
                f.write(json.dumps({'id': t['id'], 'cases': t['cases'], 'hidden': t['hidden']}) + '\n')
    jobs = [(fam, arm, S[fam], cfg, str(out)) for fam in FAMILIES for arm in a.arms.split(',')]
    with get_context('spawn').Pool(min(a.workers, len(jobs))) as pool:
        res = pool.map(job, jobs, chunksize=1)
    for r in res:
        print(json.dumps(r)[:3000])
    if any('error' in r for r in res):
        sys.exit(1)


if __name__ == '__main__':
    main()
