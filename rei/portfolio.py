"""PARALLEL-B: the single-task portfolio. REI's search stages run on one task at the same time instead of one after another.

Members, in priority order (the order a serial solve tries them): the COMPOSE stage when it is on (single-shot profile;
rei/compose1.py yields its slot to the portfolio), deduce, bidir, then each REI-best peer of the plan (macfac-v1,
conceptgraph-v1, decompose-v1 under the defaults). A member is `member(cap) -> {'program', 'via'} | None`, run
on the visible cases with the task's snapshot of REI (a forked copy of the process: the library, the memory, the active
profile and layer) and a meter of its own.

The answer is chosen by a fixed rule, never by finish time: the highest-priority member that returns a fitting program.
Cancellation: once member i fits, every member after it is stopped (it cannot win); members before it are waited for.

Budgets
  wall  members run concurrently (one forked process each) on the K cores of this worker; each may use the whole
        remaining time. The gain is more search per second: a later member no longer waits for the earlier ones' shares.
  work  each member gets a fixed share of the solve's allowance (its nominal share of the serial schedule: deduce DEDUCE,
        bidir BIDIR, the peers the rest by the plan's fractions; x MARGIN for the one-charge overshoot of each member). The
        solve's single meter is charged the counters of every member up to and including the winner (all members when none
        fits), each measured from the same starting state; members after the winner are speculative and never charged.
        So a work-budgeted portfolio's result and charges do not depend on the core count (the sequential executor gives
        the same rows as the forked one).

Selection (P2+P4, with MH2 / MH2V installed): instead of taking the highest-priority fit blindly, the portfolio collects
the fitting candidate of EVERY member (no cancellation; under a wall budget members stop at (1 - RESERVE) of the time so
selection has room) and hands them to MH2's selection: the incumbent is the highest-priority baseline fit (exactly the
program the serial solve would return first), the other members' fits are the alternatives (sources: bidir -> backward,
deduce and the peers -> decompose, compose1 -> composition, the alternative-only members 'alt:cond' / 'alt:cover' ->
conditional, specialists by name), grouped by behaviour and reranked by MH2V's verifier (rerank only; the incumbent is
kept when it abstains). Alternative-only members never answer alone: without a baseline fit the result is None, as in the
serial solve. Under a work budget every member is charged (the selector saw them all) and selection runs below the
allowance minus RESERVE, so the result and its charges stay independent of the core count. MH2's own collection is then
skipped (the result carries 'portfolio_selected').

Switch: PORTFOLIO (environment REI_PORTFOLIO). DEFAULT 'auto' (SCHEDULER2 verdict, 2026-12-21, experiments/SCHEDULER/
RESULT.md: wall 10 s dev83 31/11 -> 35/10, dev592 193/5 -> 196/5): the portfolio WITH THE SELECTOR runs when this worker has
K >= 2 cores (K = the distinct physical cores of its CPU set, SMT siblings counted once, divided by REI_CPU_SHARE), fork
is available, MH2 / MH2V is installed (the single-shot default) and NO work budget is active (the measured gain is
wall-only; a work-budget portfolio is a different solve: scheduler2 dev83 work 10 s 22/7 vs serial 24/6); otherwise the
solve is serial, so one core per worker and every work-budget run are unchanged (rows identical to main). '0' off (always serial); 'any' = the PARALLEL-B opt-in (also without a selector, highest-priority fit);
'fork' / 'seq' / 'spawn' force an executor (tests, measurements). Where os.fork is absent (native Windows, spawn-only
hosts) 'auto' / 'any' use the warm spawn pool instead (rei/portfolio_pool.py: same selection, same work-budget results as
the sequential runner). REI_LEGACY_DEFAULTS=1 is always serial, and so is MULTIHYP version 1.
"""
from __future__ import annotations

import os
import pickle
import select
import signal
import sys
import time as _time

PORTFOLIO = os.environ.get('REI_PORTFOLIO', 'auto').strip().lower() or 'auto'
MARGIN = 0.99
RESERVE = 0.05     # selection mode: the share of the solve kept for grouping and the verifier
ALT_SHARE = 0.05   # selection mode, work budget: each alternative-only member's share
MH2_SOURCE = {'bidir': 'backward', 'deduce': 'decompose', 'compose1': 'composition', 'alt:cond': 'conditional', 'alt:cover': 'conditional'}
LAST = {}          # the last portfolio solve: {'executor', 'k', 'members', 'winner', 'done', 'cancelled'} (rows / tests)
STATS = {'solves': 0, 'forked': 0, 'sequential': 0}
_DEPTH = [0]       # > 0 inside a portfolio solve (its members, nested solves of a stage): nested solves run serially
MEMBER_ONLY = [None]   # in a spawned portfolio worker: (member index, wall deadline as time.time() or None)
EXPECT_MEMBERS = [None]   # in a spawned portfolio worker: the parent's member count (the replay must build the same list)
# Portfolio invocations within one outermost solve (a stage may run nested solves, each its own portfolio): the parent logs
# each invocation's outcome and meter delta; a spawned worker replays the earlier ones from the log (same result, same
# charges) and runs its member in invocation number HISTORY[0][0].
_LOG = {'outer': None, 'log': []}
HISTORY = [None]          # in a spawned worker: (invocation index k, [(summary, meter delta)] of invocations 0..k-1)
_REPLAYED = [0]           # in a spawned worker: invocations replayed so far in this solve


def _summary(r):
    return {'program': r.get('program'), 'via': r.get('via'), 'portfolio_selected': bool(r.get('portfolio_selected'))}


def _rebuild(rei, task, sm):
    """a logged invocation's result dict (with its checker) in a worker"""
    via = sm['via']
    if sm['program'] is not None and isinstance(via, str) and via.startswith('multihyp:'):
        from rei import multihyp as MH
        from exnihilo.cosmos import dump
        run = MH._runner(rei, via.split(':', 1)[1], sm['program'])

        def ok(cases, run=run):
            try:
                return all(dump(run(c['input'])) == dump(c['output']) for c in cases)
            except Exception:  # noqa: BLE001
                return False
        out = {'program': sm['program'], 'via': via, 'ok': ok}
    else:
        out = _finish(rei, task, None if sm['program'] is None else {'program': sm['program'], 'via': via})
    if sm['portfolio_selected']:
        out['portfolio_selected'] = True
    return out


class MemberDone(BaseException):
    """raised in a spawned worker when its member has run: carries (result, meter delta) out of the replayed solve"""
    def __init__(self, payload):
        super().__init__('member done'); self.payload = payload


def _core_of(cpu):
    """(package, core) of a logical CPU from Linux sysfs, or None where the topology is not exposed"""
    base = f'/sys/devices/system/cpu/cpu{cpu}/topology/'
    try:
        with open(base + 'core_id') as f: core = int(f.read())
        with open(base + 'physical_package_id') as f: pkg = int(f.read())
        return pkg, core
    except (OSError, ValueError):
        return None


def count_physical(cpus, core_of=_core_of):
    """distinct physical cores among logical CPUs `cpus` (SMT siblings count once); without topology, the CPU count"""
    keys = [core_of(c) for c in cpus]
    if not keys or any(k is None for k in keys):
        return len(cpus)
    return len(set(keys))


_CORES = {}


def cores():
    """The cores this worker may use for members: the distinct PHYSICAL cores of its CPU set (SMT siblings do not count)
    divided among the workers sharing them (REI_CPU_SHARE)."""
    try:
        cpus = sorted(os.sched_getaffinity(0))
    except AttributeError:
        cpus = list(range(os.cpu_count() or 1))
    key = tuple(cpus)
    if key not in _CORES:
        _CORES[key] = count_physical(cpus)
    return max(1, _CORES[key] // max(1, int(os.environ.get('REI_CPU_SHARE', '1') or 1)))


def auto_blocked():
    """why the default 'auto' stays serial for this solve (None = allowed): no selector installed, or a work budget is
    active (the measured gain is wall-only; a work-budget portfolio is a different solve), or fewer than 2 cores"""
    if selection() is None:
        return 'no selector'
    w = sys.modules.get('rei.work')
    m = w.active() if w is not None else None
    if m is not None and m.limit is not None:
        return 'work budget'
    if cores() < 2:
        return 'one core'
    return None


def executor():
    """'fork' | 'seq' | None (serial Rei._solve) under the current settings"""
    mode = PORTFOLIO
    if MEMBER_ONLY[0] is not None and not _DEPTH[0]:
        return 'member'                             # a spawned worker replaying the solve up to its member
    if mode in ('0', 'off', '', 'worker') or _DEPTH[0]:
        return None
    from rei import defaults
    if defaults.LEGACY:
        return None
    mh = sys.modules.get('rei.multihyp')
    if mh is not None and mh.SWITCHES.get('S') and mh.SWITCHES.get('version') != 'mh2':
        return None                                 # MULTIHYP version 1 re-runs the solve itself: serial
    if mode == 'seq':
        return 'seq'
    if mode == 'spawn':
        return _spawn_choice(forced=True)
    if mode == 'fork':
        return 'fork' if hasattr(os, 'fork') else None
    if auto_blocked() is not None if mode == 'auto' else cores() < 2:   # 'auto': the measured winner only (wall budget,
        return None                                                     # selector, >= 2 cores)
    return 'fork' if hasattr(os, 'fork') else _spawn_choice()           # no fork: the warm spawn pool


def _spawn_choice(forced=False):
    """'spawn' when the pool is ready for this solve. Until then the solve is serial; under a work budget it is the
    sequential runner, whose rows equal the pool's, so readiness never shows in a work-budgeted result"""
    if not spawn_ok():
        return None
    from rei import portfolio_pool, work
    if portfolio_pool.choose(forced):
        return 'spawn'
    m = work.active()
    return 'seq' if m is not None and m.limit is not None else None


def spawn_ok():
    """the spawn pool can replay this solve: the outermost Rei.solve is known and language() is active (the pool's workers
    run the solve inside language() and rei.exam(); other caller-entered process patches are not replicated)"""
    from rei import scheduler
    if scheduler.OUTER[0] is None or scheduler.OUTER[0][0] is None:
        return False
    try:
        from exnihilo import cosmos, positional
        return bool(positional.OPS) and all(k in cosmos.OPS for k in list(positional.OPS)[:3])
    except Exception:                                # noqa: BLE001
        return False


def selection():
    """MH2's selector name when MH2 / MH2V is installed (the portfolio then selects among all members' fits), else None"""
    mh = sys.modules.get('rei.multihyp')
    if mh is not None and mh.SWITCHES.get('S') and mh.SWITCHES.get('version') == 'mh2':
        return mh.SWITCHES.get('selector', 'occam')
    return None


def members(rei, task, lib, offer=None):
    """[(name, nominal share, member)] in priority order, as a serial solve would try them"""
    from rei import solver as S, deduce as D, compose1
    from exnihilo import reasoning
    out = []
    base = 1.0
    if compose1.SWITCHES.get('S'):
        base = 1.0 - compose1.SHARE

        def member(cap):
            try:
                p = compose1.stage(rei, {'cases': task['cases']}, cap, offer)
            except S.ERR:
                p = None
            return {'program': p, 'via': 'compose1'} if p is not None else None
        out.append(('compose1', compose1.SHARE, member))
    own = [c for c in rei.components if c in ('deduce', 'bidir')]
    shares = {c: base * v for c, v in rei.shares().items()}
    for comp in own:
        def member(cap, comp=comp):
            with S.ab_ctx():
                try:
                    macros = [] if rei.abstraction == 'named' else [('list', b) for b in lib]
                    p = D.deduce(task, lib, cap) if comp == 'deduce' else rei._bidir(task, macros, cap)
                except S.ERR:
                    p = None
                if p is not None and S._fits(p, task['cases']):
                    return {'program': p, 'via': comp}
            return None
        out.append((comp, shares[comp], member))
    if 'reibest' in rei.components:
        plan, fix = S.REIBEST[rei.reibest]
        rest = max(0.0, base - sum(shares[c] for c in own))
        tot = sum(sh for _, sh in plan) or 1.0
        for peer, sh in plan:
            def member(cap, peer=peer):
                import contextlib
                st = contextlib.ExitStack()
                with st:
                    if fix:
                        from rei.decompose2_patch import patched
                        st.enter_context(patched())
                    st.enter_context(S._reibest_ctx())
                    try:
                        a = reasoning.run(peer, rei.g, task, cap)
                    except S.ERR as e:
                        rei.errors[type(e).__name__] = rei.errors.get(type(e).__name__, 0) + 1
                        return None
                return {'program': a['program'], 'via': peer} if a['fits_visible'] else None
            out.append((peer, rest * sh / tot, member))
    from rei import scheduler                       # P2+P4: installed specialists as members after the baseline ones;
    spec = scheduler.portfolio_members(rei, task, lib, offer)   # their shares come from the tail member's (work budget)
    if spec and out:
        n, sh, fn = out[-1]
        out[-1] = (n, max(0.0, sh - sum(s for _, s, _ in spec)), fn)
    out = out + spec
    if selection() is not None:                     # MH2's conditional source as alternative-only members
        for name, modname in (('alt:cond', 'induce_cond'), ('alt:cover', 'cover')):
            try:
                mod = __import__('rei.' + modname, fromlist=['installed'])
            except ImportError:
                continue

            def member(cap, mod=mod, name=name):
                with S.ab_ctx(), mod.installed():
                    try:
                        p = D.deduce(task, lib, cap)
                    except S.ERR:
                        p = None
                    if p is not None and S._fits(p, task['cases']):
                        return {'program': p, 'via': 'deduce'}
                return None
            out.append((name, ALT_SHARE, member))
        tot = sum(sh for _, sh, _ in out) or 1.0    # work budget: shares renormalized, RESERVE kept for selection
        out = [(n, sh * (1.0 - RESERVE) / tot, fn) for n, sh, fn in out]
    return out


def _finish(rei, task, r):
    """the result dict Rei._solve returns, with the checker for the winner's context"""
    from rei import solver as S
    from exnihilo import reasoning
    if r is None:
        return {'program': None, 'via': None, 'ok': lambda cases: False}
    p, via = r['program'], r['via']
    from rei import scheduler
    sf = scheduler.fits_for(via)
    if sf is not None:                                 # a specialist's program: its own checker
        return {'program': p, 'via': via, 'ok': lambda cases: sf(p, cases)}
    if via in ('deduce', 'bidir'):
        return {'program': p, 'via': via, 'ok': S.Rei._ok_own(p)}
    if via == 'compose1':                                  # the COMPOSE stage's own checker (rei/compose1.py)
        from rei import compose1

        def ok(cases):
            with S.ab_ctx():
                return compose1.fits(p, cases)
        return {'program': p, 'via': via, 'ok': ok}
    g = rei.g
    return {'program': p, 'via': via, 'ok': lambda cases: reasoning.fits(via, g, p, cases)}


def _run_member(fn, cap, meter, share_units):
    """run one member; in work mode under its own allowance from the current meter state. Returns (result, delta)"""
    work = sys.modules['rei.work']
    if meter is None:
        try:
            return fn(cap), None
        except work.WorkExhausted:
            return None, None
    c0 = dict(meter.c); lim0 = meter.limit
    meter.limit = meter.units() + share_units
    try:
        r = fn(cap)
        if meter.units() > meter.limit:            # nothing found beyond the member's allowance is returned
            r = None
    except work.WorkExhausted:
        r = None
    finally:
        meter.limit = lim0
    delta = {k: meter.c[k] - c0.get(k, 0) for k in meter.c if meter.c[k] != c0.get(k, 0)}
    return r, delta


def solve(rei, task, seconds, lib, how, offer=None):
    """Rei._solve's search stages as a portfolio (executor `how`: 'fork' | 'seq')"""
    from rei import work
    from rei import scheduler
    m = work.active()
    if how == 'member':                             # a spawned worker: replay earlier invocations from the parent's log
        k, hist = HISTORY[0]
        j = _REPLAYED[0]
        if j < k:
            _REPLAYED[0] += 1
            sm, delta = hist[j]
            if m is not None:
                for key, v in (delta or {}).items():
                    m.c[key] = m.c.get(key, 0) + v
            return _rebuild(rei, task, sm)
    elif _LOG['outer'] is not scheduler.OUTER[0]:    # the parent: a new outermost solve starts a new log
        _LOG['outer'] = scheduler.OUTER[0]; _LOG['log'] = []
    sel = selection()
    ms = members(rei, task, lib, offer)
    if how == 'spawn':
        from rei import portfolio_pool
        portfolio_pool._HIST[0] = (len(_LOG['log']), list(_LOG['log']))
    c0 = dict(m.c) if m is not None and how != 'member' else None
    _DEPTH[0] += 1
    try:
        if sel is None:
            r = run(ms, seconds, how, m, lambda r: _finish(rei, task, r))
        else:
            r = run(ms, seconds, how, m, collect=lambda res: _select(rei, task, ms, res, sel, seconds))
    finally:
        _DEPTH[0] -= 1
    if how != 'member':
        delta = {k: m.c[k] - c0.get(k, 0) for k in m.c if m.c[k] != c0.get(k, 0)} if c0 is not None else None
        _LOG['log'].append((_summary(r), delta))
    return r


def _select(rei, task, ms, res, selector, seconds):
    """selection mode: the incumbent (highest-priority baseline fit) and every other member's fit through MH2's grouping and
    selector (MH2V: the verifier reranks). Returns (result dict, winner name, number of candidates)."""
    from rei import multihyp as MH, work, scheduler
    from exnihilo.cosmos import dump
    spec = scheduler.specialist_names()
    fits = [(ms[i][0], r) for i, r in enumerate(res) if isinstance(r, dict) and r.get('program') is not None]
    sfits = [(n, r) for n, r in fits if n in spec]
    fits = [(n, r) for n, r in fits if n not in spec]   # specialists answer only after ordinary reasoning fails, as serially
    base = [(n, r) for n, r in fits if not n.startswith('alt:')]
    if not base:                                    # alternative-only members never answer alone
        if sfits:                                   # no baseline fit: the first specialist fit (registry order)
            return dict(_finish(rei, task, sfits[0][1]), portfolio_selected=True), sfits[0][0], len(fits) + len(sfits)
        return _finish(rei, task, None), None, len(fits)
    inc_name, inc_r = base[0]
    out = _finish(rei, task, inc_r)

    def runner(name, r):
        if name.startswith('alt:') or scheduler.fits_for(r['via']) is not None:
            return MH._own_runner(r['program'])
        return MH._runner(rei, r['via'], r['program'])
    inc = {'program': inc_r['program'], 'via': inc_r['via'], 'run': runner(inc_name, inc_r)}
    specs = {sp.name for sp in scheduler.SPECIALISTS}
    cands = [{'program': r['program'], 'via': r['via'], 'source': MH2_SOURCE.get(n) or (n if n in specs else 'decompose'),
              'run': runner(n, r)} for n, r in fits if (n, r) is not base[0]]
    m = work.active(); lim0 = m.limit if m is not None else None
    if lim0 is not None:                            # selection below the allowance: exhausting it keeps the incumbent
        m.limit = lim0 - round(RESERVE * 0.5 * seconds * work.SCALE)
    try:
        groups, npro = MH.group_mh2(task, inc, cands)
        chosen, chosen_g, kept, vrec = MH.select_mh2(rei, task, inc, groups, selector)
        rec = MH.record_mh2(inc, cands, groups, kept, chosen_g, {n: 1 for n, _ in fits}, npro, selector, vrec)
    except work.WorkExhausted:
        rec, chosen_g = None, None
    finally:
        if lim0 is not None:
            m.limit = lim0
    rei._multihyp_last = rec or {'version': 'mh2', 'note': 'portfolio selection exhausted', 'replaced': False, 'candidates': len(fits), '_runs': []}
    if rec is not None:
        rec['portfolio'] = True
        MH.MH2_STATS['solves'] += 1; MH.MH2_STATS['candidates'] += rec['candidates']; MH.MH2_STATS['groups'] += rec['distinct_behaviours']
        MH.MH2_STATS['kept'] += rec['kept_groups']; MH.MH2_STATS['contested'] += rec['distinct_behaviours'] > 1
    if rec is None or not rec['replaced']:
        return dict(out, portfolio_selected=True), inc_name, len(fits)
    MH.MH2_STATS['replaced'] += 1
    run = chosen['run']

    def ok(cases, run=run):
        try:
            return all(dump(run(c['input'])) == dump(c['output']) for c in cases)
        except Exception:  # noqa: BLE001
            return False
    name = next((n for n, r in fits if dump(r['program']) == dump(chosen['program'])), chosen['via'])
    return {'program': chosen['program'], 'via': 'multihyp:' + str(chosen['via']), 'ok': ok, 'portfolio_selected': True}, name, len(fits)


def run(ms, seconds, how, meter, finish=lambda r: r, collect=None):
    """the portfolio over members ms = [(name, share, member)]; meter: the work meter or None. collect: selection mode
    (every member runs; collect(res) -> (result, winner name, candidates))"""
    work = sys.modules['rei.work']
    work_mode = meter is not None and meter.limit is not None
    caps = [MARGIN * sh * seconds for _, sh, _ in ms] if work_mode or how == 'seq' else None
    units = [round(c * work.SCALE) for c in caps] if work_mode else [None] * len(ms)
    STATS['solves'] += 1
    every = collect is not None
    wall = seconds * (1.0 - RESERVE) if every else seconds
    if how == 'member':                             # a spawned worker: only its member, then unwind out of the solve
        i, deadline = MEMBER_ONLY[0]
        if EXPECT_MEMBERS[0] is not None and EXPECT_MEMBERS[0] != len(ms):
            raise RuntimeError(f'portfolio worker: {len(ms)} members in the replay, {EXPECT_MEMBERS[0]} in the parent')
        cap = caps[i] if caps is not None else max(0.0, (deadline - _time.time()) if deadline is not None else wall)
        raise MemberDone(_run_member(ms[i][2], cap, meter if work_mode else None, units[i]))
    if how == 'seq':
        res, deltas, cancelled = _seq(ms, caps, meter if work_mode else None, units, every)
    elif how == 'spawn':
        from rei import portfolio_pool
        t0 = _time.perf_counter()
        res, deltas, cancelled, lost = portfolio_pool.run(ms, wall, meter if work_mode else None, every)
        for k, i in enumerate(lost):                # members lost with a worker: here, as the sequential runner would
            if work_mode:
                snap = dict(meter.c)
                res[i], deltas[i] = _run_member(ms[i][2], MARGIN * ms[i][1] * seconds, meter, units[i])
                meter.c.clear(); meter.c.update(snap)
            elif not any(isinstance(r, dict) and r.get('program') is not None for r in res):
                left = (wall - (_time.perf_counter() - t0)) / (len(lost) - k)
                if left > 0: res[i], deltas[i] = _run_member(ms[i][2], left, None, None)
    else:
        res, deltas, cancelled = _fork(ms, wall, caps, meter if work_mode else None, units, every)
    # res[i]: a result dict, None (finished without a fit) or ... (not finished: cancelled or past the deadline)
    from rei import scheduler
    spec = scheduler.specialist_names()
    if spec:                                        # specialist members' record entries -> the solve's record
        scheduler.add_entries([r['entry'] for (n, _, _), r in zip(ms, res) if n in spec and isinstance(r, dict) and r.get('entry')])
    winner = next((i for i, r in enumerate(res) if isinstance(r, dict) and r.get('program') is not None), None)
    if every:
        if work_mode:                               # the selector saw every member: all are charged
            for d in deltas:
                for k, v in (d or {}).items():
                    meter.c[k] = meter.c.get(k, 0) + v
        out, wname, ncand = collect(res)
        LAST.clear(); LAST.update(executor=how, k=cores(), members=[n for n, _, _ in ms], winner=wname, selected=True,
                                  candidates=ncand, done=sum(r is not ... for r in res), cancelled=cancelled)
        return out
    if work_mode:                                   # charge every member up to and including the winner
        upto = len(ms) if winner is None else winner + 1
        for d in deltas[:upto]:
            for k, v in (d or {}).items():
                meter.c[k] = meter.c.get(k, 0) + v
    LAST.clear(); LAST.update(executor=how, k=cores(), members=[n for n, _, _ in ms], winner=None if winner is None else ms[winner][0],
                              done=sum(r is not ... for r in res), cancelled=cancelled)
    return finish(None if winner is None else res[winner])


def _seq(ms, caps, meter, units, every=False):
    """members one after another in priority order, each from the same starting meter state (work mode), stopping at the
    first fit: the reference semantics of the forked executor"""
    STATS['sequential'] += 1
    res, deltas = [...] * len(ms), [None] * len(ms)
    snap = dict(meter.c) if meter is not None else None
    for i, (_, _, fn) in enumerate(ms):
        r, d = _run_member(fn, caps[i], meter, units[i])
        if meter is not None:
            meter.c.clear(); meter.c.update(snap)   # the next member starts from the same state (the charges apply later)
        res[i], deltas[i] = r, d
        if r is not None and r.get('program') is not None and not every:
            return res, deltas, len(ms) - i - 1
    return res, deltas, 0


def _fork(ms, seconds, caps, meter, units, every=False):
    """one forked process per member; the parent waits for the deciding members only"""
    STATS['forked'] += 1
    t0 = _time.perf_counter()
    n = len(ms)
    sys.stdout.flush(); sys.stderr.flush()
    kids = {}
    NF = sys.modules.get('rei.native_factorial')
    for i, (_, _, fn) in enumerate(ms):
        rfd, wfd = os.pipe()
        pid = os.fork()
        if pid == 0:                                # member process
            try:
                os.close(rfd)
                if NF is not None:                  # PARALLEL-C threads within this member's share of the cores
                    NF.PARALLEL_THREADS = max(1, cores() // n)
                cap = caps[i] if caps is not None else max(0.0, seconds - (_time.perf_counter() - t0))
                r, d = _run_member(fn, cap, meter, units[i])
                data = pickle.dumps(('ok', r, d))
            except BaseException as e:              # noqa: BLE001  (the member process must always report and exit)
                try:
                    data = pickle.dumps(('error', f'{type(e).__name__}: {e}'[:300], None))
                except BaseException:               # noqa: BLE001
                    data = b''
            try:
                view = memoryview(data)
                while view:
                    k = os.write(wfd, view); view = view[k:]
            finally:
                os._exit(0)
        os.close(wfd)
        kids[i] = (pid, rfd, bytearray())
    res, deltas = [...] * n, [None] * n
    cancelled = 0

    def kill(i):
        pid, fd, _ = kids.pop(i)
        try: os.kill(pid, signal.SIGKILL)
        except ProcessLookupError: pass
        os.close(fd)
        os.waitpid(pid, 0)

    try:
        while kids:
            fit = None if every else next((i for i in range(n) if isinstance(res[i], dict) and res[i].get('program') is not None), None)
            if fit is not None:
                for j in [j for j in kids if j > fit]:
                    kill(j); cancelled += 1
                if all(res[j] is not ... for j in range(fit)):
                    break
            if not kids:
                break
            timeout = None
            if meter is None:                       # wall budget: nothing is waited for beyond the deadline
                timeout = seconds - (_time.perf_counter() - t0)
                if timeout <= 0:
                    break
            fds = {kids[i][1]: i for i in kids}
            ready, _, _ = select.select(list(fds), [], [], timeout)
            for fd in ready:
                i = fds[fd]
                chunk = os.read(fd, 1 << 16)
                if chunk:
                    kids[i][2].extend(chunk); continue
                pid, _, buf = kids.pop(i)
                os.close(fd); os.waitpid(pid, 0)
                try:
                    tag, r, d = pickle.loads(bytes(buf))
                except Exception:                   # noqa: BLE001  (a member that died without reporting)
                    tag, r, d = 'error', None, None
                res[i] = r if tag == 'ok' else None
                deltas[i] = d
    finally:
        for j in list(kids):
            kill(j); cancelled += 1
    return res, deltas, cancelled


def _pre_solve(rei):
    """an outermost solve starts: where the spawn pool may run, it snapshots the Rei object as it is before the solve"""
    if PORTFOLIO not in ('spawn', 'auto', 'any') or (hasattr(os, 'fork') and PORTFOLIO != 'spawn'):
        return
    from rei import portfolio_pool
    portfolio_pool._pre_solve(rei)


def _register():
    from rei import scheduler
    if _pre_solve not in scheduler.PRE_SOLVE:
        scheduler.PRE_SOLVE.append(_pre_solve)


_register()
