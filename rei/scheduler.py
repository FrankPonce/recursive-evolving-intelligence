"""P2 + P4: the shared reasoning scheduler with budget-preserving stage allowances.

Problem it removes: computational displacement. A mechanism that spends part of a solve before or inside a baseline
stage shrank every later stage's fractional cap (each cap is a share of the time left), so a specialist taxed the
baseline: deduce's 1.0 s cap fell to 0.95 s and a solve was lost (TYPED-SYNTH), a conditional synthesizer inside deduce's
share pushed deduce solves past their time (COND/COVER).

Rules
  baseline   the stages (COMPOSE when on, deduce, bidir, the REI-best plan's peers) keep exactly today's caps, computed by
             today's code from the task budget; nothing runs before them. With no specialist installed the scheduler
             changes nothing (rows identical to main).
  specialists run on an explicit reallocation: each declares `share`, a fraction of the ORIGINAL task budget S0 (the
             seconds of the outermost Rei.solve). The sum is reserved from the baseline's TAIL only: the last stage, which
             today takes whatever is left (REI-best's last peer; the last own component without REI-best), loses exactly
             the reserve; every other stage's cap is untouched. Placements:
               'post'     after ordinary reasoning fails, in registry order, each with min(share x S0, time left)
               parallel   under a wall budget with the PARALLEL-B portfolio on, as extra members after the baseline ones
                          (same share under a work budget; the whole time under a wall budget)
             The solve's total work allowance still caps everything (rei/work.py).
  dispatch   deterministic: specialists in registry order; within a specialist, its candidates in stream order; the first
             candidate whose program fits the visible cases is the answer. Never by finish time.

Specialist interface: an object with `name`, `share`, `fits(program, cases)` (its checker) and `propose(task, snapshot,
budget, cancel) -> iterable of Candidate` (a generator may yield several; it should check `cancel.cancelled` and `budget.left()`). `snapshot` is the
knowledge snapshot of the solve (offered library, its digest, the rei object, the stage library list). Candidate fields:
program, source mechanism, signature (outputs on the visible inputs), complexity (nodes), work consumed (virtual seconds
under a work budget), knowledge dependencies (library entries called) and uncertainty (None when not estimated).

Records (training data for a later learned scheduler, and the separation the lifelong rows need): LAST holds, per outermost
solve, S0, each baseline stage's cap as today's code computes it ('today'), as it got it ('given'; they differ only at the
tail, by the specialists' reserve: displacement_s) and its share of S0 ('nominal'); the knowledge snapshot (entries,
offered, digest); every specialist's budget, work, candidates and whether it was accepted; the winning source. In lifelong
rows this separates the two causes of a lost solve: budget displacement (displacement_s > 0, caps below today's) and
learning-history interference (a changed knowledge digest with today's caps).

Portability: no clock, thread or memory assumption is built in. Budgets come from RESOURCES[PROFILE] (desktop / mobile;
environment REI_RESOURCE_PROFILE): worker threads for parallel members, a memory ceiling per member and a latency factor
for wall budgets. The work meter (virtual time) or a monotonic clock is the only time source.

Switch: REI_SPECIALISTS=a,b (names in SPECIALIST_FACTORIES, e.g. cond, poly) installs specialists for every solve;
install(spec) does it in-process. Default: none.
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import sys
import time as _time
from dataclasses import dataclass, field

RESOURCES = {
    'desktop': {'threads': None, 'memory_mb': None, 'latency_factor': 1.0},   # None: whatever the host gives
    'mobile': {'threads': 2, 'memory_mb': 512, 'latency_factor': 1.0},
}
PROFILE = os.environ.get('REI_RESOURCE_PROFILE', 'desktop') or 'desktop'


def resources():
    return dict(RESOURCES.get(PROFILE, RESOURCES['desktop']))


@dataclass
class Candidate:
    program: object
    source: str
    signature: tuple | None = None
    complexity: int | None = None
    work: float | None = None
    deps: tuple = ()
    uncertainty: float | None = None


class Cancel:
    def __init__(self):
        self.cancelled = False

    def cancel(self):
        self.cancelled = True


class Budget:
    """seconds of the active clock (virtual under a work budget) from creation; threads / memory from RESOURCES"""
    def __init__(self, seconds, threads=1, memory_mb=None):
        self.seconds, self.threads, self.memory_mb = max(0.0, float(seconds)), threads, memory_mb
        self.t0 = now()

    def spent(self):
        return now() - self.t0

    def left(self):
        return max(0.0, self.seconds - self.spent())


def now():
    """the solve's clock: the work meter's virtual seconds (read without a charge), else a monotonic clock"""
    w = sys.modules.get('rei.work')
    m = w.active() if w is not None else None
    return m.seconds() if m is not None else _time.perf_counter()


# ---- registry -----------------------------------------------------------------------------------------------------------
SPECIALISTS = []                  # installed specialists, in dispatch order
SPECIALIST_FACTORIES = {}         # name -> callable() returning a specialist (rei/specialists.py registers cond, poly)


@contextlib.contextmanager
def install(*specs):
    SPECIALISTS.extend(specs)
    try:
        yield
    finally:
        for s in specs:
            SPECIALISTS.remove(s)


def install_from_env():
    """REI_SPECIALISTS=a,b: the named specialists for every solve (unknown or unavailable names are an error)"""
    names = [x.strip() for x in os.environ.get('REI_SPECIALISTS', '').split(',') if x.strip()]
    if not names:
        return
    from rei import specialists  # noqa: F401  (registers the factories)
    for n in names:
        if n not in SPECIALIST_FACTORIES:
            raise ValueError(f'unknown specialist {n!r} (known: {sorted(SPECIALIST_FACTORIES)})')
        SPECIALISTS.append(SPECIALIST_FACTORIES[n]())


def reserve_share():
    return sum(float(s.share) for s in SPECIALISTS)


# ---- per-solve scope ------------------------------------------------------------------------------------------------------
ORIGINAL = [None]                 # S0: seconds of the outermost Rei.solve in progress
LAST = {}                         # record of the last outermost solve
_REC = [None]


OUTER = [None]                    # the outermost Rei.solve's (task, seconds, meter counters at its start or None)
PRE_SOLVE = []                    # callables(rei) run when an outermost solve starts (rei/portfolio_pool.py snapshots there)


@contextlib.contextmanager
def solve_scope(seconds, task=None, rei=None):
    """entered by Rei.solve: the outermost call fixes S0 and opens the record (no clock read, no charge); it also keeps the
    outermost call's arguments and meter state, from which a spawned portfolio worker replays the solve"""
    if ORIGINAL[0] is not None:
        yield; return
    ORIGINAL[0] = float(seconds)
    w = sys.modules.get('rei.work')
    m = w.active() if w is not None else None
    OUTER[0] = (task, float(seconds), dict(m.c) if m is not None and m.limit is not None else None)
    for f in PRE_SOLVE:
        f(rei)
    rec = {'S0': float(seconds), 'caps': {}, 'specialists': [], 'source': None, 'reserve': reserve_share() * float(seconds)}
    _REC[0] = rec
    try:
        yield
    finally:
        ORIGINAL[0] = None; _REC[0] = None; OUTER[0] = None
        nominal = rec['caps']
        rec['displacement_s'] = round(sum(max(0.0, v['today'] - v['given']) for v in nominal.values()), 9)   # by specialists
        LAST.clear(); LAST.update(rec)


@contextlib.contextmanager
def metered_phase(seconds, enabled=True):
    """A phase of a solve with its OWN work share (item 1, phase accounting): under a work budget the meter's limit is
    lowered to (units now + seconds) for the block, so an inner solve can never consume the outer allowance and a later
    phase (a promised fallback) always keeps its share. Exhausting the phase's share ends the phase only: the block is left
    early and st['exhausted'] is True (the caller treats it as 'nothing found'); exhausting the solve's own allowance
    propagates as before. Without a work budget (or enabled=False) nothing changes: the phase is bounded by its seconds."""
    w = sys.modules.get('rei.work')
    m = w.active() if w is not None else None
    lim0 = m.limit if m is not None else None
    st = {'metered': False, 'exhausted': False}
    if not enabled or lim0 is None:
        yield st
        return
    m.limit = min(lim0, m.units() + round(max(0.0, seconds) * w.SCALE))
    st['metered'] = True
    try:
        yield st
    except w.WorkExhausted:
        if m.units() > lim0:
            raise
        st['exhausted'] = True
    finally:
        m.limit = lim0


def tail_reserve(left=None):
    """seconds the baseline's last stage leaves to the installed specialists (0 without specialists). `left`: the tail's
    cap today (REI-best's last peer passes it, and it is recorded)"""
    if not SPECIALISTS or ORIGINAL[0] is None:
        return 0.0
    r = reserve_share() * ORIGINAL[0]
    if left is not None:
        note_cap('reibest-tail', None, left, left - r)
    return r


def note_cap(stage, share, today, given):
    """a baseline stage's cap: `today` = what today's code gives it, `given` = what it got (they differ only at the tail,
    by the specialists' reallocation); `nominal` = its share of S0 (records only)"""
    rec = _REC[0]
    if rec is not None and stage not in rec['caps']:
        rec['caps'][stage] = {'nominal': None if share is None else round(share * rec['S0'], 9), 'today': round(today, 9), 'given': round(given, 9)}


def note_knowledge(rei, offer, lib):
    rec = _REC[0]
    if rec is None or 'knowledge' in rec:
        return
    names = sorted(rei.names()) if hasattr(rei, 'names') else []
    rec['knowledge'] = {'entries': len(names), 'offered': len(lib),
                        'digest': hashlib.sha1('\n'.join(names).encode('utf-8')).hexdigest()[:12]}


def note_source(src):
    rec = _REC[0]
    if rec is not None and rec['source'] is None:
        rec['source'] = src


def row_fields():
    """the fields a harness row records about the last solve"""
    return {k: LAST.get(k) for k in ('S0', 'reserve', 'caps', 'displacement_s', 'knowledge', 'specialists', 'source')} if LAST else None


# ---- dispatch -------------------------------------------------------------------------------------------------------------
def snapshot(rei, task, lib, offer):
    rec = _REC[0] or {}
    return {'rei': rei, 'lib': list(lib), 'offer': None if offer is None else sorted(offer),
            'knowledge': rec.get('knowledge'), 'S0': ORIGINAL[0]}


def first_fit(spec, task, snap, budget, fits):
    """run one specialist; the first candidate whose program fits the visible cases (or None), and the record entry"""
    cancel = Cancel(); entry = {'name': spec.name, 'budget_s': round(budget.seconds, 9), 'candidates': 0, 'accepted': False}
    found = None
    w = sys.modules.get('rei.work')
    meter = w.active() if w is not None else None
    lim0 = meter.limit if meter is not None else None
    if lim0 is not None:                    # work budget: the specialist's own allowance inside the solve's
        safety = round(0.001 * (ORIGINAL[0] or 0.0) * w.SCALE)    # a specialist that runs out ends itself, not the solve
        meter.limit = min(lim0 - safety, meter.units() + round(budget.seconds * w.SCALE))
    try:
        for c in spec.propose(task, snap, budget, cancel):
            entry['candidates'] += 1
            if c is not None and c.program is not None and fits(c.program):
                if lim0 is not None and meter.units() > meter.limit:
                    break                   # nothing found beyond the specialist's allowance is accepted
                found = c; cancel.cancel(); break
            if budget.left() <= 0:
                break
    except _errors() as e:
        entry['error'] = type(e).__name__
    except BaseException as e:              # the specialist's allowance ran out (rei.work.WorkExhausted)
        if w is None or not isinstance(e, w.WorkExhausted) or lim0 is None or meter.units() > lim0:
            raise                           # the solve's own allowance: the solve ends as without specialists
        entry['exhausted'] = True
    finally:
        if lim0 is not None:
            meter.limit = lim0
    entry['work_s'] = round(budget.spent(), 9)
    if found is not None:
        entry.update(accepted=True, complexity=found.complexity, deps=list(found.deps), uncertainty=found.uncertainty)
    return found, entry


def _errors():
    from exnihilo.reasoning import ERR
    return ERR


def first_baseline():
    """True for the first baseline run of the outermost solve; later runs in the same solve (MH2's component-alone
    alternatives re-entering Rei._solve) get no specialist pass"""
    rec = _REC[0]
    if rec is None:
        return True
    rec['baselines'] = rec.get('baselines', 0) + 1
    return rec['baselines'] == 1


def run_post(rei, task, lib, offer, left):
    """'post' placement: after the baseline found nothing, each specialist with min(share x S0, time left). Returns the
    result dict Rei._solve returns, or None."""
    if not SPECIALISTS or ORIGINAL[0] is None:
        return None
    snap = snapshot(rei, task, lib, offer)
    for spec in list(SPECIALISTS):
        cap = min(float(spec.share) * ORIGINAL[0], max(0.0, left()))
        if cap <= 0:
            break
        res = resources()
        budget = Budget(cap, threads=res['threads'] or 1, memory_mb=res['memory_mb'])
        found, entry = first_fit(spec, task, snap, budget, lambda p: spec.fits(p, task['cases']))
        rec = _REC[0]
        if rec is not None: rec['specialists'].append(entry)
        if found is not None:
            note_source(found.source)
            return {'program': found.program, 'via': found.source, 'ok': lambda cases, s=spec, p=found.program: s.fits(p, cases)}
    return None


def bounded(stages):
    """run the baseline stages under the solve's allowance minus the specialists' reserve (work budget): a baseline that
    overruns its stage caps is stopped there, so the reserve survives; returns the stages' result, or None when the
    lowered allowance ran out. Without a work budget the tail cap reduction alone keeps the reserve."""
    w = sys.modules.get('rei.work')
    meter = w.active() if w is not None else None
    lim0 = meter.limit if meter is not None else None
    if lim0 is None or not SPECIALISTS or ORIGINAL[0] is None:
        return stages()
    meter.limit = lim0 - round(tail_reserve() * w.SCALE)
    try:
        return stages()
    except w.WorkExhausted:
        if meter.units() > lim0:
            raise                                   # the solve's own allowance (cannot happen below the lowered one)
        rec = _REC[0]
        if rec is not None: rec['baseline_bounded'] = True
        return None
    finally:
        meter.limit = lim0


def portfolio_members(rei, task, lib, offer):
    """the installed specialists as PARALLEL-B members after the baseline ones: [(name, share, member)]"""
    out = []
    if not SPECIALISTS or ORIGINAL[0] is None:
        return out
    snap = snapshot(rei, task, lib, offer)
    for spec in list(SPECIALISTS):
        def member(cap, spec=spec):
            budget = Budget(cap, threads=1, memory_mb=resources()['memory_mb'])
            found, entry = first_fit(spec, task, snap, budget, lambda p: spec.fits(p, task['cases']))
            # the record entry travels with the result (a forked or spawned member's own record is lost otherwise)
            return {'program': found.program if found is not None else None, 'via': found.source if found is not None else None,
                    'entry': entry}
        out.append((spec.name, float(spec.share), member))
    return out


def add_entries(entries):
    """specialist record entries from portfolio members (in registry order), into the current solve's record"""
    rec = _REC[0]
    if rec is not None:
        rec['specialists'].extend(entries)


def specialist_names():
    return {s.name for s in SPECIALISTS}


def fits_for(source):
    """the checker of a specialist's program by its source name (portfolio results come back as (program, via))"""
    for s in SPECIALISTS:
        if s.name == source:
            return s.fits
    return None
