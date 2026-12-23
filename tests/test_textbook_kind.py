"""The textbook picker's kind filter (cut a) and the second-piece search: static filter by argument and result kinds; identical to the
measured picker on integer-list tasks with volume 1; the second search off unless asked for and bounded by its own share."""
import os
import random
import unittest
from unittest import mock

from rei import engine  # noqa: F401
from rei import textbook as T


INTS = T.integer_form(enumerate(T.book()))


def task(f, seed=0, n=8):
    rng = random.Random(seed)
    xs = [[rng.randint(-9, 20) for _ in range(rng.randint(3, 8))] for _ in range(n)]
    return {'cases': [{'input': x, 'output': f(x)} for x in xs]}


class KindFilter(unittest.TestCase):
    def test_volume1_passes_on_integer_lists(self):
        b = INTS
        for f in (sorted, sum, lambda x: [v * 2 for v in x], len):
            self.assertEqual(T.kind_filter(task(f)['cases'], b), b)

    def test_other_kinds_drop_out(self):
        b = INTS
        self.assertEqual(T.kind_filter([{'input': 'ab', 'output': 'b'}], b), [])
        self.assertEqual(T.kind_filter([{'input': [1, 2], 'output': True}], b), [])
        fake = [(0, {'args': ['str'], 'returns': 'str'}), (1, {'args': ['list[int]'], 'returns': 'bool'}),
                (2, {'args': ['list[int]', 'int'], 'returns': 'list[int]'}), (3, {'args': ['str', 'str'], 'returns': 'str'}),
                (4, {'args': ['list[tuple[str,int]]'], 'returns': 'list[tuple[str,int]]'}), (5, {'args': ['int'], 'returns': 'int'})]
        self.assertEqual([i for i, _ in T.kind_filter([{'input': 'ab', 'output': 'b'}], fake)], [0])   # a str k is not chosen
        self.assertEqual([i for i, _ in T.kind_filter(task(sorted)['cases'], fake)], [2])
        self.assertEqual([i for i, _ in T.kind_filter([{'input': [1], 'output': True}, {'input': [], 'output': False}], fake)], [1])
        self.assertEqual([i for i, _ in T.kind_filter([{'input': [('a', 1)], 'output': []}], fake)], [4])
        self.assertEqual([i for i, _ in T.kind_filter([{'input': 3, 'output': 4}], fake)], [5])

    def test_every_matching_function_can_reach_the_offer(self):
        """a function placed last, after every volume, is offered on a made-up task that needs it (no cap by position)"""
        last = {'name': 'times7plus3', 'fn': lambda xs: [v * 7 + 3 for v in xs], 'param': False, 'returns': 'list', 'count': lambda n, xs, k: n + 1}
        b = INTS + [(len(T.book()), last)]
        c = task(lambda x: [v * 7 + 3 for v in x])['cases']
        short, pre = T.shortlist(c, T.kind_filter(c, b))
        self.assertIn(len(T.book()), [i for i, _ in short]); self.assertGreater(pre, 0)
        offer = T.pick(c, short, 6)[0]
        self.assertIn(len(T.book()), [i for i, _ in offer])

    def test_shortlist_compares_all_and_keeps_n(self):
        b = INTS; c = task(sorted)['cases']
        short, _ = T.shortlist(c, T.kind_filter(c, b))
        self.assertEqual(len(short), T.SHORTLIST)
        self.assertEqual(T.shortlist(c, T.kind_filter(c, b)), T.shortlist(c, T.kind_filter(c, b)))


class Added(unittest.TestCase):
    """the probe adds functions; it does not push out the usual ones"""
    def setUp(self): p = mock.patch.object(T, 'SECOND', [0]); p.start(); self.addCleanup(p.stop)

    def offer(self, f, seed=0, **e):
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1-4', **e}): return T.picked(task(f, seed), 60.0)

    def test_the_usual_offer_stays_first(self):
        for f in (sorted, lambda x: sum(sorted(x)[:3]), lambda x: [v * 7 + 3 for v in x], lambda x: x[::-1][1:]):
            plain = self.offer(f, REI_TEXTBOOK_VOLUMES='1', REI_TEXTBOOK_PROBE='0')[0]; got = self.offer(f, REI_TEXTBOOK_PROBE='1')[0]
            usual = {i for i, _ in T.usual(INTS)}
            self.assertEqual(got[:len(plain)], plain); self.assertLessEqual(len(got), len(plain) + T.ADDED[0])
            self.assertFalse({i for i, _ in got[len(plain):]} & usual); self.assertEqual(len({i for i, _ in got}), len(got))

    def test_second_pieces_take_only_the_added_places(self):
        f = lambda x: sum(sorted(x)[:3])  # noqa: E731
        plain = self.offer(f, REI_TEXTBOOK_VOLUMES='1', REI_TEXTBOOK_PROBE='0')[0]
        with mock.patch.object(T, 'SECOND', [2]): got = self.offer(f, REI_TEXTBOOK_PROBE='1')[0]
        self.assertEqual(got[:len(plain)], plain); self.assertLessEqual(len(got), len(plain) + 2)

    def test_the_limit_holds(self):
        with mock.patch.dict(os.environ, {'REI_TEXTBOOK_VOLUMES': '1-4', 'REI_TEXTBOOK_PROBE': '1'}):
            for secs in (0.0, 0.001, 0.05, 0.3):
                self.assertLessEqual(T.picked(task(sorted), secs)[1], T.visits_in(secs))


class Index(unittest.TestCase):
    def test_built_once_and_cost_per_task_is_a_lookup(self):
        b = INTS
        T._INDEX.clear(); T.kind_filter(task(sorted)['cases'], b); n = len(T._INDEX)
        T.kind_filter(task(sum)['cases'], b); T.kind_filter([{'input': 'ab', 'output': 'b'}], b)
        self.assertEqual(len(T._INDEX), n)                                 # no rebuild for later tasks
        ix = T.kind_index(b)
        self.assertEqual(ix[('list[int]', 'number')], b); self.assertEqual(ix[('list[int]', None)], b)


class Second(unittest.TestCase):
    def test_pick_itself_has_it_off(self):
        b = INTS[:50]; c = task(lambda x: sorted(x)[::-1])['cases']
        self.assertEqual(T.pick(c, b, 6), T.pick(c, b, 6, second=0))

    def test_no_room_means_the_first_choice(self):
        b = INTS[:50]; c = task(lambda x: sum(sorted(x)[1:]))['cases']
        old = T.SECOND_ROOM
        try:
            T.SECOND_ROOM = 0.0
            self.assertEqual(T.pick(c, b, 6, second=2)[0], T.pick(c, b, 6)[0])
        finally:
            T.SECOND_ROOM = old

    def test_second_search_bounded_and_deterministic(self):
        b = INTS[:50]
        for seed in range(3):
            c = task(lambda x: sum(sorted(x)[:3]), seed)['cases']
            o1, v1, _ = T.pick(c, b, 6); o2, v2, stopped = T.pick(c, b, 6, second=2)
            self.assertEqual((o2, v2, stopped), T.pick(c, b, 6, second=2))
            self.assertLessEqual(len(o2), 6); self.assertEqual(o2[:4], o1[:4])
            self.assertLessEqual(v2, v1 * (1 + T.SECOND_ROOM) + 64)      # one charge may cross the share before it stops
            self.assertEqual(len({i for i, _ in o2}), len(o2))

    def test_room_never_raises_from_the_second_search(self):
        b = INTS[:50]; c = task(lambda x: sorted(x)[::-1])['cases']
        o, v, _ = T.pick(c, b, 6)
        got = T.pick(c, b, 6, v, second=2); self.assertEqual(got[0][:4], o[:4]); self.assertLessEqual(got[1], v)     # room = the first search's visits exactly


if __name__ == '__main__':
    unittest.main()
