"""DREAM-1 (rei/replay.py): replay, dreams and cross-type specializations for GUIDE-1. Small synthetic sources only (no
lineage, no benchmark material); every test runs in well under a second of kernel work."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import replay as R  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

X = ['input']
REV = ['reverse', X]
SORT = ['sort', X]
INC = ['h_map', ['add', X, ['d_k1', X]], X]
EVEN = ['h_filter', ['d_even', X], X]
TAIL = ['d_tail', X]


def src(*progs):
    return [R.Source(f't:{i}', 'solution', p) for i, p in enumerate(progs)]


class Utilities(unittest.TestCase):
    def test_bigrams_shape_compose(self):
        self.assertEqual(R.bigrams(INC), [['<start>', 'h_map', 0], ['h_map', 'add', 0], ['add', '$e', 0],
                                          ['add', 'd_k1', 1], ['d_k1', '$e', 0], ['h_map', '$x', 1]])
        self.assertEqual(R.shape(INC), 'H(F(e,K),x)')
        self.assertEqual(R.compose(INC, REV), ['h_map', ['add', X, ['d_k1', X]], REV])   # body untouched
        self.assertEqual(R.splice(['d_tail', REV], (1,), SORT), ['d_tail', ['sort', REV]])

    def test_forbidden_paths(self):
        for p in ('D:/automata-eval/x', 'D:\\automata-eval\\x', '/mnt/automata-eval/x', 'automata-eval/x',
                  '/home/u/archive/automata-eval', ROOT / 'data' / 'dev', ROOT / 'engine' / 'x'):
            with self.assertRaises(PermissionError):
                R._check_path(p)
        for p in ('scratch/dream1/x', '/tmp/dream1-out', ROOT / 'experiments' / 'DREAM-1' / 'results'):
            R._check_path(p)                                    # ordinary output paths are allowed

    def test_switch_off(self):
        self.assertFalse(R.ENABLED)
        with self.assertRaises(RuntimeError):
            R.generate(sources=src(REV), lib={})

    def test_solver_does_not_import_replay(self):
        for f in ('solver.py', 'context.py', 'work.py', 'deduce.py'):
            text = (ROOT / 'rei' / f).read_text(encoding='utf-8')
            self.assertNotIn('rei.replay', text, f); self.assertNotIn('import replay', text, f)


class Evaluate(unittest.TestCase):
    def setUp(self):
        self.cfg = R.Config(); self.c = R.Counter(); self.pr = R.Profile()
        self.st = R._language(); self.st.__enter__()

    def tearDown(self):
        self.st.__exit__(None, None, None)

    def ev(self, p, **k):
        return R.evaluate(p, {}, self.pr, self.cfg, self.c, **k)[0]

    def test_valid_and_rejections(self):
        self.assertIsNone(self.ev(REV))
        self.assertEqual(self.ev(['d_single', ['d_k3', X]]), 'constant')
        self.assertEqual(self.ev(['reverse', REV]), 'identity')
        self.assertEqual(self.ev(['reverse', ['sum', X]]), 'type')
        big = X
        for _ in range(10):
            big = ['reverse', big]
        self.assertEqual(self.ev(big), 'size')                 # depth beyond the kernel's limit
        nc = ['h_filter', ['d_gt', X, ['d_mul', ['d_k9', X], ['d_k9', X]]], X]  # x > 81: mostly empty
        self.assertEqual(self.ev(nc), 'near_constant')
        self.assertIsNone(self.ev(nc, lenient=True))           # replays of REI's own solutions are kept

    def test_genericity(self):
        self.assertEqual(R.genericity(REV, {}, self.cfg, self.c), 'equality')
        self.assertEqual(R.genericity(SORT, {}, self.cfg, self.c), 'order')
        self.assertIsNone(R.genericity(INC, {}, self.cfg, self.c))
        self.assertIsNone(R.genericity(EVEN, {}, self.cfg, self.c))

    def test_specializations_share_a_family(self):
        recs = R.specialize(REV, {}, self.cfg, self.c, 'fam-x', 'equality', {'source': 'specialization'})
        self.assertEqual(sorted(r['origin']['domain'] for r in recs), ['char', 'event', 'number', 'word'])
        for r in recs:
            self.assertEqual(r['family'], 'fam-x')
            for e in r['examples']:
                self.assertEqual(e['output'], e['input'][::-1])
        recs = R.specialize(SORT, {}, self.cfg, self.c, 'fam-s', 'order', {'source': 'specialization'})
        self.assertNotIn('event', [r['origin']['domain'] for r in recs])   # events are unordered
        for r in recs:
            for e in r['examples']:
                self.assertEqual(e['output'], sorted(e['input']))


class Generate(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix='dream1-test-'))

    def tearDown(self):
        shutil.rmtree(self.dir, ignore_errors=True)

    def run_batch(self, name, progs, lib=None, **cfg):
        lib = lib or {}
        srcs = src(*progs) + [R.Source(n, 'library', [n, X]) for n in sorted(lib)]
        return R.generate(sources=srcs, lib=lib, cfg=R.Config(dreams=200, **cfg), out_dir=self.dir / name, force=True)

    def test_end_to_end_deterministic_and_separate(self):
        lib = {'d_lrev': REV}
        m1 = self.run_batch('a', [INC, EVEN, TAIL, ['reverse', SORT]], lib)
        m2 = self.run_batch('b', [INC, EVEN, TAIL, ['reverse', SORT]], lib)
        self.assertEqual(m1['files'], m2['files'])
        self.assertEqual(m1['manifest_sha256'], m2['manifest_sha256'])
        recs = list(R.read_records(self.dir / 'a'))
        kinds = {r['kind'] for r in recs}
        self.assertEqual(kinds, {'replay', 'dream', 'specialization'})
        self.assertTrue(all(r['generated'] and not r['authored'] for r in recs))
        behaviors = [r['behavior'] for r in recs if r['kind'] in ('replay', 'dream')]
        self.assertEqual(len(behaviors), len(set(behaviors)))          # one record per behavior
        for r in recs:
            with R._language(), R.installed(r['deps']):
                for e in r['examples']:
                    ok = R.run(r['program'], e['input'])
                    self.assertEqual(ok[0], 'ok'); self.assertEqual(dump(ok[1]), dump(e['output']))
        pairs = list(R.training_examples(self.dir / 'a'))
        self.assertEqual(len(pairs), len(recs))
        ledger = [json.loads(x) for x in (self.dir / 'ledger.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual([x['event'] for x in ledger], ['batch', 'batch'])
        R.register_model('guide1-test', [self.dir / 'a' / 'manifest.json'], 'test-trainer', root=self.dir)
        last = json.loads((self.dir / 'ledger.jsonl').read_text(encoding='utf-8').splitlines()[-1])
        self.assertEqual(last['datasets'][0]['sha256'], m1['manifest_sha256'])

    def test_mdl_canonical_for_library_call(self):
        lib = {'d_linc': INC}
        self.run_batch('c', [['h_map', ['add', X, ['d_k1', X]], X]], lib, specialize=False)
        recs = list(R.read_records(self.dir / 'c', kinds=('replay',)))
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]['canonical'], ['d_linc', X])          # the shorter equivalent under the library
        task, tgt = next(R.training_examples(self.dir / 'c', kinds=('replay',)))
        self.assertEqual(tgt['program'], ['d_linc', X])
        self.assertEqual(tgt['bigrams'], [['<start>', 'd_linc', 0], ['d_linc', '$x', 0]])

    def test_dreams_keep_shortest_per_behavior(self):
        self.run_batch('d', [REV, SORT, INC, TAIL], specialize=False)
        recs = list(R.read_records(self.dir / 'd'))
        progs = {dump(r['program']) for r in recs}
        self.assertNotIn(dump(['reverse', REV]), progs)                 # identity dream rejected
        self.assertNotIn(dump(['sort', REV]), progs)                    # behaves as the replay SORT: duplicate
        self.assertNotIn(dump(['sort', SORT]), progs)                   # likewise
        self.assertIn(dump(['reverse', SORT]), progs)                   # a new behavior (descending order)
        man = json.loads((self.dir / 'd' / 'manifest.json').read_text(encoding='utf-8'))
        self.assertGreater(man['rejects']['dream'].get('identity', 0), 0)
        self.assertGreater(man['rejects']['dream'].get('duplicate', 0), 0)


if __name__ == '__main__':
    unittest.main()
