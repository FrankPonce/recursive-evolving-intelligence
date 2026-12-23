"""Learner.choose builds the table of entry names once per call (rei/onerei.py): the offers are identical to the earlier
choose, which rebuilt the table for every entry, on random libraries with ties (equal evidence, uses, sizes and groups)."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


class _Rei:
    def __init__(self, bodies):
        self.bodies, self.calls, self.archived = bodies, 0, []

    def names(self):
        self.calls += 1
        return dict(self.bodies)


def old_choose(L, evidence, info=None):
    """the choose before the fix, verbatim except for its name"""
    from rei.onerei import CAP, DEMOTE_AFTER
    self = L
    size = lambda n: len(str(self.rei.names().get(n)))
    demoted_ = lambda n: self.items[n]['uses'] == 0 and self.items[n]['offers'] >= DEMOTE_AFTER
    best = [sorted(grp, key=lambda n: (demoted_(n), -self.items[n]['uses'], size(n), n))[0] for grp in self.groups(evidence)]
    rank = lambda n: (-evidence[n], -self.items[n]['uses'], size(n), n)
    fresh = sorted([n for n in best if not demoted_(n)], key=rank)
    demoted = sorted([n for n in best if demoted_(n)], key=rank)
    if info is not None:
        info.update(eligible=len(evidence), groups=len(best), cut=max(0, len(best) - CAP))
    return (fresh + demoted)[:CAP]


def learner(seed, n):
    from rei import onerei
    rng = random.Random(seed)
    names = [f'd_l{rng.randrange(16 ** 8):08x}' for _ in range(n)]
    bodies = {m: ['reverse'] * rng.choice((1, 1, 2, 3)) + ['input'] for m in names}        # many equal sizes
    for m in rng.sample(names, k=min(5, n)):
        bodies[m] = ['d_tail', ['input']]                                                   # equal bodies too
    L = onerei.Learner(_Rei(bodies), on=True)
    L.items = {m: {'level': 0, 'kind': 'whole', 'offers': rng.choice((0, 1, 3, 4)), 'uses': rng.choice((0, 0, 1, 2))} for m in names}
    L._sig = {m: rng.choice(('a', 'b', 'c', 'd', 'e', m)) for m in names}                   # behaviour groups, some shared
    ev = {m: rng.choice((1, 2, 2, 3, 4)) for m in rng.sample(names, k=max(1, int(n * rng.uniform(0.3, 1.0))))}
    return L, ev


class ChooseTest(unittest.TestCase):
    def test_identical_offers_on_random_libraries(self):
        for seed in range(300):
            n = random.Random(seed).choice((1, 3, 8, 20, 60, 150))
            L, ev = learner(seed, n)
            i_old, i_new = {}, {}
            self.assertEqual(old_choose(L, ev, i_old), L.choose(ev, i_new), seed)
            self.assertEqual(i_old, i_new, seed)

    def test_one_table_build_per_call(self):
        L, ev = learner(7, 150)
        L.rei.calls = 0
        L.choose(ev)
        self.assertEqual(L.rei.calls, 1)
        L.rei.calls = 0
        old_choose(L, ev)
        self.assertGreater(L.rei.calls, 100)                                               # the earlier cost, for contrast


if __name__ == '__main__':
    unittest.main()
