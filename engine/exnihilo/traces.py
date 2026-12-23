"""Attempt traces and graded evaluation (docs/INVENTION_ENGINE.md 35.2, on explore/invention-engine). Off by default:
nothing in Genesis calls this module; `search.py` and `schedule.py` are unchanged.

A TracingEnumerator is a schedule.ResumableEnumerator whose observation hook also records, for every NEW behaviour
(a candidate whose outputs on the distinct visible inputs differ from every earlier candidate's), a fit mask: bit i is
set when the candidate's output on visible input i equals the target output. Masks are aligned with the task's
distinct visible inputs in case order (the same order the target key uses). Exact fit on every visible case remains
the only acceptance; masks are evidence for construction.

Retention (bounded): for each distinct non-zero mask, the FIRST program reaching it in enumeration order (which is
level by level, so a lowest-level representative; not proven globally smallest), up to CAP masks; later new masks
are counted as discarded, and the candidate count at which the cap was first reached is recorded.
"""
import json
import time

from . import schedule
from .cosmos import dump
from .genesis import _ctx, _inputs

CAP = 64


def _undefined(o): return isinstance(o, dict) and o.get('__undefined__')


class TracingEnumerator(schedule.ResumableEnumerator):
    def arm(self, task):
        super().arm(task)
        ys, seen = [], set()
        for c in task['cases']:
            if dump(c['input']) not in seen: seen.add(dump(c['input'])); ys.append(c['output'])
        self._yd = [dump(y) for y in ys]
        self.trace = {'n_cases': len(ys), 'masks': {}, 'hist': [0] * (len(ys) + 1), 'new_behaviours': 0, 'undefined_outputs': 0,
                      'cap': CAP, 'cap_reached_at': None, 'discarded_masks': 0}

    def _observe(self, r, q, lvl, key):
        super()._observe(r, q, lvl, key)
        if key in self.seen[r]: return
        t = self.trace; t['new_behaviours'] += 1; out = json.loads(key); m = 0
        for i, (o, yd) in enumerate(zip(out, self._yd)):
            if _undefined(o): t['undefined_outputs'] += 1
            elif dump(o) == yd: m |= 1 << i
        t['hist'][bin(m).count('1')] += 1
        if m and m not in t['masks']:
            if len(t['masks']) < CAP: t['masks'][m] = {'program': q, 'level': lvl, 'order': self.generated}
            else:
                t['discarded_masks'] += 1
                if t['cap_reached_at'] is None: t['cap_reached_at'] = self.generated


def search(g, task, seconds=None, cands=None, traced=True, strict=None):
    """Forward search only (no backward phase), exactly as Genesis's resumable forward enumerator. Returns
    (program or None, enumerator). With traced=False the plain ResumableEnumerator runs, for overhead comparisons.
    strict='strict-v1' runs the strict operator set (section 37) inside the substrate."""
    import contextlib
    from . import strict as _strict
    with _ctx(g.state['substrate']), (_strict.installed(strict) if strict else contextlib.nullcontext()):
        xs = _inputs(task); cls = TracingEnumerator if traced else schedule.ResumableEnumerator
        e = cls({'t': {'train': xs, 'probe': xs}}); e.run(0.0); e.arm(task); t0 = time.perf_counter()
        e.exhausted = None
        try: p = e.slice(seconds=seconds, cands=cands)
        except MemoryError: p = None; e.exhausted = 'memory'          # an ordinary recorded outcome, not a crash (36.2)
        e.wall = time.perf_counter() - t0
    return p, e


def attempt(p, e, top=8):
    """A bounded attempt record: what an organism can keep about one reasoning attempt."""
    t = e.trace; full = (1 << t['n_cases']) - 1; ms = sorted(t['masks'], key=lambda m: (-bin(m).count('1'), t['masks'][m]['order']))
    pair = next(([a, b] for i, a in enumerate(ms) for b in ms[i + 1:] if a | b == full), None)
    best = bin(ms[0]).count('1') if ms else 0
    if p is not None: kind = 'solved'
    elif getattr(e, 'exhausted', None): kind = f'resource exhausted ({e.exhausted})'
    elif not ms: kind = 'nothing fitted any case'
    else: kind = 'partial fits only'
    return {'outcome': kind, 'n_cases': t['n_cases'], 'best_cases_fitted': best, 'masks_kept': len(ms), 'masks_discarded': t['discarded_masks'],
            'cap_reached_at': t['cap_reached_at'], 'complementary_pair': pair is not None,
            'pair': [{'mask': m, 'program': t['masks'][m]['program'], 'level': t['masks'][m]['level']} for m in pair] if pair else None,
            'best_partial': [{'mask': m, 'cases': bin(m).count('1'), 'program': t['masks'][m]['program'], 'level': t['masks'][m]['level']} for m in ms[:top]],
            'hist': t['hist'], 'new_behaviours': t['new_behaviours'], 'generated': e.generated, 'levels_done': e.done,
            'undefined_outputs': t['undefined_outputs'], 'wall': round(getattr(e, 'wall', 0.0), 3)}
