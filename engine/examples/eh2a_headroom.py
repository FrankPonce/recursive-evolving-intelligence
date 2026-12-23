"""EH2-A oracle-headroom diagnostic on the DEV part of the enumerated pools (Astra, 2026-12-03): the enumerated pools
changed the task difficulty, so the oracle ceiling is re-measured at the registered 10 s budget before seeds 2 and 3
exist. Arms: RAW, ORACLE (30/70 policy), ORACLE-PURE. Reported per environment and per level. Development data only;
it changes no threshold and selects no tasks.

  python examples/eh2a_headroom.py OUT [--workers 12] [--tasks 20]
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar  # noqa: E402
import eh2_pool as P  # noqa: E402
import eh2a_lib as L  # noqa: E402
import eh2a_run as R  # noqa: E402
from eh2_oracle import organism  # noqa: E402

ARMS = ('RAW', 'ORACLE', 'ORACLE-PURE')


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    out = Path(argv[1]); out.mkdir(parents=True, exist_ok=True); n = int(opt('--tasks', 20)); T = 10.0; org = organism(out); L.install_null()
    with Pool(len(R.ENVS)) as p: pools = dict(zip(R.ENVS, p.map(R.pool_job, R.ENVS)))
    lab = L.labels(R.lib().values()); by_name = {v['name']: c for c, v in lab.items()}; jobs = []; tasks = {}
    for e in R.ENVS:
        tasks[e], _ = P.draw(e, [o for o in pools[e][0] if o['part'] == 'dev'], n, 11, 'h')
        orc = [by_name['identity' if e == 'null' else f'oracle:{e}']]
        spec = {'RAW': ([], T, 0), 'ORACLE': (orc, T, L.RAW_FRACTION), 'ORACLE-PURE': (orc, T, 0.0)}
        jobs += [(a, t, org, *spec[a]) for a in ARMS for t in tasks[e]]
    random.Random(3).shuffle(jobs); t0 = time.perf_counter()
    with Pool(int(opt('--workers', 12))) as p: rows = p.map(R.eval_job, jobs, chunksize=1)
    S = {}
    for e in R.ENVS:
        s = {'of': n}
        for a in ARMS:
            X = [r for r in rows if r['env'] == e and r['arm'] == a]; ok = [r for r in X if r['valid']]
            s[a] = {'valid': len(ok), 'by_level': {str(l): f"{sum(r['valid'] for r in X if r['level'] == l)}/{sum(1 for r in X if r['level'] == l)}"
                                                    for l in sorted({r['level'] for r in X})},
                    'mean_seconds_to_valid': round(sum(r['answer_wall'] for r in ok) / len(ok), 3) if ok else None,
                    'max_overrun': max(r['overrun'] for r in X), 'mean_overrun': round(sum(r['overrun'] for r in X) / len(X), 4),
                    'late_answers': sum(r['late'] for r in X), 'wrong_answers': sum(r['answered'] and not r['valid'] for r in X)}
        S[e] = s; print(e, json.dumps(s))
    pulsar.profile('accelerated')
    res = {'status': 'development diagnostic (DEV part of the pools; no threshold or task selection depends on it)', 'budget_seconds': T,
           'summary': S, 'wall': round(time.perf_counter() - t0, 1), 'stamp': pulsar.stamp(11, {'wall_seconds': T})}
    (out / 'rows.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows), encoding='utf-8')
    (out / 'summary.json').write_text(json.dumps(res, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main(sys.argv)
