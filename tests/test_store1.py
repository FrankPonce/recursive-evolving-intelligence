"""STORE-1 (rei/translate.py, rei.context.STORE_TRANSLATE): exact translation of REI-best-only programs before storing."""
import contextlib
import pickle
import random
import unittest

X = ['input']
PROGRAMS = {
    'running max': ['e_scan0', ['d_max', X], X],
    'reversed running sum': ['reverse', ['e_scan0', ['sum', X], X]],
    'fold sum': ['d_single', ['e_fold0', ['sum', X], X]],
    'reduce max': ['d_single', ['e_reduce', ['d_max', X], X]],
    'zip add': ['e_mapn', ['add', ['d_head', X], ['d_last', X]], ['zip', X, ['reverse', X]]],
    'adjacent sum': ['e_mapn', ['sum', X], ['adjacent', X]],
    'zip filter': ['e_filter', ['d_gt', ['d_head', X], ['d_last', X]], ['zip', X, ['reverse', X]]],
    'nested': ['reverse', ['e_mapn', ['d_min', X], ['zip', ['e_scan0', ['sum', X], X], X]]],
}


def _union():
    from rei import engine  # noqa: F401
    from rei.solver import ab_ctx, language
    from exnihilo import cosmos, folds, numeric, typed
    st = contextlib.ExitStack(); st.enter_context(language()); st.enter_context(ab_ctx())
    if 'e_scan0' not in cosmos.HIGHER:
        st.enter_context(folds.installed())
    if 'd_div' not in cosmos.OPS:
        st.enter_context(numeric.installed())
    if 'e_map' not in cosmos.HIGHER:
        st.enter_context(typed.installed())
    return st


def _base():
    from rei import engine  # noqa: F401
    from rei.solver import ab_ctx, language
    st = contextlib.ExitStack(); st.enter_context(language()); st.enter_context(ab_ctx())
    return st


def _lang():
    from rei import engine  # noqa: F401
    from rei.solver import language
    return language()                                       # store enters the store stage (ab_ctx) itself, as in REI


def _outs(p, xs):
    from exnihilo.cosmos import dump, execute
    out = []
    for x in xs:
        try:
            out.append(dump(execute(p, x, {})))
        except Exception:  # noqa: BLE001
            out.append('error')
    return out


class TestTranslation(unittest.TestCase):
    def test_exact_including_exceptional_inputs(self):
        from rei import engine  # noqa: F401
        from rei.translate import STAGE_ONLY, translate
        rng = random.Random(5)
        xs = [[], [5], [0], [-3], [-3, 7], [7, -3, -3]] + [[rng.randint(-30, 50) for _ in range(rng.randint(0, 10))] for _ in range(150)]
        for name, p in PROGRAMS.items():
            t = translate(p)
            self.assertIsNotNone(t, name)
            from rei.solver import calls
            self.assertFalse(set(calls(t)) & set(STAGE_ONLY), name)
            with _union():
                orig = _outs(p, xs)
            with _base():
                new = _outs(t, xs)
            self.assertEqual(orig, new, name)               # equal outputs AND equal errors

    def test_untranslatable(self):
        from rei.translate import translate
        for p in (['e_map', ['reverse', X], ['zip', X, X]], ['e_mapn', ['sum', X], X], ['h_map', ['d_div', X, ['d_k2', X]], X]):
            self.assertIsNone(translate(p))


class TestStoreHook(unittest.TestCase):
    def _rei(self):
        from rei.solver import Rei
        from rei import context as CX
        rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act='act')
        CX.set_session(rei, 's1', 'A')
        return rei

    def _task(self, p):
        xs = [[3, 1, 4, 1, 5], [9, 2, 6], [5, 3, 5, 8], [2, 7, 1, 8, 2]]
        with _union():
            return {'cases': [{'input': x, 'output': __import__('exnihilo.cosmos', fromlist=['execute']).execute(p, x, {})} for x in xs]}

    def test_switch_off_rejects_as_before(self):
        from rei import solver  # noqa: F401  (import first: its import applies the defaults, which set STORE_TRANSLATE)
        from rei import context as CX
        saved = CX.STORE_TRANSLATE; CX.STORE_TRANSLATE = False      # the switch-off path (default on since 2026-12-20)
        self.addCleanup(setattr, CX, 'STORE_TRANSLATE', saved)
        rei = self._rei(); p = PROGRAMS['running max']; task = self._task(p)
        with _lang():
            self.assertIsNone(CX.store(rei, task, p, 'macfac-v1', 'unit'))
        self.assertEqual(rei.ctx['rejected'], {'not executable in REI context': 1})
        self.assertNotIn('translated', rei.ctx)

    def test_switch_on_stores_persists_and_runs(self):
        from rei import context as CX
        from rei.solver import calls
        from exnihilo.cosmos import dump
        rei = self._rei(); p = PROGRAMS['zip add']; task = self._task(p)
        saved = CX.STORE_TRANSLATE; CX.STORE_TRANSLATE = True
        try:
            with _lang():
                pid = CX.store(rei, task, p, 'macfac-v1', 'unit')
        finally:
            CX.STORE_TRANSLATE = saved
        self.assertIsNotNone(pid)
        self.assertEqual(rei.ctx['rejected'], {})
        self.assertEqual(rei.ctx['translated'], 1)
        e = next(e for e in rei.ctx['store'] if e['id'] == pid)
        self.assertIn('e_mapi', calls(e['program']))
        r2 = pickle.loads(pickle.dumps(rei))                 # checkpoint restore: persists and still executes
        e2 = next(e for e in r2.ctx['store'] if e['id'] == pid)
        with _base():
            self.assertTrue(all(dump(CX.run(r2, e2['program'], c['input'], e2['deps'])) == dump(c['output']) for c in task['cases']))
            with CX.activated(r2, [e2]) as names:            # later retrieval: activated and called from the base stage
                from exnihilo.cosmos import execute
                self.assertTrue(all(dump(execute([names[0], X], c['input'], {})) == dump(c['output']) for c in task['cases']))

    def test_translated_program_charged_at_expanded_cost(self):
        from rei import context as CX, work as W
        from rei.translate import translate
        p = PROGRAMS['running max']; t = translate(p)
        rei = self._rei(); x = [3, 1, 4, 1, 5]
        with _base():
            m = W.Meter()
            with W.work_mode(m):
                CX.run(rei, t, x, {})
            v_t = m.c['visits_logical']
        with _union():
            m2 = W.Meter()
            with W.work_mode(m2):
                from exnihilo.cosmos import execute
                execute(p, x, {})
            v_p = m2.c['visits_logical']
        self.assertGreater(v_t, v_p)                         # the expanded body costs more node visits, and is charged them


if __name__ == '__main__':
    unittest.main()
