"""PULSAR fixed-time comparison: reference vs accelerated execution profile at an equal wall budget per task.
Protocol (frozen before any result was seen): docs/PULSAR_FIXED_TIME_PROTOCOL.md.

Each job runs plain typed bottom-up enumeration with OE (search.Enumerator) for the FULL budget (no early stop, so the
completed level measures depth reached), then takes the first admitted program reproducing the visible cases (as
ca2_diag.solve) and checks it on the hidden cases (always re-run; nothing cached). The count-built pool is built once
per process before the clock starts, identically for both profiles.

  python examples/pulsar_fixed_time.py run OUT.jsonl --families 34-43 [--seconds 10] [--workers 10] [--resume]
  python examples/pulsar_fixed_time.py summary OUT.jsonl
"""
import json
import random
import sys
import time
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import pulsar, search  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402

PROFILES = ('reference', 'accelerated')


def tasks(families):
    out = []
    for sd in families:
        _, _, rel, unr = ca2_diag.generate(sd, 8, 12)
        out += [dict(t, id=f's{sd}:{t["id"]}', family=sd) for t in rel + unr]
    return out


def job(a):
    prof, task, seconds = a
    pulsar.profile(prof)
    with installed(A3), higher_installed(HIGHER_OPS):
        xs, seen = [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input'])
        e = search.Enumerator({'t': {'train': xs, 'probe': xs}}); e.run(0.0)  # pool (once per process), outside the clock
        t0 = time.perf_counter(); c0 = time.process_time(); levels = e.run(seconds); wall = time.perf_counter() - t0
        cpu = time.process_time() - c0
        prog = next((t['program'] for t in e.trials if ca2_diag.fits(t['program'], task['cases'])), None)
        valid = prog is not None and ca2_diag.fits(prog, task['hidden'])  # hidden-case check: always re-run
        st = pulsar.stamp(budget={'wall_seconds': seconds})
    return {'profile': prof, 'task': task['id'], 'family': task['family'], 'levels_done': levels, 'executed': e.n,
            'solved': prog is not None, 'valid': valid, 'wall': round(wall, 3), 'cpu': round(cpu, 3), 'stamp': st}


def run(out, families, seconds, workers, resume, seed=34):
    ts = tasks(families); jobs = [(p, t, seconds) for p in PROFILES for t in ts]; random.Random(seed).shuffle(jobs)
    done = set()
    if resume and Path(out).exists():
        done = {(r['profile'], r['task']) for r in map(json.loads, Path(out).read_text(encoding='utf-8').splitlines())}
    todo = [j for j in jobs if (j[0], j[1]['id']) not in done]; t0 = time.perf_counter(); n = 0
    print(json.dumps({'jobs': len(jobs), 'todo': len(todo), 'workers': workers}), flush=True)
    with open(out, 'a', encoding='utf-8') as fh, Pool(workers) as p:
        for r in p.imap_unordered(job, todo, chunksize=1):
            fh.write(json.dumps(r) + '\n'); fh.flush(); n += 1
            if n % max(1, len(todo) // 20) == 0 or n == len(todo):
                el = time.perf_counter() - t0; print(f'[{n}/{len(todo)}] {el:.0f}s ~{el / n * (len(todo) - n):.0f}s left', flush=True)


def summary(out):
    rows = [json.loads(l) for l in Path(out).read_text(encoding='utf-8').splitlines()]
    fams = sorted({r['family'] for r in rows}); res = {}
    for p in PROFILES:
        R = [r for r in rows if r['profile'] == p]
        res[p] = {'tasks': len(R), 'valid': sum(r['valid'] for r in R), 'solved': sum(r['solved'] for r in R),
                  'mean_levels_done': round(sum(r['levels_done'] for r in R) / max(1, len(R)), 3),
                  'levels_hist': {L: sum(r['levels_done'] == L for r in R) for L in sorted({r['levels_done'] for r in R})},
                  'executed': sum(r['executed'] for r in R), 'cpu': round(sum(r['cpu'] for r in R), 1),
                  'valid_per_family': [sum(r['valid'] for r in R if r['family'] == f) for f in fams]}
    d = [a - b for a, b in zip(res['accelerated']['valid_per_family'], res['reference']['valid_per_family'])]
    rng = random.Random(0); ms = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(10000)) if d else []
    pair = {}
    for r in rows: pair.setdefault(r['task'], {})[r['profile']] = r
    both = [v for v in pair.values() if len(v) == 2]
    res['paired'] = {'families': fams, 'valid_diff_per_family': d, 'mean_diff': round(sum(d) / max(1, len(d)), 3),
                     'ci95': [round(ms[250], 3), round(ms[9750], 3)] if ms else None,
                     'families_better': sum(x > 0 for x in d), 'families_worse': sum(x < 0 for x in d),
                     'tasks_deeper': sum(v['accelerated']['levels_done'] > v['reference']['levels_done'] for v in both),
                     'tasks_shallower': sum(v['accelerated']['levels_done'] < v['reference']['levels_done'] for v in both),
                     'valid_gained': sum(v['accelerated']['valid'] and not v['reference']['valid'] for v in both),
                     'valid_lost': sum(v['reference']['valid'] and not v['accelerated']['valid'] for v in both)}
    print(json.dumps(res, indent=1)); return res


def main(argv):
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if argv[1] == 'summary': return summary(argv[2])
    a, b = (int(x) for x in opt('--families', '34-43').split('-'))
    run(argv[2], list(range(a, b + 1)), float(opt('--seconds', 10)), int(opt('--workers', 10)), '--resume' in argv)


if __name__ == '__main__':
    main(sys.argv)
