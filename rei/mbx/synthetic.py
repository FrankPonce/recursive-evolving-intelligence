"""Controlled synthetic feedback for Gate 2 (no REI solver, no hidden data).

Two task types over random integer lists. Each task's shortlist has three useless anchors and four eligible memories in
a random CTX order (so ACT's fourth is right about a quarter of the time). A planted rule decides which eligible
memory "is used": the sorting memory on sort-type tasks, the reversing memory on reverse-type tasks. Every memory
gets a FRESH reference per task, so success requires generalizing from program structure and behavior, never from
identity. `sham=True` replaces the outcome with a coin flip independent of the selection: a learner must then stay
near chance (anything better means leakage or a bug).
"""
from __future__ import annotations

from fractions import Fraction

from rei.mbx.rng import SplitMix64
from rei.mbx.types import Candidate, CognitiveOutcome, LearnerTask, MemoryRecord

OPS = {
    'sort': lambda x: tuple(sorted(x)),
    'reverse': lambda x: tuple(reversed(x)),
    'd_tail': lambda x: x[1:],
    'd_init': lambda x: x[:-1],
    'unique': lambda x: tuple(dict.fromkeys(x)),
    'd_nsort': lambda x: tuple(sorted(x, reverse=True)),
    'd_every2': lambda x: x[::2],
}
ANCHOR_OPS = ('d_tail', 'd_init', 'unique')
DISTRACTORS = ('d_nsort', 'd_every2')


def _lst(rng, lo=3, hi=7):
    return tuple(rng.uniform(20) for _ in range(lo + rng.uniform(hi - lo + 1)))


class SyntheticWorld:
    def __init__(self, seed=1):
        self.rng = SplitMix64(seed)
        self.n = 0

    def task(self):
        """(LearnerTask, candidates, right_op)."""
        rng, i = self.rng, self.n
        self.n += 1
        kind = 'sort' if rng.uniform(2) == 0 else 'reverse'
        xs = [_lst(rng) for _ in range(3)]
        if kind == 'sort':
            cases = tuple((x, tuple(sorted(x))[1:]) for x in xs)
        else:
            cases = tuple((x, tuple(reversed(x)) + (0,)) for x in xs)
        task = LearnerTask(cases)
        eligible = ['sort', 'reverse'] + list(DISTRACTORS)
        order = []
        while eligible:                                   # random CTX order of the eligible memories
            order.append(eligible.pop(rng.uniform(len(eligible))))
        ops = list(ANCHOR_OPS) + order
        cands = []
        for r, op in enumerate(ops):
            origin = (((4, 1, 3), OPS[op]((4, 1, 3))),)
            rec = MemoryRecord(ref=f't{i:05d}-{op}', op_name='d_m%010x' % (i * 16 + r), program=(op, ('input',)),
                               cases=origin, via='bidir')
            cands.append(Candidate(rec, tuple(OPS[op](x) for x, _ in cases), 0.5, r, len(ops)))
        return task, cands, kind

    def outcome(self, decision, cands, right, sham=False):
        sel = next(c for c in cands if c.ref == decision.selected_ref)
        op = sel.record.program[0]
        ok = (self.rng.uniform(4) == 0) if sham else (op == right)
        deps = frozenset({sel.record.op_name}) if ok and not sham else frozenset()
        return CognitiveOutcome(decision.decision_id, sel.ref, available=True, accepted=ok, solution_dependencies=deps,
                                work_consumed=Fraction(3 if ok else 10), allowance=Fraction(10), via='bidir' if ok else None)


def run(controller, n_train=200, n_eval=100, seed=1, sham=False):
    """Train in learning mode, then evaluate greedy decisions in exam mode on fresh tasks. Returns eval accuracy."""
    w = SyntheticWorld(seed)
    for _ in range(n_train):
        t, cands, right = w.task()
        d = controller.choose_activation(t, cands, mode='learn')
        controller.observe(d, w.outcome(d, cands, right, sham))
    hits = 0
    for _ in range(n_eval):
        t, cands, right = w.task()
        d = controller.choose_activation(t, cands, mode='exam')
        hits += next(c for c in cands if c.ref == d.selected_ref).record.program[0] == right
    return Fraction(hits, n_eval) if n_eval else None
