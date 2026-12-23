"""PARALLEL-B without fork: a persistent, spawn-compatible worker pool for the portfolio (rei/portfolio.py).

Where os.fork is absent (native Windows, spawn-only hosts) the default portfolio uses warm worker processes instead of a
forked copy per member. Each worker is a plain `python` subprocess (not a multiprocessing child, so it also works inside
daemonic pool workers such as bench_mode's) that imports REI once and holds a pickled snapshot of the Rei object. Per task
the parent sends every worker the OUTERMOST Rei.solve call (task, seconds, the work meter's counters at its start) and a
member index; the worker replays that solve deterministically under language() and rei.exam() up to the portfolio hook,
runs only its member (rei.portfolio.MEMBER_ONLY) and returns (result, meter delta), exactly what the forked member
returns. So the selection, the work-budget charges and the results are the same as with fork, and equal to the sequential
runner under a work budget (tests/test_portfolio_pool.py); under a wall budget each member gets the time left until the
parent's deadline (its replay of the pre-portfolio stages counts against it).

State: the snapshot is re-sent when the Rei object's state key changes (library, solutions, pool, knowledge tiers), so
learning between solves reaches the workers. META1V2's work bank is sent with every job (tests/test_portfolio_pool_bank.py). Contract: the caller runs the solve inside language() (checked) and rei.exam()
semantics; other process-wide patches a caller enters around Rei.solve are not replicated (use fork or REI_PORTFOLIO=0).

Start-up (never inside a solve): workers start in a background thread, AT_ONCE at a time; a solve asks once, when it
starts, whether the pool is ready and otherwise runs without it (serially; under a work budget as the sequential runner,
whose rows are the pool's). Every message to a worker goes through a writer thread, so a worker that is still importing
or still computing never blocks the parent. The default pool starts only after START_AFTER solves that could have used
it, so a process that solves a task or two never pays for it. Limits: WORKERS workers, MEM_MB for all of them together
(shared among REI_CPU_SHARE processes), and no start with less than FREE_MB of free memory. A worker that dies, or is not
ready within START_TIMEOUT, ends the pool for this process: one line on stderr, then serial solves; a member lost that way
is run in the parent. A member still computing GRACE seconds past its deadline has its worker replaced in the background.

Messages: 8-byte length + pickle over the worker's stdin / a duplicate of its original stdout (its fd 1 is redirected to
stderr, so stray prints never corrupt the protocol). One reader and one writer thread per worker.
"""
from __future__ import annotations

import atexit
import collections
import json
import os
import pickle
import queue
import struct
import subprocess
import sys
import threading
import time

WORKERS = int(os.environ.get('REI_POOL_WORKERS', '8') or 8)     # one per member of the single-shot portfolio
AT_ONCE = 2         # workers importing and warming at the same time
MEM_MB = float(os.environ.get('REI_POOL_MEM_MB', '1024') or 1024)   # all workers together (measured: 40-50 MB each, 71 MB peak)
FREE_MB = 2048      # do not start (another) worker with less free memory than this
MIN_WORKERS = 4     # fewer allowed than this (or than WORKERS): no pool
START_AFTER = 2     # the default pool starts with the solve after this many that could have used it (0 when forced)
START_TIMEOUT = 120.0
GRACE = 30.0
WORKER_CODE = ('import sys, json; sys.path[:0] = json.loads(sys.argv[1]); '
               'from rei import portfolio_pool; portfolio_pool._serve()')
STATS = {'spawned': 0, 'replaced': 0, 'state_sent': 0, 'tasks': 0}


def _send(f, obj):
    b = pickle.dumps(obj, protocol=pickle.HIGHEST_PROTOCOL)
    f.write(struct.pack('<Q', len(b))); f.write(b); f.flush()


def _recv(f):
    h = f.read(8)
    if len(h) < 8:
        raise EOFError
    (n,) = struct.unpack('<Q', h)
    b = f.read(n)
    if len(b) < n:
        raise EOFError
    return pickle.loads(b)


class _Worker:
    """a worker process; never blocks its creator"""
    def __init__(self):
        self.p = subprocess.Popen([sys.executable, '-I', '-c', WORKER_CODE, json.dumps([p for p in sys.path if p])],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=dict(os.environ))
        self.born = time.monotonic()
        self.ready = self.dead = False
        self.mb = None                             # its memory after warming, MB
        self.busy = None                           # tag of the job it is running (None = idle)
        self.until = None                          # when a straggling job gets its worker replaced (monotonic)
        self.key = None                            # state key of the snapshot it holds
        self.out = queue.SimpleQueue()
        self.threads = [threading.Thread(target=f, daemon=True) for f in (self._reader, self._writer)]
        try:
            for t in self.threads: t.start()
        except RuntimeError:                       # the interpreter is shutting down
            self.p.kill(); raise
        STATS['spawned'] += 1

    def _reader(self):
        try:
            _, self.mb = _recv(self.p.stdout)       # ('ready', MB)
            self.ready = True; _WAKE.set()
            while True:
                _INBOX.put((self, _recv(self.p.stdout)))
        except Exception:                          # noqa: BLE001  (EOF: the worker exited)
            self.dead = True; _WAKE.set(); _INBOX.put((self, ('dead',)))

    def _writer(self):
        try:
            while True:
                m = self.out.get()
                if m is None: return
                _send(self.p.stdin, m)
        except (OSError, ValueError):               # the worker is gone; its reader reports it
            return

    def send(self, m):
        self.out.put(m)

    def idle(self):
        return self.ready and not self.dead and self.busy is None

    def close(self, patience=0.0):
        """end the process (an idle worker is asked first) and wait for it"""
        if patience and self.idle():
            self.send(('stop',))
            try: self.p.wait(timeout=patience)
            except subprocess.TimeoutExpired: pass
        if self.p.poll() is None:
            self.p.kill()
        self.p.wait(timeout=10)
        self.out.put(None)


_POOL = []
_INBOX = queue.Queue()                              # (worker, message) from every reader thread
_WAKE = threading.Event()                           # a worker became ready or died
_LOCK = threading.RLock()
_STATE = {'thread': None, 'settled': False, 'failed': None, 'closed': False}
_USE = [False]                                      # the current outermost solve uses the pool (decided once, at its start)
_SEEN = [None, 0]                                   # the last outermost solve that wanted the pool, and how many did
_TAG = [0]


def _free_mb():
    """free physical memory in MB, or None where it cannot be read"""
    try:
        if os.name == 'nt':
            import ctypes

            class S(ctypes.Structure):
                _fields_ = [('len', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(f, ctypes.c_ulonglong) for f in 'abcdefg']
            m = S(); m.len = ctypes.sizeof(m)
            return m.b / 2 ** 20 if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)) else None
        with open('/proc/meminfo') as f:
            return next(int(l.split()[1]) / 1024 for l in f if l.startswith('MemAvailable'))
    except Exception:                              # noqa: BLE001
        return None


def _allowed():
    """how many workers the limits allow, from the memory the ready ones really use"""
    share = max(1, int(os.environ.get('REI_CPU_SHARE', '1') or 1))
    mb = max([w.mb for w in _POOL if w.ready and w.mb], default=None)
    return WORKERS if mb is None else min(WORKERS, int(MEM_MB / share // mb))


def _fail(why):
    """end the pool for this process: one line, then every solve runs without it"""
    with _LOCK:
        if _STATE['failed'] or _STATE['closed']:
            return
        _STATE['failed'] = why
        ws, _POOL[:] = list(_POOL), []
    sys.stderr.write(f'REI portfolio pool: {why}; solving serially from now on\n'); sys.stderr.flush()
    for w in ws:
        w.close()


def start():
    """start the pool in the background (returns at once; no effect if it is running, starting or has failed)"""
    with _LOCK:
        t = _STATE['thread']
        if _STATE['failed'] or _STATE['closed'] or (t is not None and t.is_alive()):
            return
        _STATE['thread'] = threading.Thread(target=_starter, daemon=True); _STATE['thread'].start()


def _starter():
    try:
        while True:
            _WAKE.clear()
            with _LOCK:
                if _STATE['failed'] or _STATE['closed']:
                    return
                new = [w for w in _POOL if not w.ready]
                why = 'a worker died while starting' if any(w.dead for w in new) else \
                    f'a worker was not ready after {START_TIMEOUT:g} s' if any(time.monotonic() - w.born > START_TIMEOUT for w in new) else None
                n = _allowed()
                if why is None and n < min(MIN_WORKERS, WORKERS):
                    why = f'its memory limit ({MEM_MB:g} MB) allows only {n} workers'
                if why is None and len(_POOL) < n and len(new) < AT_ONCE:
                    free = _free_mb()
                    if free is None or free >= FREE_MB:
                        _POOL.append(_Worker()); continue
                    if not new and len(_POOL) < min(MIN_WORKERS, WORKERS):
                        why = f'only {free:.0f} MB of memory is free'
                    elif not new:
                        n = len(_POOL)                       # run with the workers there are
                if why is None and not new and len(_POOL) >= n:
                    _STATE['settled'] = True
                    return
            if why is not None:
                _fail(why); return
            _WAKE.wait(0.25)
    except Exception as e:                         # noqa: BLE001  (e.g. the process could not be created)
        _fail(f'could not start ({type(e).__name__}: {e})')


def prepare(timeout=300.0):
    """start the pool and wait for it, OUTSIDE any solve (benchmarks and tests that measure the warm pool); returns the
    number of ready workers (0: no pool)"""
    start()
    t_end = time.monotonic() + timeout
    while not (_STATE['settled'] or _STATE['failed']) and time.monotonic() < t_end:
        time.sleep(0.05)
    return sum(w.ready for w in _POOL) if _STATE['settled'] else 0


def choose(forced=False):
    """whether the current outermost solve uses the pool; if it cannot yet, the pool is started for later solves"""
    from rei import scheduler
    if _USE[0]:
        return True
    if scheduler.OUTER[0] is not _SEEN[0]:
        _SEEN[0] = scheduler.OUTER[0]; _SEEN[1] += 1
    if not _STATE['settled'] and (forced or _SEEN[1] > START_AFTER):
        start()
    return False


def state_key(rei):
    def n(x):
        try: return len(x)
        except TypeError: return 0
    return (id(rei), getattr(rei, 'mode', None), tuple(getattr(rei, 'ss_extras', None) or ()), getattr(rei, '_loaded', None)) + \
        tuple(n(getattr(rei, a, ())) for a in ('library', 'solutions', 'pool', 'promoted', 'archived', 'kstate'))


_SNAP = {'key': None, 'bytes': None, 'bank': {}}
_BANKS = ('_meta1_bank', '_meta1_bank_target')   # META1V2's work bank (rei/meta1.py BANK_KEY): it moves on almost every solve
#                                                  and sets the replayed allowance, so it travels with each job, not the snapshot


def _poll():
    """take in replies without waiting: stragglers that finished are idle again; a dead worker ends the pool"""
    while True:
        try: w, m = _INBOX.get_nowait()
        except queue.Empty: return
        if m[0] == 'dead':
            if w in _POOL: _fail('a worker died')
        elif m[0] == w.busy:
            w.busy = None


def _pre_solve(rei):
    """at the start of an outermost solve: decide whether it uses the pool (it does not change during the solve), and if so
    make sure the workers hold a snapshot of the Rei object as it is BEFORE the solve (a worker replays the solve from this
    state; e.g. the first solve's lazy memory load is then replayed and charged as in the parent). Never waits."""
    _USE[0] = False
    if rei is None or not _STATE['settled'] or _STATE['failed']:
        return
    _poll()
    with _LOCK:
        late = [w for w in _POOL if w.busy is not None and w.until is not None and time.monotonic() > w.until]
        for w in late:
            _POOL.remove(w)
    for w in late:
        w.close(); STATS['replaced'] += 1
    if late:
        start()
    idle = [w for w in _POOL if w.idle()]
    if _STATE['failed'] or not idle or 2 * len(idle) < len(_POOL):
        return
    _SNAP['bank'] = {k: dict(getattr(rei, k)) for k in _BANKS if getattr(rei, k, None) is not None}
    from rei import textbook
    with textbook.before(rei):                     # the textbook enters before this hook; the worker's replay enters it again
        key = state_key(rei)
        if key != _SNAP['key']:
            _SNAP['key'], _SNAP['bytes'] = key, snapshot(rei); STATS['state_sent'] += 1
    _USE[0] = True


def snapshot(rei):
    """pickle of the Rei object without its transient per-solve attributes (private attributes that do not pickle, e.g.
    MH2's last record holding closures)"""
    try:
        return pickle.dumps(rei, protocol=pickle.HIGHEST_PROTOCOL)
    except Exception:                              # noqa: BLE001
        pass
    clone = object.__new__(type(rei))
    state = {}
    for k, v in rei.__dict__.items():
        if k.startswith('_'):
            try:
                pickle.dumps(v, protocol=pickle.HIGHEST_PROTOCOL)
            except Exception:                      # noqa: BLE001
                continue
        state[k] = v
    clone.__dict__.update(state)
    return pickle.dumps(clone, protocol=pickle.HIGHEST_PROTOCOL)


_HIST = [None]      # (invocation index, log of earlier invocations) of the portfolio invocation being dispatched


def run(ms, wall, meter, every):
    """the portfolio's members on the warm pool: (res, deltas, cancelled) as rei.portfolio._fork returns them, plus the
    members lost with a worker (the caller runs them). Members go to idle workers in priority order; with fewer idle
    workers than members the rest follow as workers become free."""
    from rei import scheduler, textbook
    task, seconds, meter0 = scheduler.OUTER[0]
    n = len(ms)
    STATS['tasks'] += 1
    deadline = None if meter is not None else time.time() + wall
    res, deltas = [...] * n, [None] * n
    todo, running, lost, bad = collections.deque(range(n)), {}, [], None
    while todo or running:
        for w in [w for w in _POOL if todo and w.idle()]:
            if not todo: break
            i = todo.popleft(); _TAG[0] += 1
            if w.key != _SNAP['key']:
                w.send(('state', _SNAP['bytes'])); w.key = _SNAP['key']
            w.busy = _TAG[0]; w.until = None if deadline is None else time.monotonic() + max(0.0, deadline - time.time()) + GRACE
            w.send(('run', w.busy, i, n, task, seconds, meter0 if meter is not None else None, deadline, _HIST[0], _SNAP['bank'], textbook.picks()))
            running[w] = i
        if not running and not any(w.busy is not None and not w.dead for w in _POOL):
            lost += todo; todo.clear(); break       # no worker left
        try:
            w, m = _INBOX.get(timeout=None if deadline is None else max(0.0, deadline - time.time()))
        except queue.Empty:
            break                                   # the deadline: what is still running is cancelled
        if m[0] == 'dead':
            w.busy = None
            if w in _POOL: bad = 'a worker died'
            if w in running: lost.append(running.pop(w))    # also when the pool failed or replaced it meanwhile
            continue
        if m[0] != w.busy:
            continue
        w.busy = None
        if w not in running:
            continue                                # a straggler of an earlier solve finished
        i = running.pop(w)
        if m[1] == 'ok':
            res[i], deltas[i] = m[2], m[3]
        else:
            lost.append(i); bad = f'a worker could not replay the solve ({m[2]})'
        if not every:
            fit = next((j for j in range(n) if isinstance(res[j], dict) and res[j].get('program') is not None), None)
            if fit is not None:                     # later members cannot win; their replies are taken in later
                todo = collections.deque(j for j in todo if j < fit)
                running = {v: j for v, j in running.items() if j < fit}
                lost = [j for j in lost if j < fit]
    if bad is not None:
        _fail(bad)
    return res, deltas, sum(r is ... for r in res) - len(lost), sorted(lost)


def shutdown():
    """end every worker and wait for it (also at interpreter exit)"""
    with _LOCK:
        _STATE['closed'] = True
        ws, _POOL[:] = list(_POOL), []
    for w in ws:
        if w.idle(): w.send(('stop',))
        else: w.p.kill()
    for w in ws:
        w.close(patience=2.0)


atexit.register(shutdown)


# ---- worker side ----------------------------------------------------------------------------------------------------------
def _own_mb():
    """this process's peak memory in MB (None where it cannot be read)"""
    try:
        from rei import work
        return max(x for x in work._rss() if x) / 2 ** 20
    except Exception:                              # noqa: BLE001
        return None


def _serve():
    proto_out = os.fdopen(os.dup(1), 'wb')       # the protocol channel; fd 1 itself goes to stderr from here on
    os.dup2(2, 1)
    sys.stdout = sys.stderr
    inp = sys.stdin.buffer
    from rei import solver, backend, textbook, work as W, portfolio as PF  # noqa: F401
    from rei.solver import language
    backend.apply_default()
    PF.PORTFOLIO = 'worker'                      # a worker never runs a portfolio of its own (only its member, via MEMBER_ONLY)
    solver.warm_process(1.0)                     # the engine's process caches, as bench_mode warms its workers
    state = None
    _send(proto_out, ('ready', _own_mb()))
    while True:
        try:
            msg = _recv(inp)
        except EOFError:
            return
        if msg[0] == 'stop':
            return
        if msg[0] == 'state':
            state = msg[1]; continue
        _, tag, i, n, task, seconds, meter0, deadline, hist, bank, picks = msg
        rei = pickle.loads(state)                # every job from the snapshot: an earlier replay changed this worker's copy
        #                                          (its lazy memory load would not be charged again, for example)
        PF.MEMBER_ONLY[0] = (i, deadline)
        PF.EXPECT_MEMBERS[0] = n
        PF.HISTORY[0] = hist; PF._REPLAYED[0] = 0
        textbook.GIVEN[0] = picks                # not picked again: it is the parent's real time too
        out = ('error', 'the replay never reached the portfolio', None)
        try:
            with language(), rei.exam():
                for k in _BANKS:                 # the parent's bank before this solve (exam() has set this copy's aside)
                    setattr(rei, k, bank.get(k))
                if meter0 is not None:
                    m = W.Meter(); m.c.update(meter0)
                    with W.work_mode(m):
                        rei.solve(task, seconds)
                else:
                    rei.solve(task, seconds)
        except PF.MemberDone as d:
            out = ('ok',) + tuple(d.payload)
        except BaseException as e:                   # noqa: BLE001  (report and keep serving)
            out = ('error', f'{type(e).__name__}: {e}'[:200], None)
        finally:
            PF.MEMBER_ONLY[0] = None
        _send(proto_out, (tag,) + out)
