"""MBX II Gate 2: numerics, RNG, observation types, features and the sparse encoder (docs/research/mbx-ii-*.md)."""
import os
import random
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei.mbx import features as F  # noqa: E402
from rei.mbx import sparse  # noqa: E402
from rei.mbx.baselines.base import CAND_DIMS, SHARED_DIMS  # noqa: E402
from rei.mbx.domains import integer_lists as D  # noqa: E402
from rei.mbx.fixedpoint import Q, q12, q12_float, rhaz  # noqa: E402
from rei.mbx.rng import SplitMix64  # noqa: E402
from rei.mbx.types import Candidate, LearnerTask, MemoryRecord, freeze  # noqa: E402


def T(pairs):
    return LearnerTask.from_task({'cases': [{'input': x, 'output': y} for x, y in pairs]})


class NumericsTest(unittest.TestCase):
    def test_rhaz_rounds_half_away_from_zero(self):
        for n, d, want in [(5, 2, 3), (-5, 2, -3), (3, 2, 2), (-3, 2, -2), (1, 3, 0), (2, 3, 1), (-1, 2, -1), (0, 7, 0),
                           (7, 7, 1), (-7, 7, -1)]:
            self.assertEqual(rhaz(n, d), want, (n, d))
        with self.assertRaises(ValueError):
            rhaz(1, 0)

    def test_q12_exact(self):
        self.assertEqual(q12(Fraction(1, 2)), 2048)
        self.assertEqual(q12(Fraction(1, 8192)), 1)          # 0.5 ulp rounds away from zero
        self.assertEqual(q12(Fraction(-1, 8192)), -1)
        self.assertEqual(q12_float(0.35), q12(Fraction(0.35)))
        with self.assertRaises(TypeError):
            q12(0.5)                                        # floats only through q12_float

    def test_splitmix64_reference_value_and_uniform(self):
        self.assertEqual(SplitMix64(0).next_u64(), 0xE220A8397B1DCDAF)
        r = SplitMix64(7)
        counts = [0] * 5
        for _ in range(20000):
            counts[r.uniform(5)] += 1
        self.assertTrue(all(3700 < c < 4300 for c in counts), counts)
        r = SplitMix64(9)
        hits = sum(r.bernoulli(1, 5) for _ in range(20000))
        self.assertTrue(3700 < hits < 4300, hits)


class ObservationTest(unittest.TestCase):
    def test_hidden_fields_cannot_reach_mbx(self):
        base = {'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3]}]}
        noisy = {'cases': [{'input': [3, 1, 2], 'output': [1, 2, 3], 'note': 'x'}], 'hidden': [{'input': [9], 'output': [9]}],
                 'id': 'F3-L2-07', 'family': 'F3', 'level': 2, 'reference': ['sort', ['input']]}
        a, b = LearnerTask.from_task(base), LearnerTask.from_task(noisy)
        self.assertEqual(a, b)
        self.assertEqual(a.digest(), b.digest())
        self.assertEqual(F.to_vector(F.task_block(a)), F.to_vector(F.task_block(b)))

    def test_values_are_frozen(self):
        t = T([([1, [2, 3]], [3])])
        self.assertEqual(t.cases[0][0], (1, (2, 3)))
        with self.assertRaises(Exception):
            t.cases[0][0][1].append(4)


class FeatureTest(unittest.TestCase):
    def v(self, t):
        return F.to_vector(F.task_block(t))

    def test_registry_is_complete_and_unique(self):
        self.assertEqual([s.idx for s in F.REGISTRY], list(range(256)))
        self.assertEqual(len({s.name for s in F.REGISTRY}), 256)
        for s in F.REGISTRY:
            if s.valid is not None:
                self.assertIn(s.valid, range(224, 256), s.name)

    def test_sort_task(self):
        v = self.v(T([([3, 1, 2], [1, 2, 3]), ([5, 4, 9], [4, 5, 9])]))
        name = {s.name: s.idx for s in F.REGISTRY}
        for f in ('in_kind_list', 'out_kind_list', 'len_eq', 'out_sorted', 'perm', 'multisubset', 'subset',
                  'len_rel_consistent', 'valid_224'):
            self.assertEqual(v[name[f]], Q, f)
        for f in ('len_lt', 'len_gt', 'new_elems', 'reverse'):
            self.assertEqual(v[name[f]], 0, f)

    def test_booleans_are_not_numbers(self):
        name = {s.name: s.idx for s in F.REGISTRY}
        vb = self.v(T([([1, 2], True), ([3], False)]))
        vn = self.v(T([([1, 2], 1), ([3], 0)]))
        self.assertEqual((vb[name['out_kind_bool']], vb[name['out_kind_number']]), (Q, 0))
        self.assertEqual((vn[name['out_kind_bool']], vn[name['out_kind_number']]), (0, Q))
        self.assertEqual(vb[name['valid_228']], 0)          # numeric-output relations undefined for booleans

    def test_empty_lists_and_partial_definitions(self):
        name = {s.name: s.idx for s in F.REGISTRY}
        v = self.v(T([([], []), ([2], [])]))
        self.assertEqual(v[name['any_empty_in']], Q)
        self.assertEqual(v[name['any_empty_out']], Q)
        self.assertEqual(v[name['valid_227']], 0)           # no list long enough for sortedness
        self.assertEqual(v[name['in_sorted']], 0)

    def test_degenerate_affine_is_undefined(self):
        name = {s.name: s.idx for s in F.REGISTRY}
        v = self.v(T([([2, 2], [5, 5]), ([2], [5])]))
        self.assertEqual((v[name['affine_all']], v[name['valid_230']]), (0, 0))
        v = self.v(T([([1, 2], [3, 5]), ([4], [9])]))       # y = 2x + 1
        self.assertEqual((v[name['affine_all']], v[name['valid_230']]), (Q, Q))

    def test_exact_similarity_matches_engine_within_one_q12_unit(self):
        from rei import engine  # noqa: F401
        from exnihilo import semantic_memory as SM
        rng = random.Random(3)
        for _ in range(400):
            a = [rng.randrange(5) for _ in range(rng.randrange(6))]
            b = [rng.randrange(5) for _ in range(rng.randrange(6))]
            if rng.random() < 0.2:
                b = rng.randrange(5)
            self.assertLessEqual(abs(q12(D.similarity_exact(freeze(a), freeze(b))) - q12_float(SM.similarity(a, b))), 1)

    def test_one_step_matches_solver(self):
        from rei.solver import Rei
        rng = random.Random(5)
        for _ in range(300):
            n = rng.randrange(1, 4)
            outs = [[rng.randrange(4) for _ in range(rng.randrange(5))] for _ in range(n)]
            ys = [sorted(o) if rng.random() < 0.3 else [rng.randrange(4) for _ in range(rng.randrange(5))] for o in outs]
            self.assertEqual(D.one_step([freeze(o) for o in outs], [freeze(y) for y in ys]),
                             Fraction(Rei.one_step(outs, ys)).limit_denominator(2), (outs, ys))

    def test_operator_categories_cover_installed_language(self):
        from rei import solver
        from exnihilo import cosmos
        with solver.language(), solver.ab_ctx():
            ops = set(cosmos.OPS) | set(cosmos.HIGHER)
        other = D.CATEGORY_NAMES.index('other')
        self.assertEqual(sorted(o for o in ops if D.category(o) == other), [])
        self.assertEqual(D.category('d_l0123abcd'), D.CATEGORY_NAMES.index('library_call'))
        self.assertEqual(D.category('d_m0123456789'), D.CATEGORY_NAMES.index('memory_call'))

    def test_expanded_size_inlines_dependencies(self):
        deps = {'d_l00000001': freeze(['reverse', ['sort', ['input']]])}
        p = freeze(['d_l00000001', ['d_tail', ['input']]])
        self.assertEqual(D.expanded_size(p, deps), 4)        # reverse(sort(d_tail(input)))
        self.assertIsNone(D.expanded_size(freeze(['d_l00000002', ['input']]), {'d_l00000002': freeze(['d_l00000002', ['input']])}))

    def test_relation_block_uses_given_outputs_only(self):
        t = T([([3, 1, 2], [1, 2, 3])])
        rec = MemoryRecord('m', 'd_m0000000001', freeze(['sort', ['input']]))
        c = Candidate(rec, (freeze([1, 2, 3]),), 1.0, 3, 6)
        v = F.to_vector(F.relation_block(t, c, ()))
        name = {s.name: s.idx for s in F.REGISTRY}
        self.assertEqual(v[name['exact_cases']], Q)
        self.assertEqual(v[name['ctx_similarity']], Q)
        self.assertEqual(v[name['one_step']], Q)
        self.assertEqual(v[name['exec_success']], Q)          # structurally constant on executable shortlists
        self.assertIn(name['exec_success'], F.STRUCTURALLY_DEGENERATE_ON_SHORTLIST)


class SparseTest(unittest.TestCase):
    P = sparse.Projection(seed=11)

    def test_projection_is_reproducible(self):
        q = sparse.Projection(seed=11)
        self.assertEqual((q.idx, q.sign, q.checksum), (self.P.idx, self.P.sign, self.P.checksum))
        self.assertNotEqual(sparse.Projection(seed=12).checksum, self.P.checksum)
        self.assertTrue(all(len(set(i)) == 12 for i in self.P.idx))

    def test_topk_ties_and_bounds(self):
        h = [5] * 10 + [0] * 5 + [-3] * 5
        K, _ = sparse.code(h, 4)
        self.assertEqual(K, (0, 1, 2, 3))
        self.assertEqual(sparse.code([0, -1, 0], 4)[0], ())
        rng = random.Random(1)
        h = [rng.randrange(-50, 50) for _ in range(4096)]
        K, _ = sparse.code(h, 128)
        self.assertLessEqual(len(K), 128)
        self.assertTrue(all(h[j] > 0 for j in K))
        Kt, _ = sparse.code(h, 128, 'threshold')
        self.assertLessEqual(len(Kt), 128)

    def test_shared_contributions_equal_full_drive(self):
        rng = random.Random(2)
        x = [rng.randrange(-Q, Q + 1) if rng.random() < 0.4 else 0 for _ in range(256)]
        full, _ = self.P.drive(x)
        base, _ = self.P.drive(x, SHARED_DIMS)
        part, _ = self.P.drive(x, CAND_DIMS, base=base)
        self.assertEqual(full, part)

    def test_codes_identical_across_processes(self):
        code = ("import sys; sys.path.insert(0, r'%s'); from rei.mbx import sparse;"
                "p = sparse.Projection(seed=11); x = [((i * 37) %% 9 - 4) * 512 for i in range(256)];"
                "print(p.checksum, sparse.code(p.drive(x)[0], 128)[0])" % ROOT)
        outs = set()
        for seed in ('0', '12345'):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.add(subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, env=env,
                                    check=True).stdout)
        self.assertEqual(len(outs), 1, outs)


if __name__ == '__main__':
    unittest.main()
