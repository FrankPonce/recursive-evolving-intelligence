import random
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / 'examples'))
import eh2_envs as V  # noqa: E402
import eh2a1_build as B  # noqa: E402


def old_ints(v): return isinstance(v, list) and all(isinstance(a, int) and not isinstance(a, bool) for a in v)
def old_P(v): return isinstance(v, list) and all(isinstance(p, list) and len(p) == 2 and old_ints(p) for p in v)


class DomainCheckTest(unittest.TestCase):
    """The faster checks (INVENTION_ENGINE 27.1) agree with the old ones on every kind of value the engine meets."""
    def values(self):
        rng = random.Random(0); atoms = [0, 1, -3, 7, True, False, 1.5, None, 'a', [], [1], [1, 2], (1, 2), {'a': 1}]
        out = list(atoms)
        for _ in range(3000):
            n = rng.randint(0, 5); out.append([rng.choice(atoms) for _ in range(n)])
            out.append([[rng.choice(atoms), rng.choice(atoms)] for _ in range(n)])
            out.append([rng.choice(atoms) for _ in range(rng.randint(0, 3))] if rng.random() < 0.5 else tuple(range(n)))
        return out

    def test_ints_agrees(self):
        for v in self.values(): self.assertEqual(V._ints(v), old_ints(v), repr(v))

    def test_pairs_agree(self):
        for v in self.values(): self.assertEqual(B.is_P(v), old_P(v), repr(v))


if __name__ == '__main__':
    unittest.main()
