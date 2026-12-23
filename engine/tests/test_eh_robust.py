import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh_basis as EB  # noqa: E402
import eh_robust as RB  # noqa: E402


def poly_obs(n, deg, seed):
    rng = random.Random(seed); out = []
    for _ in range(n):
        c = [rng.randint(-4, 4) for _ in range(deg + 1)]; out.append([sum(c[k] * i ** k for k in range(deg + 1)) for i in range(EB.NP)])
    return out


class RobustTest(unittest.TestCase):
    def test_clean_span_kept_with_one_outlier(self):
        O = poly_obs(120, 3, 1); out = [17, -230, 911, -4402, 12077, -30251, 71113]; ch = RB.choose_subspace(O + [out])
        self.assertEqual(ch['rank'], 4); self.assertEqual(ch['exceptions'], 1); self.assertEqual(ch['full_rank'], 5)

    def test_no_exceptions_when_clean(self):
        ch = RB.choose_subspace(poly_obs(80, 2, 2)); self.assertEqual((ch['rank'], ch['exceptions']), (3, 0))

    def test_random_values_have_no_structure(self):
        rng = random.Random(3); O = [[rng.randint(-50, 50) for _ in range(EB.NP)] for _ in range(60)]
        ch = RB.choose_subspace(O); self.assertEqual(ch['rank'], 0); self.assertEqual(ch['exceptions'], 60)

    def test_gate_and_no_basis_are_outcomes(self):
        rng = random.Random(4); O = [[rng.randint(-50, 50) for _ in range(EB.NP)] for _ in range(30)]
        vec, rec = RB.acquire(O, [], gate=True); self.assertIsNone(vec); self.assertEqual(rec['outcome'], 'no structure')
        vec, rec = RB.acquire(poly_obs(40, 2, 5), [([1] * EB.NP, 1)], gate=True); self.assertIsNone(vec); self.assertEqual(rec['outcome'], 'no basis')

    def test_code_length_is_lossless_accounting(self):
        O = poly_obs(30, 2, 6); L_full, inl = RB.code_length(O, EB.echelon(O)); self.assertEqual(len(inl), 30)
        L_none, inl0 = RB.code_length(O, []); self.assertEqual(inl0, []); self.assertLess(L_full, L_none)


if __name__ == '__main__':
    unittest.main()
