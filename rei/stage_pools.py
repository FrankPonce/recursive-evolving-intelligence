"""PY-TO-RUST stage 1b: the forward enumerator that COMPOSE-1 and NEURO-C2 build their value pools with (experiments/NATIVE-NC2/PLAN.md).

REI_STAGE_POOLS, read at import:
  python            exnihilo.search.Enumerator, the reference
  native (default)  the Rust enumerator bidir uses, under bidir's condition (native backend on, every higher-order operator known to Rust), else Python
  check             both at every run under a work meter, compared; Python's result and charges count. One line per run goes to REI_STAGE_POOLS_LOG
Native and check apply only where charged work is the only limit of the call. If real time limits it, the stages always run the slow Python enumerator:
they gave the enumerator a share of their time and then tested everything it found without looking at the clock, so a pool ten times larger cost them their
whole budget (job nc21).

The repair for real time (NATIVE-CORE 2c): the test of the pool ends with the stage's time, and REI_STAGE_POOLS_WALL=native lets the Rust enumerator run under
real time, ended by Room when the rest of the stage could not process more programs. In the gate of 2026-12-22 3 and 8 of 724 solves still ran past 10 s by
5 % or more: NEURO-C2 built and sorted its table without looking at the clock. Fixed since; the default stays python until a run has measured the fix.
"""
from __future__ import annotations

import os
import time

from rei import engine  # noqa: F401
from exnihilo import cosmos, search
from rei import native_run

MODE = os.environ.get('REI_STAGE_POOLS', '') or 'native'
if MODE not in ('native', 'python', 'check'):
    raise ValueError(f'REI_STAGE_POOLS={MODE!r}: native, python or check')
LOG = os.environ.get('REI_STAGE_POOLS_LOG', '')
WALL = os.environ.get('REI_STAGE_POOLS_WALL', '') or 'python'
if WALL not in ('native', 'python'):
    raise ValueError(f'REI_STAGE_POOLS_WALL={WALL!r}: native or python')
AFTER = 1.0        # time of everything after the enumeration, as a multiple of Room's own sample (reading and testing one program, about 20 us).
                   # From job core4 (stage_times.py, 20 s): the rest of the stages took 7 to 15 us per program, so 1 still leaves a margin; 3 ended them at half their time


def only_work_limits():
    """True if charged work alone can end the call in progress. Read at every call from what will stop it: the clock its enumerator and its stage
    measure `seconds` with, and a portfolio member's wall deadline. False as soon as real time is one of the limits, with or without a work limit."""
    from rei import portfolio, solver, work
    m = work.active()
    if m is None or not all(getattr(t, '_v', False) and getattr(t, '_m', None) is m for t in (search.time, solver.time)): return False
    member = portfolio.MEMBER_ONLY[0]                       # (member, wall deadline or None) in a portfolio worker
    return member is None or member[1] is None


def real_deadline(seconds):
    """when (time.perf_counter()) a call that may take `seconds` from now must end in real time, or None if only charged work limits it"""
    from rei import portfolio
    if only_work_limits(): return None
    member = portfolio.MEMBER_ONLY[0]
    left = seconds if member is None or member[1] is None else min(seconds, member[1] - time.time())
    return time.perf_counter() + left


def left(deadline):
    """real seconds left, at least 0; None without a real deadline"""
    return None if deadline is None else max(0.0, deadline - time.perf_counter())


class Room:
    """Ends an enumeration when the rest of the stage needs the time left to process the programs found: AFTER times what reading and testing a program
    takes, measured on samples during the run. The samples use the kernel's own execute, which charges nothing. Asked before every batch: between two
    samples the last one counts, so programs that got slow to make cannot use up the time the rest needs."""

    def __init__(self, deadline, cases): self.deadline, self.cases, self.next, self.read, self.each = deadline, cases, 4096, 0, AFTER * 20e-6; self.at, self.kept = 0, 1.0

    def __call__(self, e):
        n = e.n
        if (self.read + (n - self.at) * self.kept) * self.each >= self.deadline - time.perf_counter(): return True      # e.n counts repeated behaviours too, e.trials does not
        if n < self.next: return False
        t0 = time.perf_counter(); new = e.trials[self.read:]; t1 = time.perf_counter(); self.read += len(new); self.at, self.kept = n, self.read / n
        if not new: self.next = n + 4096; return False
        some = [t['program'] for t in new[-256:]]; native_run.first_fit(work_execute(), some, self.cases)
        now = time.perf_counter(); self.each = AFTER * ((t1 - t0) / len(new) + (now - t1) / len(some)); room = (self.deadline - now) / self.each
        self.next = n + max(1024, min(n // 4, int(room - self.read)))
        return self.read >= room


def work_execute():
    from rei import work
    return work.pristine()['execute']


def enumerator(xs, stage, cases=None, deadline=None):
    """An enumerator over the inputs `xs`, one world, no macros. `deadline`: the stage's real_deadline; `cases`: the task's."""
    from rei import solver
    task, cases = cases, {'t': {'train': xs, 'probe': xs}}; E = solver.BIDIR_ENUMERATOR; real = not only_work_limits()
    if MODE == 'python' or (real and (MODE, WALL) != ('native', 'native')) or E is None or not getattr(E, 'eligible', lambda: True)():
        return search.Enumerator(cases, [])
    if MODE == 'native':
        e = E(cases, [])
        if real and deadline is not None and task: e.enough = Room(deadline, task)
        return e
    return Checked(E, cases, stage)


class Checked:
    """The Python enumerator, with the native one beside it. The native run comes first and is undone: counters and strict-mode counts are set back."""

    def __init__(self, native, cases, stage):
        from rei import work
        self._stage = stage; self._m = work.active(); self._equal = []
        self._native, a = self._undone(lambda: native(cases, []))
        self._e, b = self._counted(lambda: search.Enumerator(cases, [])); self._equal.append(a == b)

    def _counted(self, f):
        """(result of f, what it did to the counters); an exhausted allowance is a result here"""
        from rei import work
        from exnihilo import strict
        try: r, stop = f(), None
        except work.WorkExhausted as e: r, stop = e, str(e)
        return r, (stop, {k: self._m.c[k] for k in work.COUNTERS}, dict(strict.COUNTS), dict(strict.DETAIL))

    def _undone(self, f):
        from exnihilo import strict
        keep = [(d, dict(d)) for d in (self._m.c, strict.COUNTS, strict.DETAIL)]; notes = _notes()
        try: return self._counted(f)
        finally:
            for d, old in keep: d.clear(); d.update(old)
            _notes(notes)

    def _pool(self, e):
        """every kept program in order with its values and visits, the size of each level, trials, and the behaviour table"""
        from exnihilo import backward, pulsar
        r = next(iter(e.worlds)); inner = getattr(e, '_ne', None); dump = cosmos.dump
        sizes = inner.level_sizes() if inner is not None else [len(e.levels[r].get(i, [])) for i in range(max(e.levels[r], default=0) + 1)]
        while sizes and not sizes[-1]: sizes.pop()
        entries = [(dump(q), [None if v is pulsar.ERRV else dump(v) for v in vals], list(visits)) for q, vals, visits in e._vc[r].values()]
        tab, nums, lists = backward.build_table(e)
        return {'programs': [x[0] for x in entries], 'levels': list(sizes), 'values': [x[1] for x in entries], 'visits': [x[2] for x in entries],
                'trials': [dump(t['program']) for t in e.trials], 'table': [(k, dump(q)) for k, q in tab.items()], 'nums': dump(nums), 'lists': dump(lists)}

    def run(self, seconds, *a, **k):
        x, cx = self._undone(lambda: self._native.run(seconds, *a, **k))
        y, cy = self._counted(lambda: self._e.run(seconds, *a, **k))
        (p, _), (q, _) = self._undone(lambda: self._pool(self._native)), self._undone(lambda: self._pool(self._e))
        diff = [n for n in p if p[n] != q[n]] + [n for n, i, j in zip(('stop', 'charges', 'strict counts', 'strict detail'), cx, cy) if i != j]
        if cy[0] is None and x != y: diff.append('levels done')
        if not all(self._equal): diff.append('charges at the start')
        if LOG:
            with open(LOG, 'a', encoding='utf-8') as f:
                f.write(f'{"same" if not diff else "DIFFERENT"} {self._stage} programs={len(q["programs"])} levels={len(q["levels"])} stopped={cy[0] or "no"} {",".join(diff).replace(" ", "_")}\n')
        elif diff: raise AssertionError(f'stage pools: native and Python differ in {diff}')
        if cy[0] is not None: raise y
        return y

    def __getattr__(self, n):
        if n in ('_e', '_native', '_ne'): raise AttributeError(n)
        return getattr(self._e, n)


def _notes(put=None):
    """the per-solve memory notes of rei.work (recorded only): the native run beside the reference must not leave any"""
    from rei import work
    d = work._MEM_NOTE[0]
    if put is None: return None if d is None else {k: dict(v) for k, v in d.items()}
    if d is not None: d.clear(); d.update(put)
