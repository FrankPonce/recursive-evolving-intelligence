import random
import unittest

from exnihilo import cosmos, strict, traces
from exnihilo.cosmos import dump, execute
from exnihilo.genesis import Genesis, _ctx


class StrictTest(unittest.TestCase):
    def setUp(self): self.g = Genesis(); self.sub = self.g.state['substrate']

    def run_prog(self, p, x, use_strict):
        with _ctx(self.sub):
            if not use_strict: return execute(p, x, {})
            with strict.installed('strict-v1'): return execute(p, x, {})

    def test_the_c242_program_is_refused_before_allocating(self):
        p = ['d_mul', ['d_product', ['input']], ['d_head', ['adjacent', ['input']]]]
        x = [9, 9, 9, 9, 9, 9, 9, 9, 9]
        with self.assertRaises(ValueError): self.run_prog(p, x, True)
        self.assertGreater(strict.COUNTS['type_rejected'], 0)

    def test_well_typed_programs_keep_their_outputs(self):
        progs = [['reverse', ['input']], ['sort', ['input']], ['d_head', ['input']], ['sum', ['input']], ['d_max', ['input']],
                 ['d_mul', ['d_head', ['input']], ['d_last', ['input']]], ['concat', ['input'], ['reverse', ['input']]],
                 ['d_product', ['d_take', ['input'], ['d_k3', ['input']]]], ['delta', ['input']], ['d_snoc', ['input'], ['length', ['input']]]]
        rng = random.Random(2)
        for _ in range(40):
            x = [rng.randint(0, 99) for _ in range(rng.randint(1, 9))]
            for p in progs:
                try: a = dump(self.run_prog(p, x, False))
                except ValueError: a = 'refused'
                try: b = dump(self.run_prog(p, x, True))
                except ValueError: b = 'refused'
                self.assertEqual(a, b, (p, x))

    def test_bounds_refuse_before_allocation(self):
        with self.assertRaises(strict.ResourceRejected): self.run_prog(['d_product', ['input']], [10 ** 6] * 5, True)
        with self.assertRaises(ValueError): self.run_prog(['d_product', ['input']], [10 ** 6] * 5, False)    # kernel refuses after computing

    def test_cancellation_and_shrinking_products_keep_their_values(self):
        for x in ([10 ** 7, 10 ** 7, 0], [0, 10 ** 9, 10 ** 9], [10 ** 7, 10 ** 7, 0.00001], [3, 4, 5]):
            try: a = dump(self.run_prog(['d_product', ['input']], x, False))
            except ValueError: a = 'refused'
            try: b = dump(self.run_prog(['d_product', ['input']], x, True))
            except ValueError: b = 'refused'
            self.assertEqual(a, b, x)

    def test_nested_use_does_not_wrap_twice(self):
        with _ctx(self.sub):
            with strict.installed():
                inner_fn = cosmos.OPS['d_head'][2]
                with strict.installed(): self.assertIs(cosmos.OPS['d_head'][2], inner_fn)
                self.assertIs(cosmos.OPS['d_head'][2], inner_fn)

    def test_library_programs_go_through_the_checked_operators(self):
        lib = {'p_bad': {'program': ['d_mul', ['d_product', ['input']], ['d_head', ['adjacent', ['input']]]], 'input_kind': 'list', 'output_kind': 'number'}}
        with _ctx(self.sub), strict.installed():
            with self.assertRaises(ValueError): execute(['p_bad', ['input']], [9, 9, 9, 9], lib)

    def test_operators_are_restored(self):
        before = {k: v[2] for k, v in cosmos.OPS.items()}
        with _ctx(self.sub):
            with strict.installed(): pass
        self.assertEqual(before, {k: v[2] for k, v in cosmos.OPS.items()})

    def test_search_runs_strict(self):
        rng = random.Random(1); task = {'cases': [{'input': x, 'output': sorted(x)} for x in ([rng.randint(0, 9) for _ in range(5)] for _ in range(6))]}
        p, e = traces.search(self.g, task, cands=2000, strict='strict-v1'); self.assertIsNotNone(p)


if __name__ == '__main__':
    unittest.main()
