"""Loaded versus unloaded CPU (docs/INVENTION_ENGINE.md section 53): the same search (`search 16 20` at seed 0 on LIST2's
acquisition split, deterministic candidate count) run as 1, 5, 10 and 20 concurrent copies. Reports CPU, wall time and
candidates per run.   python examples/cpu_load53.py OUT_DIR
"""
import json
import statistics
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import folds, procedures, pulsar  # noqa: E402
import headroom51 as H  # noqa: E402
import procedure_search as PS  # noqa: E402


def job(_):
    acq, _val = H.material(str(ROOT / 'results' / 'law-mine2-2026-12-06'))['LIST2']
    g = PS.genesis()
    with folds.installed(): r = procedures.run([['search', 16, 20]], g, acq, 150.0, 0, cand_rate=PS.RATE)
    return {'cpu': r['cpu'], 'wall': r['wall'], 'searched': r['searched'], 'candidates': len(r['candidates'])}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); res = {}
    for n in (1, 5, 10, 20):
        with Pool(n) as p: rs = p.map(job, range(n))
        res[n] = {'runs': rs, 'median_cpu': statistics.median(r['cpu'] for r in rs), 'median_wall': statistics.median(r['wall'] for r in rs),
                  'cpu_per_million': round(statistics.median(r['cpu'] for r in rs) / (rs[0]['searched'] / 1e6), 2)}
        print(n, res[n]['median_cpu'], res[n]['median_wall'], rs[0]['searched'], res[n]['cpu_per_million'], flush=True)
    (out / 'summary.json').write_text(json.dumps({'design': 'docs/INVENTION_ENGINE.md section 53', 'levels': res,
                                                  'stamp': pulsar.stamp(0, {'procedure': 'search 16 20', 'cand_rate': PS.RATE})}, indent=1))


if __name__ == '__main__':
    main()
