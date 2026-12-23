"""M1: memory along a task stream (docs/INVENTION_ENGINE.md section 61).

  python examples/memory_m1.py OUT_DIR --part calibration|development [--cands 200000] [--workers 6]

Arms (same fork, same order, strict-v1, folds): A forward base; A+ corrected enumerator; B remembers, never activates;
C remembers, activates 8 random memories; D remembers, activates behaviourally; D+ D on the corrected enumerator.
Memory at the start (B, C, D, D+): the G3 experience corpus as transferred executables. Hidden cases only score.
"""
import argparse
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import construction as C, folds, pulsar, semantic_memory as SM, strict  # noqa: E402
from exnihilo.genesis import _ctx, _inputs  # noqa: E402
from exnihilo.lineage import Lineage  # noqa: E402
import ca2_diag  # noqa: E402
import factorial_f1 as F  # noqa: E402

ARMS = ('A', 'A+', 'B', 'C', 'D', 'D+')


def plain(task, cands, complete):
    xs = _inputs(task); e = (C.CompleteEnumerator if complete else C.FactorialEnumerator)({'t': {'train': xs, 'probe': xs}})
    e.run(0.0); e.arm(task)
    try: return e.slice(cands=cands), {'via': 'search', 'generated': e.generated}
    except MemoryError: return None, {'via': None, 'generated': e.generated}


def corpus_cases():
    """The G3 experience corpus programs with the visible cases of the tasks they solved."""
    import guidance_g3 as G3
    rows = [json.loads(x) for x in F.KNOW.read_text().splitlines()]
    exp, _ = G3.build(5300); by_id = {t['id']: t for t in exp}
    return [(r['found'], by_id[r['task']]['cases']) for r in rows if r['phase'] == 'experience' and r['found'] is not None and r['task'] in by_id]


def arm(job):
    name, ids, cands, cc = job
    pulsar.profile('accelerated'); g = Lineage(str(ROOT / 'lineage' / 'rei')).fork(); rows = []; rng = random.Random(6101)
    mem = name in ('B', 'C', 'D', 'D+')
    with folds.installed(), _ctx(g.state['substrate']), strict.installed('strict-v1'):
        if mem:
            for prog, cases in cc: SM.remember(g, prog, cases, 'transferred', 'G3 experience corpus')
        for tid in ids:
            t = json.loads((F.DEV / f'{tid}.json').read_text()); task = {'cases': t['visible']}; c0 = time.process_time()
            if name in ('A', 'A+', 'B'): p, info = plain(task, cands, name == 'A+'); act = []
            else:
                act = SM.activate(g, task, rng=rng if name == 'C' else None)
                p, info = SM.search(g, task, cands, act, complete=name == 'D+')
            rem = SM.remember(g, p, task['cases'], 'acquired', f'M1 stream {tid}') if (mem and p is not None) else None
            rows.append({'arm': name, 'task': tid, 'found': p, 'hidden_valid': p is not None and ca2_diag.fits(p, t['hidden']),
                         'via': info.get('via'), 'generated': info.get('generated'), 'cpu': round(time.process_time() - c0, 2),
                         'remembered': rem, 'memory_size': len(SM.memories(g)), 'top': [(d['id'], d['score'], d['how']) for d in act[:3]]})
    return rows


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--part', required=True, choices=('calibration', 'development'))
    ap.add_argument('--cands', type=int, default=200000); ap.add_argument('--workers', type=int, default=6); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite')
    ids = F.split()[a.part]; cc = corpus_cases()
    with Pool(min(a.workers, len(ARMS))) as pool: res = pool.map(arm, [(n, ids, a.cands, cc) for n in ARMS], chunksize=1)
    rows = [r for rs in res for r in rs]
    with (out / 'rows.jsonl').open('w') as f:
        for r in rows: f.write(json.dumps(r) + '\n')
    tab = {n: {'hidden_valid': sum(r['hidden_valid'] for r in rows if r['arm'] == n), 'visible_only': sum(r['found'] is not None and not r['hidden_valid'] for r in rows if r['arm'] == n),
               'by_recall': sum(r['via'] == 'recall' and r['hidden_valid'] for r in rows if r['arm'] == n),
               'cpu': round(sum(r['cpu'] for r in rows if r['arm'] == n), 1), 'memory_end': max((r['memory_size'] for r in rows if r['arm'] == n), default=0),
               'solved': sorted(r['task'] for r in rows if r['arm'] == n and r['hidden_valid'])} for n in ARMS}
    hv = {n: tab[n]['hidden_valid'] for n in ARMS}
    reading = {'memory_helps': hv['D'] >= max(hv['A'], hv['C']) + 3, 'defect_fix_helps': hv['A+'] >= hv['A'] + 2, 'negative_transfer': hv['D'] < hv['A'] - 2}
    summ = {'design': 'docs/INVENTION_ENGINE.md 61', 'part': a.part, 'tasks': len(ids), 'corpus_memories': len(cc), 'arms': tab,
            'distinct_solved_sets': len({tuple(tab[n]['solved']) for n in ARMS}), 'reading': reading, 'stamp': pulsar.stamp(6101, {'cands': a.cands})}
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps({k: v for k, v in summ.items() if k != 'stamp'}, indent=1))


if __name__ == '__main__':
    main()
