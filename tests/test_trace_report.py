"""TRACE-LOOP part B (experiments/TRACE-LOOP/PLAN-B.md): the observer's new DETAILED fields change nothing in a solve
(equal meter counters and program with recording OFF and DETAILED), the commutative-operator list is reproducible, the
canonical form orders only commutative arguments, and the report's refusal rules hold."""
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT, ROOT / 'tools'):
    sys.path.insert(0, str(p))


_CHILD = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from rei import backend as B
B.apply(sys.argv[5])                      # explicit: the per-candidate fields exist only where Python enumerators search
from rei import observe, solver, work as W
level, which, secs = sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
fs = [lambda x: max(x) - min(x), lambda x: sum(v * v for v in x)]
xs = [[3, 1, 2], [5, -2, 7, 7], [0, 4], [9, 9, 4, 1, 6], [2, 8, 1]]
task = {'cases': [{'input': x, 'output': fs[which](x)} for x in xs]}
rei = solver.Rei(mode='single-shot')
with solver.language(), observe.recording(level):
    m = W.Meter()
    with W.work_mode(m):
        r = rei.solve(task, secs)
    fin = [e['outputs'] for e in observe.EVENTS if e['kind'] == 'STRATEGY_FINISHED' and 'rep_executed' in (e['outputs'] or {})]
print('RESULT ' + json.dumps({'units': m.units(), 'charged': {k: m.c[k] for k in W.COUNTERS}, 'program': r.get('program'),
                              'fin': [{k: o.get(k) for k in ('rep_executed', 'rep_repeats', 'rep_prunable')} for o in fin]}))
"""


class TestHooks(unittest.TestCase):
    """Fresh processes: in one process, the first solve builds uncharged caches (memo, element pools), so later solves run
    fewer real executions (recorded-only counters such as exec_python and memo_hits differ). Charged units are identical
    across those solves (checked 2026-12-22, Python backend, fresh Rei each time); fresh processes keep the comparison clean."""

    def _solve(self, level, which, secs, backend='python'):
        import subprocess
        out = subprocess.run([sys.executable, '-c', _CHILD, str(ROOT), level, str(which), str(secs), backend], capture_output=True,
                             text=True, env={**__import__('os').environ, 'PYTHONIOENCODING': 'utf-8'})
        line = next((l for l in out.stdout.splitlines() if l.startswith('RESULT ')), None)
        self.assertIsNotNone(line, out.stderr[-2000:])
        return json.loads(line[7:])

    def test_detailed_changes_nothing_native3(self):
        """Under native3 most stages search natively, so the per-candidate fields may be absent; solves and charged work
        must still be identical."""
        try:
            from rei import engine, native_enum  # noqa: F401
        except ImportError:
            self.skipTest('no native core here')
        for which, secs in ((0, 0.5), (1, 0.3)):
            a, b = self._solve('OFF', which, secs, 'native3'), self._solve('DETAILED', which, secs, 'native3')
            self.assertEqual(a['units'], b['units']); self.assertEqual(a['charged'], b['charged']); self.assertEqual(a['program'], b['program'])

    def test_detailed_changes_nothing(self):
        """Python backend (the per-candidate hook's domain)."""
        for which, secs in ((0, 0.5), (1, 0.3)):
            a, b = self._solve('OFF', which, secs), self._solve('DETAILED', which, secs)
            self.assertEqual(a['units'], b['units']); self.assertEqual(a['charged'], b['charged']); self.assertEqual(a['program'], b['program'])
            self.assertTrue(b['fin'], 'no stage reported the per-candidate counts')
            for o in b['fin']:
                self.assertGreaterEqual(o['rep_executed'], o['rep_repeats']); self.assertGreaterEqual(o['rep_repeats'], o['rep_prunable'])


class TestCanon(unittest.TestCase):
    def test_commutative_list_reproducible(self):
        import commutative_ops as C
        res = C.commutative_ops()
        want = json.loads((ROOT / 'tools' / 'commutative_ops.json').read_text(encoding='utf-8'))['commutative']
        self.assertEqual(sorted(n for n, r in res.items() if r['commutative']), want)
        self.assertIn('add', want); self.assertNotIn('subtract', want); self.assertNotIn('concat', want)

    def test_canon_orders_only_commutative(self):
        from rei import engine, observe  # noqa: F401  (engine puts exnihilo on the path)
        X = ['input']
        a, b = ['length', X], ['sum', X]
        self.assertEqual(observe.canon(['add', a, b]), observe.canon(['add', b, a]))
        self.assertNotEqual(observe.canon(['subtract', a, b]), observe.canon(['subtract', b, a]))


class TestRefusal(unittest.TestCase):
    def _run(self, **kw):
        base = {'rows': {'t1': {}, 't2': {}}, 'budget': ['work', 10], 'backend': ['native3'], 'accounting': ['v8'], 'profile': 'single-shot'}
        base.update(kw); return base

    def test_rules(self):
        import trace_report as T
        a = SimpleNamespace(accounting_pair=None, relabeled=None, profile_comparison=False)
        self.assertEqual(T.check(self._run(), self._run(), a), [])
        with self.assertRaises(SystemExit):
            T.check(self._run(), self._run(rows={'t1': {}}), a)
        with self.assertRaises(SystemExit):
            T.check(self._run(), self._run(accounting=['v8+graph0']), a)
        a2 = SimpleNamespace(accounting_pair='v8,v8+graph0', relabeled='conceptgraph-v1', profile_comparison=False)
        notes = T.check(self._run(), self._run(accounting=['v8+graph0']), a2)
        self.assertTrue(any('not comparable' in n for n in notes))
        with self.assertRaises(SystemExit):
            T.check(self._run(), self._run(profile='lifelong'), a)
        a3 = SimpleNamespace(accounting_pair=None, relabeled=None, profile_comparison=True)
        self.assertTrue(any('profile comparison' in n for n in T.check(self._run(), self._run(profile='lifelong'), a3)))
        self.assertEqual(T.PREDICTION, 'REI makes no explicit prediction in task solving today')


class TestHeldFit(unittest.TestCase):
    def test_full_fit_not_returned_counted(self):
        import trace_report as T
        ev = [{'_ep': 'e1', 'event': 1, 'kind': 'STRATEGY_STARTED', 'source': 'conceptgraph-v1', 'inputs': {'seconds': 1.0}, 'work_units': 0},
              {'_ep': 'e1', 'event': 2, 'kind': 'STRATEGY_FINISHED', 'source': 'conceptgraph-v1', 'deps': [1], 'work_units': 10,
               'outputs': {'stop': 'exhausted', 'found': False, 'partial_full': 1}}]
        run = {'rows': {'t1': {'found': False}}, 'eps': {'t1': ev}}
        other = {'rows': {'t1': {'found': False}}, 'eps': {}}
        st = T.stage_table(run, other, 10)
        self.assertEqual(st['conceptgraph-v1']['full_fit_not_returned'], 1)
        run['rows']['t1'] = {'found': True, 'fit': True, 'via': 'bidir', 'hidden_kernel': True}
        self.assertEqual(T.stage_table(run, other, 10)['conceptgraph-v1']['full_fit_not_returned'], 0)


if __name__ == '__main__':
    unittest.main()
