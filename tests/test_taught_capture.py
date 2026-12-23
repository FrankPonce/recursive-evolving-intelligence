"""rei/taught.py capture_ops: a stored procedure whose body calls an operator installed only during a solve still runs
after that operator leaves the live table (LESSONS-3's "passed the gate, not stored"). No solving."""
import types
import unittest

from rei import engine  # noqa: F401
from rei import taught
from exnihilo import cosmos

X = ['input']


class Capture(unittest.TestCase):
    def test_solve_only_higher_operator(self):
        name = 'e_test_only_in_solve'
        spec = ('number', 'number', ('list',), 'list', lambda f, xs: [f(e) for e in xs][::-1])
        self.assertNotIn(name, taught.tables()[1])
        rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
        prog = [name, ['abs', X], X]
        cosmos.HIGHER[name] = spec                                    # as a stage installs it during a solve
        try:
            before = None
            try:
                before = taught.run(prog, [1, -2, 3])
            except Exception:  # noqa: BLE001
                pass
            self.assertIsNone(before)                                 # the old fault: not in the tables
            n = taught.store(rei, {'program': prog, 'helpers': {}, 'kind': 'list',
                                   'types': {'scheme': 'v1', 'in': 'Seq[Int]', 'out': 'Seq[Int]'}})
            self.assertEqual(rei.learned_procedures[n]['ops_captured'], [name])
        finally:
            cosmos.HIGHER.pop(name, None)                             # the stage ends
        self.assertEqual(taught.run(prog, [1, -2, 3]), [3, 2, 1])

    def test_nothing_captured_for_table_operators(self):
        self.assertEqual(taught.capture_ops([['sum', ['reverse', X]]]), [])


if __name__ == '__main__':
    unittest.main()
