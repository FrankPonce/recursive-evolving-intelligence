"""rei.taught.store_types and rei.lessons.keep_step: an exact step whose inputs mix position types (seqtypes raises
TypeErr) is still kept, with a type variable for its input. No solving."""
import types
import unittest

from rei import engine  # noqa: F401
from rei import lessons as LS, seqtypes as ST, taught

X = ['input']


class StoreTypes(unittest.TestCase):
    def test_fallback_on_mixed_positions(self):
        cases = [{'input': [0, [1, 2]], 'output': 1}, {'input': [[1], [2]], 'output': 2}]
        with self.assertRaises(ST.TypeErr):
            ST.infer_types(cases)
        ti, to, fb = taught.store_types(cases)
        self.assertTrue(fb); self.assertEqual(ST.kernel_kind(ti), '*'); self.assertEqual(ST.fmt_type(to), 'Int')

    def test_keep_step_keeps_it(self):
        rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
        cases = [{'input': [0, [1, 2]], 'output': 2}, {'input': [[1], [2]], 'output': 2}]
        label, name = LS.keep_step(rei, ['length', X], cases)
        self.assertEqual(label, 'procedure', label)
        self.assertTrue(rei.learned_procedures[name]['types_fallback'])

    def test_no_fallback_when_types_agree(self):
        ti, to, fb = taught.store_types([{'input': [1, 2], 'output': 3}])
        self.assertFalse(fb); self.assertEqual(ST.fmt_type(ti), 'Seq[Int]')


if __name__ == '__main__':
    unittest.main()
