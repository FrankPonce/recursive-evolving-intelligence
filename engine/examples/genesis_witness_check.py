"""Development check: does the INTEGRATED path (Genesis with admitted witness capabilities, policy 'bidirectional',
core search.Enumerator + exnihilo/backward.py) deliver PROP-1A's benefit? Not a confirmation: dev family 1.

  python examples/genesis_witness_check.py OUT_DIR [--family 1] [--seconds 10] [--workers 8]
Arms (same organism file, one shuffled pool): plain (forward only, policy 'plain'), bidirectional with no witnesses
(forward 20 % + resumed forward), bidirectional with the confirmed acquired witnesses.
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
from exnihilo.genesis import Genesis  # noqa: E402
import ca2_diag  # noqa: E402

ARMS = ('plain', 'bidir-none', 'bidir-acquired')


def fits(p, cases):
    with W.substrate():
        try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
        except Exception: return False


def job(a):
    arm, task, seconds, organism = a; pulsar.profile('accelerated')
    g = Genesis.load(organism)
    if arm == 'bidir-none':
        for c in g.witness_ids(): g.set_witness_status(c, 'inactive', 'arm without witnesses')
    t0 = time.perf_counter()
    p = g.reason({'id': task['id'], 'cases': task['cases']}, seconds=seconds, policy='plain' if arm == 'plain' else 'bidirectional')
    return {'arm': arm, 'task': task['id'], 'solved': p is not None, 'valid': p is not None and fits(p, task['hidden']),
            'how': getattr(g, 'last_reasoning', {}).get('how') if arm != 'plain' else ('forward' if p is not None else None),
            'wall': round(time.perf_counter() - t0, 3), 'program': p}


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True)
    fam, seconds, workers = int(opt('--family', 1)), float(opt('--seconds', 10)), int(opt('--workers', 8))
    g = Genesis()
    for c in W.load_archive(): g.admit_witness(c)
    org = str(out / 'organism.json'); h = g.save(org)
    _, _, rel, unr = ca2_diag.generate(fam, 8, 40); ts = [dict(t, id=f's{fam}:{t["id"]}') for t in rel + unr]
    jobs = [(a, t, seconds, org) for a in ARMS for t in ts]; random.Random(fam).shuffle(jobs)
    with Pool(workers) as p: rows = p.map(job, jobs, chunksize=1)
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    S = {a: {'valid': sum(r['valid'] for r in rows if r['arm'] == a), 'solved': sum(r['solved'] for r in rows if r['arm'] == a),
             'by_how': {k: sum(r['how'] == k and r['valid'] for r in rows if r['arm'] == a) for k in ('forward', 'backward', 'forward-resumed')}} for a in ARMS}
    res = {'family': fam, 'tasks': len(ts), 'seconds': seconds, 'workers': workers, 'organism_state': h, 'witnesses': len(g.witness_ids()),
           'stamp': pulsar.stamp(budget={'wall_seconds': seconds}), 'arms': S}
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8'); print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main(sys.argv)
