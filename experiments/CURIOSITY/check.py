"""CURIOSITY first check (PLAN.md section 2, frozen stop rule): over repeated tries of the same practice topics, does the
graded progress signal move at all?

    python -I experiments/CURIOSITY/check.py OUT --dev 'data/dev/S*-io.json' [--shards 2,3] [--per-family 2] [--rounds 4]
                                            [--budget 10] [--backend native3] [--limit-topics N]
One process per shard (TEACH generator seed). In each shard ONE REI's learner (rei/onerei.py, learning on) tries every
task of every topic once per round, in exam mode, work budget per solve; she learns only from tasks of PRACTICED topics
(visible fits) and consolidates after each round; RESTED topics are tried and measured but never learned from (control:
movement there comes from library growth, not from practicing the topic). Topics are REI's own (rei/curiosity.topic:
visible cases only); practiced / rested by a fixed sha256 rule on the topic key. Rows: OUT/rows-s<seed>.jsonl.
Hidden cases are read only to record hidden-valid (descriptive); nothing here selects on them.
"""
import argparse
import hashlib
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3')); sys.path.insert(0, str(ROOT / 'experiments' / 'TEACH'))
MIN_TASKS = 3


def practiced(key):
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % 2 == 0


def material(seed, per_family, dev_paths, limit_topics=None):
    import families as F
    from rei import curiosity as C
    tasks = F.generate(per_family, seed=seed)
    dev = F.load_dev_visible(dev_paths)
    if dev_paths and not dev:
        raise SystemExit('no evaluation visible cases found for the exclusion filter')
    keep, dropped = F.exclude_dev(tasks, dev)
    topics = {}
    for t in keep:
        topics.setdefault(C.topic(t), []).append(t)
    topics = {k: v for k, v in sorted(topics.items()) if len(v) >= MIN_TASKS}
    if limit_topics:
        topics = dict(list(topics.items())[:limit_topics])
    return topics, {'generated': len(tasks), 'kept': len(keep), 'excluded_dev_match': len(dropped),
                    'topics': len(topics), 'tasks in topics': sum(len(v) for v in topics.values())}


def job(args):
    seed, cfg, out = args
    try:
        import bench_mode as BM
        BM.configure(cfg['backend'])
        from rei import solver, onerei, curiosity as C
        from rei.solver import Rei, language
        import rei.work as W
        solver.warm_process(1.0)
        topics, info = material(seed, cfg['per_family'], cfg['dev'], cfg.get('limit_topics'))
        rei = Rei(); rei.mode = 'single-shot'; rei.ss_extras = ()
        L = onerei.Learner(rei, on=True)
        path = Path(out) / f'rows-s{seed}.jsonl'
        with language(), open(path, 'w', encoding='utf-8') as f:
            f.write(json.dumps({'shard': seed, 'material': info, 'topics': {k: {'tasks': len(v), 'practiced': practiced(k)} for k, v in topics.items()}}) + '\n')
            for rnd in range(1, cfg['rounds'] + 1):
                for key, ts in topics.items():
                    pr = practiced(key)
                    for t in ts:
                        task = {'cases': t['cases']}
                        row = {'shard': seed, 'round': rnd, 'topic': key, 'practiced': pr, 'id': t['id']}
                        m = W.Meter()
                        try:
                            with W.work_mode(m), rei.exam():
                                r, rec = L.solve(task, cfg['seconds'])
                            row['units'] = m.units()
                            p = r.get('program')
                            solved = p is not None and bool(r['ok'](t['cases']))
                            row.update(solved=solved, via=r.get('via'), used=rec.get('used'))
                            if p is not None:
                                row['hidden_valid'] = bool(r['ok'](t['hidden']))        # descriptive only
                            if solved:
                                row['partial'] = 1.0
                                if pr:
                                    L.learn(task, p)
                            else:
                                m2 = W.Meter()
                                with W.work_mode(m2):
                                    row['partial'], row['partial_entry'] = C.partial(L, task)
                                row['units_partial'] = m2.units()
                            row['grade'] = C.grade(solved, row['partial'])
                        except Exception as e:  # noqa: BLE001
                            row.update(error=f'{type(e).__name__}: {e}', solved=False, partial=0.0, grade=0.0)
                        f.write(json.dumps(row) + '\n'); f.flush()
                new = L.consolidate(0)
                f.write(json.dumps({'shard': seed, 'after_round': rnd, 'added': len(new), 'entries': len(L.items),
                                    'library': len(rei.library)}) + '\n'); f.flush()
        return {'shard': seed, **info}
    except BaseException:  # noqa: BLE001
        return {'shard': seed, 'error': traceback.format_exc()[-3000:]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--dev', nargs='*', default=[]); ap.add_argument('--shards', default='2,3')
    ap.add_argument('--per-family', type=int, default=2); ap.add_argument('--rounds', type=int, default=4)
    ap.add_argument('--budget', type=float, default=10.0); ap.add_argument('--backend', default='native3')
    ap.add_argument('--limit-topics', type=int)
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    cfg = {'per_family': a.per_family, 'dev': a.dev, 'rounds': a.rounds, 'seconds': a.budget, 'backend': a.backend,
           'limit_topics': a.limit_topics}
    shards = [int(s) for s in a.shards.split(',')]
    (out / 'config.json').write_text(json.dumps({**cfg, 'shards': shards, 'started': time.time()}, indent=1), encoding='utf-8')
    with get_context('spawn').Pool(len(shards)) as pool:
        res = pool.map(job, [(s, cfg, str(out)) for s in shards], chunksize=1)
    for r in res:
        print(json.dumps(r)[:3000])
    if any('error' in r for r in res):
        sys.exit(1)


if __name__ == '__main__':
    main()
