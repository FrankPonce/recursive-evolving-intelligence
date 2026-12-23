"""STEPPING-STONES harness (experiments/STEPPING-STONES/PLAN.md): case drawing skips inputs outside the domain, gates draw
new inputs per round, broad inputs cover the typed kinds, every arm's material is distinct, and the summary counts
transfer as right - 2 x wrong with chains and non-chains apart. No search is run here."""
import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'STEPPING-STONES'))
import stones as S  # noqa: E402
import toys  # noqa: E402


class TestHarness(unittest.TestCase):
    def test_undefined_inputs_never_count(self):
        def ref(xs):
            if not xs:
                raise toys.Undefined()
            return xs[0]
        t = {'id': 'u', 'gen': lambda r: [] if r.random() < 0.5 else [r.randint(0, 9)], 'reference': ref}
        cases = S.draw(t, 'visible', 5)
        self.assertTrue(cases and all(c['input'] for c in cases))

    def test_gates_are_new_inputs(self):
        t = toys.TOYS[0]['parts'][0]
        g1 = S.gate('toys', t, 1, []); g2 = S.gate('toys', t, 2, [])
        self.assertEqual(len(g1), 20)
        self.assertLess(len({repr(c['input']) for c in g1} & {repr(c['input']) for c in g2}), 10)
        self.assertEqual(S.gate('toys', t, 1, []), g1)      # seeded: same across arms
        hid = S.hidden('toys', t, S.visible('toys', t))
        self.assertEqual(len(hid), 32); self.assertEqual(sum(c['stratum'] == S.AS_SHOWN for c in hid), 8)

    def test_broad_kinds(self):
        rng = random.Random(0); xs = [S.broad_input({}, rng) for _ in range(300)]
        self.assertTrue(any(x == [] for x in xs)); self.assertTrue(any(x and min(x) < 0 for x in xs))
        self.assertTrue(any(len(x) >= 12 for x in xs)); self.assertTrue(any(len(x) > 1 and len(set(x)) == 1 for x in xs))

    def test_summary(self):
        res = [{'arm': 'B', 'group': 'long', 'target_acquired': True, 'teacher_answers': 60,
                'stones': [{'found': True, 'kept': True, 'kept_wrong': False, 'relearned': False, 'store': 'library'}],
                'transfer': [{'chain': True, 'right': True, 'wrong': False}, {'chain': False, 'right': False, 'wrong': True}],
                'cap_binds': False}]
        s = S.summarize(res)['B']
        self.assertEqual(s['transfer_score'], 1 - 2); self.assertEqual(s['chain_score'], 1); self.assertEqual(s['nonchain_score'], -2)
        self.assertEqual(s['stores'], {'library': 1}); self.assertEqual(s['teacher_answers'], 60)

    def test_solve_requires_language(self):
        from rei import solver
        rei = solver.Rei(mode='single-shot')          # built before language(), as REI requires
        self.assertFalse(S.language_active())
        with self.assertRaises(AssertionError):
            S.solve(rei, [{'input': [1, 2], 'output': [2, 1]}], 0.1)
        with solver.language():
            self.assertTrue(S.language_active())
        self.assertFalse(S.language_active())

    def test_except_empty_count(self):
        hid = [{'input': [], 'output': 0, 'stratum': 'wide'}, {'input': [1], 'output': 1, 'stratum': 'as shown'}]
        r = {'program': ['x'], 'ok': lambda cases: all(c['input'] != [] for c in cases)}     # wrong only on the empty list
        h = S.hidden_record(r, hid)
        self.assertFalse(h['hidden_exact']); self.assertTrue(h['exact_except_empty'])

    def test_split_checks_stop_on_empty(self):
        S.check_material(toys.TOYS)                                   # the toys pass
        bad = [dict(toys.TOYS[0], group=None)]
        with self.assertRaises(SystemExit):
            S.check_material(bad)
        only_chains = [dict(toys.TOYS[0], transfer=[t for t in toys.TOYS[0]['transfer'] if S.is_chain(t)])]
        with self.assertRaises(SystemExit):
            S.check_material(only_chains)
        with self.assertRaises(SystemExit):
            S.check_splits([{'group': 'long', 'transfer': [{'chain': True}]}])
        S.check_splits([{'group': 'long', 'transfer': [{'chain': True}, {'chain': False}]}])

    def test_toy_material_shape(self):
        for c in toys.TOYS:
            self.assertEqual(len(c['parts']), len(c['placebo_parts']))
            self.assertEqual(len(c['transfer']), 4)
            self.assertEqual(sum('.c' in t['id'] for t in c['transfer']), 2)


if __name__ == '__main__':
    unittest.main()
