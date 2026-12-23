"""Solve-only operators after a save and load (sm0's OtherProcessTest, COMPOUND-1): rei.taught.load_state restores
captured operators in a new process; Rei._named lets a library entry calling such an operator run, without adding it to
the search's table. A second Python process is used for the save/load test."""
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

from rei import engine  # noqa: F401
from rei import scanz, solver, taught
from exnihilo import cosmos

ROOT = Path(__file__).resolve().parents[1]
X = ['input']
PROG = ['sum', ['e_zscan', ['d_head', X], ['d_k0', X], ['zip', X, X]]]

SAVE = '''
import json, types
from rei import engine
from rei import scanz, taught, solver
from exnihilo import cosmos
rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
with solver.ab_ctx():
    cosmos.HIGHER['e_zscan'] = scanz.SPECS['e_zscan']                     # as a stage installs it during a solve
    n = taught.store(rei, {'program': %r, 'helpers': {}, 'kind': 'number', 'types': {'scheme': 'v1', 'in': 'Seq[Int]', 'out': 'Int'}})
    cosmos.HIGHER.pop('e_zscan', None)
print(json.dumps(taught.dump_state(rei)))
''' % (PROG,)

LOAD = '''
import json, sys, types
from rei import engine
from rei import taught
if sys.argv[1] == 'off': taught.restore_ops = lambda r: None
rei = types.SimpleNamespace(library=[], learned_procedures={}, procedures={})
taught.load_state(rei, json.loads(sys.stdin.read())); (n, r), = rei.learned_procedures.items()
try: print(json.dumps(taught.run(r['program'], [1, 2, 3], r['helpers'])))
except Exception as e: print(type(e).__name__)
'''


class OtherProcess(unittest.TestCase):
    def run_py(self, code, text='', *args):
        env = {**os.environ, 'PYTHONPATH': str(ROOT), 'PYTHONIOENCODING': 'utf-8'}
        return subprocess.run([sys.executable, '-c', code, *args], input=text, capture_output=True, text=True, env=env, cwd=str(ROOT))

    def test_saved_procedure_with_solve_only_operator_runs_in_a_new_process(self):
        s = self.run_py(SAVE); self.assertEqual(s.returncode, 0, s.stderr[-800:])
        saved = s.stdout.strip().splitlines()[-1]; self.assertIn('ops_captured', saved)
        on = self.run_py(LOAD, saved, 'on').stdout.strip().splitlines()[-1]
        off = self.run_py(LOAD, saved, 'off').stdout.strip().splitlines()[-1]
        self.assertNotIn('Error', on)
        self.assertEqual(off, 'ValueError')

    def test_unknown_saved_operator_raises(self):
        with self.assertRaises(LookupError):
            taught.restore_ops({'d_tx': {'ops_captured': ['e_not_anywhere']}})


class LibraryEntry(unittest.TestCase):
    def make(self):
        rei = object.__new__(solver.Rei)
        rei.library, rei.abstraction, rei.ctx, rei.learned_procedures = [], 'named', None, {}
        return rei

    def test_entry_calling_a_solve_only_operator_runs_and_stays_out_of_search(self):
        body = ['e_zscan', ['d_head', X], ['d_k0', X], ['zip', X, X]]
        rei = self.make(); rei.library.append(body); name = solver.lib_name(body)
        with solver.ab_ctx(), rei._named():
            self.assertNotIn('e_zscan', cosmos.HIGHER)               # the search's table is unchanged
            out = cosmos.execute([name, X], [1, 2, 3], {})
            self.assertNotIn('e_zscan', cosmos.HIGHER)
        with solver.ab_ctx():
            with self.assertRaises(Exception):
                cosmos.execute(body, [1, 2, 3], {})                  # the operator itself is absent outside the entry
        old = solver.LIB_RESTORE[0]; solver.LIB_RESTORE[0] = False
        try:
            with solver.ab_ctx(), rei._named():
                with self.assertRaises(Exception):
                    cosmos.execute([name, X], [1, 2, 3], {})         # the old behaviour: unknown operator
        finally:
            solver.LIB_RESTORE[0] = old
        self.assertIsInstance(out, list)

    def test_work_recognises_ordinary_entries_and_keys_special_ones_stably(self):
        # sm0's finding: work._named_parts picked the first lambda with 'e', which became the special one
        from rei import work
        plain = ['reverse', ['sort', X]]
        special = ['e_zscan', ['d_head', X], ['d_k0', X], ['zip', X, X]]
        rei = self.make(); rei.library += [plain, special]
        with solver.ab_ctx(), rei._named():
            fp = cosmos.OPS[solver.lib_name(plain)][2]; fs = cosmos.OPS[solver.lib_name(special)][2]
            self.assertEqual(work._named_parts(fp)[0], plain)          # ordinary: (body, lib)
            self.assertIsNone(work._named_parts(fs))                  # special: opaque
            key1 = work._fid(fs)
        with solver.ab_ctx(), rei._named():                           # a new lambda, the same key
            key2 = work._fid(cosmos.OPS[solver.lib_name(special)][2])
        self.assertEqual(key1, key2)
        self.assertEqual(key1[0], 'named-restore')

    def test_identity_without_solve_only_operators(self):
        self.assertEqual(solver._solve_only_needs(['reverse', ['sort', X]]), {})


if __name__ == '__main__':
    unittest.main()
