import unittest

from exnihilo import construction as C, pulsar, schedule
from exnihilo.cosmos import dump
from exnihilo.genesis import Genesis, _ctx

X = ['input']
TASK = {'cases': [{'input': x, 'output': list(reversed([x, 3]))} for x in ([1, 2], [5], [4, 0, 7], [], [9, 9])]}


def run(cls, task, cands, **kw):
    g = Genesis()
    with _ctx(g.state['substrate']):
        xs = [c['input'] for c in task['cases']]; e = cls({'t': {'train': xs, 'probe': xs}})
        for k, v in kw.items(): setattr(e, k, v)
        e.run(0.0); e.arm(task); p = e.slice(cands=cands)
        return p, e.generated, dump({k: [dump(q) for q, _ in v] for k, v in e.levels['t'].items()})


class ConstructionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_sexpr_roundtrip_and_fill(self):
        p = ['reverse', ['pair', ['sort', X], ['d_k3', X]]]
        self.assertEqual(C.from_sexpr(C.to_sexpr(p)), p)
        body = C.from_sexpr('(reverse (pair input #0))'); self.assertEqual(C.holes(body), {0})
        self.assertEqual(C.fill(body, [['d_k3', X]]), ['reverse', ['pair', X, ['d_k3', X]]])

    def test_all_off_is_the_base_enumerator(self):
        a = run(schedule.ResumableEnumerator, TASK, 20000); b = run(C.FactorialEnumerator, TASK, 20000)
        self.assertEqual(a, b)

    def test_abstraction_shortens_the_search(self):
        ab = [{'arity': 1, 'body': C.from_sexpr('(reverse (pair input #0))')}]
        p0, g0, _ = run(C.FactorialEnumerator, TASK, 200000)
        p1, g1, _ = run(C.FactorialEnumerator, TASK, 200000, abstractions=ab)
        self.assertIsNotNone(p1); self.assertTrue(p0 is None or g1 < g0)


if __name__ == '__main__':
    unittest.main()


class CompleteEnumeratorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): pulsar.profile('accelerated')

    @classmethod
    def tearDownClass(cls): pulsar.profile('legacy')

    def test_last_argument_input_becomes_reachable(self):
        task = {'cases': [{'input': x, 'output': sorted(x) + x} for x in ([3, 1, 2], [5, 4], [9], [2, 2, 1])]}
        p0, g0, _ = run(C.FactorialEnumerator, task, 3000)
        p1, g1, _ = run(C.CompleteEnumerator, task, 3000)
        self.assertIsNone(p0); self.assertEqual(p1, ['concat', ['sort', X], X])
