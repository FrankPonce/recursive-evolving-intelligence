"""Diagnostics for robust acquisition (29.2), acquisition alone, reported only. DEVELOPMENT.

Run 5's observations (20 DEV acquisition tasks of poly, seed 13, cases and hidden) with out-of-span vectors injected
(0, 1, 2 observations, 5 % and 10 %, at seeded positions), and with null environment values mixed in at 50 %. For each:
the exact span's rank (what 29's acquisition is forced to cover) and the robust model choice (rank, exceptions, and
whether its inliers span exactly the clean span). Usage: python examples/eh_robust_diag.py OUT
"""
import json
import random
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2_pool as P  # noqa: E402
import eh2a_run as R  # noqa: E402
import eh_basis as EB  # noqa: E402
import eh_robust as RB  # noqa: E402


def ints(vs): return [list(v) for v in vs if type(v) is list and len(v) == EB.NP and all(type(x) is int for x in v)]


def same_span(a, b):
    ra, rb = EB.echelon(a), EB.echelon(b)
    return len(ra) == len(rb) and all(EB._reduce(ra, v) is None for v in b)


def job(a):
    name, clean, O = a; ch = RB.choose_subspace(O); inl = [O[j] for j in ch['inliers']]
    return {'condition': name, 'observations': len(O), 'exact_rank': ch['full_rank'], 'robust_rank': ch['rank'], 'exceptions': ch['exceptions'],
            'robust_keeps_clean_span': same_span(inl, clean), 'subspaces_scored': ch['subspaces_scored']}


def main():
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    pool = R.pool_job('poly'); dev = [o for o in pool[0] if o['part'] == 'dev']
    t40, _ = P.draw('poly', dev, 40, 13, 'b'); clean = [list(t) for t in sorted({tuple(v) for v in ints(R.a1_values(t40[:20]))})]
    npool = R.pool_job('null'); ndev = [o for o in npool[0] if o['part'] == 'dev']; nt, _ = P.draw('null', ndev, 20, 13, 'b')
    nulls = [list(t) for t in sorted({tuple(v) for v in ints(R.a1_values(nt))})]
    red = EB.echelon(clean); mag = max(abs(x) for v in clean for x in v); jobs = [('clean', clean, clean)]
    for k_name, k in (('1 outlier', 1), ('2 outliers', 2), ('5 %', round(0.05 * len(clean))), ('10 %', round(0.10 * len(clean)))):
        for s in range(3):
            rng = random.Random(1000 * s + k); O = list(clean); idx = rng.sample(range(len(O)), k)
            for j in idx:
                while True:
                    v = [rng.randint(-mag // 10, mag // 10) for _ in range(EB.NP)]
                    if EB._reduce(red, v) is not None: break
                O[j] = v
            jobs.append((f'{k_name} (seed {s})', [c for j, c in enumerate(clean) if j not in set(idx)], O))
    rng = random.Random(7); half = rng.sample(clean, len(clean) // 2); jobs.append(('50 % null mixed in', half, half + nulls[:len(half)]))
    with Pool(min(len(jobs), 16)) as p: rows = p.map(job, jobs)
    (out / 'summary.json').write_text(json.dumps({'status': '29.2 diagnostics, acquisition alone, DEV', 'clean_distinct': len(clean), 'null_distinct': len(nulls), 'rows': rows}, indent=1))
    for r in rows: print(json.dumps(r))


if __name__ == '__main__':
    main()
