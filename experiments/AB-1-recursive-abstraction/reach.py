"""AB-1 development: reachability of a DEVELOPMENT family's level-1 and control tasks by plain enumeration at a budget.

    python reach.py IO.json SECONDS [--levels 1,control] [--workers 18]
"""
import json, sys
from multiprocessing import Pool
from pathlib import Path

ENGINE = Path(__file__).resolve().parents[2] / 'engine'
sys.path.insert(0, str(ENGINE)); sys.path.insert(0, str(ENGINE / 'examples'))
from exnihilo.domains import installed  # noqa: E402
from substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
from ca2_diag import solve, fits  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402


def job(a):
    t, s = a
    with installed(A3), higher_installed(HIGHER_OPS):
        p = solve(t, [], s)
        return t['id'], p is not None and fits(p, t['hidden']), dump(p) if p else None


if __name__ == '__main__':
    d = json.load(open(sys.argv[1])); s = float(sys.argv[2])
    lv = sys.argv[sys.argv.index('--levels') + 1].split(',') if '--levels' in sys.argv else ['1', 'control']
    L = [t for t in d['tasks'] if str(t['level']) in lv]
    with Pool(18) as pool:
        for r in pool.imap_unordered(job, [(t, s) for t in L]):
            print(r, flush=True)
