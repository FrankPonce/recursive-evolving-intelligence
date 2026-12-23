"""M3 replay (experiments/SMALL-GUIDE/replay.py): exact against a plain heap search, right answers, charges, overlap."""
import heapq
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'experiments' / 'SMALL-GUIDE')]
try:
    import numpy as np
    import replay as R
except ImportError:
    np = None


def heap_search(rec, target, key):
    """The definition, word for word: take the available candidate with the smallest key, ties in today's order."""
    built = {int(v) for v in np.flatnonzero(rec.vlevel == 0)}; q = []; queued = set(); taken = 0

    def offer():
        for e in range(len(key)):
            if e not in queued and all(a < 0 or a in built for a in rec.args[e].tolist()):
                queued.add(e); heapq.heappush(q, (key[e], e))
    offer()
    while q:
        _, e = heapq.heappop(q); taken += 1; v = int(rec.res[e])
        if v not in built:
            built.add(v); offer()
        if v == target:
            return taken, len(queued), len(built), True
    return len(key), len(key), rec.n, False


def random_record(r, n=14, m=60):
    vl = [0] + sorted(r.randint(1, 4) for _ in range(n - 1)); rows = []
    for v in range(1, n):                                                    # every value has one construction from earlier ones
        lo = [u for u in range(n) if vl[u] < vl[v]]; rows.append((vl[v], [r.choice(lo) for _ in range(r.randint(1, 2))], v))
    for _ in range(m):                                                       # and random others, cycles included
        rows.append((r.randint(1, 4), [r.choice([-3, *range(n)]) for _ in range(r.randint(1, 3))], r.randrange(n)))
    rows.sort(key=lambda x: x[0]); a = np.array([x[1] + [-1] * (3 - len(x[1])) for x in rows])
    return R.Record(np.zeros(len(rows), int), a, np.array([x[2] for x in rows]), np.array([x[0] for x in rows]), np.array(vl), ['o'],
                    [None] * n, [None] * n, [])


@unittest.skipIf(np is None, 'numpy missing')
class Replay(unittest.TestCase):
    def test_equals_the_heap_search(self):
        r = random.Random(1); unreachable = 0
        for i in range(400):
            rec = random_record(r); t = r.randrange(1, rec.n)
            key = np.array([r.choice((r.random(), r.randint(0, 3))) for _ in rec.res])                 # with ties
            if i % 5 == 0:                                                                             # and unreachable targets
                rec.res[rec.res == t] = 0
            want = heap_search(rec, t, key); unreachable += not want[3]; self.assertEqual(R.replay(rec, t, key), want, i)
        self.assertGreater(unreachable, 40)

    def test_guide_time_is_charged(self):
        rec = random_record(random.Random(2)); t = rec.n - 1
        base = R.work(rec, t); g = R.work(rec, t, score=np.zeros(len(rec.res)), us_per_candidate=3.0, us_per_choice=1.5, us_per_value=6.0, fixed_us=30.0)
        self.assertEqual(g['taken'], base['taken'])
        self.assertAlmostEqual(g['work'], base['taken'] + g['scored'] / 2 + 2 * heap_search(rec, t, rec.level)[2] + 10)
        with self.assertRaises(ValueError):
            R.work(rec, t, us_per_choice=1.0)

    def test_decision_labels(self):
        for seed in range(100):
            rec = random_record(random.Random(seed)); t = rec.n - 1; m = R.right(rec, t); need = set(rec.res[m].tolist())
            for lvl in range(1, int(rec.vlevel[t]) + 1):
                rows, y = R.decision(rec, t, lvl)
                self.assertTrue((rec.level[rows] == lvl).all())
                self.assertTrue((rec.vlevel[rec.res[rows[y == 1]]] == lvl).all() and m[rows[y == 1]].all())
                self.assertFalse(need & set(rec.res[rows[y == 0]].tolist()))
                self.assertEqual(len(R.decision(rec, t, lvl, rec.names)[0]), 0)

    def test_overlap(self):
        X = ['input']; a, b, c = ['d_take', X, ['d_k3', X]], ['d_take', X, ['d_k4', X]], ['reverse', X]
        o = R.overlap([a], [a, b, c, c]); self.assertEqual((o['same_program'], o['same_up_to_constants'], o['same_family']), (.25, .5, .5))


@unittest.skipIf(np is None, 'numpy missing')
class OnARealRecord(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from rei import engine  # noqa: F401
        from rei.solver import ab_ctx, language
        cls.st = language(); cls.st.__enter__(); cls.ab = ab_ctx(); cls.ab.__enter__()
        cls.xs = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0, 2, 8], [2, 8]]; cls.rec = R.record(cls.xs, max_level=2)

    @classmethod
    def tearDownClass(cls):
        cls.ab.__exit__(None, None, None); cls.st.__exit__(None, None, None)

    def test_record_is_the_unchanged_search(self):
        from exnihilo import cosmos, search
        from exnihilo.cosmos import dump
        e = search.Enumerator({'t': {'train': self.xs, 'probe': self.xs}}, []); e.run(1e9, max_level=2); rec = self.rec
        self.assertEqual(len(rec.res), e.n)
        self.assertEqual([dump(p) for p in rec.programs[1:]], [dump(p) for lvl in (1, 2) for p, _ in e.levels['t'][lvl]])
        for i in random.Random(0).sample(range(len(rec.res)), 200):                                   # each edge computes what it says
            p = [rec.names[rec.op[i]]] + [rec.bodies[-a - 2] if a < -1 else rec.programs[a] for a in rec.args[i].tolist() if a != -1]
            self.assertEqual(dump(cosmos.outputs(p, self.xs)), rec.keys[rec.res[i]])

    def test_todays_order_and_a_perfect_guide(self):
        rec = self.rec
        for t in random.Random(1).sample(range(40, rec.n), 25):
            today = R.work(rec, t); first = int(np.flatnonzero(rec.res == t)[0]) + 1
            self.assertEqual(today['taken'], first)                                                    # today: its position in the record
            ok = R.right(rec, t); self.assertTrue(ok[rec.res == t].any()); self.assertTrue(ok[first - 1])
            best = R.work(rec, t, score=ok * 100.0)
            self.assertLessEqual(best['taken'], int(ok.sum())); self.assertLessEqual(best['taken'], today['taken'])

    def test_path_keys(self):
        rec = self.rec; k = R.path_keys(rec, np.ones(len(rec.res)))
        self.assertEqual([k[i] for i in range(5)], [1.0] * 5); self.assertGreater(k.max(), 1.0)
        v = int(rec.args[-1].max()); b = np.zeros(rec.n); b[v] = 1.0
        self.assertLessEqual(R.path_keys(rec, np.ones(len(rec.res)), b).sum(), k.sum())


if __name__ == '__main__':
    unittest.main()
