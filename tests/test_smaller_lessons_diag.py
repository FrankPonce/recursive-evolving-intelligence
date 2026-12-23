"""SMALLER-LESSONS diagnosis: child steps, the bare-constant counter, type kinds, the reading's classes and the summary.
No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'SMALLER-LESSONS'))
import diag as D  # noqa: E402
import killtest as KT  # noqa: E402
import toys_kill  # noqa: E402

HIGHER = {'h_map', 'h_filter'}


class Pure(unittest.TestCase):
    def test_children_nearest_any_scope(self):
        w = toys_kill.CONCEPTS[2]['witnesses'][0]          # K3: add(sum(h_map(d_mul(x,x), delta(reverse x))), length x)
        st = KT.cut(w, HIGHER)
        paths = [s['path'] for s in st]
        root = len(st) - 1
        self.assertEqual(sorted(paths[j] for j in D.children(st, root)), [(1,), (2,)])        # sum(...) and length(x)
        hm = paths.index((1, 1))                                                               # h_map node
        self.assertEqual(sorted(paths[j] for j in D.children(st, hm)), [(1, 1, 1), (1, 1, 2)])  # body (element) and delta
        dl = paths.index((1, 1, 2))
        self.assertEqual([paths[j] for j in D.children(st, dl)], [(1, 1, 2, 1)])              # reverse x (bare)

    def test_big_constant(self):
        self.assertTrue(D.big_constant(['d_mod', ['input'], ['lit', 10]]))
        self.assertTrue(D.big_constant(['add', ['input'], ['lit', -12]]))
        self.assertFalse(D.big_constant(['d_mod', ['input'], ['lit', 9]]))
        self.assertFalse(D.big_constant(['reverse', ['input']]))

    def test_kind(self):
        self.assertEqual(D.io_kind([{'input': [1, 2], 'output': 3}]), ('list', 'number'))
        self.assertEqual(D.kind([[1, [2, 3]]]), 'nested')
        self.assertEqual(D.kind([[1, 2], [3]]), 'list-of-lists')
        self.assertEqual(D.kind(True), 'bool')
        self.assertEqual(D.kind([]), 'list')

    def test_classify_order(self):
        c = lambda s60, w10, w60, ch=True: D.classify({'S60': s60, 'W10': w10, 'W60': w60, 'has_children': ch})  # noqa: E731
        self.assertEqual(c(True, True, True), 'budget')
        self.assertEqual(c(False, True, True), 'missing piece')
        self.assertEqual(c(False, False, True), 'missing piece and budget')
        self.assertEqual(c(False, False, False), 'not built from given pieces')
        self.assertEqual(c(False, False, False, ch=False), 'no children, not built at 60 s')

    def test_summary(self):
        base = {'set': 'H1', 'kind': 'outer', 'in_body': False, 'size': 4, 'depth': 2, 'in': 'list', 'out': 'list',
                'children_bare': 0, 'S10': {'found': False, 'kept': False, 'right': False, 'gate_rejected': False}}
        steps = [dict(base, id='a', step=1, is_root=False, children=1, children_kept=0, S60={'kept': False}, W10={'kept': True, 'right': True},
                      W60={'kept': True}),
                 dict(base, id='a', step=3, is_root=True, children=2, children_kept=2, S60={'kept': False}, W10={'kept': False},
                      W60={'kept': False, 'found': True, 'gate_rejected': True}),
                 dict(base, id='b', step=0, is_root=False, children=0, children_kept=0, S60={'kept': True, 'right': False},
                      W10={}, W60={})]
        rows = [{'id': 'a', 'skip_bare': 2, 'skip_bare_big_constant': 1, 'kept_outer': 1}, {'id': 'b', 'skip_bare': 0}]
        s = D.summarize(rows, steps, run1={'a': {'kept_outer': 1, 'skip_bare': 2}, 'b': {'skip_bare': 5}})
        self.assertEqual(s['inner']['class'], {'missing piece': 1, 'budget': 1})
        self.assertEqual(s['roots']['class'], {'not built from given pieces': 1})
        self.assertEqual(s['inner']['cells_wrong_kept']['S60'], 1)
        self.assertEqual(s['roots']['cells_gate_rejected']['W60'], 1)
        self.assertEqual(s['roots']['children_kept_all'], 1)
        self.assertEqual((s['skip_bare'], s['skip_bare_big_constant']), (2, 1))
        self.assertEqual(s['replay_matches_run1'], 1)          # a matches run 1, b does not


if __name__ == '__main__':
    unittest.main()
