"""SMALLER-LESSONS diagnosis 2: assembling a step from its pieces, the procedure stage's grammar, caps and the classes.
No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'SMALLER-LESSONS'))
import diag2 as D2  # noqa: E402

H = {'h_map', 'h_filter'}
X = ['input']


class Assemble(unittest.TestCase):
    def test_assemble_replaces_children(self):
        sub = ['add', ['sum', ['delta', X]], ['length', X]]
        asm = D2.assemble(sub, [(1,), (2,)], ['d_t1', 'd_t2'])
        self.assertEqual(asm, ['add', ['d_t1', X], ['d_t2', X]])
        self.assertEqual(D2.ops_count(asm), 3)
        self.assertEqual(D2.depth(asm), 3)

    def test_body_child(self):
        sub = ['h_map', ['add', ['d_mul', X, X], X], ['delta', X]]
        asm = D2.assemble(sub, [(1,), (2,)], ['d_tbody', 'd_l1'])
        self.assertEqual(asm, ['h_map', ['d_tbody', X], ['d_l1', X]])
        self.assertTrue(D2.in_body(asm, (1,), H))
        self.assertFalse(D2.in_body(asm, (2,), H))


class Grammar(unittest.TestCase):
    def test_relevant_grammar(self):
        P = {'d_t1', 'd_t2'}
        self.assertEqual(D2.relevant_expressible(['d_t1', X], P, H), (True, 'one call, the rest on its values'))
        self.assertTrue(D2.relevant_expressible(['reverse', ['d_t1', X]], P, H)[0])
        self.assertEqual(D2.relevant_expressible(['add', ['d_t1', X], ['d_t2', X]], P, H)[1], 'more than one procedure call')
        self.assertEqual(D2.relevant_expressible(['add', ['d_t1', X], ['length', X]], P, H)[1], 'input used outside the call')
        self.assertEqual(D2.relevant_expressible(['h_map', ['d_t1', X], X], P, H)[1], 'procedure inside a loop body')
        self.assertEqual(D2.relevant_expressible(['d_t1', ['reverse', X]], P, H)[1], 'procedure argument is not the input')
        self.assertEqual(D2.relevant_expressible(['reverse', X], P, H), (True, 'no procedure'))


class SmokeFaults(unittest.TestCase):
    """The two harness faults the sd2b smoke exposed (toys only, before any real data)."""

    def test_body_pool_uses_captured_kinds(self):
        hk = {'h_map': 'number', 'h_filter': 'number'}
        self.assertFalse(D2.body_over_pool(['h_map', ['add', X, X], X], hk, set()))
        self.assertTrue(D2.body_over_pool(['h_map', ['d_t1', X], X], hk, {'d_t1'}))                       # a piece in the body
        self.assertTrue(D2.body_over_pool(['h_map', ['add', ['add', ['add', ['add', X, X], X], X], X], X], hk, set()))   # 4 ops
        self.assertTrue(D2.body_over_pool(['e_map', ['add', X, X], X], {'e_map': 'list'}, set()))          # not a number body

    def test_library_piece_runs_on_the_full_table(self):
        import contextlib
        from rei import engine  # noqa: F401
        from exnihilo import cosmos
        full = dict(cosmos.OPS)
        full['d_lX'] = (('list',), 'list', lambda x: cosmos.execute(['reverse', X], x, {}))

        @contextlib.contextmanager
        def swap(t):
            cur = dict(cosmos.OPS); cosmos.OPS.clear(); cosmos.OPS.update(t)
            try:
                yield
            finally:
                cosmos.OPS.clear(); cosmos.OPS.update(cur)
        table = D2.restricted_ops({'d_lX', 'sum'}, full, {'d_lX'}, swap)
        self.assertEqual(set(table), {'d_lX', 'sum'})
        with swap(table):                                     # 'reverse' is NOT in the restricted table
            self.assertEqual(cosmos.execute(['sum', ['d_lX', X]], [1, 2, 3], {}), 6)
            self.assertEqual(table['d_lX'][2]([1, 2]), [2, 1])
            self.assertNotIn('reverse', cosmos.OPS)

    def test_error_label(self):
        try:
            {}['h_map']
        except KeyError as e:
            lab = D2.error_label(e)
        self.assertTrue(lab.startswith("KeyError['h_map'] at test_smaller_lessons_diag2.py:"), lab)


class Classes(unittest.TestCase):
    def base(self, **k):
        r = {'kernel_fits': True, 'pieces_procedure': 0, 'relevant_ok': True, 'ops_absent': 0, 'over_kernel_cap': False,
             'body_over_pool': False, 'bare_found': False}
        r.update(k); return r

    def test_order(self):
        self.assertEqual(D2.classify(self.base(kernel_fits=False)), 'assembled program does not fit')
        self.assertEqual(D2.classify(self.base(pieces_procedure=1, relevant_ok=False)), 'piece never offered')
        self.assertEqual(D2.classify(self.base(pieces_procedure=1, relevant_ok=True, ops_absent=1)), 'operator absent from the vocabulary')
        self.assertEqual(D2.classify(self.base(body_over_pool=True)), 'over a cap')
        self.assertEqual(D2.classify(self.base(bare_found=True)), 'offered and in range, not reached in order')
        self.assertEqual(D2.classify(self.base()), 'assembled program not small')

    def test_summary(self):
        r = dict(self.base(bare_found=True), id='a', step=1, is_root=False, asm_ops=3, asm_nodes=3, asm_depth=2, relevant_reason='no procedure',
                 procedure_in_body=0, procedures_live=0, library_live=True, families={'kernel base': 2}, families_absent={},
                 bare_right=True, bare_work=0.5, bare_level=3, **{'class': 'offered and in range, not reached in order'})
        s = D2.summarize([r, {'id': 'b', 'step': 0, 'is_root': True, 'error': 'X'}])
        self.assertEqual(s['inner']['class'], {'offered and in range, not reached in order': 1})
        self.assertEqual(s['errors'], {'X': 1})


if __name__ == '__main__':
    unittest.main()
