import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
from exnihilo import retention  # noqa: E402

A, B, C, D = ['a', 'b'], ['c', 'd'], ['e', 'f'], ['g', 'h']


def cand(prog, **gain): return {'program': prog, 'gain': gain}


class RetentionTest(unittest.TestCase):
    def pool(self):
        # A alone helps t1 a little; A then B helps t1 a lot; B then C helps t2 a lot; D is short and useless.
        return [cand(A, t1=10), cand(B, t1=1), cand(C, t2=1), cand(D, t1=0, t2=0), cand(A + B, t1=100), cand(B + C, t2=100)]

    def test_versions(self):
        self.assertEqual(retention.VERSIONS, ('shortest-v0', 'set-greedy-v1'))
        with self.assertRaises(ValueError): retention.select(self.pool(), version='nope')

    def test_shortest_is_length_then_gain(self):
        self.assertEqual(retention.select(self.pool(), capacity=2, version='shortest-v0'), [A, B])

    def test_set_rule_values_what_stones_achieve_together(self):
        got = retention.select(self.pool(), capacity=3, version='set-greedy-v1')
        self.assertNotIn(D, got)                                     # short but useless is not kept
        self.assertLessEqual(len(got), 3)
        self.assertTrue(any(x in got for x in (A + B, A, B)))       # the high-gain composition for t1 is covered
        self.assertTrue(any(x in got for x in (B + C, C)))          # and the one for t2

    def test_kept_stones_count_as_pieces(self):
        free = retention.select(self.pool(), capacity=1, version='set-greedy-v1')
        given = retention.select(self.pool(), kept=[A + B], capacity=1, version='set-greedy-v1')
        self.assertNotEqual(free, given)                             # what is already kept changes the choice
        self.assertNotIn(A + B, given)

    def test_matches_ladder_runner_on_a_constructed_pool(self):
        """The module must choose what examples/ie3_mirror_set.py chose (the rule judged in 22.21 and 22.23)."""
        try:
            import ie3_mirror_set as S
        except Exception as e:                                       # examples need the full repository
            self.skipTest(f'examples not importable: {e}')
        per_env = {'t1': [{'spec': A, 'gain': 10}, {'spec': B, 'gain': 1}, {'spec': A + B, 'gain': 100}],
                   't2': [{'spec': C, 'gain': 1}, {'spec': B + C, 'gain': 100}, {'spec': D, 'gain': 0}]}
        SL = [p['program'] for p in retention._shortest([cand(c['spec'], **{t: c['gain']}) for t, cs in per_env.items() for c in cs])][:30]
        piece = {S.key(s): i for i, s in enumerate(SL)}; lens = sorted({len(s) for s in SL})
        ent = [S.set_entries(cs, piece, lens) for cs in per_env.values()]
        V = lambda X: sum(max([g for fs, g in e.items() if fs <= X] + [0]) for e in ent)
        X = frozenset()
        for _ in range(3): X = X | {max((i for i in range(len(SL)) if i not in X), key=lambda i: (V(X | {i}), -i))}
        mine = retention.select([cand(c['spec'], **{t: c['gain']}) for t, cs in per_env.items() for c in cs], capacity=3)
        self.assertEqual(sorted(map(json.dumps, mine)), sorted(json.dumps(SL[i]) for i in X))


if __name__ == '__main__':
    unittest.main()
