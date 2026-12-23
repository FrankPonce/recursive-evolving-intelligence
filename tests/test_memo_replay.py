"""The concept memo's one-step replay (rei.work.MEMO_FAST) leaves exactly what the event-by-event replay leaves."""
import unittest

from rei import engine  # noqa: F401

XS = [[[1], [2]], [[3], [4], [5]], [[6]], [[7], [8]], [1, 2, 3], [4, 5], [9, 8, 7, 6], [0]]


class MemoReplayTest(unittest.TestCase):
    def _hit(self, fast, body, limit_from_total=None, strict_on=False):
        """Miss then hit under one meter; returns (hit result, meter counters after the hit, strict deltas of the hit,
        exception name of the hit or None, fast/slow replay counts of the hit)."""
        from exnihilo import concept_graph as KG, strict
        from rei import work as W
        from rei.solver import ab_ctx, language
        W._CONCEPT_MEMO.clear()
        m = W.Meter()
        saved = W.MEMO_FAST
        W.MEMO_FAST = fast
        try:
            with language(), ab_ctx(), W.work_mode(m):
                ctx = strict.installed('strict-v1') if strict_on else _null()
                with ctx:
                    strict.DETAIL_ON[0] = strict_on
                    try:
                        u0 = m.units()
                        KG.learn_concept('a', body, 'list', XS)                 # miss: computed and logged
                        total = m.units() - u0
                        if limit_from_total is not None:
                            m.limit = m.units() + limit_from_total(total)
                        c0, d0 = dict(strict.COUNTS), dict(strict.DETAIL)
                        st0 = list(W.MEMO_FAST_STATS)
                        res, exc = None, None
                        try:
                            res = KG.learn_concept('b', body, 'list', XS)       # hit: replayed
                        except W.WorkExhausted as e:
                            exc = ('WorkExhausted', str(e))
                        deltas = ({k: strict.COUNTS[k] - c0.get(k, 0) for k in strict.COUNTS},
                                  {k: strict.DETAIL[k] - d0.get(k, 0) for k in strict.DETAIL},
                                  list(strict.COUNTS), list(strict.DETAIL))
                        stats = [W.MEMO_FAST_STATS[0] - st0[0], W.MEMO_FAST_STATS[1] - st0[1]]
                    finally:
                        strict.DETAIL_ON[0] = False
                        m.limit = None
        finally:
            W.MEMO_FAST = saved
        return res, dict(m.c), deltas, exc, stats

    def test_fast_path_taken_and_identical(self):
        body = ['reverse', ['sort', ['input']]]
        a = self._hit(True, body)
        b = self._hit(False, body)
        self.assertEqual(a[4], [1, 0], 'one-step replay not taken')
        self.assertEqual(b[4], [0, 1])
        self.assertEqual(a[:4], b[:4])
        self.assertGreater(a[1]['executions'], 0)

    def test_near_limit_exhausts_at_the_same_event(self):
        body = ['reverse', ['sort', ['input']]]
        for cut in (lambda t: t // 2, lambda t: t - 1, lambda t: 0):
            a = self._hit(True, body, limit_from_total=cut)
            b = self._hit(False, body, limit_from_total=cut)
            self.assertEqual(a[3][0], 'WorkExhausted')
            self.assertEqual(a[4], [0, 1], 'a replay that crosses the allowance must go event by event')
            self.assertEqual(a[:4], b[:4])
        a = self._hit(True, body, limit_from_total=lambda t: t)              # exactly at the allowance: fits
        b = self._hit(False, body, limit_from_total=lambda t: t)
        self.assertEqual(a[4], [1, 0])
        self.assertIsNone(a[3])
        self.assertEqual(a[:4], b[:4])

    def test_strict_diagnostics_identical(self):
        body = ['d_head', ['input']]                     # a list where a number is declared: strict rejects
        a = self._hit(True, body, strict_on=True)
        b = self._hit(False, body, strict_on=True)
        self.assertEqual(a[4], [1, 0])
        self.assertGreater(a[2][0].get('type_rejected', 0), 0)
        self.assertEqual(a[:4], b[:4])


class _null:
    def __enter__(self): return self
    def __exit__(self, *a): return False


if __name__ == '__main__':
    unittest.main()
