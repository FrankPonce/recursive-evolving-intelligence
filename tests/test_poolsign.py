"""POOL-SIGN (rei/poolsign.py): sign-sensitive bodies enter the element pools, builds are uncharged and deterministic, and
nothing changes with the extra off."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import engine, poolsign  # noqa: E402,F401
from exnihilo import cosmos, pulsar, search, typed  # noqa: E402

X = ['input']


class PoolSignTest(unittest.TestCase):
    def test_sign_sensitive_bodies_enter_the_pool(self):
        from rei.solver import language, ab_ctx
        pulsar.profile('accelerated')
        with language(), ab_ctx():
            old = [q for q, _ in search.make_pools_count(1500)[('number', 'number')]]
            with poolsign.installed():
                new = [q for q, _ in search.make_pools_count(1500)[('number', 'number')]]
                again = [q for q, _ in search.make_pools_count(1500)[('number', 'number')]]
        self.assertNotIn(['abs', X], old)
        self.assertIn(['abs', X], new)
        self.assertEqual(json.dumps(new), json.dumps(again))

    def test_samples_contain_the_ordinary_ones(self):
        self.assertTrue(set(range(100)) < set(poolsign.DOMAIN))
        rows = typed.sample_rows()
        with poolsign.installed():
            self.assertEqual(typed.sample_rows()[:len(rows)], rows)
            self.assertTrue(any(min(r, default=0) < 0 for r in typed.sample_rows()))

    def test_restored_and_uncharged(self):
        from rei.solver import language, ab_ctx
        from rei.work import Meter, work_mode
        pulsar.profile('accelerated')
        before = search.make_pools_count, search._POOLS, typed.sample_rows, typed._ROW_POOLS
        m = Meter()
        with language(), ab_ctx(), work_mode(m):
            with poolsign.installed():
                u = m.units(); search.make_pools_count(300); self.assertEqual(m.units(), u)
        self.assertEqual([id(v) for v in (search.make_pools_count, search._POOLS, typed.sample_rows, typed._ROW_POOLS)], [id(v) for v in before])

    def test_reaches_a_solve_only_through_the_extra(self):
        from rei import defaults
        from rei.solver import Rei, language
        self.assertNotIn('POOLSIGN', defaults.profile_extras(()))
        rei = Rei(mode='single-shot', memory=False)
        with language():
            for extras in ((), ('POOLSIGN',)):
                rei.ss_extras = extras
                with defaults.solve_ctx(rei):
                    self.assertIs(search._POOLS is poolsign._POOLS, bool(extras))


if __name__ == '__main__':
    unittest.main()
