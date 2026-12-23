import csv
import random
import tempfile
import unittest
from pathlib import Path
from exnihilo.realdata import (load_series, load_text, Binner, analyze, alignment, main,
                               SERIES_BASELINES, SERIES_OPERATORS, describe)


def write_customers(path, n=80, seed=3):
    rng = random.Random(seed); rows = []
    for c in range(n):
        level = rng.choice([10, 20, 30]); bursty = c % 2
        vals = [0] * 6
        if bursty:
            for _ in range(2): vals[rng.randrange(6)] += level * 3
        else:
            vals = [level + rng.randint(-2, 2) for _ in range(6)]
        for m, v in enumerate(vals, 1):
            rows.append({'customer': f'C{c:03d}', 'month': m, 'spend': v, 'pattern': 'bursty' if bursty else 'steady'})
    rng.shuffle(rows)  # file order must not matter; time column orders each series
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['customer', 'month', 'spend', 'pattern']); w.writeheader(); w.writerows(rows)


class RealDataTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.p = Path(self.tmp.name)
        self.csv = self.p / 'c.csv'; write_customers(self.csv)

    def tearDown(self): self.tmp.cleanup()

    def test_series_loader_orders_by_time_and_carries_outcome(self):
        xs, ids, notes, ys = load_series(self.csv, 'customer', 'spend', 'month', outcome='pattern')
        self.assertEqual(len(xs), len(ids)); self.assertEqual(len(ys), len(xs))
        self.assertTrue(all(len(x) == 6 for x in xs))
        self.assertEqual(set(ys), {'bursty', 'steady'})
        with self.assertRaises(ValueError): load_series(self.csv, 'nope', 'spend')

    def test_binner_fits_on_training_only_and_caps_resolution(self):
        b = Binner(list(range(100)), 4)
        self.assertEqual(len({b(x) for x in range(-50, 500)}), 4)
        self.assertEqual(b(10 ** 6), b(99))
        c = Binner(['a'] * 5 + ['b'] * 4 + ['c'] * 3 + ['d'] * 2 + ['e'], 4)
        self.assertEqual({c(x) for x in 'abcde'}, {'"a"', '"b"', '"c"', 'other'})
        self.assertFalse(Binner([str(i) for i in range(40)], 4).usable)

    def test_alignment(self):
        r = [0, 1, 0, 1]; pairs = [(0, 1), (2, 3), (0, 2)]
        self.assertAlmostEqual(alignment(r, pairs, ['x', 'y', 'x', 'y']), 1.0)
        self.assertIsNone(alignment(r, pairs, ['x'] * 4))

    def test_outcome_never_influences_search_or_ranking(self):
        xs, _, _, ys = load_series(self.csv, 'customer', 'spend', 'month', outcome='pattern')
        base = [b for b in SERIES_BASELINES if b[0] in ('total', 'count')]
        a = analyze(xs, base, SERIES_OPERATORS, trials=300, seed=1, outcomes=ys)
        shuffled = list(ys); random.Random(9).shuffle(shuffled)
        b = analyze(xs, base, SERIES_OPERATORS, trials=300, seed=1, outcomes=shuffled)
        strip = lambda r: [[(d['program'], d['replicated_split_rate']) for d in run['dimensions']] for run in r['runs'].values()]
        self.assertEqual(strip(a), strip(b))
        self.assertEqual(analyze(xs, base, SERIES_OPERATORS, trials=300, seed=1, outcomes=ys), a)

    def test_cli_writes_report_and_refuses_overwrite(self):
        out = self.p / 'r.md'
        main(['series', str(self.csv), '--entity', 'customer', '--value', 'spend', '--time', 'month',
              '--outcome', 'pattern', '--baselines', 'total,count', '--trials', '200', '--out', str(out)])
        text = out.read_text(encoding='utf-8')
        self.assertIn('Incumbent metrics', text); self.assertIn('outcome alignment', text)
        self.assertTrue(out.with_suffix('.json').exists())
        with self.assertRaises(SystemExit):
            main(['series', str(self.csv), '--entity', 'customer', '--value', 'spend', '--trials', '200', '--out', str(out)])

    def test_resolution_adversary_rejects_noise_readers(self):
        from exnihilo.realdata import nudge, readings, Binner
        import random as _r
        rng = _r.Random(0); xs = []
        for _ in range(60):
            x = [rng.randint(-20, 20) for _ in range(12)]; x[-1] -= sum(x)  # sums to 0, like z-normalized days
            x[0] += rng.choice([-1, 0, 1]); xs.append(x)                    # only rounding-scale residue
        noisy = ['sum', ['input']]; robust = ['d_max', ['input']]
        from exnihilo.realdata import installed, SERIES_OPERATORS
        with installed(SERIES_OPERATORS):
            for prog, expect_stable in ((noisy, False), (robust, True)):
                b = Binner(readings(prog, xs)); r = [b(v) for v in readings(prog, xs)]
                n = [b(v) for v in readings(prog, nudge(xs))]
                stability = sum(a == c for a, c in zip(r, n)) / len(r)
                self.assertEqual(stability >= 0.9, expect_stable, (prog, stability))
        self.assertIsNone(nudge(['text']))

    def test_text_loader_and_describe(self):
        t = self.p / 't.csv'
        with open(t, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['review']); w.writerows([['good'], ['bad'], ['good'], ['']])
        xs, _, notes = load_text(t, 'review')
        self.assertEqual(xs, ['good', 'bad']); self.assertEqual(notes['duplicates_dropped'], 1)
        self.assertEqual(describe(['sum', ['delta', ['input']]]), 'total(step-to-step changes(input))')


if __name__ == '__main__':
    unittest.main()
