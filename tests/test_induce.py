"""LANG-2b I1 (rei/induce.py): the body synthesizer, the deduce hook, and the switch-off identity."""
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import engine  # noqa: F401,E402  (engine on sys.path)


def _ctx():
    from rei.solver import ab_ctx, language
    import contextlib
    st = contextlib.ExitStack(); st.enter_context(language()); st.enter_context(ab_ctx())
    return st


def _task(fn, seed=3, n=8, hidden=12):
    rng = random.Random(seed)

    def draw(k, lo, hi):
        return [rng.randint(lo, hi) for _ in range(rng.randint(4, 9))]
    vis = [draw(0, 0, 30) for _ in range(n)]
    hid = [draw(0, 0, 60) for _ in range(hidden)]
    return ({'cases': [{'input': x, 'output': fn(x)} for x in vis]},
            [{'input': x, 'output': fn(x)} for x in hid])


def _run(p, x):
    from exnihilo.cosmos import execute
    return execute(p, x, {})


class TestSynthesizer(unittest.TestCase):
    def test_finds_smallest_bodies_deterministically(self):
        from rei import induce as I
        with _ctx():
            rows = [{'x': v} for v in (3, 1, 4, 1, 5, 9, 2, 6)]
            g = I.Grammar(variables=[('x', ['input'])], constants=I.data_constants([(r['x'], 3 * r['x'] + 2) for r in rows]))
            b1 = I.synthesize(rows, [3 * r['x'] + 2 for r in rows], g, I.Budget(deadline=float('inf')))
            b2 = I.synthesize(rows, [3 * r['x'] + 2 for r in rows], g, I.Budget(deadline=float('inf')))
            self.assertIsNotNone(b1)
            self.assertEqual(b1, b2)
            self.assertTrue(all(_run(b1, r['x']) == 3 * r['x'] + 2 for r in rows))

    def test_window_variables_and_caps(self):
        from rei import induce as I
        with _ctx():
            rows = [{'l': a, 'x': b, 'r': c, 'sum': a + b + c, 'max': max(a, b, c), 'min': min(a, b, c)}
                    for a, b, c in ((1, 2, 3), (4, 0, 7), (2, 9, 5), (8, 8, 1), (3, 6, 0))]
            h = I.Hypothesis('window', ('l', 'x', 'r'), 'same')
            g = I.Grammar(variables=h.grammar_vars(), constants=list(range(11)))
            b = I.synthesize(rows, [r['l'] + r['r'] for r in rows], g, I.Budget(deadline=float('inf')))
            self.assertIsNotNone(b)
            self.assertTrue(all(_run(b, [r['l'], r['x'], r['r']]) == r['l'] + r['r'] for r in rows))
            nothing = I.synthesize(rows, [hash((r['l'], r['x'])) % 97 for r in rows], g,
                                   I.Budget(deadline=float('inf'), max_candidates=2000))
            self.assertIsNone(nothing)                       # the candidate cap stops an unreachable target


class TestDeduceHook(unittest.TestCase):
    CASES = {
        'neighbour sum (same length)': lambda xs: [xs[i - 1 if i else 0] + xs[i + 1 if i + 1 < len(xs) else i] for i in range(len(xs))],
        'pairwise difference + 3 (length - 1)': lambda xs: [xs[i + 1] - xs[i] + 3 for i in range(len(xs) - 1)],
        'two-op map': lambda xs: [(3 * v + 1) % 7 for v in xs],
    }

    def test_induction_solves_and_generalizes(self):
        from rei import deduce as D, induce as I
        with _ctx():
            for name, fn in self.CASES.items():
                task, hidden = _task(fn)
                with I.enabled('I1'):
                    p = D.deduce(task, [], 30.0)
                self.assertIsNotNone(p, name)
                self.assertTrue(all(_run(p, c['input']) == c['output'] for c in task['cases']), name)
                self.assertTrue(all(_run(p, c['input']) == c['output'] for c in hidden), name)

    def test_switch_off_is_identity(self):
        from rei import deduce as D, induce as I
        self.assertIsNone(D.INDUCE)
        with _ctx():
            for name, fn in list(self.CASES.items()) + [('plain map', lambda xs: [v + 5 for v in xs])]:
                task, _ = _task(fn, seed=11)
                before = D.deduce(task, [], 2.0)
                with I.enabled('I1'):
                    pass
                self.assertIsNone(D.INDUCE)
                after = D.deduce(task, [], 2.0)
                self.assertEqual(before, after, name)


class TestWorkMode(unittest.TestCase):
    def test_charged_and_deterministic(self):
        from rei import deduce as D, induce as I
        from rei import work as W
        fn = TestDeduceHook.CASES['pairwise difference + 3 (length - 1)']
        task, hidden = _task(fn, seed=5)
        results = []
        with _ctx():
            for _ in range(2):
                m = W.Meter()
                with W.work_mode(m), I.enabled('I1'):
                    p = D.deduce(task, [], 2.0)
                results.append((p, dict(m.c)))
            m0 = W.Meter()
            with W.work_mode(m0):
                p0 = D.deduce(task, [], 2.0)
        (p1, c1), (p2, c2) = results
        self.assertEqual(p1, p2)
        self.assertEqual(c1, c2)                      # identical logical and recorded counters across runs
        self.assertGreater(c1['generated'], m0.c['generated'])   # synthesis is charged as enumeration
        if p1 is not None:
            self.assertTrue(all(_run(p1, c['input']) == c['output'] for c in hidden))


class TestV7Stop(unittest.TestCase):
    """Accounting v7: synthesis stops at the exact charge (defer == 0) or candidate (defer > 0) crossing the allowance."""

    def _run(self, limit, defer=0):
        from rei import induce as I, work as W
        rows = [{'x': v} for v in (3, 1, 4, 1, 5, 9, 2, 6, 5, 3)]
        targets = [hash((r['x'], 7)) % 97 for r in rows]           # unreachable: synthesis runs until stopped
        g = I.Grammar(variables=[('x', ['input'])], constants=list(range(11)))
        m = W.Meter(); log = []
        with W.work_mode(m):
            real = m.charge

            def charge(k, n=1):
                real(k, n); log.append(m.units())
            m.charge = charge
            m.defer = defer
            if limit is not None:
                m.limit = limit
            stop = None
            try:
                I.synthesize(rows, targets, g, I.Budget(deadline=float('inf'), max_candidates=3000))
            except W.WorkExhausted as e:
                stop = str(e)
            units = m.units()
            m.defer = 0
            del m.charge
        return log, units, stop

    def test_exact_charge_stop(self):
        with _ctx():
            full, _, stop = self._run(None)
            self.assertIsNone(stop)
            for L in (full[10] - 1, full[len(full) // 2] + 1, full[-7]):
                _, units, stop = self._run(L)
                self.assertIsNotNone(stop)
                self.assertEqual(units, next(u for u in full if u > L))   # the first charge whose units exceed L

    def test_candidate_stop_inside_enumeration(self):
        with _ctx():
            full, _, _ = self._run(None)
            L = full[len(full) // 2]
            _, units, stop = self._run(L, defer=1)
            self.assertEqual(stop, 'candidate')
            self.assertGreater(units, L)
            self.assertLessEqual(units - L, max(b - a for a, b in zip(full, full[1:])) * 3)  # within one candidate


if __name__ == '__main__':
    unittest.main()
