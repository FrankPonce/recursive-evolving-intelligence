import random
import unittest

from exnihilo.selfknowledge import Record


def runner_rule(stats, usable, gain, entered, used, update):
    """The rule as written inline in examples/eh_learned_phases.py and eh_lifecycle.py (copied, for equality)."""
    if not update:
        est = lambda c: (stats.get(c, [0, 0])[0] + 1) / (stats.get(c, [0, 0])[1] + 2)
        return sorted(usable, key=lambda c: (-est(c), -gain[c], c))
    for c in entered: stats.setdefault(c, [0, 0])
    if used and used != 'raw':
        stats[used][0] += 1
        for c in entered[:entered.index(used) + 1]: stats[c][1] += 1
    else:
        for c in entered: stats[c][1] += 1


class SelfKnowledgeTest(unittest.TestCase):
    def test_equal_to_the_runners_rule(self):
        rng = random.Random(4); rec = Record(); stats = {}; ids = [f'm{i}' for i in range(6)]
        for _ in range(300):
            usable = rng.sample(ids, rng.randint(1, 6)); gain = {c: rng.randint(-3, 3) for c in usable}
            a = runner_rule(stats, usable, gain, None, None, False); b = rec.order(usable, key=lambda c: -gain[c])
            self.assertEqual(a, b)
            used = rng.choice(a + ['raw', None]); runner_rule(stats, usable, gain, a, used, True); rec.update(a, used)
            self.assertEqual(stats, rec.stats)

    def test_static_does_not_learn(self):
        rec = Record('static-v0'); rec.update(['a', 'b'], 'b')
        self.assertEqual(rec.order(['b', 'a']), ['a', 'b']); self.assertEqual(rec.stats, {})

    def test_round_trip(self):
        rec = Record(); rec.update(['a', 'b'], 'b'); r2 = Record.load(rec.dump())
        self.assertEqual(r2.order(['a', 'b', 'c']), rec.order(['a', 'b', 'c']))

    def test_learns_the_useful_mechanism(self):
        rec = Record()
        for _ in range(5): o = rec.order(['a', 'b', 'c']); rec.update(o, 'c')
        self.assertEqual(rec.order(['a', 'b', 'c'])[0], 'c')


if __name__ == '__main__':
    unittest.main()
