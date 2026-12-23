"""AB-2 development: reach of plain enumeration vs deduction+enumeration on a DEVELOPMENT family (prints solved ids and
programs; never use on a sealed family).

    python reach_dev.py IO.json [--seconds 10] [--levels 0,1,control] [--workers 18] [--show]
"""
import json, sys, time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import deduce as D  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from substrates import HIGHER_OPS, higher_installed  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402


def job(a):
    arm, t, s = a; t0 = time.perf_counter()
    with installed(D.A5), higher_installed(HIGHER_OPS):
        p = D.enum_solve(t, [], s) if arm == 'enum' else D.solve2(t, [], s)
        ok = p is not None and D.fits(p, t['hidden'])
    return arm, t['id'], ok, dump(p) if p else None, round(time.perf_counter() - t0, 1)


if __name__ == '__main__':
    d = json.load(open(sys.argv[1]))
    opt = lambda k, v: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else v
    s = float(opt('--seconds', 10)); lv = opt('--levels', '0,1,control').split(',')
    L = [t for t in d['tasks'] if str(t['level']) in lv]
    res = {}
    with Pool(int(opt('--workers', 18))) as pool:
        for arm, tid, ok, p, sec in pool.imap_unordered(job, [(a, t, s) for t in L for a in ('enum', 'deduce')]):
            res[(arm, tid)] = ok
            if '--show' in sys.argv and arm == 'deduce':
                print(tid, ok, sec, p, flush=True)
    for lvl in lv:
        ids = [t['id'] for t in L if str(t['level']) == lvl]
        print('level', lvl, {a: sum(res[(a, i)] for i in ids) for a in ('enum', 'deduce')}, 'of', len(ids))
