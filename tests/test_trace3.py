"""LESSONS-3 trace: the module loads and uses LESSONS-2's first-failure classes. No solving."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'experiments' / 'LESSONS-3'))
import trace3 as T3  # noqa: E402


class Load(unittest.TestCase):
    def test_counts_and_classes(self):
        self.assertIn('h_helpers', T3.COUNTS)
        self.assertEqual(T3.T2.first_failure({'acquired': True})[0], 'acquired')
        self.assertEqual(T3.ARM_SPEC['SEEDED+H'], ('SEEDED', False, False, True))


if __name__ == '__main__':
    unittest.main()
