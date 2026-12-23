"""experiments/EXT-3/bench_mode.py: arms in one worker do not influence each other (experiments/EXT-3/ARM_ISOLATION.md)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'EXT-3'))
import bench_mode as BM  # noqa: E402

D = 'NEW+ALL+M2r+W2'
MACHINE = ('arm', 'wall_s', 'cpu_s', 'rss_peak_mb')          # the label and the machine's own readings


def task(name, f, xs):
    c = [{'input': x, 'output': f(x)} for x in xs]
    return {'id': name, 'src': 'test', 'cases': c[:4], 'hidden': c[4:]}


XS = [[3, 1, 2], [5, 4], [9, 1, 7, 7], [1], [6, 2, 8], [4, 4, 0]]
TASKS = [task('sort', sorted, XS), task('sum-plus-1', lambda x: sum(x) + 1, XS), task('evens', lambda x: [v for v in x if v % 2 == 0], XS),
         task('odd-rule', lambda x: [(v * v + 3 * i) % 7 for i, v in enumerate(x)], XS)]


class PlanTest(unittest.TestCase):
    def test_offset_0_is_the_old_order(self):
        arms, tasks, W = ['a', 'b', 'c'], list(range(10)), 4
        for mode in ('fixed', 'rotate'):
            old = (lambda j: arms[j % len(arms):] + arms[:j % len(arms)]) if mode == 'rotate' else (lambda j: arms)
            want = [[(arm, t) for j, t in enumerate(tasks) if j % W == w for arm in old(j)] for w in range(W)]
            self.assertEqual(BM.job_plan(arms, tasks, W, mode), want)
            self.assertEqual(BM.job_plan(arms, tasks, W, mode, 3), want)            # a full turn

    def test_offsets_give_each_task_every_start(self):
        arms = ['a', 'b', 'c']
        for mode in ('fixed', 'rotate'):
            first = {}
            for k in range(3):
                for jobs in BM.job_plan(arms, list(range(6)), 2, mode, k):
                    for i in range(0, len(jobs), 3):
                        first.setdefault(jobs[i][1], set()).add(jobs[i][0])
            self.assertEqual(set(map(frozenset, first.values())), {frozenset(arms)})


class UsedFolderTest(unittest.TestCase):
    def test_a_folder_with_rows_is_refused_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            old = {'rows-w0.jsonl': '{"id": "t"}\n', 'config.json': '{"old": 1}', 'summary.json': '{}'}
            for n, x in old.items(): (Path(d) / n).write_text(x, encoding='utf-8')
            with self.assertRaises(SystemExit) as e:
                BM.main([d, '--tasks', str(Path(d) / 'absent.jsonl'), '--budget', 'work:1'])
            self.assertIn('already holds rows', str(e.exception)); self.assertIn(d, str(e.exception))
            self.assertEqual({f.name: f.read_text(encoding='utf-8') for f in Path(d).iterdir()}, old)

    def test_a_folder_without_rows_passes_the_check(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'config.json').write_text('{}', encoding='utf-8'); (Path(d) / 'rows-w0.jsonl').write_text('', encoding='utf-8')
            with self.assertRaises(FileNotFoundError):              # it goes on to load the (absent) tasks
                BM.main([d, '--tasks', str(Path(d) / 'absent.jsonl'), '--budget', 'work:1'])


class StateTest(unittest.TestCase):
    def test_counters_and_reis_per_arm(self):
        c = {'n': 0}; made = []
        s = BM.ArmState(['a', 'b'], 'rei-a', lambda: made.append(1) or 'rei-b', [c])
        self.assertEqual(s.enter('a'), 'rei-a'); c['n'] += 5
        self.assertEqual(s.enter('b'), 'rei-b'); self.assertEqual(c['n'], 0); c['n'] += 1
        s.enter('a'); self.assertEqual(c['n'], 5)
        s.enter('b'); self.assertEqual(c['n'], 1); self.assertEqual(len(made), 1)

    def test_one_arm_swaps_nothing(self):
        c = {'n': 0}
        s = BM.ArmState(['a'], 'rei', lambda: self.fail('a second Rei was built'), [c])
        self.assertEqual(s.enter('a'), 'rei'); c['n'] = 2
        self.assertEqual(s.enter('a'), 'rei'); self.assertEqual(c['n'], 2)


class RunTest(unittest.TestCase):
    """real solves in this process (worker() is what a pool process runs), work budget, Python backend"""
    @classmethod
    def setUpClass(cls):
        from rei import engine, solver, meta1  # noqa: F401
        cls.tmp = tempfile.TemporaryDirectory(); cls.n = 0
        cls.meta1, cls.decide = meta1, meta1.decide
        meta1.decide = lambda *a, **k: False                     # every MH2 is skipped, so every solved task deposits in the bank

    @classmethod
    def tearDownClass(cls):
        cls.meta1.decide = cls.decide; cls.tmp.cleanup()

    def run_arms(self, arms, tasks=TASKS, **over):
        type(self).n += 1; out = Path(self.tmp.name) / f'rows-{self.n}.jsonl'
        cfg = dict({'budget': ('work', 0.5), 'backend': 'python', 'arms': arms, 'library': None, 'relevance': False, 'topk': None,
                    'taught': None, 'compile': False, 'pool': None}, **over)
        r = BM.worker(0, cfg, BM.job_plan(arms, tasks, 1)[0], None, str(out))
        self.assertTrue(r['ok'], r.get('error'))
        rows = [json.loads(l) for l in out.read_text(encoding='utf-8').splitlines()]
        self.assertFalse([x['error'] for x in rows if 'error' in x])
        return {a: [{k: v for k, v in x.items() if k not in MACHINE} for x in rows if x['arm'] == a] for a in arms}

    def test_two_arms_equal_two_one_arm_runs(self):
        other = 'NEW+ALL+M2r+W2-noTEACH'
        one = self.run_arms([D])[D]; alone = self.run_arms([other])[other]
        self.assertTrue(sum(bool(x.get('fit')) for x in one[:-1]) > 0, 'nothing was solved, so nothing could have been banked')
        self.assertEqual({(x['meta1_bank']['bank_before'], x['meta1_bank']['bonus']) for x in one}, {(0, 0)})   # exam tasks carry no bank (2026-12-22)
        twin = self.run_arms([D, D + '@2'])
        self.assertEqual(twin[D], one); self.assertEqual(twin[D + '@2'], one)          # identical arms, bank fields included
        both = self.run_arms([D, other])
        self.assertEqual(both[D], one); self.assertEqual(both[other], alone)

    def test_pool_ledger_bank_per_arm(self):
        pool = {'ledger': {t['id']: 2.0 for t in TASKS}, 'cap': 1.0, 'source': 'test'}
        arm = 'NEW+ALL+M2r+W2-noMETA1'
        one = self.run_arms([arm], TASKS[:2], pool=pool)[arm]
        self.assertTrue(any(x['pool']['bonus'] > 0 for x in one))
        twin = self.run_arms([arm, arm + '@2'], TASKS[:2], pool=pool)
        self.assertEqual(twin[arm], one); self.assertEqual(twin[arm + '@2'], one)


if __name__ == '__main__':
    unittest.main()
