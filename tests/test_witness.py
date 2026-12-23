"""WITNESS-2: witness outcomes are sound (IMPOSSIBLE only when brute force finds no program of that shape), the
alignment graph matches brute-force enumeration of alignments, and the deduce adapter finds what the greedy alignment
missed (index filters), exact slicing constants beyond deduce's fixed range, and concat of two structural steps."""
import itertools
import random
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def alignments(x, y):
    """All index sets S (sorted) with [x[i] for i in S] == y (brute force)."""
    return [S for S in itertools.combinations(range(len(x)), len(y)) if [x[i] for i in S] == list(y)]


class TestWitness(unittest.TestCase):
    def test_alignment_matches_brute_force(self):
        from rei import engine  # noqa: F401
        from rei import witness as W
        rng = random.Random(7)
        for _ in range(400):
            x = [rng.randrange(3) for _ in range(rng.randint(0, 7))]
            y = [rng.randrange(3) for _ in range(rng.randint(0, 4))]
            labels, n = W.alignment(x, y)
            al = alignments(x, y)
            if not al:
                self.assertIsNone(labels); continue
            self.assertEqual(n, len(al))
            for i, lab in enumerate(labels):
                kept = [i in S for S in al]
                self.assertEqual(lab, 'keep' if all(kept) else 'drop' if not any(kept) else 'both')

    def test_filter_impossible_is_sound(self):
        from rei import engine  # noqa: F401
        from rei import witness as W
        rng = random.Random(11)
        for _ in range(300):
            vals = [[rng.randrange(4) for _ in range(rng.randint(1, 6))] for _ in range(2)]
            if rng.random() < 0.5:                        # a real filter output half of the time
                keep = {v: rng.random() < 0.5 for v in range(4)}
                outs = [[a for a in v if keep[a]] for v in vals]
            else:
                outs = [[rng.randrange(4) for _ in range(rng.randint(0, 3))] for _ in range(2)]
            r = W.w_filter(vals, outs)
            exists = any(all([a for a in v if dict(zip(range(4), bits))[a]] == o for v, o in zip(vals, outs))
                         for bits in itertools.product((True, False), repeat=4))
            self.assertEqual(r.outcome == W.IMPOSSIBLE, not exists, (vals, outs, r.outcome))

    def test_slicing_and_concat_witnesses(self):
        from rei import engine  # noqa: F401
        from rei import witness as W
        vals = [list(range(12)), list(range(5, 20))]
        self.assertEqual(W.w_take(vals, [v[:8] for v in vals]).spec, 8)
        self.assertEqual(W.w_drop(vals, [v[9:] for v in vals]).spec, 9)
        self.assertTrue(W.w_take(vals, [v[:8] for v in vals[:1]] + [vals[1][:7]]).prunes)
        self.assertTrue(W.w_concat_right([[1, 2, 3]], [[2]]).prunes)
        self.assertEqual(W.w_concat_right([[1, 2, 3]], [[1]]).spec, [[2, 3]])
        self.assertEqual(W.w_scan_state([[1, 1, 0]], [[1, 0, 0]]).outcome, W.EXACT)
        self.assertTrue(W.w_scan_state([[1, 1], [1]], [[1, 0], [0]]).prunes)     # (0,1) -> 1 and (0,1) -> 0
        self.assertEqual(W.w_scan_hidden([[1, 1], [1]], [[1, 0], [0]]).outcome, W.AMBIGUOUS)   # hidden register: no proof
        self.assertEqual(W.witness('nope', 'x').outcome, W.UNSUPPORTED)
        self.assertEqual(W.w_filter([['a', 'b', 'a']], [['a', 'a']]).outcome, W.EXACT)        # type-generic

    def test_deduce_adapter(self):
        from rei import engine  # noqa: F401
        from rei import deduce as D, witness_deduce as WD
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute, dump

        def task(f, xs):
            return {'cases': [{'input': x, 'output': f(x)} for x in xs]}
        rng = random.Random(3)
        xs = [[rng.randrange(10) for _ in range(rng.randint(10, 14))] for _ in range(6)]
        cases = {'index filter (greedy misses)': (lambda x: [v for i, v in enumerate(x) if i >= 2], 'e_filteri'),
                 'take 9': (lambda x: x[:9], 'd_take'),
                 'concat(tail, reverse)': (lambda x: x[1:] + x[::-1], 'concat')}
        with language(), ab_ctx():
            for name, (f, head) in cases.items():
                t = task(f, xs)
                with WD.installed():
                    p = D.deduce(t, [], 5.0)
                self.assertIsNotNone(p, name)
                self.assertTrue(all(dump(execute(p, c['input'], {})) == dump(c['output']) for c in t['cases']), name)
            self.assertEqual(D.candidates_for.__module__, 'rei.deduce')       # restored on exit


if __name__ == '__main__':
    unittest.main()
