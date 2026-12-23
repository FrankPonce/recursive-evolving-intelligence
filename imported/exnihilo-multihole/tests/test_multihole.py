"""Multi-parameter abstractions (H18-lite): arity-generic kernel, binary sleep, strict redundancy adversary."""
import unittest
from exnihilo.cosmos import (IDENT, new_state, initial_cases, step, execute, infer, compact, refs, redundant,
                             redundant_expanded, binary_templates, digest)

GAP = ['subtract', ['length', IDENT], ['length', ['hole1']]]


def lib_with(body, kinds, outk):
    return {'p_x': {'program': body, 'input_kind': kinds[0], 'input_kinds': list(kinds), 'output_kind': outk,
                    'dependencies': [], 'world': 'list', 'born': 0}}


class Kernel(unittest.TestCase):
    def test_binary_call_executes_types_and_expands(self):
        lib = lib_with(GAP, ('list', 'list'), 'number')
        call = ['p_x', IDENT, ['unique', IDENT]]
        self.assertEqual(infer(call, 'list', lib), 'number')
        self.assertEqual(execute(call, [1, 2, 2, 3, 3, 3], lib), 3)
        base = compact(call, lib)
        self.assertEqual(base, ['subtract', ['length', IDENT], ['length', ['unique', IDENT]]])
        self.assertEqual(execute(base, [1, 2, 2, 3, 3, 3], {}), 3)

    def test_arity_is_not_hard_coded(self):
        body = ['concat', ['concat', IDENT, ['hole1']], ['hole2']]
        lib = lib_with(body, ('list', 'list', 'list'), 'list')
        call = ['p_x', IDENT, ['reverse', IDENT], ['sort', IDENT]]
        self.assertEqual(execute(call, [3, 1, 2], lib), [3, 1, 2, 2, 1, 3, 1, 2, 3])
        self.assertEqual(execute(compact(call, lib), [3, 1, 2], {}), [3, 1, 2, 2, 1, 3, 1, 2, 3])

    def test_holes_outside_an_abstraction_are_rejected(self):
        with self.assertRaises(ValueError): infer(['length', ['hole1']], 'list', {})
        with self.assertRaises(ValueError): execute(['length', ['hole1']], [1, 2], {})
        self.assertEqual(infer(GAP, 'list', {}, 0, ('text',)), 'number')

    def test_templates_need_recurring_fillers(self):
        corpus = {1: ('list', ['subtract', ['length', IDENT], ['length', ['unique', IDENT]]]),
                  2: ('list', ['subtract', ['length', IDENT], ['length', ['adjacent', IDENT]]]),
                  3: ('list', ['sum', ['sort', IDENT]])}
        found = {str(c['T']) for c in binary_templates(corpus, {'list': 'list'})}
        self.assertIn(str(GAP), found)
        self.assertFalse(any('sum' in t for t in found), 'a pattern seen once is not a template')


class Adversary(unittest.TestCase):
    def test_strict_redundancy_sees_through_library_calls(self):
        lib = lib_with(['render', ['concat', IDENT, ['hole1']]], ('list', 'list'), 'text')
        hidden = ['render', ['p_x', IDENT, ['sort', IDENT]]]
        self.assertFalse(redundant(hidden), 'the raw check misses it (the gap)')
        self.assertTrue(redundant_expanded(hidden, lib))
        selfpair = lib_with(['pair', IDENT, ['hole1']], ('list', 'list'), 'list')
        self.assertTrue(redundant_expanded(['p_x', ['sort', IDENT], ['sort', IDENT]], selfpair))

    def test_strict_redundancy_legitimacy(self):
        # A legitimate use of a binary abstraction must pass the new adversary.
        lib = lib_with(GAP, ('list', 'list'), 'number')
        self.assertFalse(redundant_expanded(['p_x', IDENT, ['unique', IDENT]], lib))
        self.assertFalse(redundant_expanded(['length', IDENT], {}))


class Search(unittest.TestCase):
    def run_(self, seed=3, trials=500, **keys):
        s = new_state(seed, initial_cases()); s['mode'] = 'portfolio'; s.update(keys)
        for _ in range(trials): step(s, mode='portfolio')
        return s

    def test_default_invents_only_unary(self):
        s = self.run_(trials=300)
        self.assertFalse(any(v.get('input_kinds') for v in s['lib'].values()))

    def test_binary_sleep_is_consistent_and_deterministic(self):
        for sel in ('affordance', 'compression', 'random'):
            s = self.run_(max_holes=2, binary_select=sel, strict_redundant=True)
            bins = {k for k, v in s['lib'].items() if v.get('input_kinds')}
            self.assertTrue(bins, sel)
            for k in bins: self.assertEqual(len(s['lib'][k]['input_kinds']), 2)
            for t in s['trials']:
                if not t.get('ok') or not refs(t['program']) & bins or s['worlds'][t['world']]['depth']: continue
                xs = s['worlds'][t['world']]['train']
                try: base = compact(t['program'], s['lib']); [execute(base, xs[0], {})]
                except ValueError: continue  # expansion beyond MAX_NODES/MAX_DEPTH: what abstraction buys (also unary)
                self.assertEqual([execute(t['program'], x, s['lib']) for x in xs], [execute(base, x, {}) for x in xs])
            self.assertEqual(digest(s), digest(self.run_(max_holes=2, binary_select=sel, strict_redundant=True)))


if __name__ == '__main__':
    unittest.main()
