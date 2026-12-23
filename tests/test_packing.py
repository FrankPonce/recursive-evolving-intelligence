"""rei/packing.py (EXT-3 Phase 2, args-v1): reversible, boundary- and type-preserving, refuses what it cannot carry;
the wrapper lets a benchmark call a compiled REI program with its own signature."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import packing as P  # noqa: E402
from rei import to_python as TP  # noqa: E402


class PackingTest(unittest.TestCase):
    def test_roundtrip_random(self):
        rng = random.Random(5)
        for _ in range(2000):
            n = rng.randint(1, 5)
            args = tuple(rng.choice([rng.randint(-99, 99), [rng.randint(-9, 9) for _ in range(rng.randint(0, 6))]])
                         for _ in range(n))
            self.assertEqual(P.unpack(P.pack(args), n), args)

    def test_boundaries_and_types_preserved(self):
        self.assertNotEqual(P.pack(([1, 2], 3)), P.pack(([1], [2, 3])))
        self.assertNotEqual(P.pack((1, 2)), P.pack(([1], [2])))
        self.assertEqual(P.pack(([], 0)), [[], 0])
        self.assertEqual(P.pack(([4, 5],)), [4, 5])                   # arity 1: unchanged (phase-1 format)
        self.assertEqual(P.check_roundtrip([([1], 2), ([], 3)]), {'scheme': 'args-v1', 'arity': 2, 'kinds': ['list[int]', 'int']})

    def test_refusals(self):
        for bad in [('a', 1), (1.5, 2), (True, 1), ([[1]], 1), ((1, 2), 3), ({'k': 1}, 2), (10 ** 13, 1), ([0] * 257, 1)]:
            with self.assertRaises(P.NotPackable):
                P.pack(bad)
        with self.assertRaises(P.NotPackable):
            P.check_roundtrip([([1], 2), (3, 2)])                       # kinds disagree across calls
        with self.assertRaises(P.NotPackable):
            P.unpack([1, 2, 3], 2)

    def test_wrapper_calls_compiled_program(self):
        prog = ['d_last', ['d_take', ['flatten', ['input']], ['d_last', ['input']]]]   # xs[k-1] over [xs, k]
        code = TP.compile_program(prog, 'own') + '\n' + P.python_wrapper(2)
        f = TP.load(code, 'rei_entry')
        self.assertEqual(f([10, 20, 30], 2), 20)
        self.assertEqual(TP.load(code)([[10, 20, 30], 3]), 30)


if __name__ == '__main__':
    unittest.main()
