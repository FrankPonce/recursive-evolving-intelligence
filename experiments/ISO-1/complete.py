"""Complete an interrupted ISO-1 reporting run (PREREG.md section 6): run only the jobs missing from rows.jsonl, with the
frozen runner's own job() and summarise() (run.py, unchanged since commit 85b6034), then write summary.json.

    python experiments/ISO-1/complete.py experiments/ISO-1/results --workers 60 --where "verda CPU-TURIN.120V.480G"

Why this exists: the local run (5 workers on the owner's PC) was stopped on 2026-12-16 after 32 of 99 jobs because it was
about 10x slower than the pre-registered estimate and the owner needed the machine. The owner approved finishing on a
rented Verda CPU machine (on-demand, cap $5). Coverage and candidate counts are deterministic and do not depend on the
machine; CPU is reported, never scored; any run whose CPU ceiling bound is reported by the integrity block.
"""
import argparse
import os
import json
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import run as R  # noqa: E402  (the frozen runner)


def _prov():
    try: return R.provenance()          # needs git; the rented machine gets a git archive without history
    except Exception as e: return {'error': repr(e)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('--workers', type=int, default=5); ap.add_argument('--where', default='')
    ap.add_argument('--shard', default='', help='i/n: run only shard i of n of the missing jobs into rows.shard-i.jsonl (no summary)')
    ap.add_argument('--merge', action='store_true', help='append rows.shard-*.jsonl to rows.jsonl before completing')
    a = ap.parse_args(); out = Path(a.out)
    if a.merge:
        have = {(r['variant'], r['material'], r['seed']) for r in (json.loads(l) for l in (out / 'rows.jsonl').read_text().splitlines() if l.strip())}
        with (out / 'rows.jsonl').open('a') as fh:
            for f in sorted(out.glob('rows.shard-*.jsonl')):
                for l in f.read_text().splitlines():
                    r = json.loads(l) if l.strip() else None
                    if r and (r['variant'], r['material'], r['seed']) not in have: have.add((r['variant'], r['material'], r['seed'])); fh.write(json.dumps(r) + '\n')
    if (out / 'summary.json').exists(): sys.exit('refusing to overwrite summary.json')
    rows = [json.loads(l) for l in (out / 'rows.jsonl').read_text().splitlines() if l.strip()]
    done = {(r['variant'], r['material'], r['seed']) for r in rows}
    jobs = [(v, m, s, R.BUDGETS) for m in R.PRIMARY + R.SECONDARY for s in R.SEEDS[m] for v in R.VARIANTS]
    todo = [j for j in jobs if (j[0], j[1], j[2]) not in done]
    rows_file = out / 'rows.jsonl'
    if a.shard:                                       # greedy split: the costly V6 jobs first, one per shard where possible
        i, n = map(int, a.shard.split('/')); cost = lambda j: 4 if j[0] == 'V6-WIDE' else (0 if j[0] == 'V0-AU' else 1)
        load = [0] * n; owner = {}
        for j in sorted(todo, key=lambda j: (-cost(j), j[1], j[0], j[2])):
            k = min(range(n), key=lambda x: (load[x], x)); load[k] += cost(j); owner[(j[0], j[1], j[2])] = k
        todo = [j for j in todo if owner[(j[0], j[1], j[2])] == i]; rows_file = out / f'rows.shard-{i}.jsonl'
    print(f'{len(rows)} done, {len(todo)} to run, {len(jobs)} in the design', flush=True)
    t0 = time.time()
    with Pool(min(a.workers, max(1, len(todo)))) as pool, rows_file.open('a') as fh:
        for r in pool.imap_unordered(R.job, todo):
            r['completed_in'] = 'completion'; rows.append(r); fh.write(json.dumps(r) + '\n'); fh.flush()
            print(r['material'], r['variant'], r['seed'], r['auc'], [x['coverage'] for x in r['rows']], r['error'] or '', flush=True)
    if a.shard: print(f'shard {a.shard} done: {len(todo)} jobs in {round(time.time() - t0)} s'); return
    assert len(rows) == len(jobs) and {(r['variant'], r['material'], r['seed']) for r in rows} == {(j[0], j[1], j[2]) for j in jobs}
    summ = R.summarise(rows)
    summ['provenance'] = json.loads((out / 'provenance.json').read_text())
    summ['completion'] = {'reason': 'local run stopped after 32 of 99 jobs (about 10x the estimated cost; owner needed the PC); remainder run here',
                          'where': a.where, 'workers': a.workers, 'jobs_run': len(todo), 'wall_s': round(time.time() - t0, 1),
                          'python': sys.version.split()[0], 'source_commit_env': os.environ.get('EXN_SOURCE_COMMIT', ''),
                          'provenance_of_completion': _prov()}
    summ['smoke'] = False
    (out / 'summary.json').write_text(json.dumps(summ, indent=1)); print(json.dumps(summ['readings'], indent=1))


if __name__ == '__main__':
    main()
