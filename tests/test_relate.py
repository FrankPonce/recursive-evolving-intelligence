"""RELATE-1 (rei/relate.py): relations, signatures, sound admissibility, structural similarity; LIB-BOUND structural ranking."""
import unittest

XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6]]


class TestRelate(unittest.TestCase):
    def test_signatures(self):
        from rei import relate as R
        sig = R.signature(XS, [sorted(x) for x in XS])
        for r in ('permutation', 'output sorted', 'len=', 'membership'):
            self.assertIn(r, sig)
        self.assertIn('reverse of input', R.signature(XS, [x[::-1] for x in XS]))
        self.assertIn('len-1 (adjacency)', R.signature(XS, [[b - a for a, b in zip(x, x[1:])] for x in XS]))
        self.assertIn('prefix', R.signature(XS, [x[:2] for x in XS]))
        self.assertIn('positional / transition consistent', R.signature(XS, [[v + 1 for v in x] for x in XS]))
        self.assertIn('periodic', R.case_relations([1, 2], [1, 2, 1, 2, 1, 2]))

    def test_admissible_is_sound_for_whole_solutions(self):
        from rei import relate as R
        ys = [sorted(x) for x in XS]
        sig = R.signature(XS, ys)
        self.assertTrue(R.admissible(sig, XS, ys))                      # the targets themselves are always admissible
        self.assertFalse(R.admissible(sig, XS, [x[1:] for x in XS]))   # wrong length: cannot be the final answer
        self.assertFalse(R.admissible(sig, XS, [x[::-1] for x in XS]))  # not sorted

    def test_similarity(self):
        from rei import relate as R
        a = R.signature(XS, [sorted(x) for x in XS]); b = R.signature(XS, [sorted(x)[::-1] for x in XS])
        self.assertGreater(R.similarity(a, a), R.similarity(a, b))
        self.assertEqual(R.similarity(a, a), 1.0)


class TestStructuralRetrieval(unittest.TestCase):
    def test_structural_ranking_prefers_relationally_similar_memories(self):
        from tests.test_libbound import _rei, _store
        from rei import libbound as LB
        from rei.solver import language
        rei = _rei()
        progs = [['reverse', ['input']], ['d_tail', ['input']], ['d_nsort', ['input']]]
        _store(rei, progs)
        for e in rei.ctx['store']:                                     # all proven, so probation does not decide
            LB.state(rei)['items']['m:' + e['id']] = {'uses': 1, 'misses': 0, 'demoted': False}
        task = {'cases': [{'input': x, 'output': sorted(x)[::-1]} for x in [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [6, 0, 4, 4]]]}
        ranked = sorted(rei.ctx['store'], key=lambda e: e['program'] != ['d_tail', ['input']])   # recall puts d_tail first
        with language():
            plain = LB.select_procedures(rei, task, ranked, LB.Config(caps={'procedures': 1, 'abstractions': 4, 'schemas': 4}))
            struct = LB.select_procedures(rei, task, ranked, LB.Config(caps={'procedures': 1, 'abstractions': 4, 'schemas': 4}, structural=True))
        self.assertEqual(plain[0]['program'], ['d_tail', ['input']])
        self.assertNotEqual(struct[0]['program'], ['d_tail', ['input']])   # a length-preserving permutation ranks higher


if __name__ == '__main__':
    unittest.main()
