"""Pruning audit pilot: novelty pruning (cosmos.redundant) vs semantic pruning (OE only) for plain enumeration on the
held-out list_functions split (spent data; dev). One shuffled pool, paired per task.
  python examples/prune_pilot.py OUT.json [--seconds 10] [--workers 12]"""
import json, random, sys
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import libenum  # noqa: E402
from seed_eval import load_family  # noqa: E402
from ca1 import split, _fits  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402


def job(a):
    prune, task, seconds = a
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, seen = [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
        e = libenum.Enumerator({'t': {'train': xs, 'probe': xs}}, [], prune=prune); e.run(0.0); lv = e.run(seconds)
        p = next((t['program'] for t in e.trials if _fits(t['program'], task['cases'])), None)
        return {'prune': prune, 'task': task['id'], 'ok': bool(p) and _fits(p, task['hidden']), 'levels': lv}


if __name__ == '__main__':
    out = Path(sys.argv[1]); opt = lambda k, d: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    tasks, _ = load_family('lf:' + str(ROOT / 'data' / 'external' / 'list_functions')); _, ev = split(tasks)
    jobs = [(pr, t, float(opt('--seconds', 10))) for pr in ('novelty', 'semantic') for t in ev]; random.Random(4).shuffle(jobs)
    with Pool(int(opt('--workers', 12))) as p: rows = p.map(job, jobs, chunksize=1)
    M = {pr: {r['task']: int(r['ok']) for r in rows if r['prune'] == pr} for pr in ('novelty', 'semantic')}
    d = [M['semantic'][t] - M['novelty'][t] for t in M['novelty']]; rng = random.Random(0); n = len(d)
    bs = sorted(sum(d[rng.randrange(n)] for _ in range(n)) for _ in range(4000))
    res = {'n': n, 'novelty': sum(M['novelty'].values()), 'semantic': sum(M['semantic'].values()), 'diff': sum(d), 'ci95': [bs[100], bs[3899]],
           'wins': sum(x > 0 for x in d), 'losses': sum(x < 0 for x in d),
           'mean_levels': {pr: sum(r['levels'] for r in rows if r['prune'] == pr) / n for pr in M}, 'rows': rows}
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(json.dumps(res, indent=1), encoding='utf-8')
    print({k: v for k, v in res.items() if k != 'rows'})
