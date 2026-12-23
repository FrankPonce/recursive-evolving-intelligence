import random
import unittest

from exnihilo import sigma2 as S, sigma2_synth as Y


def task(f, seed, n=8):
    rng = random.Random(seed); xs = [[rng.randint(-9, 9) for _ in range(rng.randint(0, 6))] for _ in range(n)]
    return [{'input': x, 'output': f(x)} for x in xs]


class StructuredSynthesisTest(unittest.TestCase):
    def ok(self, f, seconds=20):
        q, st = Y.synthesize(task(f, 5, 12), seconds=seconds)     # 12 examples: capability, not false-fit rate
        self.assertIsNotNone(q, st)
        self.assertTrue(all(S.run(q, c['input']) == c['output'] for c in task(f, 6)), q)
        return q, st

    def test_theta_interval_keeps_uncertainty(self):
        q, st = self.ok(lambda x: [v for v in x if v > 3])
        th = [t for t in st['theta'] if 'interval' in t]
        self.assertTrue(th)                                             # the threshold came from constraint solving
        self.assertEqual(th[0]['alternatives'] > 1, bool(th[0]['discriminating_inputs']))   # inputs listed iff θ is ambiguous
        self.assertEqual(Y._discriminating('gt', 2, 3), [3])           # Astra's correction: only x = 3 separates θ = 2 and 3

    def test_closure_over_outer_value(self):
        q, _ = self.ok(lambda x: [v + sum(x) for v in x])
        import json; self.assertIn('["var", 1]', json.dumps(q[1][2]))   # the lambda body reads the enclosing list

    def test_constant_by_parameter_not_enumeration(self):
        q, st = self.ok(lambda x: [v + 7 for v in x], seconds=10)
        self.assertLess(st['candidates'], 5000)

    def test_scan_and_aggregate_decompositions(self):
        self.ok(lambda x: [sum(x[:i + 1]) for i in range(len(x))])
        self.ok(lambda x: sum(1 for v in x if v < 0))


if __name__ == '__main__':
    unittest.main()


class AcquisitionTest(unittest.TestCase):
    def test_lifting_is_capture_safe(self):
        from exnihilo import sigma2_acquire as A
        body = ['prim', 'add', ['var', 0], ['prim', 'sum', ['var', 1]]]          # inside map's lambda: x + sum(outer)
        n, lifted, fv = A.lift(body)
        self.assertEqual((n, fv), (2, [0, 1]))
        prog = ['map', ['lam', 1, ['call', S.procedure(n, lifted, 'acquired', 'test'), ['var', 0], ['var', 1]]], ['var', 0]]
        self.assertEqual(S.run(prog, [1, 2, 3]), [7, 8, 9])                         # same behaviour as the original closure

    def test_shared_fragment_becomes_a_procedure(self):
        from exnihilo import sigma2_acquire as A
        sq = ['prim', 'mul', ['var', 0], ['var', 0]]
        lib = A.Library('compositional')
        lib.acquire('A', ['prim', 'sum', ['map', ['lam', 1, sq], ['var', 0]]])
        added = lib.acquire('B', ['prim', 'max', ['map', ['lam', 1, sq], ['var', 0]]])
        bodies = [S.definition(n)['body'] for n in added]
        self.assertIn(sq, bodies)                                                    # square, shared by two problems
        self.assertEqual(A.uses(['call', added[0], ['var', 0]], set(added)), 'recall')
        self.assertEqual(A.uses(['prim', 'len', ['call', added[0], ['var', 0]]], set(added)), 'composition')
