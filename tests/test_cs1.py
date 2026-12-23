"""CS-1: e_zscan (rei/scanz.py) semantics and exact compilation, and the rolling-sums lesson (rei/lesson.py) acquiring a
verified, stored, parameterized procedure."""
import json
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'CS-1'))

from rei import engine  # noqa: E402,F401
import common  # noqa: E402

FIXED = json.load(open(ROOT / 'experiments/CS-1/fixed_procedure.json'))['program']


def rolling(xs, k): return [sum(xs[i:i + k]) for i in range(len(xs) - k + 1)]


class CS1Test(unittest.TestCase):
    def test_zscan_semantics_and_compile(self):
        from rei.solver import language, ab_ctx
        from rei import to_python as TP
        from exnihilo import cosmos
        rng = random.Random(7)
        src = TP.compile_program(FIXED, 'own', limits=TP.active_limits())
        f = TP.load(src)
        with language(), ab_ctx(), common.arm_context():
            for _ in range(200):
                n = rng.randint(1, 60); xs = [rng.randint(-50, 50) for _ in range(n)]; k = rng.randint(1, n)
                self.assertEqual(cosmos.execute(FIXED, [xs, k], {}), rolling(xs, k))
                self.assertEqual(f([xs, k]), rolling(xs, k))
            with self.assertRaises(ValueError):
                cosmos.execute(['e_zscan', ['d_head', ['input']], ['d_k0', ['input']], ['input']], [1, 2], {})

    def test_lesson_acquires_procedure(self):
        from rei.solver import Rei, language
        from rei import lesson
        from rei.work import Meter, work_mode
        L = json.load(open(ROOT / 'experiments/CS-1/lesson_rolling.json', encoding='utf-8'))
        rei = Rei(mode='single-shot', memory=False)
        with language(), common.arm_context(), work_mode(Meter()):
            r = lesson.learn(rei, L, 10.0)
        self.assertIsNotNone(r['program'], r['provenance'])
        self.assertIn(r['program'], rei.library)
        self.assertTrue(r['provenance']['steps']['law_holds_on_trace'])
        self.assertEqual(r['program'][0], 'e_zscan')
        from exnihilo import cosmos
        with language(), common.arm_context():
            from rei.solver import ab_ctx
            with ab_ctx():
                for xs, k in (([1, -2, 3, 9], 2), ([5], 1), ([-1, -2, -3], 3)):
                    self.assertEqual(cosmos.execute(r['program'], [xs, k], {}), rolling(xs, k))


if __name__ == '__main__':
    unittest.main()
