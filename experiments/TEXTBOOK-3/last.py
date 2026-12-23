"""TEXTBOOK-3 (PLAN.md): TEXTBOOK-1's six functions, offered only after REI's ordinary stages found nothing. Taught knowledge,
development evidence. experiments/EXT-3/bench_mode.py uses this module instead of TEXTBOOK-1's offer.py if REI_TEXTBOOK_PLACE is set:

  REI_TEXTBOOK_PLACE   first  TEXTBOOK-1's arm as it is (offer.ctx)
                       last   a specialist of rei/scheduler.py, placement 'post', share 0.2 (REI_TEXTBOOK = PICK6 or PLACEBO)
  REI_TEXTBOOK_TIMES   1      real time spent in the picker, in COMPOSE-1's call and in the functions goes into the row (either place)

last, for a solve of S seconds:
  the ordinary stages keep today's caps; under a work budget the scheduler stops them at 0.8 S (rei.scheduler.bounded). The last
  stage is not told about the reserve, so until 0.8 S everything is exactly what it is without the textbook. In real time there is
  no such stop, and the last stage's cap is lowered instead, as for every specialist.
  a program fits: nothing of this module runs, and the check of alternatives gets its usual time (no reserve there).
  none fits: the picker, charged at once; then COMPOSE-1's stage with the functions as operators, for at most its usual share of S.
  The functions stay installed until the hidden check is done if they gave the answer; otherwise they are gone before NEURO-C2 runs.
Tasks the picker or COMPOSE-1 cannot take (anything but lists of integers in and out) get no specialist: exactly the solve without it.
"""
from __future__ import annotations

import contextlib
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'TEXTBOOK-1'))
import offer as T  # noqa: E402  (frozen: textbook, picker, charge)

VERSION = 'textbook-last-v1'
SHARE = 0.2
PLACES = ('first', 'last')


def takes(task):
    """what both the picker and COMPOSE-1 accept: a list of integers in and out in every case"""
    return bool(task['cases']) and all(type(v) is list and all(type(a) is int for a in v) for c in task['cases'] for v in (c['input'], c['output']))


class Times:
    """real seconds by part, only with REI_TEXTBOOK_TIMES=1"""

    def __init__(self): self.on = os.environ.get('REI_TEXTBOOK_TIMES') == '1'; self.s = {'picker': 0.0, 'stage': 0.0, 'functions': 0.0}; self.calls = 0

    def part(self, name, f, *a):
        if not self.on: return f(*a)
        t0 = time.perf_counter()
        try: return f(*a)
        finally: self.s[name] += time.perf_counter() - t0

    def op(self, op):
        """the operator with its time counted; a new function object, so only for a timed run"""
        if not self.on: return op
        f = op[2]

        def timed(*a):
            self.calls += 1
            return self.part('functions', f, *a)
        return (*op[:2], timed)

    def note(self, info):
        if self.on: info['times'] = {**{k: round(v, 6) for k, v in self.s.items()}, 'calls': self.calls}


class Last:
    """the specialist; one object per task"""
    name = 'textbook'

    def __init__(self, info, arm, task, n, times): self.info, self.arm, self.task, self.n, self.times = info, arm, task, n, times; self.ran, self.installed = False, []

    @property
    def share(self):
        """the reserve belongs to the solve's own pass: none once this ran, and none in MH2's runs of single components"""
        from rei import compose1
        return 0.0 if self.ran or compose1.SKIP[0] else SHARE

    def install(self, offer):
        from exnihilo import cosmos
        for i, k in sorted(offer, key=lambda o: o[0]):      # textbook order, not rank, as in offer.ctx
            e = T.book()[i]
            for name, op in [T.spec(e)] + ([T.spec(e, k)] if k is not None else []):
                if name in cosmos.OPS: raise ValueError(f'operator {name} is already installed')
                cosmos.OPS[name] = self.times.op(op); self.installed.append(name)

    def remove(self):
        from exnihilo import cosmos
        for name in self.installed: cosmos.OPS.pop(name, None)
        self.installed = []

    def propose(self, task, snap, budget, cancel):
        from exnihilo.cosmos import size
        from rei import compose1, scheduler
        self.ran = True; self.info.update(ran=True, start_s=round(scheduler.now(), 6))
        offer, spent = self.times.part('picker', T.chosen, self.arm, self.task, self.n)
        self.info.update(offered=len(offer), picker_visits=spent, names=[T.book()[i]['name'] + ('' if k is None else f' k={k}') for i, k in offer])
        T._charge_active(spent)                             # may end this specialist; NEURO-C2 then has the rest
        seconds = min(compose1.SHARE * snap['S0'], budget.left())
        if not offer or seconds <= 0: return
        kept = False
        try:
            self.install(offer)
            p = self.times.part('stage', compose1.stage, snap['rei'], {'cases': task['cases']}, seconds, snap['offer'])
            if p is not None and compose1.fits(p, task['cases']) and not over():
                kept = True
        finally:
            if not kept: self.remove()
        if kept: yield scheduler.Candidate(p, self.name, complexity=size(p), work=budget.spent())

    def fits(self, p, cases):
        from rei import compose1
        from rei.solver import ab_ctx
        with ab_ctx(): return compose1.fits(p, cases)


def over():
    """True if the specialist's own allowance is used up: the scheduler would refuse the program"""
    from rei import work
    m = work.active()
    return m is not None and m.limit is not None and m.units() > m.limit


@contextlib.contextmanager
def first(rei, task, times):
    """offer.ctx, unchanged; with times its picker and operators are wrapped for this task"""
    if not times.on:
        with T.ctx(rei, task) as info: yield info
        return
    chosen, spec, made = T.chosen, T.spec, {}

    def timed_spec(e, k=None):
        n, op = spec(e, k)
        if n not in made: made[n] = times.op(op)
        return n, made[n]
    T.chosen = lambda *a: times.part('picker', chosen, *a); T.spec = timed_spec
    try:
        with T.ctx(rei, task) as info:
            try: yield info
            finally: times.note(info)
    finally: T.chosen, T.spec = chosen, spec


@contextlib.contextmanager
def ctx(rei, task):
    """Around one solve and the hidden check after it. Yields the row's record."""
    place = os.environ['REI_TEXTBOOK_PLACE']; times = Times()
    if place not in PLACES: raise ValueError(f'REI_TEXTBOOK_PLACE={place!r}: one of {PLACES}')
    if place == 'first':
        with first(rei, task, times) as info: yield info
        return
    arm = os.environ['REI_TEXTBOOK']; n = int(os.environ.get('REI_TEXTBOOK_N') or 6)
    if arm not in ('PICK6', 'PLACEBO'): raise ValueError(f'REI_TEXTBOOK={arm!r}: place last takes PICK6 or PLACEBO')
    info = {'version': VERSION, 'arm': arm, 'place': 'last', 'takes': takes(task), 'ran': False, 'offered': 0, 'picker_visits': 0}
    if not info['takes']:
        yield info; return
    from exnihilo import reasoning
    from rei import compose1, scheduler, solver, work  # noqa: F401  (solver sets the hook below)
    me = Last(info, arm, task, n, times); hook, own_pass = reasoning.TAIL_RESERVE[0], scheduler.first_baseline

    def tail(left=None):
        m = work.active()
        return 0.0 if m is not None and m.limit is not None else hook(left)       # charged work: scheduler.bounded alone keeps the reserve
    reasoning.TAIL_RESERVE[0] = tail
    # If COMPOSE-1 or CONST-1 answered, MH2's first run of a single component would pass for the solve's own pass: one more charged clock read
    scheduler.first_baseline = lambda: not compose1.SKIP[0] and own_pass()
    try:
        with scheduler.install(me): yield info
    finally:
        reasoning.TAIL_RESERVE[0], scheduler.first_baseline = hook, own_pass; me.remove(); times.note(info)
