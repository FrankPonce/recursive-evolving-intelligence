"""P4 TEACH (rei/teach.py, experiments/TEACH): families and the disjointness filter, distillation, the visible-case gate
and bounded activation. Synthetic material only; no evaluation data."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'experiments' / 'TEACH'))

import families as F  # noqa: E402
from rei import replay, teach  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

X = ['input']
REV = ['reverse', X]
TAIL_REV = ['d_tail', ['reverse', X]]
ROT = ['concat', ['d_tail', X], ['d_single', ['d_head', X]]]
ROT_LONG = ['reverse', ['reverse', ['concat', ['d_tail', X], ['d_single', ['d_head', X]]]]]


def cases(f, xs):
    return [{'input': x, 'output': f(x)} for x in xs]


XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0, 2, 8], [2, 8, 6, 6, 1, 3], [9, 2], [4, 0, 1, 1]]


class Families(unittest.TestCase):
    def test_deterministic_and_generated(self):
        a, b = F.generate(1, seed=3), F.generate(1, seed=3)
        self.assertEqual(json.dumps(a), json.dumps(b))
        self.assertGreater(len({t['family'] for t in a}), 40)
        for t in a:
            self.assertTrue(t['generated']); self.assertFalse(t['authored'])
            self.assertEqual((len(t['cases']), len(t['hidden'])), (8, 12))
            f = F.function_of(t)
            for c in t['cases'] + t['hidden']:
                self.assertEqual(f(list(c['input'])), c['output'])

    def test_exclusion_filter(self):
        ts = [t for t in F.generate(2, seed=0) if t['family'] in ('move_first_last', 'sort_desc')]
        dev = [cases(lambda x: x[1:] + x[:1], XS[:4])]               # an "evaluation task" equal to move_first_last
        keep, dropped = F.exclude_dev(ts, dev)
        self.assertTrue(dropped and all(t['family'] == 'move_first_last' for t in dropped))
        self.assertTrue(keep and all(t['family'] == 'sort_desc' for t in keep))


class Distill(unittest.TestCase):
    def test_store(self):
        items = [{'program': p, 'cases': cases(fn, XS), 'family': fam} for p, fn, fam in
                 ((ROT_LONG, lambda x: x[1:] + x[:1], 'a'), (ROT, lambda x: x[1:] + x[:1], 'a'),
                  (TAIL_REV, lambda x: x[::-1][1:], 'b'), (['d_snoc', X, ['c_66']], lambda x: x + [66], 'c'))]
        s = teach.distill(items, n_entries=8)
        progs = [dump(m['program']) for m in s['memories']]
        self.assertIn(dump(ROT), progs); self.assertNotIn(dump(ROT_LONG), progs)      # shortest per behavior
        self.assertTrue(any('d_k6' in p for p in progs))                              # CONST-1 literal expanded
        self.assertEqual(s['counts']['behaviors'], 3)
        self.assertTrue(all(e['name'].startswith('d_l') for e in s['entries']))
        self.assertEqual(s['provenance']['profile'], 'autonomous')


class Gate(unittest.TestCase):
    def setUp(self):
        self.st = replay._language(); self.st.__enter__()
        self.entries = [{'name': 'd_lrot', 'body': ROT, 'size': 6}, {'name': 'd_lrev', 'body': REV, 'size': 2},
                        {'name': 'd_ltr', 'body': TAIL_REV, 'size': 3}]

    def tearDown(self):
        self.st.__exit__(None, None, None)

    def test_gate(self):
        task = {'cases': cases(lambda x: x[1:] + x[:1], XS[:4])}
        self.assertEqual(teach.gate(task, self.entries)[0], 'd_lrot')                # exact: score 3
        task = {'cases': cases(lambda x: [v + 1 for v in x[::-1]], XS[:4])}          # reverse, then a map
        self.assertIn('d_lrev', teach.gate(task, self.entries))
        task = {'cases': cases(lambda x: [sum(x)], XS[:4])}
        self.assertEqual(teach.gate(task, self.entries), [])                         # nothing qualifies
        self.assertLessEqual(len(teach.gate({'cases': cases(lambda x: x[1:] + x[:1], XS[:4])}, self.entries * 3, cap=2)), 2)


class Activation(unittest.TestCase):
    def test_select_offers_own_plus_gated_only(self):
        from rei import solver
        store = {'schema': teach.STORE_SCHEMA, 'version': teach.VERSION, 'entries':
                 [{'name': solver.lib_name(ROT), 'body': ROT, 'size': 6}, {'name': solver.lib_name(REV), 'body': REV, 'size': 2}],
                 'memories': []}
        real = solver.Rei.solve
        rei = solver.Rei(memory=False)
        with teach.installed(store):
            self.assertIsNot(solver.Rei.solve, real)
            rei.library = [TAIL_REV, ROT, REV]; rei._teach_own = {solver.lib_name(TAIL_REV)}
            rei._teach_taught = {solver.lib_name(ROT), solver.lib_name(REV)}      # set by teach.activation in a solve
            rei._teach_gated, rei._teach_relevance = [solver.lib_name(REV)], False
            self.assertEqual(solver.Rei.select(rei, {'cases': []}), {solver.lib_name(TAIL_REV), solver.lib_name(REV)})
            rei._teach_gated = []
            self.assertEqual(solver.Rei.select(rei, {'cases': []}), {solver.lib_name(TAIL_REV)})
        self.assertIs(solver.Rei.solve, real)


if __name__ == '__main__':
    unittest.main()


class ShippedDefault(unittest.TestCase):
    """TEACH ships in both profiles' defaults (experiments/TEACH/RESULT.md); legacy and the opt-outs exclude it."""

    def test_store_is_versioned_and_checked(self):
        s = teach.default_store()
        self.assertEqual((s['schema'], s['version']), (teach.STORE_SCHEMA, teach.VERSION))
        self.assertEqual(s['provenance']['profile'], 'autonomous')
        self.assertEqual(len(s['entries']), 64)
        json.dumps(s)                                                 # plain JSON, portable

    def test_default_on_in_both_profiles_and_opt_outs(self):
        from rei import defaults, solver
        if defaults.LEGACY:
            self.skipTest('legacy switch set in this environment')
        for mode in ('single-shot', 'lifelong'):
            self.assertTrue(defaults.teach_enabled(solver.Rei(memory=False, mode=mode)), mode)
            self.assertFalse(defaults.teach_enabled(solver.Rei(memory=False, mode=mode, taught=False)), mode)
            self.assertFalse(defaults.teach_enabled(solver.Rei(memory=False, mode=mode, ss_extras=('NO_TEACH',))), mode)
        self.assertNotIn('NO_TEACH', defaults.profile_extras(('NO_TEACH',)))

    def test_default_solve_offers_taught_knowledge(self):
        from rei import solver
        rei = solver.Rei(memory=False, mode='lifelong', components=('deduce',))
        n0 = teach.STATS['solves']
        with solver.language():
            rei.solve({'cases': [{'input': [3, 1, 2], 'output': [3, 1, 2]}, {'input': [5, 4], 'output': [5, 4]}]}, 0.2)
        self.assertEqual(teach.STATS['solves'], n0 + 1)
        self.assertGreaterEqual(len(rei.library), 64)                 # taught entries joined the library (inert unless gated)
        off = solver.Rei(memory=False, mode='lifelong', components=('deduce',), taught=False)
        with solver.language():
            off.solve({'cases': [{'input': [3, 1, 2], 'output': [3, 1, 2]}, {'input': [5, 4], 'output': [5, 4]}]}, 0.2)
        self.assertEqual(teach.STATS['solves'], n0 + 1)
        self.assertEqual(off.library, [])

    def test_legacy_and_env_exclude(self):
        import os
        import subprocess
        code = ("import sys; sys.path.insert(0, '.'); from rei import defaults, solver; "
                "print(defaults.teach_enabled(solver.Rei(memory=False, mode='lifelong')))")
        for env in ({'REI_LEGACY_DEFAULTS': '1'}, {'REI_TEACH': '0'}):
            out = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True,
                                 env={**os.environ, **env}, timeout=300)
            self.assertEqual(out.stdout.strip().splitlines()[-1], 'False', (env, out.stderr[-500:]))
