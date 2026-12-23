"""ARGCOMP-1 (rei/argcompose.py): argument-preserving composition of a registered multi-argument procedure. Targeted
checks on CS-1's debugging misses (never the frozen ARGCOMP-1 evaluation tasks), and the default path untouched."""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei import engine  # noqa: E402,F401
from rei import argcompose, lesson, seqtypes as ST  # noqa: E402

FIXED = json.load(open(ROOT / 'experiments/CS-1/fixed_procedure.json'))['program']
TYPES = {'scheme': 'seqtypes-v0', 'in': 'Pack[Seq[Int],Int]', 'out': 'Seq[Int]'}


def cs1(fam):
    for l in open(ROOT / 'experiments/CS-1/tasks/eval.jsonl', encoding='utf-8'):
        t = json.loads(l)
        if t['family'] == fam: return t


class ArgComposeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from rei.solver import Rei, lib_name
        cls.rei = Rei(mode='single-shot', memory=False)
        cls.rei.library.append(FIXED); cls.name = lib_name(FIXED)
        lesson.register(cls.rei, cls.name, FIXED, TYPES)

    def run_stage(self, t):
        from rei.solver import language
        from rei import lang_str
        task = ST.declare(t['cases'], *ST.task_types(t))
        with language(), lesson.educated(), lang_str.task_context(task), self.rei._named():
            p = argcompose.stage(self.rei, task, 1e9)
            ok = None
            if p is not None:
                from rei.solver import ab_ctx
                from exnihilo import cosmos
                hid = ST.declare(t['hidden'], *ST.task_types(t))['cases']
                with ab_ctx():
                    ok = all(cosmos.execute(p, c['input'], {}) == c['output'] for c in hid)
        return p, ok

    def test_transformed_argument_square(self):
        p, ok = self.run_stage(cs1('C-sq'))           # rolling_sums(map(square, xs), k)
        self.assertEqual(p, [self.name, ['pair', ['h_map', ['d_mul', ['input'], ['input']], ['d_a0l', ['input']]], ['d_a1n', ['input']]]])
        self.assertTrue(ok)

    def test_characters_through_an_indicator(self):
        p, ok = self.run_stage(cs1('C-digits'))       # rolling_sums(map(isdigit -> 1/0, s), k)
        self.assertIsNotNone(p); self.assertTrue(ok)
        self.assertIn('d_cdigit', json.dumps(p))

    def test_carried_constant_and_outer(self):
        p, ok = self.run_stage(cs1('C-k3'))           # rolling_sums(xs, 3): k carried as a constant
        self.assertEqual(p, [self.name, ['pair', ['input'], ['d_k3', ['input']]]]); self.assertTrue(ok)
        p, ok = self.run_stage(cs1('C-maxsum'))       # max(rolling_sums(xs, k)): the task's pack carried whole
        self.assertEqual(p, ['d_max', [self.name, ['input']]]); self.assertTrue(ok)

    def test_not_addressed(self):
        for fam in ('C-argmax', 'C-avg', 'C-vowels', 'C-count10'):    # index-of-max, k inside a body, literal set, threshold
            p, ok = self.run_stage(cs1(fam))
            self.assertFalse(bool(ok), fam)

    def test_educated_switch(self):
        """On by default inside educated(), off by argument or environment, installed at most once, always restored."""
        from rei import solver
        real = solver.Rei._solve
        with lesson.educated():
            on = solver.Rei._solve
            self.assertIsNot(on, real)
            with argcompose.installed():
                self.assertIs(solver.Rei._solve, on)            # nested: not patched twice
            self.assertIs(solver.Rei._solve, on)
        self.assertIs(solver.Rei._solve, real)
        with lesson.educated(arg_composition=False):
            self.assertIs(solver.Rei._solve, real)
        old = os.environ.get(lesson.ARGCOMPOSE_ENV)
        os.environ[lesson.ARGCOMPOSE_ENV] = '0'
        try:
            with lesson.educated():
                self.assertIs(solver.Rei._solve, real)
                with argcompose.installed():                    # ARGCOMP-1's +AC arms under the opt-out
                    self.assertIsNot(solver.Rei._solve, real)
        finally:
            os.environ.pop(lesson.ARGCOMPOSE_ENV) if old is None else os.environ.__setitem__(lesson.ARGCOMPOSE_ENV, old)
        self.assertIs(solver.Rei._solve, real)

    def test_rei_outside_educated_is_unchanged(self):
        """The same solves by an ordinary Rei before and after the educated profile was used in the process: same
        program, route and work units; same operator tables; the stage never runs, even for a Rei that holds a
        registered procedure."""
        from rei import solver
        from rei.solver import Rei, language
        from rei.work import Meter, work_mode
        from exnihilo import cosmos
        tasks = [ST.declare(cs1(f)['cases'], *ST.task_types(cs1(f))) for f in ('C-sq', 'C-k3')]
        plain = [Rei(mode='single-shot', memory=False) for _ in range(2)]
        holder = Rei(mode='single-shot', memory=False); lesson.register(holder, self.name, FIXED, TYPES)

        def solves(rei):
            out = []
            for t in tasks:
                m = Meter()
                with work_mode(m), rei.exam():
                    r = rei.solve(t, 0.3)
                out.append((r['program'], r['via'], m.units()))
            return out
        with language():
            tables = (set(cosmos.OPS), set(cosmos.HIGHER)); n0 = argcompose.STATS['tasks']
            before = solves(plain[0])
            with lesson.educated():
                self.assertIn('e_zscan', cosmos.HIGHER)
            self.assertEqual((set(cosmos.OPS), set(cosmos.HIGHER)), tables)
            self.assertEqual(solves(plain[1]), before)
            self.assertEqual(solves(holder), before)
            self.assertEqual(argcompose.STATS['tasks'], n0)


if __name__ == '__main__':
    unittest.main()
