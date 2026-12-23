"""Gate 0 (2026-12-19, advisor-approved): all five contextual-memory arms at the full allowance must be exactly
deterministic across process histories and checkpoint restores, under accounting v6. Development material only.

Conditions, each a spec run in its own fresh (spawned) process, like a runner worker:
  SEQ   one process runs an arm's chain s0..sN (each session restored from the previous checkpoint, as the runner does):
        sessions s1.. have an IDENTICAL prior trajectory history in the process
  FRESH a fresh process runs one session, restored from SEQ's checkpoint
  UNREL a process first runs another arm on the OTHER stream (unrelated history), then the target session
  DIFF  a process first runs another arm on the SAME stream (different-arm history), then the target session
Every (arm, session) present in several conditions must agree exactly in: rows (phase, task, route, fit, hidden, program
hash), activation sets, logical counters, per-solve records (integer units, allowance, accepted, exhausted, where,
overshoot) and the end-of-session state fingerprint (wall stamps removed). Recorded-only statistics (cache builds,
native/Python split, memo hits, real time) are reported, not compared. Learn-phase solves also record which state
components they changed, so exhausted searches can be checked for unintended persistent learning.

    python -I gate0.py OUT_DIR [--smoke] [--workers 4] [--sessions 4] [--io DEV_IO_DIR] [--backend native|native2|native3]
"""
import json, multiprocessing as mp, os, sys, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
X = ROOT / 'experiments' / 'CTX-1b-context'
ARMS = ('FRESH', 'LOCAL', 'LOCAL+MEM', 'LOCAL+MEM+ACT', 'LOCAL+MEM+RAND')
PER_SOLVE = ('allowance_units', 'units', 'overshoot_units', 'accepted', 'exhausted', 'exhausted_at')


def load_runner():
    import importlib.util
    spec = importlib.util.spec_from_file_location('ctx1b_run', X / 'run.py'); R = importlib.util.module_from_spec(spec)
    argv = sys.argv; sys.argv = [argv[0]]; spec.loader.exec_module(R); sys.argv = argv
    return R


def run_spec(spec):
    """One process: set up exactly like a runner worker, then run the spec's items in order."""
    try:
        R = load_runner()
        from rei import engine  # noqa: F401
        import rei.native_exec  # noqa: F401
        from rei import bench, solver
        from rei.solver import warm_process
        import rei.work as W
        from rei.native_enum import NativeEnumerator
        solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
        if spec['cfg'].get('backend') in ('native2', 'native3'):  # + native REI-best search and the extended kernel (NATIVE-2)
            solver.REIBEST_NATIVE = True; rei.native_exec.EXTENDED_HIGHER = True
        if spec['cfg'].get('backend') == 'native3':            # + NATIVE-3 ports and MEM-NATIVE-1 (all switches on)
            from rei import native_factorial as NF, deduce, native_backward
            solver.NATIVE_FITSCAN = True; NF.LAZY_LEVELS = True; NF.COMPACT = True; NF.NATIVE_REACH = True
            NF.NATIVE_KGSEARCH = True; deduce.NATIVE = True; native_backward.enable()
        if spec['cfg'].get('limits'):                          # --limits (rei/limits.py); absent = legacy-256, cfg unchanged
            from rei import limits; limits.apply(spec['cfg']['limits'])
        meters, changes = [], []
        base = W.Meter

        class M(base):
            def __init__(self, *a, **k):
                super().__init__(*a, **k); meters.append(self)
        W.Meter = M
        real_solve = solver.Rei.solve

        def solve(self, task, seconds, *a, **k):            # state components a solve changes (outside exam restore)
            f0 = R.C1.fingerprint(self)
            try: return real_solve(self, task, seconds, *a, **k)
            finally:
                f1 = R.C1.fingerprint(self); changes.append(sorted(c for c in f0 if f0[c] != f1[c]))
        counters = R.Counters(); counters.install()
        warm_process(1.0); bench.probe(2000)
        solver.Rei.solve = solve                            # after the warm-up (its throwaway REI has no store)
        cfg = dict(spec['cfg'], ckpt_dir=None)                # checkpoints under DIR/ckpt/JOB/sI.r0.pkl
        streams = R.make_streams(spec['io'], R.DEV_SETS)
        if cfg['smoke']: streams = {k: v[:spec['sessions']] for k, v in streams.items()}
        out = []
        for it in spec['items']:
            job = {'arm': it['arm'], 'stream': it['stream'], 'rep': 0, 'id': f"{it['arm']}__{R.safe(it['stream'])}__r0"}
            restore = None if it.get('restore') is None else {'si': it['si'] - 1, 'run': 0, 'path': it['restore']}
            t = R.make_task(cfg, Path(spec['dir']), job, streams, it['si'], 0, restore); t['queue_pos'] = 0
            meters.clear(); changes.clear()
            msg = R.do_task(t, cfg, counters, 0, None)
            rec = json.loads(Path(t['record_out']).read_text())
            m = meters[-1]
            rows = [{'phase': r['phase'], 'task': r['task'], 'via': r['via'], 'fit': r['fit'], 'hidden_ok': r['hidden_ok'],
                     'prog': r['prog'], 'cpu': r['cpu'], 'wall': r['wall']} for r in rec['rows']]
            for r, s, ch in zip(rows, m.solves, changes):       # one solve per row, in order
                r.update({k: s.get(k) for k in PER_SOLVE}); r['solve_cpu_s'] = s.get('cpu_s'); r['solve_wall_s'] = s.get('wall_s')
                r['state_changed'] = ch
            out.append({'cond': spec['cond'], 'arm': it['arm'], 'stream': it['stream'], 'si': it['si'], 'target': it.get('target', False),
                        'ok': msg.get('ok'), 'n_rows': len(rows), 'n_solves': len(m.solves), 'rows': rows,
                        'activation': [sorted(map(str, x.get('activated', []))) for x in rec['checks'].get('ctx stats', [])],
                        'logical': rec['work']['logical'], 'recorded': rec['work']['recorded'], 'excluded': rec['work']['excluded'],
                        'fingerprint_end_det': rec['fingerprint_end_det'], 'ckpt': t['ckpt_out'], 'pid': os.getpid()})
        from rei import runinfo
        return {'name': spec['name'], 'items': out, 'applied': runinfo.applied()}
    except BaseException:  # noqa: BLE001
        return {'name': spec['name'], 'error': traceback.format_exc()}


def compare(results):
    """Group every session by (arm, stream, si) across conditions and compare the deterministic fields."""
    groups = {}
    for res in results:
        for it in res.get('items', []):
            groups.setdefault((it['arm'], it['stream'], it['si']), []).append(it)
    det = lambda it: {'rows': [{k: r[k] for k in ('phase', 'task', 'via', 'fit', 'hidden_ok', 'prog') + PER_SOLVE} for r in it['rows']],
                      'activation': it['activation'], 'logical': it['logical'], 'fp': it['fingerprint_end_det']}
    table, bad = [], []
    for k, its in sorted(groups.items()):
        if len(its) < 2: continue
        ref = det(its[0]); diff = {}
        for it in its[1:]:
            d = det(it)
            for f in ref:
                if d[f] != ref[f]: diff.setdefault(f, []).append(it['cond'])
        table.append({'arm': k[0], 'stream': k[1], 'si': k[2], 'conditions': [i['cond'] for i in its], 'differing': diff})
        if diff: bad.append(table[-1])
    return table, bad


def learning_on_exhaustion(results):
    """Learn-phase solves: which state components changed, split by outcome (exhausted / unsolved / solved)."""
    out = {}
    for res in results:
        for it in res.get('items', []):
            if it['cond'] != 'SEQ': continue
            for r in it['rows']:
                if r['phase'] != 'learn': continue
                kind = 'exhausted' if r['exhausted'] else ('solved' if r['fit'] else 'unsolved')
                o = out.setdefault(kind, {'solves': 0, 'changed any': 0, 'by component': {}})
                o['solves'] += 1; o['changed any'] += bool(r['state_changed'])
                for c in r['state_changed']: o['by component'][c] = o['by component'].get(c, 0) + 1
    return out


def main():
    a = sys.argv[1:]; out = Path(a[0]).resolve(); out.mkdir(parents=True, exist_ok=True)
    opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    smoke = '--smoke' in a; workers = int(opt('--workers', 4)); n = int(opt('--sessions', 3 if smoke else 4))
    io = opt('--io', 'D:/automata-eval/ab1/dev9/io')
    arms = opt('--arms', ','.join(ARMS)).split(',')
    cfg = {'backend': opt('--backend', 'native'), 'budget': 'work', 'secs': 0.3 if smoke else 10.0, 'smoke': smoke, 'r': 4,
           'probe_n': 2000 if smoke else 20000, 'cpu': None, 'calib_thr': None, 'seed': 20261219, 'det_stream': None}
    if opt('--limits'): cfg['limits'] = opt('--limits')
    A, B = 'S0-S3:XYZW', 'S0-S3:ZWXY'
    sp = lambda name, cond, items: {'name': name, 'cond': cond, 'items': items, 'cfg': cfg, 'io': io, 'sessions': n,
                                    'dir': str(out / name)}
    chain = lambda arm, stream, upto, d: [{'arm': arm, 'stream': stream, 'si': i,
                                           'restore': None if (arm == 'FRESH' or i == 0) else f"{d}/ckpt/{arm}__{stream.replace(':', '_')}__r0/s{i - 1}.r0.pkl"}
                                          for i in range(upto)]
    T0 = time.time(); ctx = mp.get_context('spawn')
    phase1 = [sp(f'SEQ-{arm}', 'SEQ', chain(arm, A, n, str(out / f'SEQ-{arm}'))) for arm in arms]
    with ctx.Pool(workers, maxtasksperchild=1) as pool:
        res1 = pool.map(run_spec, phase1, chunksize=1)
    print('phase 1 done', round(time.time() - T0), 's', [r.get('error', 'ok')[:200] for r in res1], flush=True)
    seqck = lambda arm, i: None if (arm == 'FRESH' or i == 0) else str(out / f'SEQ-{arm}' / 'ckpt' / f"{arm}__{A.replace(':', '_')}__r0" / f's{i - 1}.r0.pkl')
    last = n - 1; phase2 = []
    for j, arm in enumerate(arms):
        other = arms[(j + 1) % len(arms)]
        for i in range(1, n):
            phase2.append(sp(f'FRESH-{arm}-s{i}', 'FRESH', [{'arm': arm, 'stream': A, 'si': i, 'restore': seqck(arm, i), 'target': True}]))
        d = str(out / f'UNREL-{arm}')
        phase2.append(sp(f'UNREL-{arm}', 'UNREL', chain(other, B, 2, d) + [{'arm': arm, 'stream': A, 'si': last, 'restore': seqck(arm, last), 'target': True}]))
        d = str(out / f'DIFF-{arm}')
        phase2.append(sp(f'DIFF-{arm}', 'DIFF', chain(other, A, last, d) + [{'arm': arm, 'stream': A, 'si': last, 'restore': seqck(arm, last), 'target': True}]))
    with ctx.Pool(workers, maxtasksperchild=1) as pool:
        res2 = pool.map(run_spec, phase2, chunksize=1)
    results = res1 + res2
    errors = [r for r in results if 'error' in r]
    table, bad = compare(results)
    from rei import runinfo
    summary = {'run': runinfo.static(), 'applied': {r['name']: r.get('applied') for r in results}, 'smoke': smoke, 'secs': cfg['secs'], 'sessions': n, 'arms': arms, 'specs': len(results), 'spec errors': len(errors),
               'session errors': sum(not it['ok'] for r in results for it in r.get('items', [])),
               'compared groups': len(table), 'differing groups': len(bad), 'differing (first 10)': bad[:10],
               'over-allowance accepted solves': sum(r['accepted'] and r['overshoot_units'] > 0 for x in results for it in x.get('items', []) for r in it['rows']),
               'learn-phase state changes by outcome (SEQ)': learning_on_exhaustion(results),
               'wall s': round(time.time() - T0)}
    (out / 'results.json').write_text(json.dumps(results)); (out / 'summary.json').write_text(json.dumps(summary, indent=1))
    for e in errors: print('ERROR', e['name'], e['error'][-1500:])
    print(json.dumps({k: v for k, v in summary.items() if k not in ('differing (first 10)', 'run', 'applied')}, indent=1)); print('differing:', json.dumps(bad[:5]))
    print('GATE 0:', 'PASSED' if not bad and not errors and summary['session errors'] == 0 and summary['over-allowance accepted solves'] == 0 else 'FAILED')


if __name__ == '__main__':
    main()
