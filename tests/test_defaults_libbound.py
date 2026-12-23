"""LIB-BOUND in the lifelong default (rei/defaults.py LIFELONG_LIB_BOUND): on in lifelong, off in single shot and under the
legacy switch, the opt-outs (REI_LIB_BOUND=0, extra NO_LIB_BOUND, rei.lib_bound = False), the version switch, an explicit
rei.context.LIB_BOUND wins, and a lifelong CTX solve takes libbound's path."""
import os
import unittest


class _R:
    def __init__(self, mode, extras=(), lib_bound=None):
        self.mode, self.ss_extras, self.ctx = mode, extras, None
        if lib_bound is not None:
            self.lib_bound = lib_bound


def _inside(rei):
    from rei import context as CX, defaults
    with defaults.solve_ctx(rei) as mode:
        lb = CX.LIB_BOUND
    return mode, lb, CX.LIB_BOUND


class TestLifelongDefault(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.pop('REI_LIB_BOUND', None)

    def tearDown(self):
        os.environ.pop('REI_LIB_BOUND', None)
        if self.env is not None:
            os.environ['REI_LIB_BOUND'] = self.env

    def test_lifelong_includes_lib_bound(self):
        from rei import defaults
        mode, lb, after = _inside(_R('lifelong'))
        self.assertEqual(mode, 'lifelong')
        self.assertIsNotNone(lb)
        self.assertEqual(lb.version, defaults.LIFELONG_LIB_BOUND)
        self.assertIsNone(after)                                  # restored after the solve

    def test_shipped_version_is_confirmed_v1(self):
        from rei import defaults
        self.assertIn(defaults.LIFELONG_LIB_BOUND, (1, 2))

    def test_single_shot_does_not(self):
        from rei import context as CX, defaults
        with defaults.solve_ctx(_R('single-shot')):
            self.assertIsNone(CX.LIB_BOUND)

    def test_legacy_does_not(self):
        from rei import defaults
        old = defaults.LEGACY; defaults.LEGACY = True
        try:
            self.assertEqual(defaults.lib_bound_version(_R('lifelong')), 0)
            mode, lb, _ = _inside(_R('lifelong'))
            self.assertIsNone(lb)
        finally:
            defaults.LEGACY = old

    def test_opt_outs(self):
        from rei import defaults
        self.assertEqual(defaults.lib_bound_version(_R('lifelong', ('NO_LIB_BOUND',))), 0)
        self.assertEqual(defaults.lib_bound_version(_R('lifelong', lib_bound=False)), 0)
        os.environ['REI_LIB_BOUND'] = '0'
        self.assertEqual(defaults.lib_bound_version(_R('lifelong')), 0)
        self.assertIsNone(_inside(_R('lifelong'))[1])

    def test_version_switch(self):
        from rei import defaults
        os.environ['REI_LIB_BOUND'] = 'v2'
        self.assertEqual(_inside(_R('lifelong'))[1].version, 2)
        os.environ['REI_LIB_BOUND'] = 'v1'
        self.assertEqual(_inside(_R('lifelong'))[1].version, 1)
        del defaults

    def test_explicit_setting_wins(self):
        from rei import context as CX, libbound as LB
        cfg = LB.Config(reserve=0.25)
        CX.LIB_BOUND = cfg
        try:
            self.assertIs(_inside(_R('lifelong'))[1], cfg)
            self.assertIs(CX.LIB_BOUND, cfg)
        finally:
            CX.LIB_BOUND = None

    def test_no_lib_bound_is_a_valid_extra_in_single_shot(self):
        from rei import defaults
        with defaults.solve_ctx(_R('single-shot', ('NO_LIB_BOUND',))) as mode:
            self.assertEqual(mode, 'single-shot')

    def test_lifelong_ctx_solve_takes_libbound_path(self):
        from rei import context as CX, libbound as LB
        from rei.solver import Rei, language
        rei = CX.configure(Rei(memory=False, components=('deduce', 'bidir')), vocab='local', scope='all', act='act', r=16)
        CX.set_session(rei, 's1', 'A'); rei.mode = 'lifelong'
        seen = []
        real = LB.solve

        def spy(*a, **k):
            seen.append(CX.LIB_BOUND.version)
            return real(*a, **k)
        LB.solve = spy
        try:
            with language():
                rei.solve({'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}, {'input': [5, 4], 'output': [4, 5]}]}, 1.0)
        finally:
            LB.solve = real
        from rei import defaults
        self.assertEqual(seen, [defaults.LIFELONG_LIB_BOUND])


if __name__ == '__main__':
    unittest.main()
