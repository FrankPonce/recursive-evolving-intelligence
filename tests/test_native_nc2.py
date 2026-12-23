"""PY-TO-RUST stage 3a: NEURO-C2's scores, softmax and sampler in Rust equal the Python bit for bit."""
import json
import math
import random
import struct
import tempfile
import unittest
from pathlib import Path

from rei import neuro_c2 as N, solver, work

RN = None
try:
    from rei import native_enum
    RN = native_enum.rei_native if hasattr(native_enum.rei_native, 'Nc2') else None
except Exception:  # noqa: BLE001  (no native build)
    pass
bits = lambda x: 'nan' if x != x else struct.pack('d', x)


class FakePool:
    """what propose reads of a Pool, filled at random"""
    targets = [[1]] * 3

    def __init__(self, r, n):
        self.r, self.kinds, self.sig, self.enc = r, [], [], []; self.vf = []
        for _ in range(n): self.grow()

    n = property(lambda self: len(self.kinds))

    def signature(self, i): return self.sig[i]

    def grow(self):
        r = self.r; self.enc.append((str(self.n),)); self.sig.append(bytes(r.choice((0, 8, 32, 40, 255, r.randrange(256))) for _ in range(3)))
        self.kinds.append(r.choice(N.KINDS)); self.vf.append([r.choice((0.0, 1.0, 1 / 3, r.random(), r.randrange(21) / 20)) for _ in range(N.N_V)])


@unittest.skipIf(RN is None, 'no native build with Nc2')
class NativeNc2(unittest.TestCase):
    def setUp(self): self.old = N.PROPOSE, N.PROPOSE_LOG, solver.BIDIR_ENUMERATOR; solver.BIDIR_ENUMERATOR = native_enum.NativeEnumerator

    def tearDown(self): N.PROPOSE, N.PROPOSE_LOG, solver.BIDIR_ENUMERATOR = self.old

    def test_sums_exponentials_and_draws(self):
        r = random.Random(1); plain = 0
        for n in range(30000):
            e = r.choice((1, 10, 300)); xs = [r.choice((0.0, -0.0, r.uniform(-1, 1) * 10 ** r.uniform(-e, e), r.uniform(-1, 1))) for _ in range(r.randrange(30))]
            if n % 50 == 0 and xs: xs[r.randrange(len(xs))] = r.choice((math.inf, -math.inf, 1.7e308, math.nan))
            if n % 7 == 0: xs += [-x for x in xs]
            self.assertEqual(bits(float(sum(xs))), bits(RN.nc2_sum(xs)), xs); a = 0.0
            for x in xs: a += x
            plain += bits(a) != bits(float(sum(xs)))
        self.assertGreater(plain, 1000)                              # a plain loop would not do
        for _ in range(200000):
            x = -r.random() * 10 ** r.uniform(-20, 2.9); self.assertEqual(math.exp(x), RN.nc2_exp(x))
        g = RN.Nc2(list(r.getstate()[1])); self.assertEqual([r.random() for _ in range(3000)], [g.random() for _ in range(3000)])
        self.assertEqual(tuple(g.state()), r.getstate()[1])

    def both(self, pool, seed, model, ops, steps=1):
        """the same calls in Python and Rust: tuples, generator, charges, statistics"""
        a, b = random.Random(seed), random.Random(seed); nat = N.NativePropose(RN, pool, pool.vf, b); short = 0
        for _ in range(steps):
            for op in ops:
                got = []
                for f in (lambda: N.propose(pool, op, model, pool.vf, rng=a), lambda: nat.propose(op, model, pool.vf)):
                    m = work.Meter(); was = N.STATS['scores']
                    with work.work_mode(m): got.append((f(), dict(m.c), N.STATS['scores'] - was))
                self.assertEqual(got[0], got[1]); short += len(got[0][0]) < N.K
            pool.grow(); nat.add(pool.n - 1, pool.vf[-1])
        nat.close(); self.assertEqual(a.getstate(), b.getstate())
        return short

    def test_proposals_on_random_pools(self):
        N.PROPOSE = 'native'; r = random.Random(2); model = N.load(); self.assertIsNotNone(model); short = 0
        for seed in range(12): short += self.both(FakePool(r, r.choice((1, 2, 4, 40, 150))), seed, model, N.OP_NAMES, steps=2)
        self.assertGreater(short, 10)                                # few values: fewer tuples than asked for, or none
        short = self.both(FakePool(r, 30), 5, None, N.OP_NAMES)       # no model: every score 0, all ties
        big = {'w': {f'{op}/{p}': [r.uniform(-300, 300) for _ in range(20 + 4 * (p > 0))] for op in N.OP_NAMES for p in range(3)}}
        self.both(FakePool(r, 60), 6, big, N.OP_NAMES)                # one value takes all the mass, the others underflow
        self.both(FakePool(r, 5), 7, big, N.OP_NAMES, steps=3)

    def test_whole_searches_and_the_exhausted_allowance(self):
        from exnihilo import cosmos
        from rei.solver import ab_ctx, language
        X = ['input']; model = N.load(); xs = [[4, 1, 7], [2, 9], [5, 5, 1, 3]]
        with tempfile.TemporaryDirectory() as d:
            N.PROPOSE_LOG = str(Path(d, 'log')); stops = set()
            for ys in ([[99, -3], [0], [7]], [x + sorted(x) for x in xs], [[sum(x)] for x in xs]):
                for limit in (None, 0.0005, 0.002):
                    got = []
                    for mode in ('python', 'native', 'check'):
                        N.PROPOSE = mode; before = dict(N.STATS); m = work.Meter(); r = random.Random(3)
                        with language(), ab_ctx(), work.work_mode(m):
                            ents = [(p, [cosmos.execute(p, x, {}) for x in xs], 0) for p in (X, ['reverse', X], ['d_head', X], ['length', X], ['sort', X])]
                            pool = N.Pool(ents, ys); m.limit = None if limit is None else m.units() + round(limit * work.SCALE)
                            try: p = N.search(pool, {'cases': [{'input': x, 'output': y} for x, y in zip(xs, ys)]}, 1e18, lambda: 0.0, model, r)
                            except work.WorkExhausted as e: p = f'exhausted {e}'; stops.add(str(e))
                        got.append(json.dumps([p, pool.progs, pool.enc, {k: m.c[k] for k in work.COUNTERS}, {k: N.STATS[k] - before[k] for k in before}] + ([r.random()] if limit is None else [])))
                    self.assertEqual(got[0], got[1]); self.assertEqual(got[0], got[2])
            rows = Path(d, 'log').read_text(encoding='utf-8').splitlines()
        self.assertEqual(len(rows), 9); self.assertTrue(all(x.startswith('same ') for x in rows), rows); self.assertIn('visits_logical', stops)

    def test_check_reports_a_planted_difference(self):
        N.PROPOSE = 'check'; N.PROPOSE_LOG = ''; pool = FakePool(random.Random(4), 40)
        nat = N.NativePropose(RN, pool, [[x + 1e-9 for x in v] for v in pool.vf[:1]] + [[-x for x in v] for v in pool.vf[1:]], random.Random(1))
        with self.assertRaises(AssertionError):
            for op in N.OP_NAMES: nat.propose(op, N.load(), pool.vf)

    def test_python_when_the_backend_or_the_switch_says_so(self):
        pool = FakePool(random.Random(4), 5); N.PROPOSE = 'native'; self.assertIsNotNone(N._native_propose(pool, pool.vf, random.Random(1)))
        N.PROPOSE = 'python'; self.assertIsNone(N._native_propose(pool, pool.vf, random.Random(1)))
        N.PROPOSE = 'native'; solver.BIDIR_ENUMERATOR = None; self.assertIsNone(N._native_propose(pool, pool.vf, random.Random(1)))


if __name__ == '__main__': unittest.main()
