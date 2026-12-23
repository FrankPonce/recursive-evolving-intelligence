"""Reasoning scheduler: resumable forward search and protected phase allocation (2026-12-02; Astra's audit of SEL-1).

Problem it addresses (RESULTS "SEL-1 audit"): Genesis's W20R gave backward search the whole remaining deadline, so
accumulated witnesses starved resumed forward search; and `search.Enumerator.run` re-creates the generators of an
unfinished level, so "resumed" forward search re-traversed candidates instead of continuing.

ResumableEnumerator  a search.Enumerator (subclass; search.py itself is pinned by PREREG_PROP1A and unchanged) whose
                     level generators persist across slices (MS1's Resumable, examples/ms1_controller_v2.py), with
                     budgets checked per candidate so that slices of k candidates traverse EXACTLY the candidate
                     sequence of one uninterrupted run (tests/test_schedule.py). It stops at the first program whose
                     behaviour equals the target and that fits every visible case (via the _observe hook, so it works
                     under every execution profile).
run_schedule         executes a list of phases [(mode, share)] over one deadline. Unused time of a phase flows to the
                     next; a phase never takes more than its share plus that carry-over, so the final forward
                     continuation is protected. Modes are pluggable callables, so later reasoning modes (analogy,
                     resumable backward) join without replacing the scheduler.
Named schedules (fixed policies; no learned scheduler):
  W20R        forward 20 %, backward up to the deadline, forward with whatever is left (Genesis's PROP-1A schedule,
              now with exact continuation)
  P20-50-30   forward 20 %, backward at most 50 %, forward >= 30 % (+ carry-over)
  P20-30-50   forward 20 %, backward at most 30 %, forward >= 50 % (+ carry-over)
Backward search is not yet resumable: a backward phase that hits its cap loses its partial search (recorded).
"""
import time

from . import search
from .cosmos import dump, execute

ERR = (ValueError, TypeError, KeyError, OverflowError, RecursionError, ZeroDivisionError, IndexError)

SCHEDULES = {
    'W20R': [('F', 0.2), ('B', 1.0), ('F', 1.0)],
    'P20-50-30': [('F', 0.2), ('B', 0.5), ('F', 1.0)],
    'P20-30-50': [('F', 0.2), ('B', 0.3), ('F', 1.0)],
}


class Found(Exception):
    pass


class Budget(Exception):
    pass


def fits(p, cases):
    try: return all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in cases)
    except ERR: return False


class ResumableEnumerator(search.Enumerator):
    def arm(self, task):
        """Bind a task: target behaviour key (raw outputs on the distinct visible inputs) and the visible cases."""
        xs, ys, seen = [], [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); xs.append(c['input']); ys.append(c['output'])
        self.task = task; self.ykey = dump(ys); self.cur = 1; self.gens = None; self.live = set(); self.done = 0
        self.generated = 0; self.spent = 0.0; self.found = None; self._hit = None

    def _observe(self, r, q, lvl, key):
        if key == self.ykey: self._hit = q

    def _step(self, r, q):
        self._hit = None; self.generated += 1
        self._try(r, q, self.cur)
        if self._hit is not None and fits(self._hit, self.task['cases']): raise Found(self._hit)

    def slice(self, seconds=None, cands=None, max_level=12):
        """Continue the enumeration for `seconds` and/or `cands` generated candidates (checked per candidate).
        Returns the found program or None. Exactly resumable: generators are kept between calls."""
        if self.found is not None: return self.found
        t0 = time.perf_counter(); g0 = self.generated
        try:
            while self.cur <= max_level:
                if self.gens is None: self.gens = {r: self._gen(r, self.cur) for r in self.worlds}; self.live = set(self.worlds)
                while self.live:
                    for r in sorted(self.live):
                        for _ in range(64):
                            if (cands is not None and self.generated - g0 >= cands) or (seconds is not None and time.perf_counter() - t0 >= seconds):
                                raise Budget()
                            try: q = next(self.gens[r])
                            except StopIteration: self.live.discard(r); break
                            self._step(r, q)
                self.done = self.cur; self.cur += 1; self.gens = None
        except Found as f: self.found = f.args[0]
        except Budget: pass
        finally: self.spent += time.perf_counter() - t0
        return self.found


def run_schedule(phases, seconds, forward, backward):
    """phases: [(mode, share)], shares of the TOTAL budget; forward(sec) / backward(sec) run a mode for at most sec
    seconds and return a program or None. Returns (program, mode that found it, per-phase log)."""
    t0 = time.perf_counter(); log = []; carry = 0.0; modes = {'F': forward, 'B': backward}
    for i, (m, share) in enumerate(phases):
        left = seconds - (time.perf_counter() - t0)
        if left <= 0: break
        last = i == len(phases) - 1
        cap = left if last else min(left, share * seconds + carry)
        t1 = time.perf_counter(); p = modes[m](cap); used = time.perf_counter() - t1
        carry = max(0.0, cap - used) if not last else 0.0
        log.append({'phase': i, 'mode': m, 'cap': round(cap, 3), 'used': round(used, 3), 'found': p is not None})
        if p is not None: return p, m, log
    return None, None, log
