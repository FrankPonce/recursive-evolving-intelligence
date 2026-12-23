"""LESSONS-3 diagnosis 6: assembling a step from its kept children, body classes, constants, operator counts, and one
step end to end on a toy (no lesson is solved; a short forward enumeration measures the level)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3'))
import diag6 as D6  # noqa: E402
import killtest as KT  # noqa: E402

X = ['input']
H = {'h_map', 'h_filter'}
FAMS = {'plain': H, 'positional': {'e_mapi'}}
T4 = ['sum', ['h_map', ['add', ['d_mul', X, X], ['d_k1', X]], ['delta', X]]]


class Pure(unittest.TestCase):
    def setUp(self):
        self.steps = KT.cut(T4, H)
        self.paths = [s['path'] for s in self.steps]

    def test_exact_piece_body(self):
        i = self.paths.index((1,))                                   # the h_map step
        body = self.paths.index((1, 1))
        asm, kept = D6.assemble(T4, self.steps, i, {body: 'kept'})
        self.assertEqual(kept, [body])
        self.assertEqual(D6.bodies(asm, FAMS, H), [('plain', 'exact_piece')])
        self.assertEqual(D6.op_nodes(asm), 3)                         # h_map, piece, delta

    def test_body_without_piece_and_context_family(self):
        i = self.paths.index((1,))
        asm, _ = D6.assemble(T4, self.steps, i, {})
        self.assertEqual(D6.bodies(asm, FAMS, H), [('plain', 'no_piece')])
        p = ['e_mapi', ['add', [D6.PIECE, 0], ['d_k1', X]], X]
        self.assertEqual(D6.bodies(p, FAMS, {'e_mapi'}), [('positional', 'contains_piece')])

    def test_constants(self):
        self.assertEqual(D6.constants(['add', ['lit', 13], ['lit', 2]], set()), (1, 0))
        self.assertEqual(D6.op_nodes(['add', X, ['lit', 13]]), 2)
        self.assertGreater(D6.op_nodes(['add', X, ['lit', 13]], expand=KT.expand), 2)   # the kernel builds 13 from digits

    def test_summary_no_measurement(self):
        s = D6.summarize([{'id': 'a', 'step': 1, 'group': 'not_found'}])
        self.assertEqual(s['status'], 'NO MEASUREMENT')


class EndToEnd(unittest.TestCase):
    def test_one_toy_step(self):
        toys = str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3' / 'toys')
        steps = KT.cut(T4, H); paths = [s['path'] for s in steps]
        i, body = paths.index((1,)), paths.index((1, 1))
        r = D6.job((toys, 'T4', i, 'not_found', {body: 'kept'}))
        self.assertNotIn('error', r, r.get('error'))
        self.assertTrue(D6.measured(r))
        self.assertEqual(r['bodies'], [['plain', 'exact_piece']])
        self.assertIsNotNone(r['level_reached']['python_seeded'])


if __name__ == '__main__':
    unittest.main()
