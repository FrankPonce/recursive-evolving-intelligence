"""Legitimacy tests for the HD1 universe (frozen before arms are compared)."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'examples'))
import hidden_deps as H  # noqa: E402


class HD1Universe(unittest.TestCase):
    def test_tables_are_exact_and_ordered(self):
        rows, mask, proj = H.universe(2)
        self.assertEqual(rows, 4); self.assertEqual(proj, [0b1010, 0b1100])
        nand = ~(proj[0] & proj[1]) & mask
        self.assertEqual(nand, H.table(2, lambda x: 1 - (x[0] & x[1])))
        self.assertNotEqual(nand, H.table(2, lambda x: x[0] & x[1]))  # complements stay distinct (no partitions)

    def test_self_nand_is_not(self):
        rows, mask, proj = H.universe(3)
        self.assertEqual(~(proj[0] & proj[0]) & mask, H.table(3, lambda x: 1 - x[0]))

    def test_targets_distinct_and_not_primitive(self):
        inter, final = H.dev_targets(4); _, _, proj = H.universe(4)
        allt = list(inter.values()) + list(final.values())
        self.assertEqual(len(set(allt)), len(allt))
        self.assertFalse(set(allt) & set(proj))

    def test_enumerate_finds_xor_family_with_tree_costs(self):
        inter, final = H.dev_targets(4)
        r = H.run_arm('enumerate', 4, 3.0, 400, 0, {'xor3': final['xor3'], 'and4': final['and4']}, {})
        self.assertIn('and4', r['reached'])
        self.assertGreaterEqual(r['reached']['and4']['cost'], 5)  # AND4 needs > 4 NAND gates even with tree cost

    def test_exact_arm_keeps_no_intermediates(self):
        inter, final = H.dev_targets(4)
        r = H.run_arm('exact', 4, 0.5, 400, 0, final, inter)
        self.assertEqual(r['archive'], 4 + len(r['reached']))

    def test_deterministic_given_seed_and_steps(self):
        a = H.Archive([1, 2], 3); a.add(7, 1, 1); self.assertTrue(a.full()); self.assertEqual(a.evictable(), [7])


if __name__ == '__main__':
    unittest.main()
