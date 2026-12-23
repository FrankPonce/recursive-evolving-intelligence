import unittest

XS = [[3, 1, 2], [5, 4, 9, 1], [7, 7, 0], [2, 8, 6], [6, 0, 4, 4]]


def task(f):
    return {'cases': [{'input': x, 'output': f(x)} for x in XS], 'hidden': [{'input': [91, 2, 77], 'output': f([91, 2, 77])}]}


FS = [lambda x: sorted(x, reverse=True)[1:], lambda x: [v + 1 for v in sorted(x, reverse=True)[1:]],
      lambda x: sorted(x, reverse=True)[1:][::-1], lambda x: [v * 2 for v in sorted(x, reverse=True)[1:]]]


def learn_all(rei, fs=FS):
    from rei.solver import language
    with language():
        for f in fs:
            t = task(f); r = rei.solve(t, 5.0)
            if r['program'] is not None: rei.learn(t, r['program'], r['via'], 'unit')
        return rei.consolidate()


class AdmissionTest(unittest.TestCase):
    def test_episodic_and_procedural_keep_nothing_for_search(self):
        from rei.solver import Rei
        for ret in ('episodic', 'procedural'):
            rei = Rei(memory=False, components=('deduce', 'bidir'), retention=ret)
            learn_all(rei)
            self.assertTrue(rei.pool)
            self.assertEqual(rei.library, [])
            self.assertNotIn('91', str(rei.pool))                  # visible cases only, never hidden ones

    def test_lifecycle_probation_promotion_expiry(self):
        from rei.solver import Rei, language
        from rei import admission as A
        rei = Rei(memory=False, components=('deduce', 'bidir'), retention='admit')
        entered = learn_all(rei)
        self.assertTrue(entered)
        self.assertTrue(all(A.state(rei, n) == 'probation' for n in entered))
        t = task(FS[0])
        rei.learning = True
        self.assertTrue(set(entered[:A.PROB_OFFER]) & A.activation(rei, t))   # probationers offered while learning
        rei.learning = False
        self.assertFalse(set(entered) & A.activation(rei, t))                 # but never at evaluation
        rei.uses[entered[0]] = 1                                              # used after entry -> promoted
        with language():
            for _ in range(A.PROB_ROUNDS):
                rei.consolidate()
        self.assertEqual(A.state(rei, entered[0]), 'concept')
        expired = [n for n in entered[1:] if rei.uses.get(n, 0) == 0]
        self.assertTrue(expired and all(A.state(rei, n) == 'quarantine' for n in expired))
        rei.learning = True
        self.assertFalse(set(expired) & rei.closure(A.activation(rei, t)) - {entered[0]} - rei.closure({entered[0]}))
        self.assertTrue(set(expired) <= set(rei.names()))                    # quarantined, not deleted

    def test_random_activation_is_size_matched(self):
        from rei.solver import Rei
        from rei import admission as A
        rei = Rei(memory=False, components=('deduce', 'bidir'), activation='random', topk=2)
        learn_all(rei)
        rei.learning = False
        self.assertEqual(len(A.activation(rei, task(FS[1]))), min(2, len(rei.active())))


if __name__ == '__main__':
    unittest.main()
