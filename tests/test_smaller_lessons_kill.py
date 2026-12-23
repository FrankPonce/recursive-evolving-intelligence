"""SMALLER-LESSONS kill test: the mechanical cut, element-input recording, step cases and the keep_step fix. No solving."""
import sys
import types
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1] / 'experiments' / 'SMALLER-LESSONS'
sys.path.insert(0, str(HERE))
import killtest as KT  # noqa: E402
import toys_kill  # noqa: E402

HIGHER = {'h_map', 'h_filter'}
RUN = {'h_map': lambda f, x: [f(e) for e in x], 'h_filter': lambda f, x: [e for e in x if f(e) is True]}
OPS = {'sum': sum, 'reverse': lambda x: x[::-1], 'delta': lambda x: [b - a for a, b in zip(x, x[1:])],
       'add': lambda a, b: a + b, 'length': len, 'd_every2': lambda x: x[::2], 'd_scan': toys_kill._scan,
       'unique': toys_kill._unique, 'd_mul': lambda a, b: a * b, 'd_mod': lambda a, b: a % b, 'equal': lambda a, b: a == b}


def ev(p, x):
    """A tiny evaluator for the toy witnesses (the runner uses cosmos.execute)."""
    if p[0] == 'input':
        return x
    if p[0] == 'lit':
        return p[1]
    if p[0] in RUN:
        return RUN[p[0]](lambda e: ev(p[1], e), *[ev(a, x) for a in p[2:]])
    return OPS[p[0]](*[ev(a, x) for a in p[1:]])


class Cut(unittest.TestCase):
    def test_outer_postorder(self):
        w = toys_kill.CONCEPTS[0]['witnesses'][0]
        st = KT.cut(w, HIGHER)
        self.assertEqual([s['path'] for s in st], [(1, 1), (1,), ()])
        self.assertTrue(all(s['kind'] == 'outer' for s in st))
        self.assertEqual([s['size'] for s in st], [2, 3, 4])

    def test_element_steps_and_constants(self):
        w = toys_kill.CONCEPTS[1]['witnesses'][0]
        st = KT.cut(w, HIGHER)
        kinds = [(s['path'], s['kind'], s['scope']) for s in st]
        # map body: d_mul (1,1,1), add (1,1); filter body: d_mod (2,1,1,1), equal (2,1,1); filter (2,); root ()
        self.assertEqual(kinds, [((1, 1), 'element', (1,)), ((1,), 'element', (1,)),
                                 ((2, 1, 1), 'element', (2, 1)), ((2, 1), 'element', (2, 1)),
                                 ((2,), 'outer', ()), ((), 'outer', ())])
        self.assertTrue(KT.is_const(['lit', 2]) and KT.is_const(['d_k3', ['input']]) and not KT.is_const(['input']))
        self.assertEqual(st[-1]['path'], ())

    def test_scope_inputs_records_body_values(self):
        w = toys_kill.CONCEPTS[1]['witnesses'][0]
        hr = RUN.__getitem__
        got = KT.scope_inputs(w, (2, 1), [[1, 2, 3, 2]], ev, hr, HIGHER)
        self.assertEqual(got, [1, 2, 3])                    # the filter body sees each element, repeats removed
        got = KT.scope_inputs(w, (1,), [[1, 2, 3, 4]], ev, hr, HIGHER)
        self.assertEqual(got, [2, 4])                       # the map body sees only what the filter kept

    def test_nested_body_scope(self):
        # map over the list of (filter even over [x, x+1, x+2]) sums: the inner filter body sees x, x+1, x+2
        w = ['h_map', ['sum', ['h_filter', ['equal', ['d_mod', ['input'], ['lit', 2]], ['lit', 0]], ['delta', ['input']]]], ['input']]
        st = KT.cut(w, HIGHER)
        inner = [s for s in st if s['path'] == (1, 1, 1)][0]
        self.assertEqual(inner['scope'], (1, 1, 1))
        self.assertEqual(KT.owner_scope(w, (1, 1), HIGHER), (1,))

    def test_step_cases_disjoint_and_correct(self):
        w = toys_kill.CONCEPTS[1]['witnesses'][0]
        st = KT.cut(w, HIGHER)[1]                           # the map body: x*x + x on even elements
        sets = [[[2, 4, 6, 8, 10, 12, 14, 16, 18]], [[2, 20, 22]], [[24]], [[26]]]
        vis, hid, g1, g2 = KT.step_cases(w, st, sets, ev, RUN.__getitem__, HIGHER, 'salt')
        self.assertEqual(len(vis), 8)
        self.assertTrue(all(c['output'] == c['input'] ** 2 + c['input'] for c in vis + hid + g1 + g2))
        keys = [c['input'] for c in vis + hid + g1 + g2]
        self.assertEqual(len(keys), len(set(keys)))         # no input in two sets (2 is not reused in hidden)

    def test_toy_witnesses_match_references(self):
        import random
        for c in toys_kill.CONCEPTS:
            for x, y in toys_kill.draw(c['id'], random.Random(1)):
                self.assertEqual(ev(c['witnesses'][0], x), y)


class Rules(unittest.TestCase):
    def test_bare(self):
        self.assertTrue(KT.is_bare(['reverse', ['input']]))
        self.assertTrue(KT.is_bare(['d_mod', ['input'], ['lit', 2]]))
        self.assertFalse(KT.is_bare(['delta', ['reverse', ['input']]]))

    def test_empty_list_repeats_only_in_gates(self):
        w = ['delta', ['reverse', ['input']]]
        st = {'path': (), 'scope': (), 'kind': 'outer', 'size': 3}
        vis, hid, g1, g2 = KT.step_cases(w, st, [[[], [1, 2]], [[], [3]], [[]], [[]]], ev, RUN.__getitem__, HIGHER, 's')
        self.assertEqual([c['input'] for c in vis], [[], [1, 2]])
        self.assertEqual([c['input'] for c in hid], [[3]])
        self.assertEqual([c['input'] for c in g1 + g2], [[], []])

    def test_stepping_stones_layout(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'concepts.json').write_text(json.dumps({'concepts': [{'id': 'K01', 'group': 'H1', 'types': ['Seq[Int]', 'Int']}]}))
            Path(d, 'witnesses.json').write_text(json.dumps({'witnesses': {'K01': ['sum', ['input']]}}))
            Path(d, 'concepts.py').write_text("def draw(i, rng): return [([1, 2], 3)]\n"
                                              "def draw_hidden(i, rng, n=32, exclude=()): return [([], 0, 'wide'), ([5], 5, 'as shown')]\n")
            concepts, mods = KT.load(d)
            self.assertEqual(concepts[0]['set'], 'H1')
            self.assertEqual(concepts[0]['witnesses'], [['sum', ['input']]])
            vis, hid, g1, g2 = KT.concept_cases(d, concepts[0])
            self.assertTrue(any(c['input'] == [] for c in g1) and any(c['input'] == [] for c in g2))


class Control(unittest.TestCase):
    def test_control_jobs_carry_no_pieces(self):
        rows = [{'id': 'a', 'witness': 1, 'direct_secs': 7.5}, {'id': 'b', 'witness': 1, 'error': 'X'}]
        jobs = KT.control_jobs('toys', rows, 5.0)
        self.assertEqual(jobs, [('toys', 'a', 0, 7.5, 5.0)])     # ids and a budget only; no row with an error

    def test_fresh_state_and_merge(self):
        self.assertEqual(KT.kept_state(types.SimpleNamespace(library=[], learned_procedures={})), (0, 0))
        self.assertEqual(KT.kept_state(types.SimpleNamespace(library=[['reverse', ['input']]], learned_procedures={'d_t1': {}})), (1, 1))
        rows = KT.merge_control([{'id': 'a', 'witness': 1}, {'id': 'b', 'witness': 1}],
                                [{'id': 'a', 'witness': 1, 'direct': True, 'control_pieces_at_start': 0},
                                 {'id': 'b', 'witness': 1, 'error': 'RuntimeError'}])
        self.assertTrue(rows[0]['direct'] and rows[0]['control_pieces_at_start'] == 0)
        self.assertEqual(rows[1]['error'], 'control:RuntimeError')

    def test_missing_control_is_a_fault(self):
        s = KT.summarize([{'id': 'a', 'set': 'H1', 'witness': 1, 'chain': True}])
        self.assertEqual(s['missing_direct'], 1)
        self.assertEqual(s['verdict'], 'INVALID')
        self.assertTrue(any('without direct' in r for r in KT.invalid_reasons(s)))


class KeepStep(unittest.TestCase):
    def test_raising_check_removes_procedure(self):
        from rei import taught
        rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
        real = taught.run
        taught.run = lambda *a, **k: (_ for _ in ()).throw(ValueError('boom'))
        try:
            label, name = KT.keep_step(rei, ['sum', ['input']], [{'input': [1, 2], 'output': 3}, {'input': [4], 'output': 4}])
        finally:
            taught.run = real
        self.assertTrue(label.startswith('not kept') and name is None)
        self.assertEqual(rei.learned_procedures, {})
        self.assertEqual(rei.procedures, {})

    def test_procedure_calling_a_library_piece_is_stored(self):
        # sls3: a list -> number step whose program calls a kept list -> list piece failed to store
        from rei import solver
        rei = types.SimpleNamespace(library=[['reverse', ['input']]], learned_procedures={}, procedures={})
        piece = solver.lib_name(['reverse', ['input']])
        prog = ['subtract', ['d_head', [piece, ['input']]], ['d_last', [piece, ['input']]]]
        label, name = KT.keep_step(rei, prog, [{'input': [1, 2, 3], 'output': 2}, {'input': [5, 9], 'output': 4}])
        self.assertEqual(label, 'procedure', label)
        self.assertIn(piece, ''.join(rei.learned_procedures[name]['helpers']))

    def test_list_to_list_goes_to_library(self):
        rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
        label, name = KT.keep_step(rei, ['reverse', ['input']], [{'input': [1, 2], 'output': [2, 1]}])
        self.assertEqual(label, 'library')
        self.assertEqual(rei.library, [['reverse', ['input']]])


class Rule(unittest.TestCase):
    def test_verdict(self):
        base = {'concepts': 20, 'errors': {}, 'kept_wrong_share': 0.0, 'missing_direct': 0}
        self.assertEqual(KT.verdict(dict(base, K=4)), 'STOP')
        self.assertEqual(KT.verdict(dict(base, K=5)), 'GO')
        self.assertEqual(KT.verdict(dict(base, K=9, concepts=14)), 'INVALID')
        self.assertEqual(KT.verdict(dict(base, K=9, kept_wrong_share=0.11)), 'INVALID')

    def test_summary_counts_K_per_concept(self):
        rows = [{'id': 'a', 'set': 'H1', 'witness': 1, 'chain': True, 'direct': False, 'uses_piece': True},  # noqa: E501
                {'id': 'b', 'set': 'H2', 'witness': 1, 'chain': True, 'direct': True, 'uses_piece': True},
                {'id': 'c', 'set': 'H2', 'witness': 1, 'chain': True, 'direct': False, 'uses_piece': True, 'taught_element': 2},
                {'id': 'd', 'set': 'H2', 'witness': 1, 'chain': True, 'direct': False, 'uses_piece': False}]
        s = KT.summarize(rows)
        # d completes without calling a piece: not in K, only in K_any_chain
        self.assertEqual((s['K'], s['K_H1'], s['K_H2'], s['K_outer_only'], s['K_any_chain']), (2, 1, 1, 1, 3))


if __name__ == '__main__':
    unittest.main()
