import random
import unittest
from exnihilo import situations as S
from exnihilo import cosmos
from exnihilo.cosmos import redundant, wrap, IDENT, dump, SELF_RELATE
from exnihilo.domains import installed


def row(n, words, tags):
    return {'n': n, 's': n, 'w': 0, 'e': 1, 'tags': tags, 'tok': words + ['t:' + t for t in tags]}


class Situations(unittest.TestCase):
    def test_loops_need_sense_and_act(self):
        self.assertEqual(list(S.loops_of({'health'}, ['openai', 'claude'])), [])
        self.assertEqual(list(S.loops_of({'health'}, ['opencv', 'twilio', 'openai'])), [('health', 'opencv', 'twilio')])

    def test_role_new_only_proposes_new_kinds_of_loops(self):
        rows = [row(1, ['patient'], ['opencv', 'twilio']), row(2, ['patient'], ['mediapipe', 'stripe']),
                row(3, ['patient'], ['opencv', 'stripe']), row(4, ['patient'], ['mediapipe', 'twilio'])] * 2
        h = S.Situations(rows, 100)
        for d, x, y in h.generate('role_new'):
            self.assertEqual(h.roles_dom[d][(S.ROLE_OF[x], S.ROLE_OF[y])], 0)


class SelfRelate(unittest.TestCase):
    def test_default_off_keeps_old_adversary(self):
        p = ['length', ['pair', ['input'], ['input']]]
        self.assertTrue(redundant(p))
        t = SELF_RELATE.set(True)
        try:
            self.assertFalse(redundant(p))                                   # a constant is not a fake distinction
            self.assertTrue(redundant(['pair', ['input'], ['input']]))       # still rejected outside length
        finally: SELF_RELATE.reset(t)

    def test_any_slot_move_can_relate_a_value_to_itself(self):
        ops = {'d_index_of': (('list', '*'), 'number', lambda x, v: x.index(v) if v in x else -1),
               'd_top': (('list',), 'number', lambda x: max(x) if x else 0)}
        target = dump(['d_index_of', ['input'], ['d_top', ['input']]])
        with installed(ops):
            def hits(relate):
                t = SELF_RELATE.set(relate); r = random.Random(0); n = 0
                try:
                    for _ in range(3000):
                        p = wrap(r, ['d_top', ['input']], 'list', {}, [IDENT])
                        n += dump(p) == target
                finally: SELF_RELATE.reset(t)
                return n
            self.assertEqual(hits(False), 0)
            self.assertGreater(hits(True), 0)


if __name__ == '__main__':
    unittest.main()
