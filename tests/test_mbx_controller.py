"""MBX II Gate 2: plasticity, decisions, exactly-once resolution, exams, checkpoints, isolation, synthetic feedback."""
import os
import pickle
import subprocess
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei.mbx import MBXConfig, MBXController  # noqa: E402
from rei.mbx import synthetic as S  # noqa: E402
from rei.mbx.fixedpoint import Q, W_MAX  # noqa: E402
from rei.mbx.plasticity import Head  # noqa: E402
from rei.mbx.state import IncompatibleState  # noqa: E402
from rei.mbx.types import CognitiveOutcome  # noqa: E402

SMALL = dict(n_cells=512, k_active=32)        # fast configuration for mechanics tests (not a tuned value)


def world_step(c, w, mode='learn', sham=False):
    t, cands, right = w.task()
    d = c.choose_activation(t, cands, mode=mode)
    return d, cands, right, (w.outcome(d, cands, right, sham) if mode == 'learn' else None)


def accuracy_and_pairwise(c, seed=77, n=60):
    """Greedy exam accuracy and within-task pairwise accuracy of q_util (planted memory vs each other)."""
    w = S.SyntheticWorld(seed)
    hits = pair = tot = 0
    for _ in range(n):
        t, cands, right = w.task()
        d = c.choose_activation(t, cands, mode='exam')
        q = {ref: qu for ref, qu, _, _, _ in d.predicted}
        r = next(x.ref for x in cands if x.record.program[0] == right)
        for ref, v in q.items():
            if ref != r:
                tot += 1; pair += q[r] > v
        hits += next(x for x in cands if x.ref == d.selected_ref).record.program[0] == right
    return Fraction(hits, n), Fraction(pair, tot)


class PlasticityTest(unittest.TestCase):
    def test_signed_local_update(self):
        h = Head('u', 8)
        K = (1, 3, 5)
        d = h.update(K, Q, (1, 20))
        self.assertEqual(d, Q)
        self.assertEqual([h.w[j] for j in K], [205] * 3)              # rhaz(4096 / 20) = 205
        self.assertEqual([h.w[j] for j in (0, 2, 4, 6, 7)], [0] * 5)   # inactive weights unchanged
        self.assertEqual(h.predict(K), 205)                           # prediction moved by eta * delta
        h.update(K, -Q, (1, 20))
        self.assertTrue(all(h.w[j] < 205 for j in K))

    def test_clipping(self):
        h = Head('u', 4, [W_MAX] * 4)
        h.update((0, 1), Q, (1, 1))
        self.assertEqual(h.w[:2], [W_MAX, W_MAX])
        self.assertEqual(h.predict((0, 1)), Q)                         # prediction clamped to [-1, 1]


class DecisionTest(unittest.TestCase):
    def test_zero_weight_mbx_equals_act_outside_exploration(self):
        c = MBXController(MBXConfig(**SMALL))
        w = S.SyntheticWorld(3)
        for _ in range(10):
            t, cands, _ = w.task()
            d = c.choose_activation(t, cands, mode='exam')
            self.assertEqual(d.selected_ref, cands[3].ref)             # ACT's own fourth memory
            self.assertEqual(d.anchors, tuple(x.ref for x in cands[:3]))
            self.assertIn(d.selected_ref, d.candidate_refs)

    def test_forced_when_no_choice(self):
        c = MBXController(MBXConfig(**SMALL))
        t, cands, _ = S.SyntheticWorld(1).task()
        d = c.choose_activation(t, cands[:4], mode='learn')
        self.assertEqual((d.source, d.selected_ref), ('forced', None))
        self.assertEqual(c.pending_count(), 0)

    def test_exploration_matches_propensities(self):
        c = MBXController(MBXConfig(scorer='frequency', **SMALL))
        w = S.SyntheticWorld(4)
        explored_other = n = 0
        for _ in range(300):
            d, cands, right, out = world_step(c, w)
            n += 1
            explored_other += d.selected_ref != d.greedy_ref
            if d.selected_ref == d.greedy_ref:
                self.assertEqual(Fraction(*d.propensity), 1 - Fraction(1, 5) + Fraction(1, 5 * 4))
            else:
                self.assertEqual(Fraction(*d.propensity), Fraction(1, 5 * 4))
            c.observe(d, out)
        self.assertTrue(0.08 < explored_other / n < 0.24, explored_other / n)   # expected 0.15

    def test_act_baseline_never_explores(self):
        c = MBXController(MBXConfig(scorer='act', **SMALL))
        w = S.SyntheticWorld(5)
        for _ in range(50):
            d, cands, _, out = world_step(c, w)
            self.assertEqual(d.selected_ref, cands[3].ref)
            c.observe(d, out)

    def test_controller_budget_falls_back_to_act_without_learning(self):
        c = MBXController(MBXConfig(**SMALL))
        t, cands, right = S.SyntheticWorld(6).task()
        d = c.choose_activation(t, cands, budget=10, mode='learn')
        self.assertEqual((d.source, d.fallback_reason, d.selected_ref), ('fallback', 'budget', cands[3].ref))
        before = c.export_state()['scorer']
        out = CognitiveOutcome(d.decision_id, d.selected_ref, accepted=True, solution_dependencies=frozenset({cands[3].record.op_name}))
        self.assertIn('fallback', c.observe(d, out))
        self.assertEqual(c.export_state()['scorer'], before)
        self.assertEqual(c.pending_count(), 0)


class ResolutionTest(unittest.TestCase):
    def setUp(self):
        self.c = MBXController(MBXConfig(**SMALL))
        self.w = S.SyntheticWorld(8)

    def test_exactly_once(self):
        d, cands, right, out = world_step(self.c, self.w)
        self.assertEqual(self.c.pending_count(), 1)
        self.assertEqual(self.c.observe(d, out), 'resolved: updated')
        with self.assertRaises(KeyError):
            self.c.observe(d, out)

    def test_unsuccessful_learning_attempt_is_resolved_and_learned(self):
        d, cands, right, _ = world_step(self.c, self.w)
        out = CognitiveOutcome(d.decision_id, d.selected_ref, accepted=False, work_consumed=10, allowance=10)
        before = self.c.export_state()['scorer']['w_util']
        self.assertEqual(self.c.observe(d, out), 'resolved: updated')
        self.assertNotEqual(self.c.export_state()['scorer']['w_util'], before)   # target -0.1 moves the weights

    def test_unavailable_and_not_executed_do_not_update(self):
        for out_kw in ({'available': False}, {'executed_ref': 'someone-else'}):
            d, cands, right, _ = world_step(self.c, self.w)
            before = self.c.export_state()['scorer']
            kw = dict(executed_ref=d.selected_ref, accepted=True)
            kw.update(out_kw)
            status = self.c.observe(d, CognitiveOutcome(d.decision_id, **kw))
            self.assertNotEqual(status, 'resolved: updated')
            self.assertEqual(self.c.export_state()['scorer'], before)
        self.assertEqual(self.c.pending_count(), 0)

    def test_exams_are_read_only(self):
        for _ in range(5):
            d, cands, right, out = world_step(self.c, self.w)
            self.c.observe(d, out)
        h = self.c.state_hash()
        for _ in range(5):
            d, cands, right, _ = world_step(self.c, self.w, mode='exam')
            with self.assertRaises(ValueError):
                self.c.observe(d, CognitiveOutcome(d.decision_id, d.selected_ref, accepted=True))
            self.assertEqual(self.c.observe(d, None, learning_enabled=False), 'exam: ignored')
        self.assertEqual(self.c.state_hash(), h)

    def test_separate_instances_do_not_share_state(self):
        other = MBXController(MBXConfig(**SMALL))
        h = other.state_hash()
        for _ in range(5):
            d, cands, right, out = world_step(self.c, self.w)
            self.c.observe(d, out)
        self.assertEqual(other.state_hash(), h)
        self.assertNotEqual(self.c.state_hash(), h)


class CheckpointTest(unittest.TestCase):
    def run_trajectory(self, n, c=None, w=None):
        c = c or MBXController(MBXConfig(target='adv', **SMALL))
        w = w or S.SyntheticWorld(21)
        picks = []
        for _ in range(n):
            d, cands, right, out = world_step(c, w)
            picks.append(d.selected_ref)
            c.observe(d, out)
        return c, w, picks

    def test_resume_matches_uninterrupted(self):
        full, _, picks_full = self.run_trajectory(40)
        half, w, picks_a = self.run_trajectory(20)
        blob = pickle.dumps(half.export_state())
        resumed = MBXController(MBXConfig(target='adv', **SMALL), state=pickle.loads(blob))
        self.assertEqual(resumed.state_hash(), half.state_hash())
        _, _, picks_b = self.run_trajectory(20, resumed, w)
        self.assertEqual(picks_a + picks_b, picks_full)
        self.assertEqual(resumed.state_hash(), full.state_hash())

    def test_incompatible_versions_are_rejected(self):
        c, _, _ = self.run_trajectory(3)
        st = c.export_state()
        with self.assertRaises(IncompatibleState):
            MBXController(MBXConfig(target='raw', **SMALL), state=st)        # different config digest
        st2 = dict(st, projection_checksum='0' * 64)
        with self.assertRaises(IncompatibleState):
            MBXController(MBXConfig(target='adv', **SMALL), state=st2)

    def test_trajectory_identical_across_processes(self):
        code = ("import sys; sys.path.insert(0, r'%s'); from rei.mbx import MBXController, MBXConfig;"
                "from rei.mbx import synthetic as S; c = MBXController(MBXConfig(n_cells=512, k_active=32, target='adv'));"
                "S.run(c, 25, 0); print(c.state_hash())" % ROOT)
        outs = set()
        for seed in ('0', '999'):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            outs.add(subprocess.run([sys.executable, '-I', '-c', code], capture_output=True, text=True, env=env,
                                    check=True).stdout.strip())
        c = MBXController(MBXConfig(target='adv', **SMALL))
        S.run(c, 25, 0)
        outs.add(c.state_hash())
        self.assertEqual(len(outs), 1, outs)


class IsolationTest(unittest.TestCase):
    def test_living_solver_does_not_import_mbx(self):
        for f in ('rei/solver.py', 'rei/context.py', 'rei/work.py'):
            src = (ROOT / f).read_text(encoding='utf-8')
            self.assertNotIn('rei.mbx', src, f)
            self.assertNotIn('from rei import mbx', src, f)

    def test_reserved_compartments_cannot_act(self):
        from rei.mbx.compartments import context, novelty, strategy, study, valuation
        for mod, cls in ((strategy, 'StrategyCompartment'), (context, 'ContextCompartment'), (novelty, 'NoveltyCompartment'),
                         (study, 'StudyCompartment'), (valuation, 'ValuationCompartment')):
            self.assertFalse(getattr(mod, cls).ACTIVE)
            with self.assertRaises(NotImplementedError):
                getattr(mod, cls)()


class SyntheticFeedbackTest(unittest.TestCase):
    """Gate 2: a planted rule (sort memory on sort tasks, reverse memory on reverse tasks; fresh memory references on
    every task) must be learned; rewards independent of the selection (sham) must not change decisions."""

    def test_planted_rule_is_learned_within_task(self):
        c = MBXController(MBXConfig())
        S.run(c, 200, 0)
        acc, pair = accuracy_and_pairwise(c)
        self.assertGreaterEqual(pair, Fraction(9, 10), pair)

    def test_learning_changes_decisions_when_prior_weight_allows(self):
        act_acc, _ = accuracy_and_pairwise(MBXController(MBXConfig(scorer='act')))
        c = MBXController(MBXConfig(alpha=(4, 1)))      # test-only weight; alpha is screened in development
        S.run(c, 200, 0)
        acc, _ = accuracy_and_pairwise(c)
        self.assertGreaterEqual(acc - act_acc, Fraction(3, 10), (acc, act_acc))
        sham = MBXController(MBXConfig(alpha=(4, 1)))
        S.run(sham, 200, 0, sham=True)
        sham_acc, _ = accuracy_and_pairwise(sham)
        self.assertLessEqual(sham_acc - act_acc, Fraction(1, 10), (sham_acc, act_acc))


if __name__ == '__main__':
    unittest.main()
