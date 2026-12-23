"""rei/seqtypes.py + rei/seqops.py (interface v0): kind tags, capabilities, inference, generalization, the boundary,
and the first deliverable: algorithms acquired on integer sequences run on char and token sequences unchanged."""
import contextlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from rei import engine  # noqa: E402,F401
from rei import seqtypes as T  # noqa: E402
from rei import seqops  # noqa: E402

X = ['input']
P = T.parse_type


@contextlib.contextmanager
def kernel(selectors=()):
    """REI's own language (A3, language v2, extras, h_map/h_filter) + typed row operators + the seqops primitives."""
    from rei.solver import language, ab_ctx
    from rei import lang_str
    from exnihilo import typed, cosmos
    with language(), ab_ctx(), typed.installed(), seqops.installed():
        added = []
        for n in selectors:
            cosmos.OPS[n] = lang_str.selector_spec(n); added.append(n)
        try:
            yield
        finally:
            for n in added: cosmos.OPS.pop(n, None)


def run(p, value, in_type, out_type, selectors=()):
    from exnihilo.cosmos import execute
    with kernel(selectors):
        return T.decode(execute(p, T.encode(value, in_type), {}), out_type)


# programs as REI would have acquired them on integer sequences
DEDUP = ['e_mapn', ['d_head', X], ['d_runs', X]]                       # consecutive dedup
REVERSE = ['reverse', X]
RUNS = ['d_runs', X]
EVERY2 = ['d_every2', X]
THIRD = ['d_nth', X, ['d_k2', X]]
HALF = ['d_fdiv', ['length', X], ['d_k2', X]]
REPEATED = ['equal', ['d_take', X, HALF], ['d_drop', X, HALF]]          # first half == second half
REMOVE = ['d_remove', ['d_a0l', X], ['d_a1n', X]]                       # drop every element equal to the argument
SHIFT = ['h_map', ['add', X, ['d_k3', X]], X]                           # arithmetic: Int only


class SeqTypesTest(unittest.TestCase):
    def test_syntax_roundtrip(self):
        for s in ('Int', 'Str', 'Seq[Str]', 'Pack[Str,Int]', 'Tup[Int,Bool]', 'Seq[Tok]', 'Seq[State]'):
            self.assertEqual(T.fmt_type(P(s)), s)

    def test_kind_tags_never_interchangeable(self):
        for a, b in (('Int', 'Char'), ('Char', 'Tok'), ('Tok', 'State'), ('Seq[Int]', 'Str')):
            with self.assertRaises(T.TypeErr):
                T.Subst().unify(P(a), P(b))
        s = T.Subst(); a = P('Seq[a]'); s.unify(a, T.Str); self.assertEqual(s.resolve(a), T.Str)

    def test_capabilities(self):
        self.assertEqual(T.infer(SHIFT, P('Seq[Int]')), P('Seq[Int]'))
        with self.assertRaises(T.TypeErr):
            T.infer(SHIFT, T.Str)                                          # Char has no ARITH
        self.assertEqual(T.infer(['d_nsort', X], T.Str), T.Str)            # Char is ordered (code point order)
        with self.assertRaises(T.TypeErr):
            T.infer(['d_nsort', X], P('Seq[Tok]'))                          # token ids are not ordered
        self.assertEqual(T.infer(['d_max', X], P('Seq[Int]')), T.Int)

    def test_generalize(self):
        self.assertEqual(str(T.generalize(REVERSE, P('Seq[Int]'))), 'Seq[a] -> Seq[a]')
        self.assertEqual(str(T.generalize(DEDUP, P('Seq[Int]'))), 'Seq[a:EQ+SCALAR] -> Seq[a:EQ+SCALAR]')
        self.assertEqual(str(T.generalize(REPEATED, P('Seq[Int]'))), 'Seq[a:EQ] -> Bool')
        self.assertEqual(str(T.generalize(SHIFT, P('Seq[Int]'))), 'Seq[Int] -> Seq[Int]')
        self.assertEqual(str(T.generalize(THIRD, P('Seq[Int]'))), 'Seq[a] -> a')
        self.assertEqual(str(T.generalize(REMOVE, P('Pack[Seq[Int],Int]'))), 'Pack[Seq[a:EQ],a:EQ] -> Seq[a:EQ]')

    def test_applies_across_kinds(self):
        for p, frm, to, out in ((REVERSE, 'Seq[Int]', 'Str', 'Str'), (DEDUP, 'Seq[Int]', 'Seq[Tok]', 'Seq[Tok]'),
                                (RUNS, 'Seq[Int]', 'Str', 'Seq[Str]'), (REMOVE, 'Pack[Seq[Int],Int]', 'Pack[Str,Char]', 'Str'),
                                (REPEATED, 'Seq[Int]', 'Seq[State]', 'Bool')):
            self.assertEqual(T.applies(p, P(frm), P(to)), P(out), (p, to))
        self.assertIsNone(T.applies(SHIFT, P('Seq[Int]'), T.Str))
        self.assertIsNone(T.applies(REMOVE, P('Pack[Seq[Int],Int]'), P('Pack[Str,Int]')))   # Char vs Int tag
        self.assertIsNone(T.applies(['d_nsort', X], P('Seq[Int]'), P('Seq[Tok]')))

    def test_boundary(self):
        for v, t in (('héllo', 'Str'), (['ab', ''], 'Seq[Str]'), (['a', 3], 'Pack[Char,Int]'), ([True], 'Seq[Bool]'),
                     (['up', 'down'], 'Seq[Tok]')):
            self.assertEqual(T.decode(T.encode(v, P(t)), P(t)), v)
        with self.assertRaises(ValueError):
            T.encode('ab', T.Char)
        task = T.declare([{'input': 'ab', 'output': 2}], T.Str, T.Int)
        self.assertEqual(task['cases'][0]['input'], [97, 98])
        self.assertEqual(T.task_types(task), (T.Str, T.Int))

    def test_first_deliverable_execution(self):
        """Programs acquired on integers execute on characters and tokens without rediscovery, decoding exactly."""
        S, ST, TK = T.Str, P('Seq[Str]'), P('Seq[Tok]')
        self.assertEqual(run(DEDUP, [1, 1, 2, 2, 2, 1], P('Seq[Int]'), P('Seq[Int]')), [1, 2, 1])
        self.assertEqual(run(DEDUP, 'aaabccdaa', S, S), 'abcda')
        self.assertEqual(run(DEDUP, ['go', 'go', 'stop', 'go'], TK, TK), ['go', 'stop', 'go'])
        self.assertEqual(run(REVERSE, 'stressed', S, S), 'desserts')
        self.assertEqual(run(RUNS, 'aabccc', S, ST), ['aa', 'b', 'ccc'])
        self.assertEqual(run(EVERY2, 'abcdefg', S, S), 'aceg')
        self.assertEqual(run(THIRD, 'xyzw', S, T.Char), 'z')
        self.assertEqual(run(REMOVE, ['banana', 'a'], P('Pack[Str,Char]'), S, ('d_a0l', 'd_a1n')), 'bnn')
        self.assertEqual(run(REPEATED, 'abcabc', S, T.Bool), True)
        self.assertEqual(run(REPEATED, 'abcabd', S, T.Bool), False)
        self.assertEqual(run(REPEATED, ['on', 'off', 'on', 'off'], P('Seq[State]'), T.Bool), True)

    def test_string_primitives(self):
        S = T.Str
        self.assertEqual(run(['h_map', ['d_cup', X], X], 'aBc1', S, S), 'ABC1')
        self.assertEqual(run(['h_filter', ['d_cdigit', X], X], 'a1b22', S, S), '122')
        self.assertEqual(run(['d_join', ['reverse', ['d_words', X]], ['d_ksp', X]], ' hi  big world', S, S), 'world big hi')
        self.assertEqual(run(['d_split', ['d_a0l', X], ['d_a1l', X]], ['a,b,,c', ','], P('Pack[Str,Str]'), P('Seq[Str]'),
                             ('d_a0l', 'd_a1l')), 'a,b,,c'.split(','))
        self.assertEqual(run(['d_parse', X], '-42', S, T.Int), -42)
        self.assertEqual(run(['d_fmt', X], 307, T.Int, S), '307')
        self.assertEqual(run(['h_map', ['d_cup', X], X], 'straße', S, S), 'STRAßE')


if __name__ == '__main__':
    unittest.main()
