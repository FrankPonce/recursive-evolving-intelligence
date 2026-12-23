"""CONST-1 / COMPOSE-1 static development screen (Stage A; docs/research/const-1-proposal.md, compose-1-proposal.md).

Every arm solves the same development tasks from the SAME fixed pre-task state (a new REI: checkpoint-14 fork, preloaded
memory corpus, empty library and store, CTX local/session/none as CARRY-1/CTX-1b), each task in its own Rei.exam(),
at the same deterministic work allowance (rei/work.py, accounting version recorded). Hidden cases are judged after the
solve, outside the allowance. Arms differ ONLY in the mechanism switches (rei/const1.py, rei/compose1.py) or the
reasoning schedule (B1 = S0's DECOMPOSE).

    python -I screen.py OUT_DIR --io DEV_IO_DIR [--arms B0,OFF,...] [--secs 10] [--stride 1] [--workers 2]
                        [--sessions S0A,S0B,...] [--levels 0,1,2,3,control] [--shard i/n] [--tracemalloc]
    python -I screen.py OUT_DIR --list-arms

Output: OUT_DIR/config.json and OUT_DIR/rows-w<k>.jsonl, one JSON row per (arm, task): route, visible fit, hidden
validity, program and its size measures, per-solve record (integer units, allowance, accepted, exhausted, overshoot),
logical counter deltas, the mechanism's stage statistics, state fingerprint before / after (must be equal), real time.
Development material only (D:/automata-eval/ab1/dev9/io); never point --io at any other folder.
"""
import argparse, hashlib, json, os, sys, time, traceback
from multiprocessing import get_context
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

DEV_SESSIONS = ('S0A', 'S0B', 'S1A', 'S1B', 'S2A', 'S2B', 'S3A', 'S3B')
F_SESSIONS = tuple(f'F{i}{x}' for i in range(8) for x in 'AB')    # spent CTX-1b F (custodian only): --sessions F
K = lambda **s: ('const', s)
XA = lambda **s: ('abstract', s)
TR = lambda **s: ('transfer', s)
MH = lambda **s: ('multihyp', s)
P = lambda **s: ('compose', s)
# arm -> (schedule, [mechanism contexts])
ARMS = {
    'B0': ('FIXED', []),                                   # incumbent
    'B1': ('DECOMPOSE', []),                               # strongest fixed schedule (development S0)
    'OFF': ('FIXED', [K(), P(), XA()]),                          # both modules entered, every switch off: must equal B0
    # CONST-1
    'K-A': ('FIXED', [K(A=True)]),                         # compact literals in REI's own constant rendering (deduce)
    'K-S': ('FIXED', [K(S=True)]),                         # CONST stage, generate-and-test over the fixed set (control)
    'K-SA': ('FIXED', [K(S=True, A=True)]),
    'K-SB': ('FIXED', [K(S=True, B=True)]),
    'K-SC': ('FIXED', [K(S=True, C=True)]),
    'K-SABC': ('FIXED', [K(S=True, A=True, B=True, C=True)]),
    # COMPOSE-1
    'P-S': ('FIXED', [P(S=True)]),                         # concat + e_mapn o zip, indexed complement lookup, concepts
    'P-noidx': ('FIXED', [P(S=True, index=False)]),        # same candidates by full pool scan (indexing ablation)
    'P-concat': ('FIXED', [P(S=True, zipn=False)]),
    'P-zipn': ('FIXED', [P(S=True, concat=False)]),
    'P-wit': ('FIXED', [P(S=True, witness=True)]),         # + certified inverse witnesses on missed complements
    'P-pair': ('FIXED', [P(S=True, pair=True)]),           # + bounded pairing (ablation)
    'P-typed': ('FIXED', [P(S=True, rep='typed')]),        # e_mapn (REI-best) instead of the base-language e_mapi form
    # COMPOSE-1b (docs/research/compose-1b-prereg.md, frozen)
    'P-SW': ('FIXED', [P(S=True, witness=True)]),          # COMPOSE-1 as it stands (P-S + its passing witness switch)
    'P-1b': ('FIXED', [P(S=True, witness=True, partial=True)]),   # + partial-constraint lookup (the mechanism)
    'P-SWP': ('FIXED', [P(S=True, witness=True, pair=True)]),     # + bounded pairing (descriptive reference)
    'B1+P-1b': ('DECOMPOSE', [P(S=True, witness=True, partial=True)]),
    # ABSTRACT-1 (docs/research/abstract-1-proposal.md); B1 stands in for the new default (DECOMPOSE every solve)
    'X1': ('FIXED', [XA(S=True)]),
    'B1+X1': ('DECOMPOSE', [XA(S=True)]),
    # TRANSFER-0 (+ HOLE-1 partial reuse)
    'B1+T0': ('DECOMPOSE', [TR(S=True)]),
    'B1+T0H': ('DECOMPOSE', [TR(S=True, partial=True)]),
    # MULTIHYP (multi-hypothesis selection in ordinary solving)
    'B1+MH': ('DECOMPOSE', [MH(S=True)]),
    # on the strongest fixed schedule
    'B1+K-SABC': ('DECOMPOSE', [K(S=True, A=True, B=True, C=True)]),
    'B1+P-S': ('DECOMPOSE', [P(S=True)]),
}
PER_SOLVE = ('allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted', 'exhausted_at')


def schedules():
    from rei import solver
    inc = solver.BESTD
    return {'FIXED': (solver.DEDUCE, solver.BIDIR, solver.FORWARD, inc),
            'DECOMPOSE': (0.1, 0.2, 0.2, (('macfac-v1', 0.1), ('conceptgraph-v1', 0.1), ('decompose-v1', 0.8)))}


def arm_ctx(arm):
    """Enter an arm: schedule patches plus mechanism contexts (all undone on exit)."""
    import contextlib
    from rei import solver, const1, compose1, abstract1, transfer0, multihyp
    sched, mechs = ARMS[arm]
    st = contextlib.ExitStack()
    d, b, f, plan = schedules()[sched]
    for attr, val in (('DEDUCE', d), ('BIDIR', b), ('FORWARD', f), ('REIBEST', {**solver.REIBEST, 'BESTD': (plan, False)})):
        old = getattr(solver, attr); setattr(solver, attr, val)
        st.callback(setattr, solver, attr, old)
    for kind, sw in mechs:
        st.enter_context(const1.installed(**sw) if kind == 'const' else
                         compose1.installed(**sw) if kind == 'compose' else
                         abstract1.installed(**sw) if kind == 'abstract' else
                         transfer0.installed(**sw) if kind == 'transfer' else multihyp.installed(**sw))
    return st


def _h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


_WALL_KEYS = ('time', 'created', 'at', 'born')


def _no_wall(o):
    """State without write-only wall-clock audit stamps (as CTX-1b's det_fingerprint)."""
    if isinstance(o, dict):
        return {k: _no_wall(v) for k, v in o.items() if not (k in _WALL_KEYS and isinstance(v, float) and 1e9 < v < 1e10)}
    if isinstance(o, (list, tuple)):
        return type(o)(_no_wall(v) for v in o)
    return o


def fingerprint(rei):
    """CARRY-1's 5-component fingerprint with wall stamps removed and empty per-session vocabularies dropped (set_session
    adds an empty key per visited session), so it is comparable across processes and task dealings."""
    from exnihilo.lineage import full_hash
    st = rei.g.state; c = rei.ctx
    return _h({'witness statistics': full_hash(st['witnesses']),
               'other engine state': full_hash(_no_wall({k: v for k, v in st.items() if k != 'witnesses'})),
               'procedural store': _h([e['id'] for e in c['store']]),
               'vocabulary / library': _h([{k: v for k, v in c['vocab_of'].items() if v}, [str(e) for e in rei.library]]),
               'other solver state': _h([rei.solutions, rei.uses, rei.credit, rei.rounds, rei.pool])})


def _rss_peak():
    """Process peak RSS in bytes (a high-water mark for the worker process, recorded only): resource on Linux, psutil if
    available elsewhere, else None."""
    try:
        import resource
        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
    except ImportError:
        try:
            import psutil
            return getattr(psutil.Process().memory_info(), 'peak_wset', None)
        except ImportError:
            return None


def load_tasks(io, sessions, levels, stride, shard, jsonl=None):
    out = []
    if jsonl:                                   # e.g. EXT-3's converted development tasks ({'id', 'cases', 'hidden'})
        for l in open(jsonl, encoding='utf-8'):
            if l.strip():
                t = json.loads(l); t.setdefault('level', 'ext')
                out.append(('X:' + t['id'].split('/')[0], t))
        out = out[::stride]
        i, n = shard
        return [x for j, x in enumerate(out) if j % n == i]
    for s in sessions:
        d = json.load(open(Path(io) / f'{s}-io.json'))
        for t in d['tasks']:
            if str(t['level']) in levels:
                out.append((s, t))
    out = out[::stride]
    i, n = shard
    return [x for j, x in enumerate(out) if j % n == i]


def worker(widx, cfg, jobs, out_path):
    """jobs: [(arm, [(session, task), ...])] in order. One REI, one meter; every task in its own exam."""
    try:
        from rei import engine  # noqa: F401
        from rei import solver, work as W, context as CX, const1, compose1, abstract1, transfer0
        from rei.solver import Rei, language, warm_process
        from exnihilo.cosmos import dump
        solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False      # Python reference throughout
        warm_process(1.0)
        rei = CX.configure(Rei(), 'local', 'session', 'none')
        f = open(out_path, 'a', encoding='utf-8')
        with language():
            rei._load_memory()
            for arm, items in jobs:
                with arm_ctx(arm):
                    for s, t in items:
                        meter = W.Meter()       # every solve starts at virtual time 0 (stage shares use absolute floats)
                        CX.set_session(rei, s, None)
                        task = {'cases': t['cases']}
                        fp0 = fingerprint(rei); c0 = dict(meter.c); n0 = len(meter.solves)
                        const1.LAST = None; compose1.LAST = None; abstract1.LAST = None; transfer0.LAST = None
                        rei._multihyp_last = None
                        tm = None
                        if cfg['tracemalloc']:
                            import tracemalloc; tracemalloc.start()
                        w0, p0 = time.perf_counter(), time.process_time()
                        with rei.exam():
                            with W.work_mode(meter):
                                try:
                                    r = rei.solve(task, cfg['secs'])
                                except Exception as e:  # noqa: BLE001
                                    r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
                                logical = {k: meter.c[k] - c0[k] for k in W.COUNTERS}
                            wall, cpu = time.perf_counter() - w0, time.process_time() - p0
                            if cfg['tracemalloc']:
                                tm = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
                            p = r['program']
                            hid = bool(p is not None and r['ok'](t['hidden']))    # after the solve, outside the meter
                        fp1 = fingerprint(rei)
                        rec = meter.solves[-1] if len(meter.solves) > n0 else {}
                        row = {'arm': arm, 'session': s, 'task': t['id'], 'level': t['level'], 'via': r['via'],
                               'fit': p is not None, 'hidden_ok': hid, 'program': p,
                               'prog': hashlib.sha256(dump(p).encode()).hexdigest()[:12] if p is not None else None,
                               'sizes': const1.sizes(p), **{k: rec.get(k) for k in PER_SOLVE},
                               'logical': logical,
                               'const_stage': const1.LAST, 'compose_stage': compose1.LAST, 'abstract_stage': abstract1.LAST, 'transfer_stage': transfer0.LAST, 'multihyp': getattr(rei, '_multihyp_last', None),
                               'fp_before': fp0, 'fp_after': fp1, 'wall': round(wall, 4), 'cpu': round(cpu, 4),
                               'peak_bytes': tm, 'rss_peak_bytes': _rss_peak(), 'worker': widx}
                        f.write(json.dumps(row, default=str) + '\n'); f.flush()
        f.write(json.dumps({'worker_end': widx, 'counts': dict(const1.COUNTS), 'accounting': W.ACCOUNTING_VERSION,
                            'rates': W.RATES_VERSION}) + '\n')
        f.close()
    except BaseException:  # noqa: BLE001
        Path(out_path).with_suffix('.error').write_text(traceback.format_exc())
        raise


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out'); ap.add_argument('--io', default='D:/automata-eval/ab1/dev9/io')
    ap.add_argument('--arms', default='B0,OFF'); ap.add_argument('--secs', type=float, default=10.0)
    ap.add_argument('--stride', type=int, default=1); ap.add_argument('--workers', type=int, default=2)
    ap.add_argument('--sessions', default=','.join(DEV_SESSIONS)); ap.add_argument('--levels', default='0,1,2,3,control')
    ap.add_argument('--shard', default='0/1'); ap.add_argument('--tracemalloc', action='store_true')
    ap.add_argument('--list-arms', action='store_true')
    ap.add_argument('--jsonl', help='tasks from a jsonl file instead of --io sessions (EXT-3 dev)')
    ap.add_argument('--ids', help='comma-separated task ids to add to the strided sample')
    ap.add_argument('--by-arm', action='store_true', help='deal ARMS (not tasks) to workers: arm i runs in process i mod W')
    a = ap.parse_args()
    if a.list_arms:
        for k, v in ARMS.items():
            print(k, v)
        return
    if 'automata-eval' in a.io.replace('\\', '/') and not a.io.replace('\\', '/').rstrip('/').endswith('ab1/dev9/io'):
        sys.exit('development material only (ab1/dev9/io)')
    arms = a.arms.split(',')
    for x in arms:
        if x not in ARMS:
            sys.exit(f'unknown arm {x}')
    shard = tuple(int(v) for v in a.shard.split('/'))
    sess = F_SESSIONS if a.sessions == 'F' else (DEV_SESSIONS if a.sessions == 'DEV' else tuple(a.sessions.split(',')))
    tasks = load_tasks(a.io, sess, set(a.levels.split(',')), a.stride, (shard[0], shard[1]), a.jsonl)
    if a.ids:
        want = set(a.ids.split(',')); have = {t['id'] for _, t in tasks}
        extra = [x for x in load_tasks(a.io, sess, set(a.levels.split(',')), 1, (0, 1), a.jsonl) if x[1]['id'] in want - have]
        tasks = tasks + extra
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    import subprocess
    commit = subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    cfg = {'secs': a.secs, 'arms': arms, 'tasks': len(tasks), 'stride': a.stride, 'sessions': a.sessions, 'levels': a.levels,
           'shard': a.shard, 'tracemalloc': a.tracemalloc, 'commit': commit, 'workers': a.workers, 'backend': 'python'}
    (out / 'config.json').write_text(json.dumps(cfg, indent=1))
    # (arm, task) units dealt round-robin to workers by task, so every worker runs every arm on its own tasks
    W = max(1, a.workers)
    if a.by_arm:
        jobs = [[(arm, tasks) for i, arm in enumerate(arms) if i % W == w] for w in range(W)]
    else:
        jobs = [[(arm, [x for j, x in enumerate(tasks) if j % W == w]) for arm in arms] for w in range(W)]
    t0 = time.time()
    if W == 1:
        worker(0, cfg, jobs[0], out / 'rows-w0.jsonl')
    else:
        ctx = get_context('spawn')
        ps = [ctx.Process(target=worker, args=(w, cfg, jobs[w], out / f'rows-w{w}.jsonl')) for w in range(W)]
        for p in ps: p.start()
        for p in ps: p.join()
    print(f'done in {time.time() - t0:.0f} s: {len(tasks)} tasks x {len(arms)} arms -> {out}')


if __name__ == '__main__':
    main()
