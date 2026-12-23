"""Long-lived meters: cumulative work units beyond 2**53 (about 25 reference hours) keep native = Python, no fallback.

The native meter mirror computes Meter.seconds() = units / SCALE; with a plain f64 division of converted operands it would
differ from Python's correctly rounded int / int beyond 2**53, so the adapters used to refuse ('units beyond exact float
range', C2-DEV 2026-12-20). The mirror now divides exactly as Python does (search::div_round).
"""
import random
import unittest

from rei import engine  # noqa: F401
from tests.native_build import BUILT, needs_native
if BUILT:
    from rei import native_enum  # noqa: F401  (puts rei_native on sys.path)
    import rei_native


@needs_native
class BigUnitsTest(unittest.TestCase):
    def test_division_matches_python(self):
        rng = random.Random(53); S = 10 ** 11
        cases = [(2 ** 53 + k, S) for k in range(-64, 64)] + [((2 ** 53 + 1) * S, S), (2 ** 60, 3), (3 * 2 ** 70 + 1, 2 ** 17 + 1)]
        cases += [(rng.randrange(1, 2 ** 100), S) for _ in range(5000)] + [(rng.randrange(1, 2 ** 62), rng.randrange(1, 2 ** 40)) for _ in range(5000)]
        for a, b in cases:
            for x in (a, -a):
                self.assertEqual(rei_native.units_to_seconds(x, b), x / b, (x, b))

    def test_adapter_accepts_a_long_lived_meter(self):
        from rei import native_factorial as NF, work as W
        m = W.Meter(); m.c['generated'] += 4 * 2 ** 53 // m.units_rate['generated'] + 1
        self.assertGreater(m.units(), 2 ** 53)
        with W.work_mode(m):
            ms, reason = NF._meter_state()
        self.assertIsNone(reason)


if __name__ == '__main__':
    unittest.main()
