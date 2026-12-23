import unittest

from exnihilo import evidence as EV


class EvidenceTest(unittest.TestCase):
    def test_eight_booleans_cannot_beat_a_large_search(self):
        cases = [{'input': [i], 'output': i % 2 == 0} for i in range(8)]
        self.assertEqual(EV.bits(cases), 8.0)
        self.assertFalse(EV.accept(cases, 200000)); self.assertTrue(EV.accept(cases, 10))

    def test_numbers_and_lists_carry_more(self):
        nums = [{'input': [i], 'output': 7 * i} for i in range(8)]                     # span 49: about 5.6 bits each
        self.assertTrue(EV.accept(nums, 200000))
        lists = [{'input': [i], 'output': [i, i + 1, i + 2]} for i in range(8)]
        self.assertGreater(EV.bits(lists), 20); self.assertTrue(EV.accept(lists, 200000))


if __name__ == '__main__':
    unittest.main()
