"""CTX-1b determinism diagnosis (labelled DIAGNOSTIC; spent F material; counts, hashes and code locations only).

Replays a worker process history from the CTX-1b records in ONE process, exactly as `run.py` workers do (same backend
setup, warm-up, do_task), and records per-task work for the target session: budget-counter deltas, exhaustion, the
virtual seconds spent and at return, and the program hash. With --trace K, every charge event inside target task K is
logged with its counter, amount and calling code location.

    python -I diag/replay.py OUT.json --cond COND --target ARM:STREAM:REP:SI [--history ARM:STREAM:REP:SI,...] [--trace K]

COND: normal | nomemo (MEMO_CONCEPTS off). History sessions run before the target in the same process; restores come
from the CTX-1b checkpoints (shard of the target's replicate unless the item names its own).
"""
import json, os, sys, tempfile, time, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent; X = HERE.parent; ROOT = X.parents[1]
sys.path.insert(0, str(ROOT))
import importlib.util
_spec = importlib.util.spec_from_file_location('ctx1b_run', X / 'run.py'); R = importlib.util.module_from_spec(_spec)
_argv = sys.argv; sys.argv = [sys.argv[0]]; _spec.loader.exec_module(R); sys.argv = _argv

FULL = Path('D:/automata-eval/ctx1b-full'); IO = 'D:/automata-eval/ctx1b/io'
BUDGET = ('generated', 'executed', 'visits_logical', 'executions', 'witness_ops', 'structural', 'retrieval')
KEEP = BUDGET + ('exhausted', 'memo_hits', 'memo_saved_executions', 'exec_native', 'exec_python', 'visits_actual')


def opt(k, d=None):
    a = sys.argv; return a[a.index(k) + 1] if k in a else d


def streams():
    s = json.loads((FULL / 'streams.json').read_text())
    for v in s.values():
        for x in v: x['path'] = os.path.join(IO, os.path.basename(x['path']))
    return s


def shard_of(arm, stream, rep):
    for d in FULL.glob('shard-*'):
        if (d / 'ckpt' / f"{arm}__{R.safe(stream)}__r{rep}").exists() or \
                any(j['id'] == f"{arm}__{R.safe(stream)}__r{rep}" for j in json.loads((d / 'config.json').read_text())['shard jobs']):
            return d
    raise SystemExit(f'no shard for {arm} {stream} r{rep}')


def make(item, S, tmp):
    arm, stream, rep, si = item.split(':')[0], ':'.join(item.split(':')[1:3]), int(item.split(':')[3]), int(item.split(':')[4])
    job = {'arm': arm, 'stream': stream, 'rep': rep, 'id': f'{arm}__{R.safe(stream)}__r{rep}'}
    sh = shard_of(arm, stream, rep)
    restore = None if (arm == 'FRESH' or si == 0) else {'si': si - 1, 'run': 0, 'path': str(sh / 'ckpt' / job['id'] / f's{si - 1}.r0.pkl')}
    t = R.make_task(CFG, Path(tmp), job, S, si, 0, restore)
    t['queue_pos'] = 0
    return t


class Probe:
    """Per-task boundaries from the strict allowance: work_mode's solve sets meter.limit = seconds() + secs at the start of
    each solve and None at the end (pool builds suspend and restore the same value)."""

    def __init__(self, trace_k=None):
        self.tasks, self.cur, self.trace_k, self.events, self.on = [], None, trace_k, [], False


P = Probe()
METERS = []


def install_meter(trace_k):
    import rei.work as W
    base = W.Meter

    class TMeter(base):
        def __init__(self, *a, **k):
            object.__setattr__(self, '_lim', None); super().__init__(*a, **k); METERS.append(self)

        @property
        def limit(self): return self._lim

        @limit.setter
        def limit(self, v):
            if v is not None and self._lim is None and (P.cur is None or abs(P.cur['limit'] - v) > 1e-12):
                if P.cur is not None: P.tasks.append(P.cur)
                P.cur = {'limit': v, 'start_s': self.seconds(), 'c0': {k: self.c[k] for k in KEEP}}
                P.on = (trace_k is not None and len(P.tasks) == trace_k)
            elif v is None and P.cur is not None and 'end_s' not in P.cur:
                P.cur['end_s'] = self.seconds(); P.cur['d'] = {k: self.c[k] - P.cur['c0'][k] for k in KEEP}
                P.on = False
            object.__setattr__(self, '_lim', v)

        def charge(self, k, n=1):
            if P.on:
                f = sys._getframe(1); locs = []
                depth = int(os.environ.get('DIAG_DEPTH', '4'))
                if self.seconds() - P.cur['start_s'] < float(os.environ.get('DIAG_FROM', '0')): base.charge(self, k, n); return
                while f is not None and len(locs) < depth:
                    fn = f.f_code.co_filename
                    if 'work.py' not in fn or f.f_code.co_name not in ('charge', 'logging_charge', '<lambda>'):
                        locs.append(f'{os.path.basename(fn)}:{f.f_lineno}:{f.f_code.co_name}')
                    f = f.f_back
                P.events.append((k, n, round(self.seconds(), 9), '|'.join(locs)))
            base.charge(self, k, n)
    W.Meter = TMeter


def main():
    global CFG
    out = Path(sys.argv[1]); cond = opt('--cond', 'normal'); trace_k = opt('--trace'); trace_k = int(trace_k) if trace_k else None
    CFG = json.loads((FULL / 'shard-0-of-4' / 'config.json').read_text())['cfg']
    if '--smoke' in sys.argv: CFG.update(smoke=True, secs=0.3, probe_n=2000)      # harness plumbing check only
    S = streams()
    from rei import engine  # noqa: F401
    import rei.native_exec  # noqa: F401
    from rei import bench, solver
    from rei.solver import warm_process
    import rei.work as W
    from rei.native_enum import NativeEnumerator
    solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = (cond != 'nomemo')
    counters = R.Counters(); counters.install()
    warm_process(1.0); bench.probe(2000)
    install_meter(trace_k)
    hist = [h for h in (opt('--history') or '').split(',') if h]
    res = {'cond': cond, 'target': opt('--target'), 'history': hist, 'sessions': []}
    with tempfile.TemporaryDirectory() as tmp:
        for item in hist + [opt('--target')]:
            is_t = item == opt('--target')
            P.tasks, P.cur, P.events = [], None, []
            t = make(item, S, tmp); T0 = time.time()
            msg = R.do_task(t, CFG, counters, 0, None)
            if P.cur is not None: P.tasks.append(P.cur)
            rec = json.loads(Path(t['record_out']).read_text())
            rows = [(r['phase'], r['task'], r['fit'], r['hidden_ok'], r['prog']) for r in rec['rows']]
            ent = {'item': item, 'ok': msg.get('ok'), 'wall': round(time.time() - T0, 1), 'work': rec['work'],
                   'fingerprint_end_det': rec.get('fingerprint_end_det'), 'memo_size': len(W._CONCEPT_MEMO)}
            if is_t:
                ent['tasks'] = [{'row': rows[i] if i < len(rows) else None, 'spent': round(x.get('end_s', 0) - x['start_s'], 9),
                                 'd': x.get('d')} for i, x in enumerate(P.tasks)]
                if trace_k is not None: ent['trace'] = P.events
                ent['solves'] = list(getattr(METERS[-1], 'solves', []))   # v6 per-solve records (exact)
            res['sessions'].append(ent)
            print(item, 'done', ent['wall'], 's; memo', ent['memo_size'], flush=True)
    out.write_text(json.dumps(res))


if __name__ == '__main__':
    try: main()
    except BaseException: traceback.print_exc(); sys.exit(1)
