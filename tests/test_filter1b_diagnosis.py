"""FILTER-1b, after the result: the solution check pieces() lost calls because its one Lookup remembers answers for another target."""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('filter1b_diagnose', ROOT / 'experiments' / 'FILTER-1b' / 'diagnose_lost.py')
D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)

from rei import backend  # noqa: E402
from rei.solver import Rei, ab_ctx, language  # noqa: E402
from exnihilo import cosmos, search  # noqa: E402
from exnihilo.cosmos import dump  # noqa: E402

XS = [[3, 1, 2, 8], [5, 5, 6], [0, 7, 1, 4], [2, 9, 4]]
X = cosmos.IDENT


def setUpModule():
    _SAVED[:] = [backend.APPLIED[0], backend.EXPLICIT[0]]
    backend.apply('python'); Rei()



_SAVED = []


def tearDownModule():                   # put the backend back: a later module in the same process (test_native_run,
    prev_applied, prev_explicit = _SAVED  # test_work, ...) needs native3 and found Python (ONE-MEM om2's unit failures)
    try:
        backend.apply(prev_applied if prev_applied in ('python', 'native3') else 'native3')
    except ImportError:
        backend.apply('python')
    backend.EXPLICIT[0], backend.APPLIED[0] = prev_explicit, prev_applied

class SharedMemo(unittest.TestCase):
    def test_solutions_of_the_run(self):
        """Three shapes from the run: the inner call repeats the outer operator, so it is asked second."""
        for op, program in (('d_tail', ['d_tail', ['d_tail', X]]), ('d_init', ['d_init', ['d_init', X]]),
                            ('reverse', ['reverse', ['d_scan', ['reverse', X]]])):
            with language(), ab_ctx():
                shared, fresh = (D.check(XS, program, 2, f) for f in (False, True))
            inner = dump([op, X])
            self.assertEqual((shared[inner], fresh[inner]), ('lost', 'found')); self.assertEqual(set(fresh.values()), {'found'})

    def test_one_lookup_two_targets(self):
        """The lookup alone: exact for its first target, wrong for a second one, exact again with a new Lookup."""
        with language(), ab_ctx():
            e = search.Enumerator({'t': {'train': XS, 'probe': XS}}); e.run(0.0); e.run(1e9, max_level=1); levels = e.levels['t']
            once, twice = ([dump(cosmos.execute(p, x, {})) for x in XS] for p in (['d_tail', X], ['d_tail', ['d_tail', X]]))
            ask = lambda look, l, want: dump(['d_tail', X]) in {dump(q) for q in look.find('d_tail', l, want, D.F1.order_of(want), levels)}  # noqa: E731
            look = D.F1.Lookup(e); ask(look, 1, twice)
            self.assertFalse(ask(look, 1, once)); self.assertTrue(ask(D.F1.Lookup(e), 1, once))


if __name__ == '__main__': unittest.main()
