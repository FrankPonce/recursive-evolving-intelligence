"""PARALLEL-A (rei/parallel.py): independent work-budgeted units give identical, ordered results for any worker count;
snapshots give every unit its own copy of the same state."""
import unittest

from rei import engine  # noqa: F401


def _task(k):
    fs = (lambda x: [v * 2 for v in x], lambda x: sorted(x)[::-1], lambda x: [v + 3 for v in x], lambda x: x[1:] + x[:1])
    xs = [[(5 * i + 3 * k + j) % 17 for j in range(3 + (i + k) % 3)] for i in range(4)]
    return {'cases': [{'input': x, 'output': fs[k % 4](x)} for x in xs]}


def solve_unit(unit, ctx):
    """One independent unit: a fresh REI (or a restored snapshot) solves one task under a work budget."""
    from rei.solver import Rei, language
    from rei.work import Meter, work_mode
    from exnihilo.cosmos import dump
    from rei import parallel
    k, snap = unit
    rei = parallel.restore(snap) if snap is not None else Rei(memory=False, components=('deduce', 'bidir'))
    m = Meter()
    with language(), work_mode(m):
        r = rei.solve(_task(k), 0.5)
    return [k, r['via'], dump(r['program']), m.snapshot()['logical'], len(rei.library)]


class ParallelTest(unittest.TestCase):
    def test_plan_workers(self):
        from rei import parallel
        self.assertEqual(parallel.plan_workers(3, 8), 3)
        self.assertEqual(parallel.plan_workers(10, 1), 1)
        self.assertGreaterEqual(parallel.plan_workers(10, 'auto'), 1)

    def test_same_results_any_worker_count_in_order(self):
        from rei import parallel
        units = [(k, None) for k in range(4)]
        one = parallel.run_units(solve_unit, units, workers=1, warm=0.2)
        two = parallel.run_units(solve_unit, units, workers=2, warm=0.2)
        self.assertEqual([r[0] for r in two], [0, 1, 2, 3])                 # unit order
        self.assertEqual(one, two)

    def test_snapshot_isolates_units(self):
        from rei import parallel
        from rei.solver import Rei
        base = Rei(memory=False, components=('deduce', 'bidir'))
        snap = parallel.snapshot(base)
        res = parallel.run_units(solve_unit, [(0, snap), (0, snap)], workers=2, warm=0.2)
        self.assertEqual(res[0], res[1])                                    # same state, same result, no sharing
        self.assertEqual(len(base.library), 0)


if __name__ == '__main__':
    unittest.main()
