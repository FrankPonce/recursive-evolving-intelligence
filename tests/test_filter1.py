"""FILTER-1 replay (experiments/FILTER-1/replay.py): the lookup is exact, the recorder changes nothing, the credit rule is conservative."""
import importlib.util
import itertools
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('filter1_replay', ROOT / 'experiments' / 'FILTER-1' / 'replay.py')
F1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(F1)

from rei import backend, solver, work as W  # noqa: E402
from rei.solver import Rei, ab_ctx, language  # noqa: E402
from exnihilo import cosmos, pulsar, search  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

XS = [[3, 1, 2], [5, 5], [0, 7, 1, 4], [2]]


def setUpModule():
    _SAVED[:] = [backend.APPLIED[0], backend.EXPLICIT[0]]
    backend.apply('python'); Rei()                      # the engine's execution profile (value caches on)


def finished(levels=2, macros=()):
    e = search.Enumerator({'t': {'train': XS, 'probe': XS}}, macros)
    e.run(0.0); e.pools = {k: v[:12] for k, v in e.pools.items()}; e.run(1e9, max_level=levels)
    return e



_SAVED = []


def tearDownModule():                   # put the backend back: a later module in the same process (test_native_run,
    prev_applied, prev_explicit = _SAVED  # test_work, ...) needs native3 and found Python (ONE-MEM om2's unit failures)
    try:
        backend.apply(prev_applied if prev_applied in ('python', 'native3') else 'native3')
    except ImportError:
        backend.apply('python')
    backend.EXPLICIT[0], backend.APPLIED[0] = prev_explicit, prev_applied

class Exact(unittest.TestCase):
    def brute(self, e, lvl):
        """target key -> every program of level lvl with these values, by the enumerator's own generator and evaluation"""
        by = {}
        for q in e._gen('t', lvl):
            try: _, d, _, _ = pulsar.evaluate_dumps(q, e._inp['t'], e._vc['t'])
            except pulsar.CAUGHT: continue
            by.setdefault(tuple(d), set()).add(dump(q))
        return by

    def check(self, e, lvl, step):
        by = self.brute(e, lvl); by = {k: v for k, v in by.items() if not any('__undefined__' in d for d in k)}
        seen = set()
        for want in sorted(by)[::step]:
            for order in (F1.order_of(want), list(range(len(want)))):
                look = F1.Lookup(e); got = set()
                for op in look.ops():
                    got |= {dump(q) for q in look.find(op, lvl, list(want), order, e.levels['t']) if look.confirm(q, list(want))}
                self.assertEqual(got, by[want])           # nothing lost, nothing wrong
            seen |= {q[2:q.index('"', 2)] for q in got}
        return seen

    def test_level_two_all_arities(self):
        with language(), ab_ctx():
            self.assertTrue(cosmos.HIGHER); e = finished(1); seen = self.check(e, 2, 1)
            self.assertTrue(seen & set(cosmos.HIGHER)); self.assertTrue(any(len(cosmos.OPS[o][0]) == 2 for o in seen if o in cosmos.OPS))

    def test_level_three_and_macros(self):
        with language(), ab_ctx():
            e = finished(1, [('list', ['reverse', ['unique', ['input']]])]); self.check(e, 2, 25)
            e = finished(2); e.pools = {k: v[:2] for k, v in e.pools.items()}; self.check(e, 3, 900)

    def test_new_operator_needs_nothing(self):
        with language(), ab_ctx():
            cosmos.OPS['zz_mix'] = (('list', 'list', 'number'), 'list', lambda a, b, n: (a + b[::-1])[:max(0, int(n))] + [n])
            try:
                e = finished(1); lv = e.levels['t']; nums = [q for q, k in lv[1] if k == 'number']; lists = [q for q, k in lv[1] if k == 'list']
                q = next(['zz_mix', cosmos.IDENT, p, n] for p, n in itertools.product(lists, nums)
                         if '__undefined__' not in ''.join(pulsar.evaluate_dumps(['zz_mix', cosmos.IDENT, p, n], e._inp['t'], e._vc['t'])[1]))
                want = pulsar.evaluate_dumps(q, e._inp['t'], e._vc['t'])[1]; look = F1.Lookup(e)
                self.assertIn(dump(q), {dump(x) for x in look.find('zz_mix', 3, want, F1.order_of(want), lv)})
            finally: del cosmos.OPS['zz_mix']

    def test_cap_stops_the_lookup(self):
        with language(), ab_ctx():
            e = finished(1); look = F1.Lookup(e); look.cap = 10 ** 6
            with self.assertRaises(F1.Cap): look.find('concat', 2, ['[1]'] * len(XS), range(len(XS)), e.levels['t'])


class Recording(unittest.TestCase):
    TASK = {'id': 't', 'cases': [{'input': x, 'output': [sum(x) * 7 + len(x) ** 2, 3]} for x in XS], 'hidden': []}

    def test_solver_unchanged_and_work_adds_up(self):
        rei = Rei(mode='single-shot'); solver.warm_process(0.2); res = []
        real = (search.Enumerator._try, search.Enumerator.run)
        with language():
            for rec in (False, True):
                m = W.Meter()
                with W.work_mode(m), rei.exam():
                    if rec:
                        with F1.Recorder(m) as R: o = rei.solve({'cases': self.TASK['cases']}, 2)
                    else: o = rei.solve({'cases': self.TASK['cases']}, 2)
                res.append((dump(o['program']), o['via'], m.units()))
        self.assertEqual(res[0], res[1]); self.assertEqual(real, (search.Enumerator._try, search.Enumerator.run))
        logged = sum(c[1] for s in R.s.values() for v in s.log.values() for c in v) + R.body
        self.assertTrue(0 < logged < m.units())
        stages = {s.stage: F1.creditable(s) for s in R.s.values() if s.log}
        self.assertFalse(stages.get('compose1', False))
        before = {n: len(getattr(cosmos, n)) for n in F1.DICTS}
        with language():
            for s in R.s.values():
                if s.log: r = F1.replay(s, self.TASK, False); self.assertEqual((r.get('lost', 0), r.get('planted_lost', 0)), (0, 0))
        self.assertEqual(before, {n: len(getattr(cosmos, n)) for n in F1.DICTS})

    def reach(self, program, cands):
        from exnihilo import schedule
        with language(), ab_ctx():
            hid = [[4, 9, 1], [6, 6, 2, 0]]; run = lambda x: cosmos.execute(program, x, {})  # noqa: E731
            task = {'id': 't', 'cases': [{'input': x, 'output': run(x)} for x in XS], 'hidden': [{'input': x, 'output': run(x)} for x in hid]}
            m = W.Meter()
            with W.work_mode(m), F1.Recorder(m) as R:
                R.stage.append('macfac-v1'); e = schedule.ResumableEnumerator({'t': {'train': XS, 'probe': XS}}); e.run(0.0); e.arm(task)
                self.assertIsNone(e.slice(cands=cands))
            s = R.s[id(e)]; return F1.replay(s, task, False)

    def test_reach_finds_an_answer_the_search_missed(self):
        x = cosmos.IDENT
        r = self.reach(['concat', ['reverse', x], ['delta', x]], 4000)            # in the last level, after where the search stopped
        self.assertEqual(r['last'], 3); self.assertEqual((r['reach']['step'], r['reach']['valid']), ('A', True))
        r = self.reach(['d_every2', ['d_scan', ['reverse', ['d_init', x]]]], 6000)  # one level deeper: an equal program is found there
        self.assertEqual((r['last'], r['coveredA'], r['reach']['step'], r['reach']['visible']), (3, 1.0, 'B', True))

    def test_credit_rule(self):
        s = F1.Search_(None, 'bidir'); s.seg = 2
        self.assertFalse(F1.creditable(s))                # the forward part feeds the backward pass
        s.used_at = 2; self.assertFalse(F1.creditable(s)); s.seg = 3; self.assertTrue(F1.creditable(s))
        for stage, want in (('compose1', False), ('other', False), ('macfac-v1', True), ('decompose-v1', True)):
            s = F1.Search_(None, stage); s.seg = 2; self.assertEqual(F1.creditable(s), want)
            s.used_at = 2; self.assertFalse(F1.creditable(s))


if __name__ == '__main__':
    unittest.main()
