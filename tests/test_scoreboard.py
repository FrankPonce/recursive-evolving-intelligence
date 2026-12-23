"""experiments/BUILD/scoreboard.py: counts, the comparison and the two reasons to refuse a run."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'BUILD'))
import scoreboard as S  # noqa: E402
from rei import work  # noqa: E402


def rows(*states, units=10 ** 11):
    return {str(i): {'id': str(i), 'fit': s != 'none', 'hidden_kernel': {'right': True, 'wrong': False}.get(s), 'units': units, 'wall_s': 1.0} for i, s in enumerate(states)}


class Table(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(S.UNIT, work.SCALE)
        t, bad = S.table({'a': rows('right', 'none', 'wrong', 'none'), 'b': rows('none', 'right', 'none', 'right')}, 4, 10)
        self.assertEqual([(v['right'], v['wrong'], v['score'], v['against_first'], v['newly_right'], v['lost']) for v in t.values()], [(1, 1, -1, 0, 0, 0), (2, 0, 2, 3, 2, 1)]); self.assertEqual(bad, [])

    def test_refusals(self):
        a = rows('right', 'none'); over = rows('right', 'none', units=int(10.2 * S.UNIT))
        self.assertEqual(len(S.table({'a': a, 'b': over}, 2, 10)[1]), 1); self.assertEqual(S.table({'a': over, 'b': over}, 2, 10)[1][1:], [])
        self.assertEqual(len(S.table({'a': a, 'b': rows('right')}, 2, 10)[1]), 1); b = rows('right', 'none'); b['1']['error'] = 'x'
        self.assertEqual(len(S.table({'a': a, 'b': b}, 2, 10)[1]), 1)


if __name__ == '__main__':
    unittest.main()
