"""SM-0 development headroom screen (docs/research/sm-0-proposal.md section 6). DIAGNOSTIC, development material only.

REI's existing core, unchanged (default configuration: named abstractions, recursive library, semantic memory on, CTX off,
REI-best BESTD plan), solves each SM-0 dev task from the SAME fixed pre-task state (a new REI: checkpoint fork, memory
corpus preloaded, empty library), each task in its own Rei.exam(), with nothing learned, at a fixed v7 work allowance
(rei/work.py; a fresh Meter per solve, so every solve starts at virtual time 0). Hidden and long-hidden cases are judged
after the solve, outside the meter. Arms differ only in the allowance (1x = 10 reference seconds; 4x = 40, a diagnostic).

    py -3.12 -I screen.py OUT_DIR [--io DIR] [--scales 1,4] [--secs 10] [--workers 2] [--only ID,ID] [--stride 1]
                                  [--native] [--shard i/n]

Output: OUT_DIR/config.json and OUT_DIR/rows-w<k>.jsonl, one JSON row per (scale, task): via, visible fit, hidden
validity, long-hidden validity, program and size, per-solve record (integer units, allowance, accepted, exhausted,
overshoot), logical counter deltas, real time.
"""
import argparse
import hashlib
import json
import sys
import time
import traceback
from multiprocessing import get_context
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
PER_SOLVE = ('allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted', 'exhausted_at')


def load(io):
    out = []
    for f in sorted(Path(io).glob('SM0-*-io.json')):
        out += json.loads(f.read_text())['tasks']
    return out


def _size(t):
    return 1 + sum(_size(c) for c in t[1:] if isinstance(c, list)) if isinstance(t, list) else 0


def worker(widx, cfg, jobs, out_path):
    try:
        from rei import engine  # noqa: F401
        from rei import solver, work as W
        from rei.solver import Rei, language, warm_process
        from exnihilo.cosmos import dump
        if cfg['native']:                        # native3, the switch set of GATE-0's run_spec (gate0.py)
            from rei import native_exec as NX
            from rei.native_enum import NativeEnumerator
            from rei import native_factorial as NF, deduce, native_backward
            solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True
            solver.REIBEST_NATIVE = True; NX.EXTENDED_HIGHER = True
            solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True
            NF.NATIVE_KGSEARCH = True; deduce.NATIVE = True; native_backward.enable()
        else:
            solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False
        W.MEMO_CONCEPTS = False
        warm_process(1.0)
        rei = Rei()
        f = open(out_path, 'a', encoding='utf-8')
        with language():
            rei._load_memory()
            lib0, sol0 = len(rei.library), len(rei.solutions)
            for scale, t in jobs:
                meter = W.Meter()
                task = {'cases': t['cases']}
                c0 = dict(meter.c); n0 = len(meter.solves)
                w0 = time.perf_counter()
                with rei.exam():
                    with W.work_mode(meter):
                        try:
                            r = rei.solve(task, cfg['secs'] * scale)
                        except Exception as e:  # noqa: BLE001
                            r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                        logical = {k: meter.c[k] - c0[k] for k in W.COUNTERS}
                    wall = time.perf_counter() - w0
                    p = r['program']
                    hid = bool(p is not None and r['ok'](t['hidden']))
                    lng = t['sm'].get('hidden_long') or []
                    hl = bool(p is not None and lng and r['ok'](lng)) if lng else None
                rec = meter.solves[-1] if len(meter.solves) > n0 else {}
                row = {'scale': scale, 'task': t['id'], 'level': t['level'], **{k: t['sm'][k] for k in ('format', 'ability', 'family', 'class', 'Q', 'A', 'machine')},
                       'via': r['via'], 'fit': p is not None, 'hidden_ok': hid, 'long_ok': hl, 'program': p,
                       'prog': hashlib.sha256(dump(p).encode()).hexdigest()[:12] if p is not None else None,
                       'size': _size(p) if p is not None else None, **{k: rec.get(k) for k in PER_SOLVE},
                       'logical': logical, 'wall': round(wall, 3), 'worker': widx,
                       'state_unchanged': (len(rei.library), len(rei.solutions)) == (lib0, sol0)}
                f.write(json.dumps(row, default=str) + '\n'); f.flush()
        f.write(json.dumps({'worker_end': widx, 'accounting': W.ACCOUNTING_VERSION, 'rates': W.RATES_VERSION}) + '\n')
        f.close()
    except BaseException:  # noqa: BLE001
        Path(out_path).with_suffix('.error').write_text(traceback.format_exc())
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io', default=str(HERE / 'dev'))
    ap.add_argument('--scales', default='1,4'); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--workers', type=int, default=2); ap.add_argument('--only', default='')
    ap.add_argument('--stride', type=int, default=1); ap.add_argument('--native', action='store_true')
    ap.add_argument('--shard', default='0/1')
    a = ap.parse_args()
    io = a.io.replace('\\', '/')
    if 'automata-eval' in io:
        sys.exit('SM-0 screens read SM-0 development families only')
    tasks = load(a.io)
    if a.only:
        keep = set(a.only.split(','))
        tasks = [t for t in tasks if t['id'] in keep]
    tasks = tasks[::a.stride]
    i, n = (int(v) for v in a.shard.split('/'))
    scales = [float(s) for s in a.scales.split(',')]
    jobs = [(s, t) for s in scales for t in tasks]
    jobs = [j for k, j in enumerate(jobs) if k % n == i]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    import subprocess
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    io_hash = hashlib.sha256(b''.join(f.read_bytes() for f in sorted(Path(a.io).glob('SM0-*-io.json')))).hexdigest()[:16]
    cfg = {'secs': a.secs, 'scales': scales, 'tasks': len(tasks), 'jobs': len(jobs), 'commit': commit, 'io_sha256_16': io_hash,
           'workers': a.workers, 'backend': 'native' if a.native else 'python', 'native': a.native, 'shard': a.shard}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1))
    # longest jobs first across workers (4x before 1x), dealt round-robin
    jobs.sort(key=lambda j: -j[0])
    W = max(1, a.workers)
    deal = [jobs[k::W] for k in range(W)]
    ctx = get_context('spawn')
    ps = [ctx.Process(target=worker, args=(k, cfg, deal[k], str(out / f'rows-w{k}.jsonl'))) for k in range(W) if deal[k]]
    for p in ps:
        p.start()
    for p in ps:
        p.join()
    print(json.dumps(cfg))


if __name__ == '__main__':
    main()
