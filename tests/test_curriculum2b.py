"""CURRICULUM-2b: the capped procedure stage (rei/relevant.py) and its frozen decision (experiments/CURRICULUM-2b)."""
import importlib.util
import json
import unittest
from pathlib import Path

from rei import engine  # noqa: F401
from rei import relevant, seqtypes as ST, solver, taught, work as W
from exnihilo import cosmos

ROOT = Path(__file__).resolve().parents[1]


def by_path(name, rel):
    s = importlib.util.spec_from_file_location(name, ROOT / rel); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def teach(rei):
    """Two hand-made procedures: every item + 7 twice over (list), and the frequency-like list that says little."""
    body = ['h_map', ['add', ['add', cosmos.IDENT, ['d_k7', cosmos.IDENT]], ['d_k7', cosmos.IDENT]], ['input']]
    t = {'in': 'Seq[Int]', 'out': 'Seq[Int]'}
    return [taught.store(rei, {'program': p, 'helpers': {}, 'kind': 'list', 'types': t}) for p in (body, ['reverse', ['d_nsort', ['input']]])]


def task(f, xs=((3, 1, 2), (9, 4), (5, 5, 8, 1), (7,), (2, 6, 4, 11, 3))):
    return {'cases': [{'input': list(x), 'output': f(list(x))} for x in xs]}


def run(rei, t, on, secs=3):
    m = W.Meter(); relevant.LAST = None
    with on():
        with W.work_mode(m), rei.exam(): r = rei.solve(t, secs)
        fit = r['program'] is not None and r['ok'](t['cases'])
    return r['program'], r['via'], fit, m.solves[-1]['units'], relevant.LAST


HARD = task(lambda x: [sum(x) * 13 % 97 + v ** 3 % 89 for v in x])       # nothing here solves it


class Stage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = solver.Rei(mode='single-shot'); cls.rei = solver.Rei(mode='single-shot'); cls.names = teach(cls.rei)
        cls.rows_rei = solver.Rei(mode='single-shot'); cls.pair_rei = solver.Rei(mode='single-shot')       # before language()
        cls.lang = solver.language(); cls.lang.__enter__()

    @classmethod
    def tearDownClass(cls): cls.lang.__exit__(None, None, None)

    def test_nothing_learned_changes_nothing(self):
        import contextlib
        for t in (HARD, task(lambda x: sorted(x))):
            a, b = run(self.base, t, contextlib.nullcontext), run(self.base, t, relevant.installed)
            self.assertEqual(a[:4], b[:4]); self.assertIsNone(b[4])

    def test_search_never_sees_a_procedure_and_tables_are_restored(self):
        seen = []; real = solver.Rei._stages; before = set(cosmos.OPS)

        def spy(self_, *a, **k):
            seen.append(set(self.names) & set(cosmos.OPS)); return real(self_, *a, **k)
        solver.Rei._stages = spy
        try:
            run(self.rei, HARD, relevant.installed)
        finally:
            solver.Rei._stages = real
        self.assertTrue(seen); self.assertFalse(any(seen)); self.assertEqual(before, set(cosmos.OPS)); self.assertFalse(taught.HIDDEN[0]); self.assertIsNone(solver.PROCEDURES)

    def test_once_per_solve_and_capped(self):
        calls = []; real = relevant._search

        def spy(*a): calls.append(1); return real(*a)
        relevant._search = spy
        try:
            rec = run(self.rei, HARD, relevant.installed, 10)[4]
        finally:
            relevant._search = real
        self.assertEqual(len(calls), 1); self.assertLessEqual(rec['spent_s'], (relevant.CAP_RELEVANT if rec['relevant'] else relevant.CAP_IDLE) + 0.05)

    def test_the_cap_is_enforced_by_the_meter_and_gives_the_limit_back(self):
        m = W.Meter()

        class R:                                                    # a solve that charges without reading a clock
            pass
        with W.work_mode(m):
            m.limit = 5 * W.SCALE; m.start = m.units()
            with relevant._capped(0.01):
                for _ in range(10 ** 7): m.charge('visits_logical', 1000)
                self.fail('the cap did not stop the work')
            self.assertEqual(m.limit, 5 * W.SCALE); self.assertLess(m.units(), 0.02 * W.SCALE)
            m.limit = None

    def test_relevance(self):
        xs = [[1, 2, 3], [4, 5], [6]]; self.assertEqual(relevance([[9, 8, 7], [5, 4], [3]], xs, [[9, 8, 7, 1], [5, 4, 1], [3, 1]]) > 0, True)
        self.assertEqual(relevance(xs, xs, [[1, 2], [4], [6]]), 0.0)                       # says no more than the input
        self.assertEqual(relevance([[7], [8], [9]], xs, [7, 8, 9]), 1.0)                   # a number: an item of the result ...
        self.assertEqual(relevance([[1], [4], [6]], xs, [1, 4, 6]), 0.0)                   # ... and not of the input
        self.assertEqual(relevance([[1], [1], [1]], xs, [[1], [1], [1]]), 0.0)             # constant

    def test_a_relevant_procedure_that_returns_rows(self):
        """The check's crash: deduce cannot read rows. The solve goes on without an answer from the stage."""
        rei = self.rows_rei
        taught.store(rei, {'program': ['zip', ['input'], ['reverse', ['input']]], 'helpers': {}, 'kind': 'list', 'types': {'in': 'Seq[Int]', 'out': 'Seq[Tup[Int,Int]]'}})
        t = task(lambda x: [[a, b] if a % 2 else [a, a * b % 7] for a, b in zip(x, x[::-1])])
        rec = run(rei, t, relevant.installed)[4]
        self.assertEqual(rec['relevant'], list(rei.learned_procedures)); self.assertIsNone(rec['how'])

    def test_the_composition_of_calls_gets_the_declared_types(self):
        """Two lists, one case with both empty: without the declaration the arguments cannot be told apart."""
        rei = self.pair_rei; names = teach(rei)
        both = taught.store(rei, {'program': ['concat', ['reverse', ['d_a1l', ['input']]], ['d_a0l', ['input']]], 'helpers': {}, 'kind': 'list', 'types': {'in': 'Pack[Seq[Int],Seq[Int]]', 'out': 'Seq[Int]'}})
        xs = [[[], []], [[4, 1], []], [[3], [8, 5]], [[2, 7, 1], [6, 9]], [[5, 5], [1, 0, 3]]]
        t = {'cases': [{'input': x, 'output': [v + 14 for v in x[1][::-1] + x[0]]} for x in xs], 'types': {'scheme': ST.SCHEME, 'in': 'Pack[Seq[Int],Seq[Int]]', 'out': 'Seq[Int]'}}
        seen = []; real = taught.compose

        def spy(r, task_, s): seen.append(task_.get('types')); return real(r, task_, s)
        taught.compose = spy
        try:
            p, via, fit, _, rec = run(rei, t, relevant.installed, 10)
        finally:
            taught.compose = real
        self.assertEqual(seen, [t['types']]); self.assertEqual((via, fit, rec['how']), ('taught', True, 'compose')); self.assertEqual(solver.calls(p) & set(rei.learned_procedures), {names[0], both})

    def test_types_restrict_the_scan(self):
        t = task(lambda x: len(x) * 13 % 7 + 100); t = {'cases': [{'input': len(c['input']), 'output': c['output']} for c in t['cases']]}
        rec = run(self.rei, t, relevant.installed)[4]
        self.assertTrue(rec is None or rec['calls'] == 0)

    def test_not_together_with_the_first_use_stage(self):
        with taught.installed(), self.assertRaises(RuntimeError):
            with relevant.installed(): pass


relevance = relevant.relevance


class Decision(unittest.TestCase):
    def rows(self, S):
        def r(k, ok, bad=False): return {'found': ok or bad, 'fit': ok or bad, 'hidden': ok, 'via': 'x', 'units': 1, 'program': None, 'kind': k, 'mode': 'single-shot'}
        out = {}
        for s in S.HARM:
            n, (g, w) = S.SIZE[s], S.BOARD[s]
            out[s] = {i: {a: r(s, i < g, g <= i < g + w) for a in ('BASE', 'BASE+STAGE', 'LESSONS', 'PLACEBO')} for i in range(n)}
        kind = ['direct'] * 11 + ['twist'] * 11 + ['composition'] * 14 + ['control'] * 12
        out['invented'] = {i: {'BASE': r(k, False), 'TODAY': r(k, i < 5 or 22 <= i < 26), 'REPAIR': r(k, i < 5 or 22 <= i < 24)} for i, k in enumerate(kind)}
        return out, r

    def test_rule(self):
        S = by_path('curriculum2b_summary', 'experiments/CURRICULUM-2b/summary.py'); sets, r = self.rows(S)
        self.assertTrue(all(S.decide(sets)[0].values()))
        sets['invented'][22]['REPAIR'] = r('composition', False)
        self.assertFalse(S.decide(sets)[0]['invented compositions: REPAIR - TODAY scores at least -2'])
        sets, r = self.rows(S)
        for i in range(3): sets['dev592'][i]['LESSONS'] = r('dev592', False)
        c = S.decide(sets)[0]; self.assertTrue(c['dev592: LESSONS loses at most 3']); self.assertFalse(c['dev592: LESSONS scores at least -2'])
        sets, r = self.rows(S)
        sets['dev83'][60]['PLACEBO'] = r('dev83', False, True); self.assertTrue(S.decide(sets)[0]['dev83: PLACEBO scores at least -2'])
        sets['dev83'][61]['PLACEBO'] = r('dev83', False, True); self.assertFalse(S.decide(sets)[0]['dev83: PLACEBO scores at least -2'])
        sets['sm55'][0]['BASE+STAGE'] = dict(sets['sm55'][0]['BASE'], units=2); self.assertFalse(S.decide(sets)[0]['sm55: nothing learned changes nothing'])

    def test_material(self):
        P = by_path('curriculum2b_check_problems', 'experiments/CURRICULUM-2b/check_problems.py'); self.assertTrue(P)
        d = ROOT / 'experiments/CURRICULUM-2b'
        self.assertEqual(len((d / 'problems.jsonl').read_text(encoding='utf-8').splitlines()), 48)
        self.assertEqual({x['id'] for x in json.loads((d / 'SYLLABUS.json').read_text(encoding='utf-8'))['lessons']}, {f.stem for f in (d / 'lessons').glob('*.json')})


if __name__ == '__main__':
    unittest.main()
