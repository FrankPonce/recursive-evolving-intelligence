"""COVER: plain bodies are preferred; per-row covers + the decision tree find conditionals with two non-constant
branches; contradictory rows are a sound 'unsolvable'; the combined mode runs COND-1 first; installed() restores."""
import random
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _grammar(I):
    X = ['input']
    return I.Grammar(variables=[('x', X)], constants=list(range(0, 11)))


class TestCover(unittest.TestCase):
    def test_cover_conditional_and_plain(self):
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute
        rng = random.Random(1)
        xs = sorted({rng.randrange(0, 12) for _ in range(40)})
        with language(), ab_ctx():
            f = lambda v: 2 * v if v < 5 else v - 3
            body = V.synthesize([{'x': v} for v in xs], [f(v) for v in xs], _grammar(I), I.Budget(deadline=time.perf_counter() + 20))
            self.assertIsNotNone(body)
            self.assertEqual(body[0], 'd_ifn')
            self.assertTrue(all(execute(body, v, {}) == f(v) for v in range(0, 30)))       # generalizes beyond the rows
            plain = V.synthesize([{'x': v} for v in xs], [v + 3 for v in xs], _grammar(I), I.Budget(deadline=time.perf_counter() + 20))
            self.assertNotEqual(plain[0], 'd_ifn')                                          # no unnecessary branch

    def test_unsolvable_is_sound(self):
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V
        rows = [{'x': 1}, {'x': 1}, {'x': 2}]
        self.assertIsNone(V.synthesize(rows, [1, 2, 3], _grammar(I), I.Budget(deadline=time.perf_counter() + 1)))

    def test_declared_caps_gate_predicates(self):
        """Tokens are ints at run time but have EQ only: no thresholds or residues on them (lang-str's request)."""
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V, induce_cond as C
        rows = [{'x': v} for v in range(8)]
        g = _grammar(I)
        self.assertTrue(any(t[0] == 'd_gt' for _, _, t in V._preds(rows, g)))           # untyped ints: Int
        g.var_caps = {'x': {'EQ'}}                                                       # declared Tok
        ps = [t for _, _, t in V._preds(rows, g)]
        self.assertTrue(ps and all(t[0] == 'equal' and t[1] == ['input'] for t in ps))
        self.assertTrue(all(t[0] == 'equal' for _, t in C._guards(rows, g)))
        g.var_caps = {'x': set()}
        self.assertEqual(V._preds(rows, g), [])

    def test_single_shot_extras_conds_cv(self):
        """rei/defaults.py: CONDs sets COND-1's Occam selection inside the profile and restores it; CV installs the
        combined synthesizer; two synthesizer-slot extras are refused."""
        from types import SimpleNamespace
        from rei import engine  # noqa: F401
        from rei import defaults, induce as I, induce_cond as C, cover as V
        before, sel = I.synthesize, C.SELECT
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('CONDs',))):
            self.assertIs(I.synthesize, C.synthesize); self.assertEqual(C.SELECT, 'smallest')
        self.assertIs(I.synthesize, before); self.assertEqual(C.SELECT, sel)
        with defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('CV', 'MULTIHYP'))):
            self.assertIs(I.synthesize, V.combined)
        with self.assertRaises(ValueError):
            defaults.solve_ctx(SimpleNamespace(mode='single-shot', ss_extras=('CONDs', 'COVER')))

    def test_strict_acceptance(self):
        """COVER-3: a multi-predicate tree with a large literal is relearned or rejected; small-literal trees pass."""
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V
        from rei.solver import language, ab_ctx
        from exnihilo.cosmos import execute, dump
        xs = list(range(0, 100, 3))
        clamp = lambda v: 80 if v > 80 else (20 if v < 18 else v)          # needs literals 80 / 20 in a 2-predicate tree
        small = lambda v: 0 if v < 3 else (v - 3 if v < 7 else 9)           # 2 predicates, small literals, no residue
        with language(), ab_ctx():
            try:
                g = _grammar(I); g.constants = list(range(0, 11)) + [20, 80]       # data constants, as I1 supplies them
                V.STRICT = False
                loose = V.synthesize([{'x': v} for v in xs], [clamp(v) for v in xs], g, I.Budget(deadline=time.perf_counter() + 20))
                V.STRICT = True
                strict = V.synthesize([{'x': v} for v in xs], [clamp(v) for v in xs], g, I.Budget(deadline=time.perf_counter() + 20))
                ys = list(range(0, 20))
                ok = V.synthesize([{'x': v} for v in ys], [small(v) for v in ys], _grammar(I), I.Budget(deadline=time.perf_counter() + 20))
            finally:
                V.STRICT = False
        self.assertIsNotNone(loose)
        self.assertIn('d_ifn', dump(loose))
        lits = lambda t: [int(n[3:]) for n in __import__('re').findall(r'd_k[0-9]+', dump(t))]
        if strict is not None:                                               # relearned: small literals only
            self.assertTrue(dump(strict).count('d_ifn') < 2 or all(v <= 10 for v in lits(strict)))
        self.assertIsNotNone(ok)                                             # small-literal conditionals stay allowed

    def test_installed_modes_restore(self):
        from rei import engine  # noqa: F401
        from rei import induce as I, cover as V
        before = I.synthesize
        with V.installed('combined'):
            self.assertIs(I.synthesize, V.combined)
        with V.installed():
            self.assertIs(I.synthesize, V.synthesize)
        self.assertIs(I.synthesize, before)


if __name__ == '__main__':
    unittest.main()
