"""Instrument-invention pilot (Gen 24/25): adaptive vs random search, consilience sweep.

Usage: python examples/instrument_pilot.py OUT.json [ROUNDS] [SEEDS]
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path
from statistics import mean
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from exnihilo.instruments import search


def job(arg):
    mode, seed, c, rounds = arg
    return mode, c, search(rounds, seed, mode, c)


def main(out, rounds=2000, seeds=20):
    jobs = [(m, s, c, rounds) for m in ('adaptive', 'random') for c in (1, 2, 3) for s in range(seeds)]
    with Pool(18) as pool: res = pool.map(job, jobs)
    summary = {}
    for m in ('adaptive', 'random'):
        for c in (1, 2, 3):
            rs = [r for mm, cc, r in res if mm == m and cc == c]; iso = [r['calibration']['isolated'] for r in rs]
            summary[f'{m}/consilience={c}'] = {'gain': sum('gain' in i for i in iso), 'delay': sum('delay' in i for i in iso),
                                               'memory': sum('memory' in i for i in iso), 'both': sum(len(i) >= 2 for i in iso),
                                               'joint': mean(r['calibration']['joint_separation'] for r in rs),
                                               'consilient': mean(r['consilient_partitions'] for r in rs), 'runs': len(rs)}
            print(m, c, summary[f'{m}/consilience={c}'], flush=True)
    Path(out).write_text(json.dumps({'rounds': rounds, 'seeds': seeds, 'summary': summary,
                                     'runs': [{'mode': m, 'consilience': c, **r} for m, c, r in res]}, indent=1), encoding='utf-8')


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], int(a[1]) if len(a) > 1 else 2000, int(a[2]) if len(a) > 2 else 20)
