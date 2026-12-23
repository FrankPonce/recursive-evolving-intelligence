import unittest

from exnihilo import construction, elempool, numeric, pulsar, search
from exnihilo.cosmos import dump, execute
from exnihilo.genesis import Genesis, _ctx

X = ['input']; SUB = Genesis().state['substrate']


def beh(p, dom):
    out = []
    for v in dom:
        try: out.append(dump(execute(p, v, {})))
        except Exception: out.append('err')
    return out


class ElemPoolTest(unittest.TestCase):
    def setUp(self): pulsar.profile('accelerated')
    def tearDown(self): pulsar.profile('legacy')

    def test_pool_v2_keeps_square_negate_abs(self):
        dom = list(range(-20, 21))
        with _ctx(SUB), numeric.installed():
            v1 = [beh(q, dom) for q, _ in search.make_pools_count(1500)[('number', 'number')]]
            v2 = [beh(q, dom) for q, _ in elempool.make_pools_v2(1500)[('number', 'number')]]
            for t in (['d_mul', X, X], ['subtract', ['d_k0', X], X], ['abs', X]):
                self.assertNotIn(beh(t, dom), v1)                  # the defects the instrumentation found
                self.assertIn(beh(t, dom), v2)

    def test_installed_swaps_and_restores(self):
        make, cache = search.make_pools_count, search._POOLS
        with elempool.installed(): self.assertIsNot(search._POOLS, cache)
        self.assertIs(search.make_pools_count, make); self.assertIs(search._POOLS, cache)

    def test_sum_of_squares_reachable(self):
        task = {'cases': [{'input': x, 'output': sum(v * v for v in x)} for x in ([], [2, 3, 4], [-1, 5], [7], [0, -3, 2, 2])]}
        xs = [c['input'] for c in task['cases']]
        with _ctx(SUB), numeric.installed(), elempool.installed():
            e = construction.FactorialEnumerator({'t': {'train': xs, 'probe': xs}}, prune='semantic'); e.run(0.0); e.arm(task)
            p = e.slice(cands=50000)
        self.assertIsNotNone(p)


if __name__ == '__main__':
    unittest.main()
