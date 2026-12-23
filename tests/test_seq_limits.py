"""Configurable sequence limits (rei/limits.py): Python reference = Rust kernel under both profiles, legacy unchanged.

For random typed programs over REI's search operators and inputs of 3 to 9,000 elements (numbers, code-point strings,
nested lists), cosmos.execute and rei_native.Kernel.execute_one must agree on status, value, error class and message,
and node visits, under legacy-256 and seq-8192. Legacy-256 must be the historical constants; seq-8192 must accept
8,192-element sequences and refuse over-limit concat/flatten results before allocating them, on both sides.
"""
import random
import unittest

from rei import engine  # noqa: F401
from tests.native_build import BUILT, needs_native
from rei import bench, limits
if BUILT:
    from rei import native_exec
from exnihilo import cosmos

LEGACY = (256, 65536, 8192, 256, False, False)


def _gen(rng, out, ops, higher, depth):
    """A random program whose declared output kind is `out` (typing is checked by the evaluators, not here)."""
    if depth <= 0 or (out in ('list', '*') and rng.random() < 0.25):
        return ['input']
    if out == 'list' and higher and rng.random() < 0.2:
        h = rng.choice(higher); name, elem, body_out, ins, _ = h
        return [name, _gen(rng, body_out, ops, (), depth - 1)] + [_gen(rng, k, ops, higher, depth - 1) for k in ins]
    cands = [(n, ins) for n, ins, o in ops if o == out or out == '*'] or [(n, ins) for n, ins, o in ops]
    n, ins = rng.choice(cands)
    return [n] + [_gen(rng, k, ops, higher, depth - 1) for k in ins]


def _inputs(rng):
    xs = []
    for n in (3, 200, 257, 1000, 4096, 8192, 8193, 9000):
        xs.append([rng.randint(-50, 50) for _ in range(n)])
        xs.append([rng.choice((0x41, 0x61, 0x20, 0xe9, 0x4e2d, 0x1f600)) for _ in range(n)])   # a string as code points
    xs.append([[rng.randint(0, 9) for _ in range(90)] for _ in range(90)])                     # flatten: 8,100 elements
    xs.append([[rng.randint(0, 9) for _ in range(100)] for _ in range(100)])                   # flatten: 10,000 elements
    return xs


def _python(p, x):
    meter = {'nodes': 0, 'bytes': 0}; tok = cosmos._meter.set(meter)
    try:
        return 0, cosmos.execute(p, x, {}), meter['nodes']
    except (ValueError, TypeError, KeyError, OverflowError, RecursionError) as e:
        return 1, (type(e).__name__, str(e)), meter['nodes']
    finally:
        cosmos._meter.reset(tok)


def _native(K, p, x):
    s, v, n = K.execute_one(p, x, None)
    return s, ((type(v).__name__, str(v)) if s == 1 else v), n


@needs_native
class SeqLimits(unittest.TestCase):
    def setUp(self):
        self._prof = limits.active()

    def tearDown(self):
        limits.apply(self._prof)          # leave the process in the profile it had (later tests see REI's default)

    def test_legacy_profile_is_the_historical_constants(self):
        limits.apply('legacy-256')
        cur = limits.current()
        self.assertEqual(cur['python'], LEGACY)
        self.assertEqual(cur['native'], LEGACY)
        self.assertEqual(cosmos.PRECHECK, {})

    def test_python_equals_native_under_both_profiles(self):
        self.assertTrue(native_exec.ready)
        rng = random.Random(8192)
        with bench._search_contexts():
            ops = [(n, v[0], v[1]) for n, v in cosmos.OPS.items() if not n.startswith('d_k')]
            higher = [(n,) + tuple(v[:4]) for n, v in cosmos.HIGHER.items()]
            progs = [_gen(rng, rng.choice(('list', 'number', 'list')), ops, higher, rng.randint(1, 4)) for _ in range(300)]
            progs += [['concat', ['input'], ['input']], ['flatten', ['input']], ['flatten', ['pair', ['input'], ['input']]],
                      ['concat', ['reverse', ['input']], ['d_take', ['input'], ['d_k5', ['input']]]], ['h_map', ['add', ['input'], ['input']], ['input']]]
            xs = _inputs(rng)
            for prof in ('legacy-256', 'seq-8192'):
                limits.apply(prof)
                K = native_exec.kernel()
                self.assertIsNotNone(K)
                ok = err = 0
                for p in progs:
                    for x in xs:
                        py, nat = _python(p, x), _native(K, p, x)
                        self.assertNotEqual(nat[0], 2, (prof, p))
                        self.assertEqual(py, nat, (prof, p, len(x)))
                        ok += py[0] == 0; err += py[0] == 1
                self.assertGreater(ok, 200, prof); self.assertGreater(err, 200, prof)

    def test_long_sequences_and_prechecks(self):
        with bench._search_contexts():
            long = list(range(8192)); K = None
            for prof, accept in (('legacy-256', False), ('seq-8192', True)):
                limits.apply(prof); K = native_exec.kernel()
                for p, x, want in ((['reverse', ['input']], long, accept),
                                   (['concat', ['input'], ['input']], list(range(4097)), False),
                                   (['concat', ['input'], ['input']], list(range(4096)), accept),
                                   (['flatten', ['input']], [list(range(100))] * 100, False),
                                   (['flatten', ['input']], [list(range(90))] * 90, accept)):
                    py, nat = _python(p, x), _native(K, p, x)
                    self.assertEqual(py, nat, (prof, p[0], len(x)))
                    self.assertEqual(py[0] == 0, want, (prof, p[0], len(x), py[1] if py[0] else None))
                    if not want and len(x) <= 8192 and prof == 'seq-8192':
                        self.assertEqual(py[1], ('ValueError', 'collection bound'))
            # pre-allocation: under seq-8192 the 10,000-element flatten is refused before the operator runs
            calls = []
            orig = cosmos.OPS['flatten']
            cosmos.OPS['flatten'] = (orig[0], orig[1], lambda x: calls.append(1) or orig[2](x))
            try:
                self.assertEqual(_python(['flatten', ['input']], [list(range(100))] * 100)[0], 1)
            finally:
                cosmos.OPS['flatten'] = orig
            self.assertEqual(calls, [])

    def test_v8_element_charges(self):
        # seq-8192 = accounting v8: a first-order operator costs 1 + floor((argument + result lengths) / 64) visits
        from rei import work
        with bench._search_contexts():
            limits.apply('seq-8192'); K = native_exec.kernel()
            self.assertEqual(work.ACCOUNTING_VERSION, 'v8')
            x = list(range(8192)); y = list(range(8000))
            for p, z, want in ((['reverse', ['input']], x, 2 + (8192 + 8192) // 64),
                               (['length', ['input']], x, 2 + 8192 // 64),
                               # 6 nodes; d_k3: 8000 // 64; d_take: (8000 + 3) // 64; concat: (3 + 8000 + 8003) // 64
                               (['concat', ['d_take', ['input'], ['d_k3', ['input']]], ['input']], y, 6 + 125 + 125 + 250),
                               # 5 nodes; d_k5 and d_take 128 each; h_map (higher-order) none; body: 5 x (abs, input)
                               (['h_map', ['abs', ['input']], ['d_take', ['input'], ['d_k5', ['input']]]], x, 5 + 128 + 128 + 10)):
                py, nat = _python(p, z), _native(K, p, z)
                self.assertEqual(py[0], 0, p)
                self.assertEqual(py, nat, p)
                self.assertEqual(py[2], want, (p, py[2]))
            # fuel covers the extra visits: 65,535 runs out on repeated passes over 8,192 elements
            deep = ['input']
            for _ in range(9): deep = ['reverse', deep]
            py, nat = _python(deep, x), _native(K, deep, x)
            self.assertEqual(py, nat); self.assertEqual(py[0], 0)       # 9 x 257 + 1 visits
            limits.apply('legacy-256')
            self.assertEqual(work.ACCOUNTING_VERSION, 'v7')
            self.assertEqual(_python(['reverse', ['input']], list(range(200)))[2], 2)

    def test_strict_pre_checks_govern_under_strict(self):
        # under strict-v1 the wrappers' own pre-allocation checks refuse (and count) over-limit concat/flatten results,
        # as the native strict path does (a failing strict check calls the Python wrapper); cosmos.PRECHECK stands aside
        from exnihilo import strict
        with bench._search_contexts():
            limits.apply('seq-8192')
            with strict.installed():
                self.assertEqual(cosmos.PRECHECK, {})
                c0 = strict.COUNTS['resource_rejected']
                for p, x in ((['concat', ['input'], ['input']], list(range(4097))), (['flatten', ['input']], [list(range(100))] * 100)):
                    self.assertEqual(_python(p, x)[0], 1)
                self.assertEqual(strict.COUNTS['resource_rejected'] - c0, 2)
            self.assertEqual(set(cosmos.PRECHECK), {'concat', 'flatten'})

    def test_admit_input_length(self):
        limits.apply('legacy-256')
        limits.admit([[1] * 256])
        with self.assertRaises(ValueError):
            limits.admit([[[1] * 257]])
        limits.apply('seq-8192')
        limits.admit([[1] * 8192])
        with self.assertRaises(ValueError):
            limits.admit([[1] * 8193])


if __name__ == '__main__':
    unittest.main()
