"""PULSAR on OB1 (examples/pulsar_ob1.py): compiled mechanisms and the M1 guided engine make the reference decisions;
the content-addressed cache refuses evaluation-like computations and round-trips exactly."""
import json
import random
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'examples')); sys.path.insert(0, str(ROOT / 'tests'))
from exnihilo import pulsar  # noqa: E402
from exnihilo.cosmos import dump, outputs, infer, size, IDENT  # noqa: E402
from exnihilo.domains import installed  # noqa: E402
from exnihilo.substrates import A3, HIGHER_OPS, higher_installed  # noqa: E402
import ca2_diag  # noqa: E402
import ob1_diag as O  # noqa: E402
import ob1_run as R  # noqa: E402
import pulsar_ob1 as P  # noqa: E402
from test_pulsar import random_program, element_pool  # noqa: E402

E_RULES = [[['level', '>=', 3], ['len_ratio', '<=', 1.0]], [['level', '>=', 2], ['len_ratio', '>=', 1.6857142857142857]],
           [['kind', '==', 'list'], ['const', '>=', 1.0]], [['op', '==', 'render']], [['level', '>=', 3], ['op', '==', 'adjacent']],
           [['level', '>=', 3], ['op', '==', 'd_init']], [['op', '==', 'zip']], [['op', '==', 'd_nth']],
           [['elems_in_target', '>=', 0.5], ['is_input', '<=', 0.0]], [['same_kind', '==', 0.0], ['target_covered', '<=', 0.25]]]


class CompiledFeatures(unittest.TestCase):
    def test_lazy_features_and_rules_match_reference(self):
        task = ca2_diag.generate(5, 8, 12)[2][0]  # generate installs the substrate itself
        with installed(A3), higher_installed(HIGHER_OPS):
            xs, ys = O._xy(task); c = P.TaskConst(xs, ys)
            rng = random.Random(3); pool = element_pool(); pred = P.compile_rules(E_RULES); n = 0
            for _ in range(500):
                q = random_program(rng, 'list', rng.randint(1, 6), pool)
                if q == IDENT: continue
                out = outputs(q, xs); lvl = rng.randint(0, 5); ref = O.feats(q, out, xs, ys, lvl)
                for od in (None, [dump(o) for o in out]):
                    v = P.Feats(q, out, od, lvl, c)
                    self.assertEqual(v['len_ratio'], ref['len_ratio'])  # alone, before the set features
                    self.assertEqual(v.full(), ref)
                    v2 = P.Feats(q, out, od, lvl, c)
                    self.assertEqual(pred(v2), any(all(O.holds(tuple(a), ref) for a in r) for r in E_RULES)); n += 1
            self.assertGreater(n, 600)


class GuidedEquivalence(unittest.TestCase):
    def run_arm(self, engine, arm, task, cands):
        M = {'E': {'rules': E_RULES[:8]}, 'D+': {'rules': E_RULES[:8]}, 'lmax': 4}
        r = P.job((arm, engine, task, ('cands', cands), M, engine == 'fast'))  # fast arm also checks every decision
        return r['fingerprint'], r['executed'], r['pre_deferred'], r['post_deferred'], r['released_at']

    def test_fast_engine_and_compiled_hooks_make_reference_decisions(self):
        task = dict(ca2_diag.generate(14, 8, 12)[2][1], family=14)
        for arm in ('plain', 'E', 'E:hard', 'B2'):
            ref = self.run_arm('ref', arm, task, 2500)
            self.assertEqual(self.run_arm('fast', arm, task, 2500), ref, arm)
            if arm == 'E': self.assertGreater(ref[3], 0); self.assertIsNotNone(ref[4])  # deferrals and a release happened


class ContentCache(unittest.TestCase):
    def test_allow_list_isolation_and_keys(self):
        with tempfile.TemporaryDirectory() as d:
            old = pulsar.CACHE_DIR; pulsar.CACHE_DIR = d
            try:
                for bad in ('hidden_cases', 'eval_scores', 'fits_check', 'confirmatory_panel', 'heldout', 'anything_else'):
                    with self.assertRaises(ValueError): pulsar.cached(bad, [], lambda: 1)
                calls = []; val = {'a': [1, 2.5, True, None, 'x'], 'b': [[1, [2]]]}
                f = lambda: (calls.append(1), val)[1]
                self.assertEqual(pulsar.cached('ca2_generate', [1], f), val)
                self.assertEqual(pulsar.cached('ca2_generate', [1], f), val); self.assertEqual(len(calls), 1)
                pulsar.cached('ca2_generate', [2], f); self.assertEqual(len(calls), 2)  # parameters are in the key
                k0 = pulsar.content_key('ca2_generate', [1])
                with installed(A3): k1 = pulsar.content_key('ca2_generate', [1])  # configuration (operators) too
                pulsar.profile('accelerated'); k2 = pulsar.content_key('ca2_generate', [1]); pulsar.profile('legacy')
                self.assertEqual(len({k0, k1, k2}), 3)
                closure = [Path(x).name for x in pulsar.source_closure(pulsar.CACHEABLE['ca2_generate'])]
                for dep in ('ca2_diag.py', 'cosmos.py', 'memory.py', 'substrates.py', 'domains.py'): self.assertIn(dep, closure)
                self.assertGreater(pulsar.CACHE_STATS['cold_seconds'], 0); self.assertGreaterEqual(pulsar.CACHE_STATS['warm_seconds'], 0)
            finally:
                pulsar.CACHE_DIR = old


if __name__ == '__main__':
    unittest.main()
