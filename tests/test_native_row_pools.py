"""PY-TO-RUST stage 1: typed.row_pools built by the Rust enumerator equals the engine's own build."""
import contextlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rei import engine  # noqa: F401
from exnihilo import cosmos, folds, numeric, pulsar, strict, typed

ROOT = Path(__file__).resolve().parents[1]
try:
    from rei import native_enum as NE
    from rei import native_exec as NX
except Exception:  # noqa: BLE001  (no native build)
    NE = None


@contextlib.contextmanager
def fresh():
    saved = dict(typed._ROW_POOLS); typed._ROW_POOLS.clear()
    try: yield
    finally: typed._ROW_POOLS.clear(); typed._ROW_POOLS.update(saved)


@contextlib.contextmanager
def operators(**ops):
    assert not set(ops) & set(cosmos.OPS)
    cosmos.OPS.update(ops)
    try: yield
    finally:
        for n in ops: cosmos.OPS.pop(n)


def named(body): return ('list',), 'list', lambda x, e=body: cosmos.execute(e, x, {})


@unittest.skipIf(NE is None or not NX.ready, 'no native build')
class RowPools(unittest.TestCase):
    def same(self, cap=None, max_ops=3):
        counts = []; out = []
        for mode in ('python', 'native'):
            old, NE.ROW_POOLS = NE.ROW_POOLS, mode
            try:
                with fresh():
                    was = dict(strict.COUNTS); out.append(list(NE.row_pools_native(typed.row_pools, cap, max_ops).items()))
                    counts.append({k: strict.COUNTS[k] - was[k] for k in was})
            finally: NE.ROW_POOLS = old
        self.assertEqual(cosmos.dump(out[0]), cosmos.dump(out[1]))               # programs, levels, order, names of the pools
        self.assertEqual(out[0], out[1]); self.assertEqual(counts[0], counts[1])
        self.assertTrue(all(type(e) is tuple for _, v in out[1] for e in v)); self.assertGreater(len(out[0][0][1]), 50)

    def test_equal_for_the_tables_rei_uses(self):
        from rei import const1
        from rei.solver import ab_ctx, language
        pulsar.profile('accelerated')
        self.same()                                                             # the bare tables
        with language():
            self.same()
            with ab_ctx(): self.same()
            for extra in ({}, {'d_lt1': named(['d_tail', ['reverse', ['input']]])},
                          {'d_lt2': named(['sorted', ['input']]), 'd_lt3': named(['d_tail', ['d_tail', ['input']]])}):
                with contextlib.ExitStack() as st:
                    for c in (operators(**extra), folds.installed(), numeric.installed(), typed.installed(), strict.installed('strict-v1')): st.enter_context(c)
                    self.same()
            with const1.literals_installed({7, 41, -3}): self.same()

    def test_equal_at_other_caps_and_depths(self):
        from rei.solver import language
        with language():
            for cap, ops in ((1500, 2), (400, 3), (5000, 3)): self.same(cap, ops)

    def test_operators_that_fail_or_return_other_kinds(self):
        def bad(x): raise ValueError('no')

        def odd(x):
            if len(x) % 2: raise ValueError('odd')
            return len(x) / 4
        with operators(d_bad=(('list',), 'list', bad), d_odd=(('list',), 'number', odd), d_big=(('list',), 'number', lambda x: 1e13)): self.same()

    def test_work_mode_uses_it_uncharged_and_the_switch_goes_back(self):
        from rei import work as W
        from rei.solver import language
        old = NE.ROW_POOLS, W.NATIVE_EXEC; W.NATIVE_EXEC = True; seen = []; real = NE.row_pools_native
        try:
            for NE.ROW_POOLS in ('native', 'python'):
                m = W.Meter()
                with language(), fresh(), W.work_mode(m):
                    before = dict(m.c); a = typed.row_pools(); b = typed.row_pools()
                    self.assertIs(a, b)                                         # one build, then the cache
                    self.assertEqual({k: v for k, v in m.c.items() if k != 'cache_build_calls'}, {k: v for k, v in before.items() if k != 'cache_build_calls'})
                    self.assertEqual(m.c['cache_build_calls'], before['cache_build_calls'] + 2); self.assertEqual(m.excluded['typed.row_pools'][0], 2)
                    seen.append(cosmos.dump(list(a.items())))
        finally: NE.ROW_POOLS, W.NATIVE_EXEC = old
        self.assertIs(NE.row_pools_native, real); self.assertEqual(seen[0], seen[1])

    def test_check_mode_logs_every_build_and_sees_a_difference(self):
        code = ("from rei import engine, native_enum as NE\nfrom exnihilo import typed\nfrom rei.solver import language\n"
                "with language():\n NE.row_pools_native(typed.row_pools); NE.row_pools_native(typed.row_pools)\n typed._ROW_POOLS.clear()\n"
                " real = typed.row_pools\n def other(*a):\n  p = real(*a); p['list', 'bool'].pop(); return p\n NE.row_pools_native(other)\n")
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / 'log'
            subprocess.run([sys.executable, '-c', code], cwd=ROOT, check=True, env={**os.environ, 'REI_ROW_POOLS': 'check', 'REI_ROW_POOLS_LOG': str(log)})
            self.assertEqual([x.split()[0] for x in log.read_text(encoding='utf-8').splitlines()], ['same', 'DIFFERENT'])


if __name__ == '__main__': unittest.main()
