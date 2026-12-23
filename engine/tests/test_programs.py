import unittest

from exnihilo import cosmos, programs, traces
from exnihilo.cosmos import execute
from exnihilo.genesis import Genesis, _ctx
from exnihilo.programs import quote

REV = ['reverse', ['input']]; SORT = ['sort', ['input']]


class ProgramsTest(unittest.TestCase):
    def ex(self, p, x):
        with _ctx(Genesis().state['substrate']), programs.installed(): return execute(p, x, {})

    def test_inspection_and_extraction(self):
        q = quote(['reverse', SORT])
        self.assertEqual(self.ex(['pg_size', ['input']], q), 3); self.assertEqual(self.ex(['pg_head', ['input']], q), 'reverse')
        self.assertEqual(self.ex(['pg_arg0', ['input']], q), quote(SORT)); self.assertEqual(self.ex(['pg_args', ['input']], q), [quote(SORT)])

    def test_compose_subst_and_eval_match_direct_execution(self):
        with _ctx(Genesis().state['substrate']), programs.installed():
            comp = programs.OPS['pg_compose'][2](quote(REV), quote(SORT)); self.assertEqual(comp, quote(['reverse', SORT]))
            self.assertEqual(programs.OPS['pg_eval'][2](comp, [3, 1, 2]), execute(['reverse', SORT], [3, 1, 2], {}))
            sub = programs.OPS['pg_subst'][2](quote(['reverse', REV]), quote(REV), quote(SORT)); self.assertEqual(sub, quote(['reverse', SORT]))
            self.assertTrue(programs.OPS['pg_agree'][2](quote(['reverse', REV]), quote(['input']), [[1, 2, 3], [4, 4], []]))
            self.assertFalse(programs.OPS['pg_agree'][2](quote(REV), quote(SORT), [[1, 2, 3]]))

    def test_tag_wrap_and_bounds(self):
        with _ctx(Genesis().state['substrate']), programs.installed():
            with self.assertRaises(ValueError): programs.OPS['pg_size'][2]({'x': 1})
            with self.assertRaises(ValueError): programs.OPS['pg_wrap'][2]('not_an_op', quote(REV))
            with self.assertRaises(ValueError): programs.OPS['pg_wrap'][2]('pg_eval', quote(REV))
            self.assertEqual(programs.OPS['pg_wrap'][2]('sort', quote(REV)), quote(['sort', REV]))

    def test_nested_evaluation_is_bounded_transitively(self):
        inner = quote(['pg_eval', ['input'], ['input']])                         # a program that evaluates a program
        with _ctx(Genesis().state['substrate']), programs.installed():
            with self.assertRaises(ValueError): programs._run(['pg_eval', ['input'], ['input']], inner)   # depth/kind refused
            programs.NESTED_BUDGET, old = 3, programs.NESTED_BUDGET
            try:
                with self.assertRaises(ValueError): programs.OPS['pg_eval'][2](quote(['reverse', ['sort', ['reverse', ['input']]]]), [3, 1, 2])
            finally: programs.NESTED_BUDGET = old

    def test_table_restored(self):
        with programs.installed(): self.assertIn('pg_eval', cosmos.OPS)
        self.assertNotIn('pg_eval', cosmos.OPS)

    def test_enumerator_composes_program_operators(self):
        tasks = [quote(['reverse', SORT]), quote(['sort', REV]), quote(['delta', REV]), quote(['unique', SORT])]
        task = {'cases': [{'input': q, 'output': programs.quote(q['__program__'][1])} for q in tasks]}
        with programs.installed(): p, e = traces.search(Genesis(), task, cands=3000)
        self.assertEqual(p, ['pg_arg0', ['input']])


if __name__ == '__main__':
    unittest.main()
