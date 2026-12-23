"""RULE-CHECK step 2: the parts of the question test (experiments/RULE-CHECK/attack.py)."""
import importlib.util
import json
import random
import unittest
from pathlib import Path

from rei import engine  # noqa: F401
from rei import const1, replay

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location('rule_attack', ROOT / 'experiments/RULE-CHECK/attack.py')
A = importlib.util.module_from_spec(_s); _s.loader.exec_module(A)
SEEN = [[3, 1, 2], [4, 9], [5, 6, 7, 8]]
WRONG = ['d_snoc', ['input'], ['c_41']]                                     # appends 41


def task(f): return {'id': 'teach:append:0:8', 'family': 'append', 'params': [[41]], 'cases': [{'input': x, 'output': f(x)} for x in SEEN]}


class Attack(unittest.TestCase):
    def setUp(self):
        for c in (replay._language(), const1.literals_installed(range(-50, 60))): c.__enter__(); self.addCleanup(c.__exit__, None, None, None)

    def test_judge(self):
        f = lambda x: x + [41 if len(x) < 6 else 0]; inside = lambda x: min(x, default=0) >= 0  # noqa: E731
        long = [1] * 6
        self.assertEqual(A.judge(WRONG, f, inside, [[1], [2], long, long]), (3, True, 0))
        self.assertEqual(A.judge(WRONG, f, inside, [[1], [-1] * 6]), (2, False, 0))
        self.assertEqual(A.judge(WRONG, f, inside, [[1], [2]]), (None, None, 0))

        def g(x): A.F.need(len(x) > 1); return f(x)
        self.assertEqual(A.judge(WRONG, g, inside, [[1], long]), (2, True, 1))        # "not defined" uses up a question

    def test_edits_survive_only_if_they_fit(self):
        from exnihilo.cosmos import dump
        p = ['d_take', ['input'], ['d_k9', ['input']]]; cases = task(lambda x: x)['cases']; stay = A.surviving(p, cases, random.Random(1))
        self.assertIn(['d_take', ['input'], ['d_k8', ['input']]], list(A.edits(p))); self.assertTrue(stay); self.assertNotIn(p, stay)
        for e in stay: self.assertTrue(all(A.out_of(e, c['input']) == dump(c['output']) for c in cases))
        self.assertEqual(sorted(map(str, A.edits(['c_41']))), ["['c_40']", "['c_42']"])

    def test_arms_ask_new_inputs_and_repeat_exactly(self):
        t = task(lambda x: x + [41]); worked = {json.dumps(x) for x in SEEN}; stay = A.surviving(WRONG, t['cases'], random.Random(2))
        for ask in (lambda: A.ask_near(t, WRONG, 0, 20), lambda: A.ask_broad(t, WRONG, 0, 20), lambda: A.ask_attack(t, WRONG, 0, stay, {})):
            xs = ask(); self.assertEqual(xs, ask()); keys = [json.dumps(x) for x in xs]
            self.assertGreaterEqual(len(xs), 5); self.assertEqual(len(set(keys)), len(keys)); self.assertFalse(worked & set(keys))
            self.assertTrue(all(isinstance(v, int) for x in xs for v in x))
        self.assertEqual(len(A.ask_attack(t, WRONG, 0, stay, {})), A.QUESTIONS)

    def test_broken_regularities(self):
        self.assertEqual(sorted(A.regularities(SEEN)), ['large', 'long', 'negative', 'repeat', 'short'])
        self.assertIn(41, A.constants(WRONG)); self.assertEqual(A.constants(['d_take', ['input'], ['d_k9', ['c_n3']]]), {9, -3})

    def test_domain_holds_for_generated_cases(self):
        for fam in A.F.FAMILIES:
            for k in range(3):
                t = A.F.make_task(fam, k, 0)
                if t: self.assertTrue(all(A.domain(t)(c['input']) for c in t['cases'] + t['hidden'])); self.assertFalse(A.domain(t)([-1]))


if __name__ == '__main__':
    unittest.main()
