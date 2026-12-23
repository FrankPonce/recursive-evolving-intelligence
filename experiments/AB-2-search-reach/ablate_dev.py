"""AB-2 development ablation: solved (hidden-correct) tasks per arm and level on DEVELOPMENT families, no library.

    python ablate_dev.py IO1.json [IO2.json ...] [--seconds 10] [--workers 18] [--arms ref,pulsar,bidir,deduce,full]
"""
import json, sys, time
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import solvers as S  # noqa: E402
D = S.D
from exnihilo.domains import installed  # noqa: E402
from substrates import HIGHER_OPS, higher_installed  # noqa: E402


def job(a):
    arm, fam, t, s = a
    S.setup(arm)
    with installed(D.A5), higher_installed(HIGHER_OPS):
        t0 = time.perf_counter()
        try:
            p = S.solve(arm, t, [], s)
        except D.ERR:
            p = None
        return arm, fam, t['level'], t['id'], p is not None and D.fits(p, t['hidden']), round(time.perf_counter() - t0, 1)


if __name__ == '__main__':
    argv = sys.argv; flagged = {i + 1 for i, a in enumerate(argv) if a.startswith('--')}
    files = [a for i, a in enumerate(argv) if i >= 1 and i not in flagged and a.endswith('.json')]
    opt = lambda k, v: argv[argv.index(k) + 1] if k in argv else v
    s = float(opt('--seconds', 10)); arms = opt('--arms', ','.join(S.ARMS)).split(',')
    jobs = []
    for f in files:
        d = json.load(open(f))
        jobs += [(a, d['family'], t, s) for t in d['tasks'] for a in arms]
    import random; random.Random(0).shuffle(jobs)
    c = Counter()
    with Pool(int(opt('--workers', 18))) as pool:
        for arm, fam, lvl, tid, ok, sec in pool.imap_unordered(job, jobs):
            c[(arm, str(lvl))] += ok
    for lvl in ('0', '1', '2', '3', 'control'):
        print('level', lvl, {a: c[(a, lvl)] for a in arms}, flush=True)
