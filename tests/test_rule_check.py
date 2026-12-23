"""RULE-CHECK step 1: the measurement's inputs and questions (experiments/RULE-CHECK). The search hook and its test are at fcadeff."""
import importlib.util
import unittest
from pathlib import Path

from rei import engine  # noqa: F401
from rei import patterns, seqtypes as ST, solver, taught

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location('rule_check_standing', ROOT / 'experiments/RULE-CHECK/standing.py')
S = importlib.util.module_from_spec(_s); _s.loader.exec_module(S)


class Standing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rei = solver.Rei(mode='single-shot'); cls.views = S.C2.lesson_views(ROOT / 'experiments/CURRICULUM-2b/lessons')
        cls.lang = solver.language(); cls.lang.__enter__(); cls.on = taught.installed(); cls.on.__enter__()

    @classmethod
    def tearDownClass(cls): cls.on.__exit__(None, None, None); cls.lang.__exit__(None, None, None)

    def test_learning_is_unchanged(self):
        """Names are content addresses: the same procedures as in CURRICULUM-2b's run at 457af02."""
        for i, name in (('weighted-places', 'd_t3e2de051'), ('halving-steps', 'd_tec65aff9'), ('clamped-walk', 'd_t984076c4')):
            self.assertEqual(patterns.learn(self.rei, self.views[i], {}, 1.0, True)['name'], name)

    def test_inputs_have_the_declared_type(self):
        for t in ('Int', 'Seq[Int]', 'Pack[Seq[Int],Int]', 'Seq[Tup[Int,Int]]', 'Pack[Seq[Seq[Int]],Bool]'):
            t = ST.parse_type(t); xs = S.inputs(t, 100, 'x'); self.assertEqual(xs, S.inputs(t, 100, 'x')); self.assertEqual(len(xs), 100)

            def ok(v, t):
                if t == ST.Int: return type(v) is int
                if t == ST.Bool: return type(v) is bool
                return all(map(ok, v, t.items)) and len(v) == len(t.items) if isinstance(t, ST.Tup) else all(ok(e, t.elem) for e in v)
            self.assertTrue(all(ok(x, t) for x in xs))
        xs = S.inputs(ST.parse_type('Seq[Int]'), 200, 'y')
        self.assertIn([], xs); self.assertTrue(any(len(x) == 1 for x in xs)); self.assertTrue(any(len(x) >= 20 for x in xs))
        self.assertTrue(any(min(x, default=0) < 0 for x in xs)); self.assertTrue(any(len(set(x)) < len(x) for x in xs)); self.assertTrue(any(max(x, default=0) > 100 for x in xs))

    def test_questions(self):
        ask = S.ask
        self.assertEqual(ask(('1', '2'), [], ('1', '3'))['questions'], 0)                                # no rival: nothing to ask, the error stays
        r = ask(('1', '2', '5'), [('1', '3', '5'), ('9', '2', '5')], ('1', '3', '5'))
        self.assertEqual(r, {'questions': 2, 'first_question_exposes_stored': False, 'stored_dropped_at_question': 2, 'behaviors_left': 1, 'first_left_is_right': True})
        r = ask(('1', '2'), [('1', '3')], ('1', '4')); self.assertEqual((r['stored_dropped_at_question'], r['behaviors_left'], r['first_left_is_right']), (1, 0, None))
        self.assertEqual(ask(('1', '2'), [('1', '3')], ('1', None))['questions'], 0)                    # the teacher has no answer there
        self.assertTrue(S.held([1, [True, -10**12]])); self.assertFalse(S.held([[10**12 + 1]]))


if __name__ == '__main__':
    unittest.main()
