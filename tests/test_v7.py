"""Accounting v7: inside Enumerator.run the allowance is checked at every candidate boundary, so a run stops at the exact
candidate whose work crosses the allowance, in Python and in the native bidir enumerator (rei.native_enum)."""
import unittest

from tests.native_build import needs_native  # noqa: E402


def _setup():
    from rei import engine  # noqa: F401
    from rei import limits
    limits.apply('legacy-256')       # accounting v7 is the legacy-256 profile (REI's default is seq-8192 = v8)
    import rei.native_exec  # noqa: F401
    from rei import bench
    return bench


XS = [[3, 1, 4, 1, 5], [2, 7, 1, 8, 2, 8], [6, 2], [0, 0, 3]]


def _units_per_candidate(make):
    """Units after every candidate of an unlimited run(5.0): the reference trajectory the allowance is cut from."""
    from rei import work
    from exnihilo import search
    m = work.Meter(); log = []
    with work.work_mode(m):
        inner = search.Enumerator._try                      # work mode's wrapper

        e = make(); e.run(0.0)                              # builds (uncharged) element pools: not logged

        def logged(self, r, q, lvl):
            out = inner(self, r, q, lvl)
            if self is e: log.append(m.units())            # only the enumerator under test
            return out
        search.Enumerator._try = logged
        try:
            e.run(1e9, max_level=3)
        finally:
            search.Enumerator._try = inner
    return log


def _run_limited(make, limit_units):
    from rei import work
    m = work.Meter(); stop = None
    with work.work_mode(m):
        e = make(); e.run(0.0)
        m.limit = m.units() + limit_units
        try:
            e.run(1e9, max_level=3)
        except work.WorkExhausted as x:
            stop = str(x)
        finally:
            m.limit = None
    return m, stop


@needs_native
class V7Test(unittest.TestCase):
    def test_python_and_native_stop_at_the_crossing_candidate(self):
        bench = _setup()
        from rei import work
        from rei.native_enum import NativeEnumerator
        from exnihilo import search
        self.assertEqual(work.ACCOUNTING_VERSION, 'v7')
        with bench._search_contexts():
            py = lambda: search.Enumerator({'t': {'train': XS, 'probe': XS}})
            nat = lambda: NativeEnumerator({'t': {'train': XS, 'probe': XS}})
            log = _units_per_candidate(py)
            self.assertGreater(len(log), 500)
            m0 = work.Meter()
            with work.work_mode(m0):
                py().run(0.0); base = m0.units()        # construction + run(0.0) before the limit is set
            for k in (0, 1, 63, 64, 65, 200, len(log) // 2):
                limit = log[k] - base - 1                   # candidate k is the first whose units exceed the allowance
                mp, sp = _run_limited(py, limit)
                mn, sn = _run_limited(nat, limit)
                self.assertEqual(sp, 'candidate', k)
                self.assertEqual(mp.units(), log[k], k)     # stopped right after candidate k, not at a batch boundary
                self.assertEqual((sn, {c: mn.c[c] for c in work.COUNTERS}), (sp, {c: mp.c[c] for c in work.COUNTERS}), k)


if __name__ == '__main__':
    unittest.main()
