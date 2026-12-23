"""AB-2 secondary runner: search reach on natural (ungraded) sealed families, no library. AGGREGATES ONLY.

    python run_natural.py IO1.json [...] --out OUT.json [--seconds 10] [--workers 18] [--arms ref,full]
"""
import json, random, sys, time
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
        try:
            p = S.solve(arm, t, [], s)
        except D.ERR:
            p = None
        return arm, fam, str(t['level']), t['id'], p is not None and D.fits(p, t['hidden'])


if __name__ == '__main__':
    argv = sys.argv; flagged = {i + 1 for i, a in enumerate(argv) if a.startswith('--')}
    files = [a for i, a in enumerate(argv) if i >= 1 and i not in flagged and a.endswith('.json')]
    opt = lambda k, v: argv[argv.index(k) + 1] if k in argv else v
    s = float(opt('--seconds', 10)); arms = opt('--arms', 'ref,full').split(','); T0 = time.perf_counter()
    jobs, shas = [], {}
    for f in files:
        d = json.load(open(f)); shas[d['family']] = d['source sha256']
        jobs += [(a, d['family'], t, s) for t in d['tasks'] for a in arms]
    random.Random(0).shuffle(jobs)
    with Pool(int(opt('--workers', 18))) as pool:
        rows = list(pool.imap_unordered(job, jobs))
    ok = {(fam, tid, arm): v for arm, fam, lvl, tid, v in rows}; lv = {(fam, tid): lvl for arm, fam, lvl, tid, v in rows}
    counts = {fam: {lvl: {a: sum(v for (f2, t, a2), v in ok.items() if f2 == fam and a2 == a and lv[(f2, t)] == lvl) for a in arms}
                    for lvl in sorted({l for (f2, _), l in lv.items() if f2 == fam})} for fam in shas}
    tasks = sorted(lv); a, b = arms[-1], arms[0]
    diffs = [int(ok[(f, t, a)]) - int(ok[(f, t, b)]) for f, t in tasks]
    rng = random.Random(0); boots = sorted(sum(rng.choice(diffs) for _ in diffs) for _ in range(4000))
    out = {'seconds per task': s, 'families': {f: {'source sha256': shas[f], 'solved': counts[f]} for f in shas},
           'paired': {f'{a} - {b} (all tasks)': {'diff': sum(diffs), 'n': len(diffs), 'wins': diffs.count(1), 'losses': diffs.count(-1),
                                                  'boot95': [boots[100], boots[3899]],
                                                  'per family': {f: sum(int(ok[(f2, t, a)]) - int(ok[(f2, t, b)]) for f2, t in tasks if f2 == f) for f in shas}}},
           'total s': round(time.perf_counter() - T0, 1)}
    Path(opt('--out', 'natural-out.json')).write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
