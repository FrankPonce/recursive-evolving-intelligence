"""OBSERVATORY-1 unit gate: tracing never changes work-budget decisions or charges (rows identical OFF vs DEEP),
schema and levels, visible-only guard, wrappers restored, verifier explain = predict, ablations change scores."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import solver  # noqa: E402,F401
from rei import observe, verifier as VF, work as W  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

TASKS = [{'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [9, 4], 'output': [4, 9]}, {'input': [5, 7, 6], 'output': [5, 6, 7]}]},
         {'cases': [{'input': [3, 60, 12, 75], 'output': [60, 75]}, {'input': [55, 1], 'output': [55]}, {'input': [9, 99, 52], 'output': [99, 52]}]},
         {'cases': [{'input': [1, 2, 3], 'output': [2, 4, 6]}, {'input': [5], 'output': [10]}, {'input': [0, 4], 'output': [0, 8]}]}]
REQUIRED = ('schema', 'episode', 'event', 'order', 'kind', 'parent', 'deps', 'mechanism', 'source', 'inputs', 'outputs',
            'rule', 'work_units', 'wall_s', 'provenance')


def _pass(level, path=None):
    rei = solver.Rei(mode='single-shot'); rows = []
    with solver.language(), observe.recording(level, path) as evs:
        for t in TASKS:
            m = W.Meter()
            with W.work_mode(m), rei.exam():
                r = rei.solve(t, 1.0)
            rows.append({'program': dump(r.get('program')), 'via': r.get('via'), 'units': m.units(),
                         'budget': {k: m.c[k] for k in W.COUNTERS},
                         'solve': {k: v for k, v in m.solves[-1].items() if k not in ('wall_s', 'cpu_s', 'mem')}})
        evs = list(evs)
    return rows, evs


class TestObserve(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        solver.warm_process(0.5)
        _pass('OFF')                                     # process warm-up (recorded-only cache statistics settle)
        cls.off, _ = _pass('OFF')
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = str(Path(cls.tmp.name) / 'trace.jsonl')
        cls.deep, cls.events = _pass('DEEP', cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_tracing_never_changes_decisions_or_charges(self):
        self.assertEqual(self.off, self.deep)

    def test_schema_and_file(self):
        self.assertTrue(self.events)
        with open(self.path, encoding='utf-8') as fh:
            lines = [json.loads(l) for l in fh]
        self.assertEqual(len(lines), len(self.events))
        for e in lines:
            for k in REQUIRED:
                self.assertIn(k, e)
            self.assertIn(e['kind'], observe.KINDS); self.assertEqual(e['schema'], observe.SCHEMA)
        kinds = {e['kind'] for e in lines}
        self.assertTrue({'TASK_RECEIVED', 'STRATEGY_STARTED', 'STRATEGY_FINISHED', 'CANDIDATE_SELECTED'} <= kinds, kinds)
        self.assertEqual(sum(e['kind'] == 'TASK_RECEIVED' for e in lines), len(TASKS))

    def test_summary_level_filters(self):
        _, evs = _pass('SUMMARY')
        self.assertTrue(evs)
        self.assertFalse({e['kind'] for e in evs} & {k for k, v in observe.KIND_LEVEL.items() if v > 1})

    def test_visible_only_guard(self):
        rei = solver.Rei(mode='single-shot')
        with solver.language(), observe.recording('SUMMARY'):
            with self.assertRaises(ValueError):
                rei.solve(dict(TASKS[0], hidden=[{'input': [1], 'output': [1]}]), 0.2)

    def test_wrappers_restored(self):
        from rei import multihyp as MH
        before = (solver.Rei.solve, MH.select_mh2, VF.select)
        with observe.recording('DEEP'):
            self.assertIsNot(solver.Rei.solve, before[0])
        self.assertEqual((solver.Rei.solve, MH.select_mh2, VF.select), before)


class TestFiles(unittest.TestCase):
    def _rec(self, path, append=False, n=1):
        rei = solver.Rei(mode='single-shot')
        with solver.language(), observe.recording('SUMMARY', path, append=append) as evs:
            for t in TASKS[:n]:
                m = W.Meter()
                with W.work_mode(m), rei.exam():
                    rei.solve(t, 0.3)
            return len(evs)

    def _lines(self, path):
        with open(path, encoding='utf-8') as fh:
            return [json.loads(l) for l in fh]

    def test_consecutive_recordings_truncate_by_default(self):
        with tempfile.TemporaryDirectory() as d:
            p = str(Path(d) / 't.jsonl')
            self._rec(p, n=2)
            n2 = self._rec(p, n=1)
            self.assertEqual(len(self._lines(p)), n2)               # the file holds exactly the last recording

    def test_append_keeps_both(self):
        with tempfile.TemporaryDirectory() as d:
            p = str(Path(d) / 't.jsonl')
            n1 = self._rec(p, n=1)
            n2 = self._rec(p, append=True, n=1)
            self.assertEqual(len(self._lines(p)), n1 + n2)

    @unittest.skipUnless(hasattr(__import__('os'), 'fork'), 'fork only')
    def test_forked_child_writes_nothing(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            p = str(Path(d) / 't.jsonl')
            with observe.recording('SUMMARY', p) as evs:
                observe._ST['episode'] = 'test'
                observe.emit('TASK_RECEIVED', 'test')                # buffered, not yet on disk
                fh_parent = observe._ST['fh']
                pid = os.fork()
                if pid == 0:                                        # child: as a portfolio member would
                    observe.emit('STRATEGY_STARTED', 'child')
                    for f in (observe._ST['fh'], fh_parent):        # a child that flushes (or exits normally) must
                        if f is not None:                           # not re-write the parent's buffered lines
                            f.flush()
                    os._exit(0)
                os.waitpid(pid, 0)
                observe.emit('STRATEGY_FINISHED', 'parent')
                observe._ST['episode'] = None
                n = len(evs)
            self.assertEqual(len(self._lines(p)), n)
            self.assertEqual([e['mechanism'] for e in self._lines(p)], ['test', 'parent'])


class TestExplain(unittest.TestCase):
    def test_explain_matches_predict_and_ablation_moves_p(self):
        m = VF.load()
        if m is None:
            self.skipTest('no verifier model')
        x = [0.5] * len(VF.feature_names())
        ex = VF.explain(m, x)
        self.assertAlmostEqual(ex['p'], VF.predict(m, x), places=8)
        self.assertEqual([len(L['post']) for L in ex['layers']], [len(L['b']) for L in m['layers']])
        moved = [abs(VF.explain(m, x, ablate_features=[i])['p'] - ex['p']) for i in range(len(x))]
        self.assertGreater(max(moved), 0.0)
        self.assertNotEqual(VF.explain(m, x, ablate_units=[(0, 0), (0, 1), (0, 2)])['layers'][0]['post'][:3], None)


if __name__ == '__main__':
    unittest.main()
