"""H (helpers stay visible, rei/lessons.py): a kept library piece that calls a learned number procedure. Without H the
procedure is hidden one step later and the piece does not run, so a step that needs it cannot be built; with H it runs.
The stored piece also runs outside the lesson, in a fresh REI holding the saved store. No solving: a fake search that
accepts the step's correct program only if it evaluates."""
import contextlib
import unittest

from rei import engine  # noqa: F401
from rei import lessons as LS, solver, taught

X = ['input']
SQ1 = ['add', ['d_mul', X, X], ['d_k1', X]]                     # number -> number: x*x + 1


def make_rei():
    rei = object.__new__(solver.Rei)
    rei.library, rei.abstraction, rei.ctx, rei.learned_procedures, rei.procedures = [], 'named', None, {}, {}
    return rei


def keep_number_procedure(rei):
    return taught.store(rei, {'program': SQ1, 'helpers': {}, 'kind': 'number',
                              'types': {'scheme': 'v1', 'in': 'Int', 'out': 'Int'}})


@contextlib.contextmanager
def hidden_store(visible):
    """the store as a lesson step sees it: hidden (rei/relevant.py's stage), only `visible` offered"""
    old = taught.HIDDEN[0]; taught.HIDDEN[0] = True
    try:
        with taught.visible(visible):
            yield
    finally:
        taught.HIDDEN[0] = old


def fake_search(rei, program, cases):
    """accepts the step's correct program only if it fits, evaluated with the pieces the step can see"""
    with solver.ab_ctx(), rei._named():
        try:
            return program if solver._fits(program, cases) else None
        except Exception:  # noqa: BLE001
            return None


class Helpers(unittest.TestCase):
    def setUp(self):
        self.rei = make_rei()
        self.p = keep_number_procedure(self.rei)                      # step 1: an element procedure
        self.lib = ['h_map', [self.p, X], X]                          # step 2: a list piece calling it
        self.rei.library.append(self.lib)
        self.L = solver.lib_name(self.lib)
        self.step3 = ['sum', [self.L, X]]                             # step 3 needs the list piece
        self.cases = [{'input': xs, 'output': sum(x * x + 1 for x in xs)} for xs in ([1, 2], [3], [0, 4, 5], [2, 2])]

    def tearDown(self):
        taught.HIDDEN[0] = False

    def test_closure(self):
        self.assertEqual(LS.helpers_closure(self.rei, [self.L]), {self.L, self.p})
        self.assertEqual(LS.visible_helpers(self.rei), {self.p})

    def test_two_step_chain_missed_without_h_kept_with_h(self):
        with taught.helpers_visible(False), hidden_store(set()):     # the old behaviour: own procedures only (none here)
            self.assertIsNone(fake_search(self.rei, self.step3, self.cases))
        with taught.helpers_visible(False), hidden_store(LS.visible_helpers(self.rei)):   # H offered by the caller (LESSONS-3)
            self.assertEqual(fake_search(self.rei, self.step3, self.cases), self.step3)
        with hidden_store(set()):                                     # H by default in taught.install
            self.assertEqual(fake_search(self.rei, self.step3, self.cases), self.step3)

    def test_default_on_and_identity(self):
        self.assertTrue(taught.HELPERS[0])
        plain = make_rei(); p = keep_number_procedure(plain); plain.library.append(['reverse', X])   # no entry calls a procedure
        for on in (False, True):
            with taught.helpers_visible(on), hidden_store(set()):
                added = taught.install(plain)
                for n in added:
                    solver.cosmos.OPS.pop(n, None)
                self.assertEqual(added, [])                           # identical: nothing is installed either way
        self.assertEqual(LS.visible_helpers(plain), set())
        with hidden_store(set()):                                     # with an entry calling it, H installs exactly that one
            added = taught.install(self.rei)
            for n in added:
                solver.cosmos.OPS.pop(n, None)
            self.assertEqual(added, [self.p])

    def test_stored_piece_runs_outside_the_lesson(self):
        saved = {'library': list(self.rei.library), 'procedures': taught.dump_state(self.rei)}
        fresh = make_rei()
        fresh.library += saved['library']; taught.load_state(fresh, saved['procedures'])
        self.assertEqual(fake_search(fresh, self.step3, self.cases), self.step3)       # no lesson, nothing hidden
        bare = make_rei(); bare.library += saved['library']                            # the helper left behind
        self.assertIsNone(fake_search(bare, self.step3, self.cases))


if __name__ == '__main__':
    unittest.main()
