"""CTX-1b: does contextual procedural memory help, under matched and measured machine conditions? (see PLAN.md, draft)

    python -I run.py OUT_DIR --streams STREAMS.json [--secs 10] [--reps 2] [--workers 8] [--cpu "EPYC 9654"]
                     [--calib-thr THR] [--probe-n 20000] [--shard i/n] [--smoke] [--only-arms A,B] [--max-sessions N]
                     [--exclude-ids OVERLAP.json] [--seed S] [--r 4]
    python -I run.py OUT_DIR --dev-streams DEV_IO_DIR ...      two small dev streams from S0-S3 (tuned-on; smoke only)
    python -I run.py OUT_DIR --make-streams IO_DIR            write OUT_DIR/streams.json (the 4 CTX-1b streams; paths
                                                              only, the io files are never opened)
    python -I run.py OUT_DIR --rerun-flagged [--shard i/n] [--workers 8]
                     [--extra-flags FLAGS.json [--only-forced]]  testing aid: force flags ([{arm, stream, rep, si}])
    python -I run.py OUT_DIR --merge [--exclude-ids OVERLAP.json]    combine OUT_DIR/shard-*-of-*/ and summarize

Arms (rei/context.py modes: vocab / recall scope / activation; r = 4):
  FRESH            a NEW REI per session (local / session / none), inside the same long-lived warmed worker process
  LOCAL            local / session / none        baseline for the knowledge question
  LOCAL+MEM        local / all / none            memory with direct recall, no activation
  LOCAL+MEM+ACT    local / all / act (r)         PRIMARY (P)
  LOCAL+MEM+RAND   local / all / rand (r)        size-matched control for relevance
Session protocol (CARRY-1, strict exams): returning identity -> COLD START of its L1-L3 (each task in its own
Rei.exam()); LEARNING L0 -> L2 with consolidation after each level; EVALUATION of L3 + controls (each task in its own
exam). 5-component state fingerprints before / after every exam task must be equal.

Execution (docs/methodology.md, "Benchmarking standard"):
  - one job = (arm, stream, replicate) = an 8-session chain. Jobs never live in one process: after every session the
    job's REI is CHECKPOINTED (pickle of the Rei object; the solver has no snapshot API for experimental forks, and a
    pickle round-trip preserves its whole state, verified by the 5-component fingerprint at every restore).
  - W long-lived worker processes, one per physical core, pinned (bench.plan_affinity(W, 'physical')); on machines
    without affinity support (Windows) unpinned. Each worker is warmed once (warm_process) and runs many sessions.
  - SESSION LOCKSTEP: wave k = session k of every job of this shard. Wave k+1 starts only after every task of wave k
    has finished. Within a wave the tasks are queued in a seeded, blocked random order (blocks = one (stream, rep)
    unit with its arms shuffled; block order shuffled) and pulled by whichever pinned worker is free, so arms are
    spread evenly over time and randomized to cores. The core of every session is recorded.
  - a worker restores the job's checkpoint from session k-1 (FRESH and session 0: a new REI), probes (bench.probe),
    runs the session, probes again and writes the next checkpoint plus a session record.
  - flags (outcome-blind, from probes and clocks only): probe deviation > 10 % from the calibration median
    (--calib-thr; without it, from this shard's own probe median, and the summary says so), session CPU/wall < 0.9,
    steal > 5 %. --rerun-flagged restores the checkpoint BEFORE the earliest flagged session of each chain job and
    reruns that session and every later one (FRESH: only the flagged session, since nothing is carried). Both runs
    are kept; the trajectory used is the latest run of each session.
  - --shard i/n: a deterministic partition of (stream, rep) units, so every shard holds every arm equally; when n
    divides the number of streams, the two replicates of a stream go to different shards.
Outputs (OUT_DIR/shard-i-of-n/): config.json, sessions/<job>/s<k>.r<run>.json (rows, checks, probes, clocks),
ckpt/<job>/s<k>.r<run>.pkl (REI state; CONTAINS VISIBLE CASES of the material: keep outside git), waves.jsonl,
flags.json. --merge writes OUT_DIR/results.json and OUT_DIR/summary.json.
"""
import gc, hashlib, importlib.util, json, math, os, pickle, queue, random, re, statistics as S, sys, time, traceback
import weakref
from multiprocessing import get_context
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
# CARRY-1's runner (load, fingerprint, caches, _h) under its own module name: our file is also called run.py
_spec = importlib.util.spec_from_file_location('carry1_run', ROOT / 'experiments' / 'CARRY-1-carryover' / 'run.py')
C1 = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(C1)

ARMS = {'FRESH': ('local', 'session', 'none'), 'LOCAL': ('local', 'session', 'none'),
        'LOCAL+MEM': ('local', 'all', 'none'), 'LOCAL+MEM+ACT': ('local', 'all', 'act'),
        'LOCAL+MEM+RAND': ('local', 'all', 'rand')}
PRIMARY = 'LOCAL+MEM+ACT'
CONTRASTS = {'P - LOCAL': (PRIMARY, 'LOCAL'), 'P - RAND': (PRIMARY, 'LOCAL+MEM+RAND'),
             'P - (LOCAL+MEM)': (PRIMARY, 'LOCAL+MEM'), 'P - FRESH': (PRIMARY, 'FRESH'), 'LOCAL - FRESH': ('LOCAL', 'FRESH')}
COMPONENTS = ('witness statistics', 'other engine state', 'procedural store', 'vocabulary / library', 'other solver state')
PATTERN = ('XA', 'YA', 'ZA', 'XB', 'WA', 'YB', 'ZB', 'WB')        # PLAN.md: 4 returning sessions per stream
DEFAULT_SETS = (('F0', 'F1', 'F2', 'F3'), ('F4', 'F5', 'F6', 'F7'))
DEV_SETS = (('S0', 'S1', 'S2', 'S3'),)
# Second order of each set: the reversal, so the family that opens one stream is the last new context (WA) of the other.
# Open for the requester (PLAN.md only says "permutes X, Y, Z, W"); 'ZWXY' would balance return lags instead.
DEFAULT_ORDERS = ('XYZW', 'ZWXY')                     # Astra 2026-12-19: ZWXY balances return distances (3/4, 4/3)
FLAG_CRIT = {'probe_deviation': 0.10, 'cpu_per_wall': 0.90, 'steal': 0.05}     # adopted standard (methodology.md 4)

# ------------------------------------------------------------------------------------------------------------------
# FROZEN decision rule (PLAN.md "Frozen decision rule", 2026-12-19; Astra's decisions). Primary analysis: replicate 0 of
# every stream (16 returning, 12 new-context blocks per contrast); the determinism replicate is an integrity check only.
DRAFT_RULE = {'status': 'FROZEN 2026-12-19',
              'returning_min_positive_families': 5,    # rule 1 (with sum > 0 and wins > losses): of 8 families
              'new_context_allowance_per_block': 0.25, # rule 2: sum over new-context blocks >= -0.25 x blocks (12 blocks: -3)
              'control_margin_per_stream': 2.0,        # rule 3: P controls >= LOCAL controls - 2, per stream (mean)
              'manipulation_min_fraction': 0.5,        # rule 4: ACT and RAND activated sets differ on >= 50 % of eligible
                                                       #         paired tasks (both arms activated >= 1 memory)
              'task_spend_bound': 0.05}                # integrity: per-task virtual spend <= allowance + one enumeration batch


# ------------------------------------------------------------------------------------------------------------ streams
def make_streams(io_dir, sets=DEFAULT_SETS, orders=DEFAULT_ORDERS):
    """The CTX-1b streams: for every family set and every order, the pattern XA YA ZA XB WA YB ZB WB. An order is a
    permutation of 'XYZW' naming, for the roles X, Y, Z, W in turn, which position of the set plays it ('WZYX': X is
    the set's 4th family). Builds paths only: the io files are never opened here."""
    streams = {}
    for fam in sets:
        for o in orders:
            assert sorted(o) == sorted('XYZW'), o
            role = {r: fam['XYZW'.index(o[j])] for j, r in enumerate('XYZW')}
            streams[f'{fam[0]}-{fam[-1]}:{o}'] = [
                {'name': role[p[0]] + p[1], 'identity': role[p[0]], 'path': os.path.join(str(io_dir), f'{role[p[0]]}{p[1]}-io.json')}
                for p in PATTERN]
    return streams


def block_types(sessions):
    """'first' | 'new' (an A session after the first) | 'returning' (the identity was seen earlier in the stream)."""
    seen, out = set(), []
    for i, s in enumerate(sessions):
        out.append('first' if i == 0 else ('returning' if s['identity'] in seen else 'new')); seen.add(s['identity'])
    return out


def safe(x):
    return re.sub(r'[^A-Za-z0-9+.-]', '_', x)


def design_jobs(streams, reps, arms, det=None):
    """Primary jobs: replicates 0..reps-1 of every stream. det: one stream replicated once more (replicate `reps`) for
    every arm, an integrity check under deterministic budgets, excluded from the primary analysis."""
    jobs = [{'arm': a, 'stream': st, 'rep': k, 'id': f'{a}__{safe(st)}__r{k}'} for k in range(reps) for st in streams for a in arms]
    if det:
        assert det in streams, f'determinism stream {det} not in the design'
        jobs += [{'arm': a, 'stream': det, 'rep': reps, 'id': f'{a}__{safe(det)}__r{reps}', 'determinism': True} for a in arms]
    return jobs


def shard_partition(streams, reps, n, det=None):
    """(stream, rep) units -> shard index. Every unit carries all arms, so every shard holds every arm equally. If n
    divides the number of streams: shard = (stream index + rep) mod n, so a stream's replicates run on different
    machines (the replicate-pair SE then includes machine-to-machine variation); otherwise round-robin."""
    names = list(streams); out = {}
    for k in range(reps):
        for si, st in enumerate(names):
            idx = k * len(names) + si
            out[(st, k)] = (si + k) % n if len(names) % n == 0 else idx % n
    if det:                                    # the determinism replicate runs on a different machine than its primary
        out[(det, reps)] = (out[(det, reps - 1)] + 1) % n if n > 1 else 0
    return out


def blocked_order(tasks, rng):
    """Queue order inside one wave: blocks = one (stream, rep) unit with its arms shuffled; the block order shuffled."""
    units = {}
    for t in tasks: units.setdefault((t['stream'], t['rep']), []).append(t)
    keys = sorted(units); rng.shuffle(keys); out = []
    for u in keys:
        b = sorted(units[u], key=lambda t: t['arm']); rng.shuffle(b); out += b
    return out


# -------------------------------------------------------------------------------------------- counters (measurement)
class Counters:
    """Realized computation without touching engine files: candidates tried (Enumerator.n summed over every enumerator
    of the process, all subclasses) and backward operations (backward.Backward.ops). Live objects are tracked in weak
    sets; a collected object adds its count in __del__. snapshot() deltas around a task give the task's work. Cost: one
    wrapper call per enumerator / backward-search construction, nothing per candidate. Approximate where a subclass
    tries candidates without incrementing n."""

    def __init__(self):
        self.dead = [0, 0]; self.live = (weakref.WeakSet(), weakref.WeakSet()); self.installed = False

    def install(self):
        from exnihilo import backward, search
        for i, (cls, attr) in enumerate(((search.Enumerator, 'n'), (backward.Backward, 'ops'))):
            orig, live = cls.__init__, self.live[i]

            def init(obj, *a, _orig=orig, _live=live, **k):
                _orig(obj, *a, **k); _live.add(obj)

            def fin(obj, _i=i, _attr=attr):
                self.dead[_i] += getattr(obj, _attr, 0) or 0
            cls.__init__, cls.__del__ = init, fin
        self.installed = True

    def snapshot(self):
        if not self.installed: return (0, 0)
        return tuple(self.dead[i] + sum(getattr(o, a, 0) or 0 for o in list(self.live[i])) for i, a in ((0, 'n'), (1, 'ops')))


# ------------------------------------------------------------------------------------------------- REI and sessions
def new_rei(arm, cfg):
    from rei.solver import Rei
    from rei import context as CX
    v, sc, ac = ARMS[arm]
    return CX.configure(Rei(), v, sc, ac, cfg['r'])


_WALL_KEYS = ('time', 'created', 'at', 'born')


def _no_wall(o):
    """State with write-only wall-clock audit stamps removed (floats in epoch range under time/created/at/born; nothing
    reads them back: the engine's consumed 'born' fields are integer trial counters)."""
    if isinstance(o, dict):
        return {k: _no_wall(v) for k, v in o.items()
                if not (k in _WALL_KEYS and isinstance(v, float) and 1e9 < v < 1e10)}
    if isinstance(o, (list, tuple)): return type(o)(_no_wall(v) for v in o)
    return o


def det_fingerprint(rei):
    """The 5-component fingerprint with wall-clock audit stamps removed: what the determinism replicate must reproduce."""
    from exnihilo.lineage import full_hash
    fp = C1.fingerprint(rei)
    fp['other engine state'] = full_hash(_no_wall({k: v for k, v in rei.g.state.items() if k != 'witnesses'}))
    return fp


def save_ckpt(rei, path, meta):
    """Pickle of the whole Rei object (atomic write). meta carries the 5-component fingerprint for the restore check."""
    path = Path(path); path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix('.tmp')
    with open(tmp, 'wb') as f: pickle.dump({'version': 1, 'meta': meta, 'rei': rei}, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(tmp, path)


def load_ckpt(path):
    """Restore a checkpoint; returns (rei, meta, fingerprint_ok)."""
    from exnihilo import pulsar
    with open(path, 'rb') as f: d = pickle.load(f)
    pulsar.profile('accelerated')                    # process-wide setting that Rei() would make (unpickling skips it)
    rei = d['rei']; ok = C1.fingerprint(rei) == d['meta']['fingerprint']
    return rei, d['meta'], ok


def run_session(rei, s, si, stream, cfg, tag, counters=None, trace=None):
    """One session under the CTX-1 / CARRY-1 protocol with strict per-task exams, plus per-task clocks, timestamps,
    counters and CTX statistics. trace (optional list) receives (level, task index, program, via) of learned tasks."""
    from exnihilo.cosmos import dump
    from rei import bench
    from rei import context as CX
    from rei.solver import calls, language
    counters = counters or Counters()
    d = C1.load(s['path'], cfg['smoke']); returning = s['identity'] in {x['identity'] for x in stream[:si]}
    st0 = len(rei.ctx['stats'])
    rows, checks = [], {'exam tasks': 0, 'changed during exam': {}, 'caches at start': C1.caches(),
                        'witness hash at start': C1._h(rei.witness_stats()),
                        'recorded solution paths at start': len(rei.g.state['witnesses']['paths']),
                        'store at start': len(rei.ctx['store']), 'library at start': len(rei.library)}

    def attempt(t, phase, learn, ti):
        n0 = len(rei.ctx['stats']); c0 = counters.snapshot(); clk = bench.Clock(); ts = time.time()
        try: r = rei.solve(t, cfg['secs'])
        except Exception as e:  # noqa: BLE001
            r = {'program': None, 'via': f'error:{type(e).__name__}', 'ok': lambda c: False}
        tm = clk.stop(); te = time.time(); c1 = counters.snapshot()
        p = r['program']
        if learn and p is not None:
            rei.learn(t, p, r['via'], f"{s['name']}:{t['id']}")
            if trace is not None: trace.append((t['level'], ti, p, r['via']))
        st = rei.ctx['stats'][n0:]; st = st[-1] if st else {}
        rows.append({**tag, 'session': s['name'], 'identity': s['identity'], 'phase': phase, 'task': t['id'],
                     'level': t['level'], 'via': r['via'], 'fit': p is not None, 'wall': round(tm['wall'], 3),
                     'hidden_ok': bool(p is not None and r['ok'](t['hidden'])),
                     'cpu': round(tm['cpu'], 3), 'steal': tm['steal'], 't_start': round(ts, 3), 't_end': round(te, 3),
                     'cands': c1[0] - c0[0], 'bops': c1[1] - c0[1],
                     'recalled': bool(st.get('recalled')), 'W_search': st.get('W_search'), 'W_exec': st.get('W_exec'),
                     'activated': len(st.get('activated', [])), 'retrieval_s': st.get('retrieval_s'),
                     'recall_exec': (st.get('in_scope') or 0) * len(t['cases']), 'fuel_failures': st.get('fuel_failures', 0),
                     'used_activated': bool(p is not None and any(CX.is_mem(n) for n in calls(p))),
                     'prog': hashlib.sha256(dump(p).encode()).hexdigest()[:12] if p is not None else None})

    def exam(t, phase, ti):
        before = C1.fingerprint(rei)
        with rei.exam():                                             # ONE exam context per task
            attempt(t, phase, False, ti)
        after = C1.fingerprint(rei); checks['exam tasks'] += 1
        for k in before:
            if before[k] != after[k]: checks['changed during exam'][k] = checks['changed during exam'].get(k, 0) + 1

    tasks = list(enumerate(d['tasks']))
    with language():
        rei._load_memory()          # a new REI loads its preloaded memory corpus now, not inside its first (exam) task
        CX.set_session(rei, s['name'], s['identity'])
        if returning:
            for ti, t in [x for x in tasks if x[1]['level'] in (1, 2, 3)]: exam(t, 'cold', ti)
        for L in (0, 1, 2):
            for ti, t in [x for x in tasks if x[1]['level'] == L]: attempt(t, 'learn', True, ti)
            rei.consolidate()
        for ti, t in [x for x in tasks if x[1]['level'] in (3, 'control')]: exam(t, 'eval', ti)
    c = rei.ctx
    checks.update({'witness hash at end': C1._h(rei.witness_stats()), 'errors': dict(rei.errors),
                   'recorded solution paths at end': len(rei.g.state['witnesses']['paths']),
                   'store at end': len(c['store']), 'library at end': len(rei.library),
                   'vocabulary at end': len(c['vocab_of'].get(c['key'], [])), 'rejected (cumulative)': dict(c['rejected']),
                   'ctx stats': c['stats'][st0:], 'returning': returning})
    return rows, checks


# --------------------------------------------------------------------------------------------------------- workers
def worker_main(idx, cpus, cfg, task_q, result_q):
    """A long-lived worker: pin, check the CPU model, warm once, then run (job, session) tasks until told to stop."""
    try:
        from rei import engine  # noqa: F401
        import rei.native_exec  # noqa: F401  (clean-state capture of the validated originals, before any language())
        from rei import bench, solver
        from rei.solver import warm_process
        import rei.work as W
        if cfg.get('backend', 'native') == 'native':     # full native mode (WORK-1: A/B-equivalent to Python under work budgets)
            from rei.native_enum import NativeEnumerator
            solver.BIDIR_ENUMERATOR = NativeEnumerator; W.NATIVE_EXEC = True; W.MEMO_CONCEPTS = True
        else:
            solver.BIDIR_ENUMERATOR = None; W.NATIVE_EXEC = False; W.MEMO_CONCEPTS = False
        got = bench.pin(cpus)
        topo = bench.topology()
        model = bench.require_cpu(cfg['cpu'], topo) if cfg.get('cpu') else topo.get('cpu_model')
        counters = Counters(); counters.install()
        warm_process(1.0); bench.probe(2000)                          # warm-up, untimed
        result_q.put({'ready': idx, 'pid': os.getpid(), 'cpus': got, 'model': model})
    except BaseException:  # noqa: BLE001
        result_q.put({'fatal': idx, 'error': traceback.format_exc()}); return
    while True:
        task = task_q.get()
        if task is None: break
        try: msg = do_task(task, cfg, counters, idx, got)
        except BaseException:  # noqa: BLE001
            msg = {'key': task['key'], 'error': traceback.format_exc()}
        result_q.put(msg); gc.collect()


def do_task(task, cfg, counters, widx, cpus):
    from rei import bench
    T0 = time.time(); arm, si = task['arm'], task['si']; stream = task['sessions']; s = stream[si]
    if task['restore'] is None:
        rei, restored = new_rei(arm, cfg), None
    else:
        rei, meta, ok = load_ckpt(task['restore']['path'])
        assert meta['job'] == task['job'] and meta['si'] == task['restore']['si'], 'wrong checkpoint'
        restored = dict(task['restore'], fingerprint_ok=ok)
    fp0 = C1.fingerprint(rei)
    pb = bench.probe(cfg['probe_n'])
    clk = bench.Clock(); ts = time.time()
    tag = {'arm': arm, 'stream': task['stream'], 'rep': task['rep'], 'si': si, 'run': task['run']}
    work = None
    if cfg.get('budget', 'work') == 'work':        # primary: deterministic work allowance per task (rei/work.py)
        from rei.work import Meter, work_mode
        meter = Meter(); spends = []

        def _spend(t, secs, _r=rei):             # per-solve virtual spend (integrity: the strict allowance held)
            s0 = meter.seconds()
            try: return type(_r).solve(_r, t, secs)
            finally: spends.append(meter.seconds() - s0)
        rei.solve = _spend
        try:
            with work_mode(meter):
                rows, checks = run_session(rei, s, si, stream, cfg, tag, counters)
        finally:
            del rei.solve                        # never pickled into the checkpoint
        work = dict(meter.snapshot(), task_spend_max=max(spends) if spends else 0.0,
                    task_spend_violations=sum(x > cfg['secs'] + DRAFT_RULE['task_spend_bound'] for x in spends), solves=len(spends))
    else:
        rows, checks = run_session(rei, s, si, stream, cfg, tag, counters)
    te = time.time(); clock = clk.stop()
    pa = bench.probe(cfg['probe_n'])
    fp1 = C1.fingerprint(rei)
    if arm != 'FRESH':
        save_ckpt(rei, task['ckpt_out'], {'job': task['job'], 'si': si, 'run': task['run'], 'fingerprint': fp1})
    rec = {k: task[k] for k in ('key', 'job', 'arm', 'stream', 'rep', 'si', 'run')}
    rec['work'] = work
    rec.update({'session': s['name'], 'identity': s['identity'], 'wave': si, 'queue_pos': task['queue_pos'],
                'worker': widx, 'cpus': cpus, 'pid': os.getpid(), 'restored_from': restored,
                'fingerprint_start': fp0, 'fingerprint_end': fp1, 'fingerprint_end_det': det_fingerprint(rei), 'probe_before': pb, 'probe_after': pa, 'clock': clock,
                't_task_start': T0, 't_session_start': ts, 't_session_end': te, 't_task_end': time.time(),
                'rows': rows, 'checks': checks})
    p = Path(task['record_out']); p.parent.mkdir(parents=True, exist_ok=True); tmp = p.with_suffix('.tmp')
    tmp.write_text(json.dumps(rec, default=str)); os.replace(tmp, p)
    del rei
    return {'key': task['key'], 'ok': True, 'worker': widx}


def run_waves(shard_dir, cfg, tasks_by_wave, workers, topo, run_id):
    """Session lockstep over persistent pinned workers. Tasks whose record exists are skipped (resume)."""
    from rei import bench
    mode = 'physical' if topo.get('cpus') and topo.get('affinity_supported') else 'none'
    plan = bench.plan_affinity(workers, mode, topo)
    ctx = get_context('spawn'); task_q, result_q = ctx.Queue(), ctx.Queue()
    procs = [ctx.Process(target=worker_main, args=(i, plan[i], cfg, task_q, result_q)) for i in range(workers)]
    for p in procs: p.start()
    log = Path(shard_dir) / 'waves.jsonl'

    def get():
        while True:
            try: return result_q.get(timeout=20)
            except queue.Empty:
                dead = [i for i, p in enumerate(procs) if not p.is_alive()]
                if dead: raise RuntimeError(f'worker(s) {dead} died')
    try:
        ready = {}
        while len(ready) < workers:
            m = get()
            if 'fatal' in m: raise RuntimeError(f"worker {m['fatal']} failed to start:\n{m['error']}")
            ready[m['ready']] = m
        with open(log, 'a') as f:
            f.write(json.dumps({'run': run_id, 'event': 'workers ready', 'affinity mode': mode, 'workers': ready,
                                'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}) + '\n')
        for k in sorted(tasks_by_wave):
            todo = [t for t in tasks_by_wave[k] if not Path(t['record_out']).exists()]
            order = blocked_order(todo, random.Random(cfg['seed'] * 1000003 + run_id * 1009 + k))
            for i, t in enumerate(order): t['queue_pos'] = i; task_q.put(t)
            t0, got = time.time(), {}
            while len(got) < len(order):
                m = get()
                if 'error' in m: raise RuntimeError(f"task {m['key']} failed:\n{m['error']}")
                got[m['key']] = m['worker']
            with open(log, 'a') as f:
                f.write(json.dumps({'run': run_id, 'wave': k, 'start': t0, 'end': time.time(), 'tasks': len(order),
                                    'skipped (resumed)': len(tasks_by_wave[k]) - len(order),
                                    'order': [t['key'] for t in order], 'worker of': got}) + '\n')
            print(f'run {run_id} wave {k}: {len(order)} sessions in {time.time() - t0:.0f} s', flush=True)
    finally:
        for _ in procs: task_q.put(None)
        for p in procs: p.join(timeout=60)
        for p in procs:
            if p.is_alive(): p.terminate()


# ------------------------------------------------------------------------------------------ records, flags, planning
def rec_path(shard_dir, job, si, run):
    return Path(shard_dir) / 'sessions' / job / f's{si}.r{run}.json'


def ckpt_path(cfg, shard_dir, job, si, run):
    base = Path(cfg['ckpt_dir']) / Path(shard_dir).name if cfg.get('ckpt_dir') else Path(shard_dir) / 'ckpt'
    return base / job / f's{si}.r{run}.pkl'


def load_records(shard_dir):
    out = []
    for p in sorted((Path(shard_dir) / 'sessions').glob('*/s*.r*.json')):
        out.append(json.loads(p.read_text()))
    return out


def valid_records(records):
    """The trajectory used: for every (job, session), the record of the latest run."""
    best = {}
    for r in records:
        k = (r['job'], r['si'])
        if k not in best or r['run'] > best[k]['run']: best[k] = r
    return best


def probe_threshold(cfg, records):
    if cfg.get('calib_thr'): return float(cfg['calib_thr']), 'calibration median (--calib-thr)'
    thr = [p['throughput'] for r in records for p in (r['probe_before'], r['probe_after']) if p.get('throughput')]
    return (S.median(thr), 'this shard\'s own probe median (no --calib-thr given)') if thr else (None, 'no probes')


def session_flags(rec, thr):
    """Outcome-blind validity flags of one session (methodology.md 4): probes, CPU/wall and steal only."""
    why = []
    for nm in ('probe_before', 'probe_after'):
        t = rec[nm].get('throughput')
        if thr and t and abs(t / thr - 1) > FLAG_CRIT['probe_deviation']: why.append(f'{nm} deviates {t / thr - 1:+.1%}')
    c = rec['clock']
    if c.get('cpu_per_wall') is not None and c['cpu_per_wall'] < FLAG_CRIT['cpu_per_wall']:
        why.append(f"cpu/wall {c['cpu_per_wall']:.2f}")
    if c.get('steal') is not None and c['steal'] > FLAG_CRIT['steal']: why.append(f"steal {c['steal']:.1%}")
    return why


def resolve_extra(records, extra):
    """Testing aid (--extra-flags): [{arm, stream, rep, si} or {job, si}] -> the key of the CURRENT record of each
    session. Stored by record key, so a forced flag never moves to the rerun that replaces the record."""
    valid = valid_records(records); keys = []
    for e in extra:
        job = e.get('job') or f"{e['arm']}__{safe(e['stream'])}__r{e['rep']}"
        r = valid.get((job, int(e['si'])))
        if r is None: raise SystemExit(f'--extra-flags: no record for {job} session {e["si"]}')
        keys.append(r['key'])
    return keys


def compute_flags(cfg, records, forced=()):
    thr, src = probe_threshold(cfg, records)
    flags = {r['key']: session_flags(r, thr) for r in records}
    for k in forced:
        if k in flags: flags[k] = flags[k] + ['forced (--extra-flags; testing only)']
    return {'threshold': thr, 'threshold source': src, 'criteria': FLAG_CRIT, 'flags': flags, 'forced': list(forced)}


def forced_keys(shard_dir):
    p = Path(shard_dir) / 'forced-flags.json'
    return json.loads(p.read_text()) if p.exists() else []


def make_task(cfg, shard_dir, job, streams, si, run, restore):
    return {'key': f"{job['id']}/s{si}.r{run}", 'job': job['id'], 'arm': job['arm'], 'stream': job['stream'],
            'rep': job['rep'], 'si': si, 'run': run, 'sessions': streams[job['stream']], 'restore': restore,
            'ckpt_out': str(ckpt_path(cfg, shard_dir, job['id'], si, run)),
            'record_out': str(rec_path(shard_dir, job['id'], si, run))}


def plan_main(cfg, shard_dir, jobs, streams):
    n = min(len(v) for v in streams.values()); out = {}
    for si in range(n):
        for j in jobs:
            restore = None if (j['arm'] == 'FRESH' or si == 0) else \
                {'si': si - 1, 'run': 0, 'path': str(ckpt_path(cfg, shard_dir, j['id'], si - 1, 0))}
            out.setdefault(si, []).append(make_task(cfg, shard_dir, j, streams, si, 0, restore))
    return out


def plan_rerun(cfg, shard_dir, jobs, streams, records, flags, run):
    """Chain arms: from the earliest flagged CURRENT session, restore the checkpoint before it and rerun it and every
    later session. FRESH: rerun each flagged session alone (nothing is carried between its sessions)."""
    valid = valid_records(records); n = min(len(v) for v in streams.values()); out, starts = {}, {}
    for j in jobs:
        bad = [si for si in range(n) if (j['id'], si) in valid and flags[valid[(j['id'], si)]['key']]]
        if not bad: continue
        todo = bad if j['arm'] == 'FRESH' else list(range(min(bad), n))
        starts[j['id']] = bad if j['arm'] == 'FRESH' else min(bad)
        for si in todo:
            if j['arm'] == 'FRESH' or si == 0: restore = None
            elif si == min(bad):
                prev = valid[(j['id'], si - 1)]['run']
                restore = {'si': si - 1, 'run': prev, 'path': str(ckpt_path(cfg, shard_dir, j['id'], si - 1, prev))}
            else: restore = {'si': si - 1, 'run': run, 'path': str(ckpt_path(cfg, shard_dir, j['id'], si - 1, run))}
            out.setdefault(si, []).append(make_task(cfg, shard_dir, j, streams, si, run, restore))
    return out, starts


# ----------------------------------------------------------------------------------------------------------- summary
def _ids(x):
    """Every string leaf of a JSON value (the overlap list's exact layout is not assumed). Dict keys count as ids only
    when their value is a scalar ({id: reason}); keys holding lists or dicts are taken as group names."""
    if isinstance(x, str): return {x}
    if isinstance(x, dict):
        return set().union(*[_ids(v) for v in x.values()], *[{k} for k, v in x.items() if not isinstance(v, (list, dict))]) if x else set()
    if isinstance(x, list): return set().union(*[_ids(v) for v in x]) if x else set()
    return set()


def _excluded(row, ex):
    return bool(ex) and (row['task'] in ex or f"{row['session']}:{row['task']}" in ex or f"{row['session']}/{row['task']}" in ex)


def score(rec, phases=('learn', 'eval'), levels=(1, 2, 3), ex=None):
    return sum(r['hidden_ok'] for r in rec['rows'] if r['phase'] in phases and r['level'] in levels and not _excluded(r, ex))


def _mean(v): return sum(v) / len(v) if v else None


def block_stats(diffs, ident):
    """diffs: {(stream, rep, si): d}. Blocks are the unit; tasks inside a block are never treated as independent.
    SE (replicate noise): blocks that differ only by replicate (same stream and session) give the run-to-run variance
    of a block difference (pooled sample variance over pairs); se = sqrt(pooled / n_blocks). SE (between pairs):
    sd of the replicate-pair means / sqrt(n_pairs), which also contains real block-to-block heterogeneity."""
    if not diffs: return {'blocks': 0}
    v = list(diffs.values()); fam, pairs = {}, {}
    for (st, rep, si), d in diffs.items():
        fam.setdefault(ident[(st, si)], []).append(d); pairs.setdefault((st, si), []).append(d)
    fm = {f: round(_mean(x), 3) for f, x in sorted(fam.items())}
    noise = [S.variance(x) for x in pairs.values() if len(x) >= 2]
    se_n = math.sqrt(_mean(noise) / len(v)) if noise else None
    pm = [_mean(x) for x in pairs.values()]
    se_b = S.stdev(pm) / math.sqrt(len(pm)) if len(pm) >= 2 else None
    mu = _mean(v)
    return {'blocks': len(v), 'sum': sum(v), 'mean': round(mu, 3), 'wins': sum(d > 0 for d in v),
            'losses': sum(d < 0 for d in v), 'ties': sum(d == 0 for d in v), 'family means': fm,
            'families positive': sum(x > 0 for x in fm.values()), 'families': len(fm),
            'se (replicate noise)': None if se_n is None else round(se_n, 3),
            'se (between replicate pairs)': None if se_b is None else round(se_b, 3),
            'mean / se (replicate noise)': None if not se_n else round(mu / se_n, 2), 'replicate pairs': len(noise)}


def summarize(valid, all_records, streams, reps, cfg, flags, ex=None, shard_runs=None):
    recs = list(valid.values())
    arms = [a for a in ARMS if any(r['arm'] == a for r in recs)]
    n = min(len(v) for v in streams.values())
    bt = {(st, i): t for st, ss in streams.items() for i, t in enumerate(block_types(ss)[:n])}
    ident = {(st, i): ss[i]['identity'] for st, ss in streams.items() for i in range(n)}
    R = {(r['arm'], r['stream'], r['rep'], r['si']): r for r in recs}
    out = {'arms': arms, 'streams': list(streams), 'replicates': reps, 'sessions per stream': n,
           'measure': 'L1-L3 hidden-valid solves, learning + evaluation phases (CTX-1 / CARRY-1); cold start separate'}

    # per arm: L1-L3 over sessions 2..n per stream and replicate
    pa = {}
    for a in arms:
        tab = {st: [sum(score(R[(a, st, k, i)]) for i in range(1, n) if (a, st, k, i) in R) for k in range(reps)] for st in streams}
        flat = [x for v in tab.values() for x in v]
        pa[a] = {'L1-L3 sessions 2-%d (per stream: replicates)' % n: tab, 'total (mean over stream x rep)': round(_mean(flat), 2),
                 'sd over stream x rep': round(S.stdev(flat), 2) if len(flat) > 1 else 0.0,
                 'cold starts (total)': sum(score(r, ('cold',)) for r in recs if r['arm'] == a),
                 'controls (total)': sum(score(r, ('eval',), ('control',)) for r in recs if r['arm'] == a),
                 'per session (stream -> rep -> [s1..sn])': {st: {k: [score(R[(a, st, k, i)]) if (a, st, k, i) in R else None
                                                                       for i in range(n)] for k in range(reps)} for st in streams}}
    out['per arm'] = pa

    # paired block analysis
    def diffs(x, y, kind, f):
        return {(st, k, i): f(R[(x, st, k, i)]) - f(R[(y, st, k, i)]) for st in streams for k in range(reps) for i in range(n)
                if bt[(st, i)] == kind and (x, st, k, i) in R and (y, st, k, i) in R}
    measures = {'L1-L3': lambda r: score(r), 'cold-start recurrence (L1-L3 cold)': lambda r: score(r, ('cold',))}
    pb = {}
    for name, (x, y) in CONTRASTS.items():
        if x not in arms or y not in arms: continue
        e = {'returning blocks': block_stats(diffs(x, y, 'returning', measures['L1-L3']), ident),
             'new-context blocks': block_stats(diffs(x, y, 'new', measures['L1-L3']), ident),
             'cold-start recurrence (returning blocks)': block_stats(diffs(x, y, 'returning', measures['cold-start recurrence (L1-L3 cold)']), ident)}
        ctl = {st: _mean([sum(score(R[(x, st, k, i)], ('eval',), ('control',)) - score(R[(y, st, k, i)], ('eval',), ('control',))
                              for i in range(n) if (x, st, k, i) in R and (y, st, k, i) in R) for k in range(reps)]) for st in streams}
        e['controls: mean difference per stream'] = {'per stream': ctl, 'mean over streams': round(_mean(list(ctl.values())), 3)}
        if ex:
            f_ex = lambda r: score(r, ex=ex)
            e['SENSITIVITY (overlap ids excluded)'] = {'returning blocks': block_stats(diffs(x, y, 'returning', f_ex), ident),
                                                       'new-context blocks': block_stats(diffs(x, y, 'new', f_ex), ident)}
        pb[name] = e
    out['paired block analysis'] = pb
    if ex:
        out['sensitivity: rows matched by the exclusion list'] = {
            'ids in list': len(ex), 'rows excluded (all arms, all phases)': sum(_excluded(r, ex) for x in recs for r in x['rows']),
            'distinct (session, task) matched': len({(r['session'], r['task']) for x in recs for r in x['rows'] if _excluded(r, ex)})}

    # realized computation, probes and machine conditions per arm
    comp = {}
    for a in arms:
        rs = [r for r in recs if r['arm'] == a]; rows = [x for r in rs for x in r['rows']]
        thr = [p['throughput'] for r in rs for p in (r['probe_before'], r['probe_after']) if p.get('throughput')]
        comp[a] = {'sessions': len(rs), 'task CPU s': round(sum(x['cpu'] for x in rows), 1),
                   'task wall s': round(sum(x['wall'] for x in rows), 1),
                   'session wall s': round(sum(r['clock']['wall'] for r in rs), 1),
                   'candidates tried': sum(x['cands'] for x in rows), 'backward operations': sum(x['bops'] for x in rows),
                   'recall executions': sum(x['recall_exec'] for x in rows),
                   'retrieval s': round(sum(x['retrieval_s'] or 0 for x in rows), 2),
                   'probe throughput (median)': round(S.median(thr)) if thr else None,
                   'session CPU/wall (median)': round(S.median([r['clock']['cpu_per_wall'] for r in rs if r['clock']['cpu_per_wall']]), 3) if rs else None,
                   'cores used (cpus: sessions)': _count(str(r['cpus']) for r in rs)}
    out['realized computation'] = comp

    # CTX mechanism statistics
    mech = {}
    for a in arms:
        rs = [r for r in recs if r['arm'] == a]; rows = [x for r in rs for x in r['rows']]
        last = [r for r in rs if r['si'] == n - 1]
        mech[a] = {'recalled (tasks)': sum(x['recalled'] for x in rows),
                   'mean W_search': round(_mean([x['W_search'] for x in rows if x['W_search'] is not None]) or 0, 2),
                   'mean W_exec': round(_mean([x['W_exec'] for x in rows if x['W_exec'] is not None]) or 0, 2),
                   'mean activated per task': round(_mean([x['activated'] for x in rows]) or 0, 2),
                   'solutions using an activated memory': sum(x['used_activated'] and x['fit'] for x in rows),
                   'fuel failures': sum(x['fuel_failures'] or 0 for x in rows),
                   'procedural store at end of last session (mean)': _mean([r['checks']['store at end'] for r in last]),
                   'library at end of last session (mean)': _mean([r['checks']['library at end'] for r in last]),
                   'recorded witness paths at session start (mean)': round(_mean([r['checks']['recorded solution paths at start'] for r in rs]) or 0, 2),
                   'recorded witness paths at session end (mean)': round(_mean([r['checks']['recorded solution paths at end'] for r in rs]) or 0, 2)}
    out['mechanism'] = mech
    if PRIMARY in arms and 'LOCAL+MEM+RAND' in arms:          # manipulation check (CTX-1): activated sets differ
        dif = tot = elig = dif_elig = only_a = only_b = neither = 0; card_a, card_b = [], []
        for st in streams:
            for k in range(reps):
                for i in range(n):
                    a_, b_ = R.get((PRIMARY, st, k, i)), R.get(('LOCAL+MEM+RAND', st, k, i))
                    if not a_ or not b_: continue
                    for sa, sb in zip(a_['checks']['ctx stats'], b_['checks']['ctx stats']):
                        na, nb_ = len(sa['activated']), len(sb['activated']); card_a.append(na); card_b.append(nb_)
                        if na or nb_: tot += 1; dif += set(sa['activated']) != set(sb['activated'])
                        if na and nb_: elig += 1; dif_elig += set(sa['activated']) != set(sb['activated'])
                        elif na: only_a += 1
                        elif nb_: only_b += 1
                        else: neither += 1
        out['manipulation: ACT vs RAND activated sets differ (tasks)'] = [dif, tot]
        out['manipulation (frozen rule 4)'] = {
            'eligible paired tasks (both arms activated >= 1)': elig, 'differing among eligible': dif_elig,
            'fraction differing (eligible)': round(dif_elig / elig, 4) if elig else None,
            'only ACT activated': only_a, 'only RAND activated': only_b, 'neither activated': neither,
            'mean activated per task (ACT, RAND)': [round(_mean(card_a) or 0, 3), round(_mean(card_b) or 0, 3)],
            'comparable opportunity (activation-cardinality means within 10 %)':
                (abs((_mean(card_a) or 0) - (_mean(card_b) or 0)) <= 0.1 * max(_mean(card_a) or 0, _mean(card_b) or 0, 1e-9))}

    # integrity and validity
    allr = all_records
    integ = {'exam tasks (current trajectory)': sum(r['checks']['exam tasks'] for r in recs),
             'state changed during an exam, by component (current trajectory; must be 0)':
                 {k: sum(r['checks']['changed during exam'].get(k, 0) for r in recs) for k in COMPONENTS},
             'state changed during an exam (all runs incl. superseded)': sum(sum(r['checks']['changed during exam'].values()) for r in allr),
             'restore fingerprint mismatches (all runs)': sum(1 for r in allr if r['restored_from'] and not r['restored_from']['fingerprint_ok']),
             'task errors': sum(str(x['via']).startswith('error') for r in recs for x in r['rows']),
             'soft errors (sessions with any)': sum(bool(r['checks']['errors']) for r in recs)}
    bad = []
    for r in recs:                                    # every chain session restored exactly the current previous state
        if r['arm'] == 'FRESH' or r['si'] == 0:
            if r['restored_from'] is not None: bad.append(r['key'])
        else:
            prev = valid.get((r['job'], r['si'] - 1))
            rf = r['restored_from']
            if not rf or not prev or rf['si'] != prev['si'] or rf['run'] != prev['run']: bad.append(r['key'])
    integ['trajectory inconsistencies (restored state is not the current previous session)'] = bad
    lock = []
    for (sh, run), rs in _group(allr, lambda r: (r.get('_shard'), r['run'])).items():
        by = _group(rs, lambda r: r['si']); ks = sorted(by)
        for k0, k1 in zip(ks, ks[1:]):
            if min(r['t_task_start'] for r in by[k1]) < max(r['t_task_end'] for r in by[k0]): lock.append([sh, run, k1])
    integ['lockstep violations (a wave started before the previous wave ended)'] = lock
    # determinism replicate: identical rows (incl. program hashes), budget counters and end-of-session state fingerprints
    det, BUDGET = cfg.get('det_stream'), ('generated', 'executed', 'visits_logical', 'executions', 'witness_ops', 'structural', 'retrieval', 'exhausted')
    det_info = None
    if det:
        rows_of = lambda r: [(x['session'], x['phase'], x['task'], x['via'], x['fit'], x['hidden_ok'], x.get('prog')) for x in r['rows']]
        pairs = diff = 0; differing = []
        for a in arms:
            for i in range(n):
                p0, p1 = R.get((a, det, 0, i)), R.get((a, det, reps, i))
                if not p0 or not p1: continue
                pairs += 1
                same = (rows_of(p0) == rows_of(p1) and {k: (p0['work'] or {}).get(k) for k in BUDGET} == {k: (p1['work'] or {}).get(k) for k in BUDGET}
                        and p0.get('fingerprint_end_det') is not None and p0['fingerprint_end_det'] == p1.get('fingerprint_end_det'))
                if not same: diff += 1; differing.append([a, i])
        det_info = {'stream': det, 'expected pairs': len(arms) * n, 'pairs present': pairs, 'differing': diff, 'differing (arm, session)': differing}
    integ['determinism replicate'] = det_info
    last_by_job = {}
    for r in recs:
        if r['si'] >= last_by_job.get(r['job'], {'si': -1})['si']: last_by_job[r['job']] = r
    missing_deps = sum((r['checks'].get('rejected (cumulative)') or {}).get('missing dependency', 0) for r in last_by_job.values())
    integ['integrity failures'] = {
        'exam state changes': sum(sum(r['checks']['changed during exam'].values()) for r in allr),
        'restore fingerprint mismatches': integ['restore fingerprint mismatches (all runs)'],
        'task errors': integ['task errors'], 'trajectory inconsistencies': len(bad), 'lockstep violations': len(lock),
        'budget violations (task spend > allowance + one batch)': sum((r['work'] or {}).get('task_spend_violations', 0) for r in recs),
        'missing dependencies (store rejections)': missing_deps,
        'determinism: missing pairs': (det_info['expected pairs'] - det_info['pairs present']) if det_info else 0,
        'determinism: differing pairs': det_info['differing'] if det_info else 0}
    fl = flags or {}
    cur_flagged = {r['key']: fl.get(r['key'], []) for r in recs}
    integ['validity flags'] = {
        'probe threshold': fl.get('threshold source'), 'sessions (current)': len(recs),
        'flagged (current)': sum(bool(v) for v in cur_flagged.values()),
        'flagged fraction (current)': round(sum(bool(v) for v in cur_flagged.values()) / max(1, len(recs)), 3),
        'flagged (all runs)': sum(bool(v) for v in fl.get('all', {}).values()) if fl.get('all') else None,
        'superseded session runs (kept)': len(allr) - len(recs),
        'flagged by arm (current)': {a: sum(bool(cur_flagged[r['key']]) for r in recs if r['arm'] == a) for a in arms},
        'reasons (current)': _count(w.split(' ')[0] for v in cur_flagged.values() for w in v)}
    out['integrity'] = integ
    out['FROZEN rule evaluation (frozen 2026-12-19)'] = draft_rule(out)
    out['FROZEN_RULE'] = DRAFT_RULE
    if shard_runs: out['shards'] = shard_runs
    return out


def _count(xs):
    d = {}
    for x in xs: d[x] = d.get(x, 0) + 1
    return d


def _group(xs, key):
    d = {}
    for x in xs: d.setdefault(key(x), []).append(x)
    return d


def draft_rule(summ):
    """Evaluates PLAN.md's draft rule with the DRAFT_RULE placeholders. Never a decision: numbers are fixed at the freeze."""
    pb = summ['paired block analysis']; D = DRAFT_RULE; out = {'status': D['status']}

    def rule1(e):
        r = e['returning blocks']
        if not r.get('blocks'): return None
        se = r['se (replicate noise)']
        return {'sum > 0': r['sum'] > 0, 'wins > losses': r['wins'] > r['losses'],
                'se (replicate noise; descriptive, 0 expected under work budgets)': se,
                'families positive >= min': r['families positive'] >= D['returning_min_positive_families']}
    if 'P - LOCAL' in pb:
        e = pb['P - LOCAL']; nb = e['new-context blocks']
        out['1 returning (P - LOCAL)'] = rule1(e)
        out['2 no harm on new contexts'] = ('no new-context blocks' if not nb.get('blocks')
                                            else nb['sum'] >= -D['new_context_allowance_per_block'] * nb['blocks'])
        out['2 detail'] = {'blocks': nb.get('blocks'), 'sum': nb.get('sum'),
                           'allowed minimum': -D['new_context_allowance_per_block'] * (nb.get('blocks') or 0)}
        out['3 no control degradation'] = e['controls: mean difference per stream']['mean over streams'] >= -D['control_margin_per_stream']
    m = summ.get('manipulation (frozen rule 4)') or {}
    out['4 manipulation check'] = (None if m.get('fraction differing (eligible)') is None
                                   else m['fraction differing (eligible)'] >= D['manipulation_min_fraction'])
    ig = summ['integrity']; fails = {k: v for k, v in ig.get('integrity failures', {}).items() if v}
    out['integrity (all must be 0)'] = ig.get('integrity failures'); out['integrity passed'] = not fails
    out['speed flags (informational under deterministic work budgets)'] = ig['validity flags'].get('flagged fraction (current)')
    if 'P - RAND' in pb: out['attribution: relevance (P - RAND, rule 1 criteria)'] = rule1(pb['P - RAND'])
    return out


# --------------------------------------------------------------------------------------------------------- modes
def opt(a, k, d=None):
    return a[a.index(k) + 1] if k in a else d


def parse_shard(a):
    i, n = (int(x) for x in opt(a, '--shard', '0/1').split('/'))
    assert 0 <= i < n
    return i, n


def write_flags(shard_dir, cfg):
    recs = load_records(shard_dir); fl = compute_flags(cfg, recs, forced_keys(shard_dir))
    (Path(shard_dir) / 'flags.json').write_text(json.dumps(fl, indent=1))
    return recs, fl


def merge(out_dir, ex_path=None):
    """Combine every OUT_DIR/shard-i-of-n/, check completeness, and summarize."""
    out_dir = Path(out_dir); dirs = sorted(out_dir.glob('shard-*-of-*'))
    assert dirs, f'no shard directories in {out_dir}'
    cfgs = [json.loads((d / 'config.json').read_text()) for d in dirs]
    n = {c['shard'][1] for c in cfgs}; assert len(n) == 1, 'shards from different partitions'
    n = n.pop(); have = sorted(c['shard'][0] for c in cfgs)
    c0 = cfgs[0]
    design = lambda c: (c['streams'], c['reps'], c['arms'], {k: v for k, v in c['cfg'].items() if k != 'ckpt_dir'})
    assert all(design(c) == design(c0) for c in cfgs), 'shards differ in configuration'
    assert len(set(have)) == len(have), 'duplicate shard'
    allr, valid, flags, shard_runs = [], {}, {'all': {}}, []
    for d, c in zip(dirs, cfgs):
        recs = load_records(d)
        fl = compute_flags(c['cfg'], recs, forced_keys(d))
        for r in recs: r['_shard'] = c['shard'][0]
        allr += recs; valid.update(valid_records(recs)); flags['all'].update(fl['flags'])
        flags.setdefault('threshold source', fl['threshold source'])
        shard_runs.append({'shard': c['shard'], 'jobs': len(c['shard jobs']), 'record': c['run record'],
                           'probe threshold': fl['threshold'], 'threshold source': fl['threshold source']})
    flags.update(flags['all'])
    streams = c0['streams']; nsess = min(len(v) for v in streams.values())
    det = c0['cfg'].get('det_stream')
    expected = [(j['id'], si) for j in design_jobs(streams, c0['reps'], c0['arms'], det) for si in range(nsess)]
    missing = [k for k in expected if k not in valid]
    ex = _ids(json.loads(Path(ex_path).read_text())) if ex_path else None
    summ = summarize(valid, allr, streams, c0['reps'], c0['cfg'], flags, ex, shard_runs)
    summ['completeness'] = {'shards present': have, 'shards expected': n, 'sessions expected': len(expected),
                            'sessions missing': len(missing), 'missing (first 20)': missing[:20]}
    if ex_path: summ['exclusion list'] = {'path': str(ex_path), 'sha256': hashlib.sha256(Path(ex_path).read_bytes()).hexdigest()}
    jobs = []
    for j in design_jobs(streams, c0['reps'], c0['arms'], det):
        cur = [valid[(j['id'], si)] for si in range(nsess) if (j['id'], si) in valid]
        sup = [r for r in allr if r['job'] == j['id'] and valid.get((r['job'], r['si'])) is not r]
        strip = lambda r: {k: v for k, v in r.items() if k not in ('rows', 'checks')}
        jobs.append({**j, 'rows': [x for r in cur for x in r['rows']],
                     'checks': [dict(r['checks'], session=r['session'], key=r['key']) for r in cur],
                     'sessions': [dict(strip(r), flags=flags['all'].get(r['key'], [])) for r in cur],
                     'superseded': [dict(strip(r), flags=flags['all'].get(r['key'], []), rows=r['rows']) for r in sup]})
    (out_dir / 'results.json').write_text(json.dumps({'config': c0['cfg'], 'streams': streams, 'reps': c0['reps'],
                                                      'arms': c0['arms'], 'summary': summ, 'jobs': jobs}, default=str))
    (out_dir / 'summary.json').write_text(json.dumps(summ, indent=1, default=str))
    return summ


def brief(summ):
    """Counts only (no task content)."""
    print('per arm (L1-L3 sessions 2-n, mean over stream x rep):',
          {a: v['total (mean over stream x rep)'] for a, v in summ['per arm'].items()})
    for c, e in summ['paired block analysis'].items():
        r, nb = e['returning blocks'], e['new-context blocks']
        print(f"  {c:16s} returning sum {r.get('sum')} W/L/T {r.get('wins')}/{r.get('losses')}/{r.get('ties')} "
              f"se {r.get('se (replicate noise)')} fam+ {r.get('families positive')}/{r.get('families')} | new sum {nb.get('sum')}")
    print('integrity:', json.dumps(summ['integrity'], default=str)[:1500])
    print('completeness:', summ.get('completeness'))


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('--'): print(__doc__); sys.exit(2)
    out = Path(a[0])
    if '--make-streams' in a:
        out.mkdir(parents=True, exist_ok=True)
        (out / 'streams.json').write_text(json.dumps(make_streams(opt(a, '--make-streams')), indent=1))
        print('wrote', out / 'streams.json'); return
    if '--merge' in a:
        brief(merge(out, opt(a, '--exclude-ids'))); return
    from rei import bench
    i, n = parse_shard(a); shard_dir = out / f'shard-{i}-of-{n}'
    topo = bench.topology()

    if '--rerun-flagged' in a:
        conf = json.loads((shard_dir / 'config.json').read_text()); cfg = conf['cfg']
        if cfg.get('cpu'): bench.require_cpu(cfg['cpu'], topo)
        extra = json.loads(Path(opt(a, '--extra-flags')).read_text()) if opt(a, '--extra-flags') else []
        if extra:                                   # kept with the shard (by record key) so --merge sees the same flags
            keys = resolve_extra(load_records(shard_dir), extra)
            (shard_dir / 'forced-flags.json').write_text(json.dumps(forced_keys(shard_dir) + keys, indent=1))
        recs, fl = write_flags(shard_dir, cfg)
        run = max(r['run'] for r in recs) + 1
        use = fl['flags']
        if '--only-forced' in a:                    # testing only: exercise the rerun path on forced flags alone
            use = {k: [w for w in v if w.startswith('forced')] for k, v in use.items()}
        tasks, starts = plan_rerun(cfg, shard_dir, conf['shard jobs'], conf['streams'], recs, use, run)
        print('rerun', run, 'starts:', starts, flush=True)
        if tasks:
            with open(shard_dir / 'waves.jsonl', 'a') as f:
                f.write(json.dumps({'run': run, 'event': 'rerun-flagged', 'starts': starts, 'forced': fl['forced']}) + '\n')
            run_waves(shard_dir, cfg, tasks, int(opt(a, '--workers', conf['workers'])), topo, run)
        write_flags(shard_dir, cfg)
        if n == 1: brief(merge(out, opt(a, '--exclude-ids')))
        return

    smoke = '--smoke' in a
    thr = opt(a, '--calib-thr')
    cfg = {'backend': opt(a, '--backend', 'native'), 'budget': opt(a, '--budget', 'work'), 'secs': float(opt(a, '--secs', 1 if smoke else 10)), 'smoke': smoke, 'r': int(opt(a, '--r', 4)),
           'probe_n': int(opt(a, '--probe-n', 3000 if smoke else 20000)), 'cpu': opt(a, '--cpu'),
           'calib_thr': float(thr) if thr else None, 'seed': int(opt(a, '--seed', 20261219)),
           'ckpt_dir': opt(a, '--ckpt-dir'), 'det_stream': opt(a, '--det-stream')}
    if opt(a, '--streams'): streams = json.loads(Path(opt(a, '--streams')).read_text())
    elif opt(a, '--dev-streams'): streams = make_streams(opt(a, '--dev-streams'), DEV_SETS)
    else: raise SystemExit('--streams STREAMS.json or --dev-streams DEV_IO_DIR required')
    if opt(a, '--max-sessions'): streams = {k: v[:int(opt(a, '--max-sessions'))] for k, v in streams.items()}
    reps, workers = int(opt(a, '--reps', 2)), int(opt(a, '--workers', 8))
    arms = [x for x in ARMS if x in opt(a, '--only-arms', ','.join(ARMS)).split(',')]
    det = cfg.get('det_stream')
    jobs = design_jobs(streams, reps, arms, det); part = shard_partition(streams, reps, n, det)
    mine = [j for j in jobs if part[(j['stream'], j['rep'])] == i]
    if cfg['cpu']: bench.require_cpu(cfg['cpu'], topo)         # stop before any timed work on the wrong model
    conf = {'cfg': cfg, 'streams': streams, 'reps': reps, 'arms': arms, 'shard': [i, n], 'workers': workers,
            'shard jobs': mine, 'draft rule': DRAFT_RULE, 'flag criteria': FLAG_CRIT,
            'run record': bench.run_record(experiment='CTX-1b', workers=workers)}
    shard_dir.mkdir(parents=True, exist_ok=True)
    cp = shard_dir / 'config.json'
    if cp.exists():                                             # resume: the design must be identical
        old = json.loads(cp.read_text())
        assert all(old[k] == json.loads(json.dumps(conf[k])) for k in ('cfg', 'streams', 'reps', 'arms', 'shard', 'shard jobs')), \
            'OUT_DIR holds a different run'
    else: cp.write_text(json.dumps(conf, indent=1, default=str))
    print(f'shard {i}/{n}: {len(mine)} jobs ({_count(j["arm"] for j in mine)}), {workers} workers', flush=True)
    T0 = time.time()
    run_waves(shard_dir, cfg, plan_main(cfg, shard_dir, mine, streams), workers, topo, 0)
    recs, fl = write_flags(shard_dir, cfg)
    print(f'shard done in {time.time() - T0:.0f} s; flagged {sum(bool(v) for v in fl["flags"].values())}/{len(recs)} '
          f'({fl["threshold source"]})', flush=True)
    if n == 1: brief(merge(out, opt(a, '--exclude-ids')))
    else: print('merge all shards with: python -I run.py OUT_DIR --merge')


if __name__ == '__main__':
    main()
