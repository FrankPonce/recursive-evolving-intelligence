"""Regression test (advisor's review, 2026-12-18): decompose-v2's conditional search must find d_ifn(P, F1, F2) even when
the predicate P was generated BEFORE one of its branch bodies. The engine's `_try` checks each predicate once, against
the bodies available at that moment, and never reconsiders it."""
import unittest

from rei import engine as _engine  # noqa: F401


class _Stream:
    def __init__(self, domain): self.domain = domain; self.bodies = []


def _goal():
    from exnihilo import decompose2 as D2
    st = _Stream([10, 20, 60, 70])
    spec = D2.Spec([(10, 10), (20, 20), (60, 120), (70, 140)])     # x if x < 50 else 2x
    g = D2.Goal('map', ['input'], 0, spec, stream=st, cond=True)
    st.bodies += [(['input'], [10, 20, 60, 70]), (['P'], [False, False, True, True])]
    return g, st


class Decompose2CompletenessTest(unittest.TestCase):
    def _run(self, try_fn):
        g, st = _goal(); far = 1e18
        first = try_fn(g, None, None, None, far)                    # predicate seen; true branch (2x) not yet
        st.bodies.append((['DOUBLE'], [20, 40, 120, 140]))          # the missing branch body arrives later
        return first, try_fn(g, None, None, None, far)

    def test_engine_behaviour_is_incomplete(self):
        """Documents the engine as imported (verbatim, unchanged): the late branch is never combined with P."""
        from exnihilo import decompose2 as D2
        first, second = self._run(D2._try)
        self.assertIsNone(first)
        self.assertIsNone(second)

    def test_rei_patch_is_complete(self):
        from rei.decompose2_patch import complete_try
        first, second = self._run(complete_try)
        self.assertIsNone(first)
        self.assertEqual(second, ['d_ifn', ['P'], ['DOUBLE'], ['input']])


if __name__ == '__main__':
    unittest.main()
