"""FILTER-1b replay (experiments/FILTER-1b/replay.py): the lookup is exact, the recorder changes nothing, the credit rule is conservative."""
import importlib.util
import itertools
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('filter1b_replay', ROOT / 'experiments' / 'FILTER-1b' / 'replay.py')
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
                if s.stage == 'bidir' and s.log:
                    j = F1.rejoin(s, self.TASK, {'via': None, 'valid': False, 'found': False})
                    self.assertTrue(j is None or j['cost'] <= j['work'])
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

    def test_cards_only_defer(self):
        with language(), ab_ctx():
            e = finished(1); lv = e.levels['t']; look = F1.Lookup(e); L = []
            for q in e._gen('t', 2):
                try: d = pulsar.evaluate_dumps(q, e._inp['t'], e._vc['t'])[1]
                except pulsar.CAUGHT: continue
                L.append((q, 10 ** 7, '[' + ','.join(d) + ']'))
            for j in range(0, len(L), 97):
                want = [dump(v) for v in __import__('json').loads(L[j][2])]
                if any('__undefined__' in w for w in want): continue
                hits = [q for o in look.ops() for q in look.find(o, 2, want, F1.order_of(want), lv)]
                c = F1.Cards(look, lv, 2, L, 10 ** 7).score(look.ops(), want, hits)
                self.assertEqual(c['ingredients'], len({dump(q) for q in hits})); self.assertLessEqual(c['allowed'], c['combos'])
                self.assertLessEqual(c['deferred'], len(hits)); self.assertGreater(c['cards'], 0)
                if c['op'] is None: self.assertGreaterEqual(c['cards'], c['today'])      # all deferred: they run after everything else

    def test_rejoin_finds_what_only_new_values_give(self):
        x = cosmos.IDENT; R = {k: round(v * W.SCALE) for k, v in W.RATES.items()}
        wit = [{'id': f'w{j}', 'op': 'add', 'ins': ['number', 'number'], 'out': 'number', 'form': 'one-sided', 'arg': j,
                'program': lambda z: z[0] - z[1]} for j in (0, 1)]
        with language(), ab_ctx():
            J = F1.rejoiner(wit[:1], R); ys = [30, 41, 52]                  # one witness only: scans one side
            J.add([(x, [10, 11, 12]), (['d_k0', x], [0, 0, 0])]); self.assertIsNone(J.join(ys)); first = J.units
            self.assertTrue(J.open)
            J.add([(['length', x], [20, 30, 40])]); p = J.join(ys)           # 10+20, 11+30, 12+40: old entry, new partner
            self.assertEqual(p[0], 'add'); self.assertEqual({dump(q) for q in p[1:]}, {dump(x), dump(['length', x])})
            self.assertLess(J.units - first, first * 3)
            J = F1.rejoiner(wit, R); J.add([(x, [10, 11, 12])]); J.join(ys); J.cap = J.units
            from exnihilo import backward
            J.add([(['length', x], [20, 30, 40])])
            with self.assertRaises(backward.Budget): J.join(ys)              # joins are charged

    def test_rejoin_end_to_end_on_a_planted_target(self):
        rei = Rei(mode='single-shot'); solver.warm_process(0.2); m = W.Meter()
        with language():
            with W.work_mode(m), rei.exam(), F1.Recorder(m) as R: rei.solve({'cases': self.TASK['cases']}, 6)
            s = next(s for s in R.s.values() if s.stage == 'bidir' and s.log); self.assertIsNotNone(s.witnesses)
            vc = s.e._vc['t']; num = lambda q: id(q) in vc and all(type(v) in (int, float) for v in vc[id(q)][1])  # noqa: E731
            new = [c[0] for k in sorted(s.log) if k[0] > s.used_at for c in s.log[k] if num(c[0])]
            self.assertTrue(new); fits = 0
            for q in new[:6]:                              # new value + known value: only the continuation's value makes it a sum of table entries
                other = next(c[0] for k in sorted(s.log) if k[0] <= s.used_at for c in s.log[k] if num(c[0]) and len({dump(v) for v in vc[id(c[0])][1]}) > 2)
                ys = [a + b for a, b in zip(vc[id(q)][1], vc[id(other)][1])]
                j = F1.rejoin(s, {'cases': [{'input': x, 'output': y} for x, y in zip(XS, ys)], 'hidden': []}, {'via': None, 'valid': False, 'found': False})
                self.assertLessEqual(j['cost'], j['work']); fits += j['fit'] or bool(j.get('first'))
            self.assertGreater(fits, 0)

    def test_a_finished_level_is_not_one_more(self):
        s = {'last_cands': 9, 'size': 10, 'last_work': 100, 'work': 100, 'repeated': 0, 'credit': True, 'query_last': 0, 'query_earlier': 0, 'need': 1, 'done': False}
        row = {'valid': False, 'found': False, 'units': 1, 'body_work': 0, 'rejoin': [], 'searches': [s]}
        self.assertEqual(F1.totals([row])['level'], 1)
        for change in ({'last_cands': 10}, {'done': True}, {'need': 34}, {'need': None}, {'credit': False}):
            self.assertEqual(F1.totals([dict(row, searches=[dict(s, **change)])])['level'], 0)

    def test_factor(self):
        s = {'credit': True, 'level_work': {'1': 10, '2': 990}, 'level_query': {'1': 1, '2': 29}}
        self.assertAlmostEqual(F1.factor(s, 1), 1000 / 40); self.assertAlmostEqual(F1.factor(s, 3), 1000 / 100)
        self.assertEqual(F1.factor(dict(s, credit=False), 1), 1.0); self.assertEqual(F1.factor(dict(s, level_work={}), 1), 1.0)
        self.assertAlmostEqual(F1.geo([4.0, 1.0]), 2.0)

    def test_pieces_of_a_solution(self):
        x = cosmos.IDENT; p = ['concat', ['reverse', x], ['h_map', ['d_k1', x], ['unique', x]]]
        with language(), ab_ctx():
            m = W.Meter()
            with W.work_mode(m), F1.Recorder(m) as R:
                e = search.Enumerator({'t': {'train': XS, 'probe': XS}}); e.run(0.0); e.run(1e9, max_level=1)
            state = {}; F1.pieces(R.s[id(e)], p, XS, state)
            self.assertEqual({v for v in state.values() if v != 'deferred'}, {'found'})
            self.assertGreaterEqual(len(state), 3)              # reverse x, unique x, h_map(.., unique x); concat needs level 2 values
            real = F1.Lookup.test; F1.Lookup.test = lambda *a: False
            try: state = {}; F1.pieces(R.s[id(e)], p, XS, state)
            finally: F1.Lookup.test = real
            self.assertIn('lost', state.values())               # a lookup that loses pieces is caught

    def test_credit_rule(self):
        s = F1.Search_(None, 'bidir'); s.seg = 2
        self.assertFalse(F1.creditable(s))                # the forward part feeds the backward pass
        s.used_at = 2; self.assertFalse(F1.creditable(s)); s.seg = 3; self.assertTrue(F1.creditable(s))
        for stage, want in (('compose1', False), ('other', False), ('macfac-v1', True), ('decompose-v1', True)):
            s = F1.Search_(None, stage); s.seg = 2; self.assertEqual(F1.creditable(s), want)
            s.used_at = 2; self.assertFalse(F1.creditable(s))


if __name__ == '__main__':
    unittest.main()
