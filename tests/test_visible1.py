"""VISIBLE-1: the switch in rei/taught.py (off = today's behaviour, only the offered names, restored after an exception)
and the check's rule. No solving."""
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'experiments' / 'SMALLER-LESSONS'))
from rei import engine  # noqa: E402,F401
from rei import taught  # noqa: E402
from exnihilo import cosmos  # noqa: E402
import vis1 as V  # noqa: E402


def _rei_with_two():
    rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
    names = []
    for prog in (['sum', ['input']], ['length', ['input']]):
        names.append(taught.store(rei, {'program': prog, 'helpers': {}, 'kind': 'number',
                                        'types': {'scheme': 'v1', 'in': 'Seq[Int]', 'out': 'Int'}}))
    return rei, names


class Switch(unittest.TestCase):
    def tearDown(self):
        for n in list(cosmos.OPS):
            if n.startswith('d_t'):
                cosmos.OPS.pop(n, None)
        taught.HIDDEN[0] = False

    def _install(self, rei):
        added = taught.install(rei)
        for n in added:
            cosmos.OPS.pop(n, None)
        return set(added)

    def test_off_is_todays_behaviour(self):
        rei, names = _rei_with_two()
        self.assertEqual(taught.VISIBLE[0], frozenset())
        taught.HIDDEN[0] = True
        self.assertEqual(self._install(rei), set())                 # hidden: nothing, as before
        taught.HIDDEN[0] = False
        self.assertEqual(self._install(rei), set(names))            # not hidden: everything, as before

    def test_only_offered_names(self):
        rei, names = _rei_with_two()
        taught.HIDDEN[0] = True
        with taught.visible({names[0]}):
            self.assertEqual(self._install(rei), {names[0]})
        self.assertEqual(taught.VISIBLE[0], frozenset())
        self.assertEqual(self._install(rei), set())

    def test_restored_after_exception(self):
        rei, names = _rei_with_two()
        with self.assertRaises(ValueError):
            with taught.visible(set(names)):
                raise ValueError('boom')
        self.assertEqual(taught.VISIBLE[0], frozenset())

    def test_not_hidden_ignores_the_set(self):
        rei, names = _rei_with_two()
        with taught.visible({names[0]}):                             # without HIDDEN the whole store is installed, as before
            self.assertEqual(self._install(rei), set(names))


class Rule(unittest.TestCase):
    def s(self, inner_right, roots_right, kept_wrong=0, **k):
        cell = lambda r, w=0: {'found': r, 'kept': r + w, 'right': r, 'gate_rejected': 0, 'calls_offered': r, 'kept_wrong': w}  # noqa: E731
        base = {'errors': {}, 'visible_not_restored': 0, 'hidden_mismatch': 0,
                'inner': {'n': 47, 'V60': cell(inner_right, kept_wrong)}, 'roots': {'n': 12, 'V60': cell(roots_right)}}
        base.update(k); return base

    def test_rule(self):
        self.assertTrue(V.verdict(self.s(24, 5)).startswith('JUSTIFIED'))
        self.assertEqual(V.verdict(self.s(23, 12)), 'NOT JUSTIFIED')
        self.assertEqual(V.verdict(self.s(47, 4)), 'NOT JUSTIFIED')
        self.assertEqual(V.verdict(self.s(24, 5, kept_wrong=4)), 'NOT JUSTIFIED')      # 4 wrong of 33 kept > 10 %
        self.assertEqual(V.verdict(self.s(30, 6, hidden_mismatch=1)), 'INVALID')
        self.assertEqual(V.verdict(self.s(30, 6, visible_not_restored=1)), 'INVALID')

    def test_select_matches_diag1_class(self):
        rows = [{'id': 'a', 'step': 1, 'children': 1, 'children_bare': 0, 'S60': {}, 'W10': {}, 'W60': {}},
                {'id': 'a', 'step': 2, 'children': 1, 'children_bare': 0, 'S60': {}, 'W10': {'kept': True}, 'W60': {}},
                {'id': 'b', 'step': 0, 'children': 1, 'children_bare': 1, 'S60': {}, 'W10': {}, 'W60': {}}]
        self.assertEqual(V.select(rows), {('a', 1)})

    def test_select_on_committed_diag1(self):
        import json
        p = ROOT / 'experiments' / 'SMALLER-LESSONS' / 'results' / 'diag1' / 'steps.jsonl'
        rows = [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
        sel = V.select(rows)
        roots = {(r['id'], r['step']) for r in rows if r['is_root']}
        self.assertEqual((len(sel - roots), len(sel & roots)), (47, 12))


if __name__ == '__main__':
    unittest.main()
