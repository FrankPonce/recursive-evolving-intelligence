"""MBX II, third Gate 2 review: contrastive plasticity (development-only), constant-reward nulls, matched-delay
control, candidate-pool perturbations (learning contract §18)."""
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from rei.mbx import MBXConfig, MBXController  # noqa: E402
from rei.mbx import synthetic2 as W  # noqa: E402
from rei.mbx.baselines.dense import contrastive_dense  # noqa: E402
from rei.mbx.plasticity import Q24, contrastive_sparse, predict24  # noqa: E402
from rei.mbx.types import CognitiveOutcome  # noqa: E402

SMALL = dict(n_cells=512, k_active=32)


class ContrastiveRuleTest(unittest.TestCase):
    def codes(self, seed=1, M=5, n=512, k=32):
        rng = random.Random(seed)
        return [tuple(sorted(rng.sample(range(n), k - rng.randrange(3)))) for _ in range(M)]

    def test_expected_update_is_zero_under_uniform_selection(self):
        codes = self.codes()
        total = [0] * 512
        single = None
        for sel in range(len(codes)):
            w = [0] * 512
            contrastive_sparse(w, codes, sel, 4096, (1, 20), 32)
            single = single or max(abs(v) for v in w)
            total = [a + b for a, b in zip(total, w)]
        self.assertLessEqual(max(abs(v) for v in total), len(codes))     # rhaz rounding only
        self.assertGreater(single, 10 ** 5)                               # versus a real update's size

    def test_small_updates_survive_rounding(self):
        codes = self.codes(2)
        w = [0] * 512
        n = contrastive_sparse(w, codes, 0, 5, (1, 20), 32)              # adv = 5 / 4096
        self.assertGreater(n, 0)
        shared = [j for j in set().union(*map(set, codes[1:])) if j not in codes[0]]
        self.assertTrue(all(w[j] < 0 for j in shared))                    # the tiny shared-cell corrections remain

    def test_selected_moves_up_relative_to_the_mean(self):
        codes = self.codes(3)
        w = [0] * 512
        contrastive_sparse(w, codes, 2, 4096, (1, 20), 32)
        q = [predict24(w, K) for K in codes]
        self.assertEqual(max(range(len(q)), key=q.__getitem__), 2)
        # zero-sum in expectation over selections (test above), not exactly over predictions: overlapping mean
        # readouts leave a small residual relative to the selected candidate's gain
        self.assertLess(abs(sum(q)), q[2] / 4)

    def test_dense_contrastive_moves_selected_by_eta_adv(self):
        rng = random.Random(4)
        xs = [[rng.randrange(-4096, 4097) for _ in range(16)] for _ in range(4)]
        w = [0] * 16
        contrastive_dense(w, xs, 1, 4096, (1, 20))
        q = [sum(a * b for a, b in zip(w, x)) / Q24 for x in xs]
        rel = q[1] - sum(q) / 4                  # q_sel - mean_a q_a must move by exactly eta * adv (Q12)
        self.assertAlmostEqual(rel / 4096, 0.05, delta=0.001)

    def test_config_restrictions(self):
        with self.assertRaises(AssertionError):
            MBXConfig(encoder='M2', rule='contrastive')
        with self.assertRaises(AssertionError):
            MBXConfig(scorer='knn', rule='contrastive')
        with self.assertRaises(AssertionError):
            MBXConfig(rule='contrastive', target='adv')


class ContrastiveControllerTest(unittest.TestCase):
    def test_only_uniform_exploration_updates_utility(self):
        c = MBXController(MBXConfig(encoder='M3', rule='contrastive', **SMALL))
        w = W.World(task_seed=5, reward_seed=6)
        seen = set()
        explores = 0
        for _ in range(40):
            t, cands, meta = w.task()
            d = c.choose_activation(t, cands, mode='learn')
            before = list(c.state.scorer['w_ctr'])
            status = c.observe(d, w.outcome(d, cands, meta))
            changed = c.state.scorer['w_ctr'] != before
            seen.add(d.source)
            explores += d.source == 'explore'
            if d.source == 'greedy':
                self.assertFalse(changed, status)
                self.assertIn('no contrastive update', status)
            elif d.source == 'explore':
                self.assertIn('contrastive', status)
        self.assertEqual(seen, {'greedy', 'explore'})
        self.assertEqual(c.state.scorer['ctr_updates'], explores)

    def test_checkpoint_round_trip(self):
        c = MBXController(MBXConfig(encoder='M3', rule='contrastive', **SMALL))
        W.train(c, W.World(task_seed=7, reward_seed=8), 15)
        c2 = MBXController(MBXConfig(encoder='M3', rule='contrastive', **SMALL), state=c.export_state())
        self.assertEqual(c2.state_hash(), c.state_hash())


class LinUCBExamTest(unittest.TestCase):
    def test_exams_use_the_mean_without_the_optimism_bonus(self):
        t, cands, meta = W.World(task_seed=3, reward_seed=4).task()
        c = MBXController(MBXConfig(scorer='linucb', **SMALL))
        exam = c.choose_activation(t, cands, mode='exam')
        self.assertTrue(all(q == 0 for _, q, *_ in exam.predicted))     # untrained: theta = 0, no bonus in exams
        learn = c.choose_activation(t, cands, mode='learn')
        self.assertTrue(all(q > 0 for _, q, *_ in learn.predicted))     # learning mode adds alpha * sqrt(x'A^-1x)
        c.observe(learn, CognitiveOutcome(learn.decision_id, learn.selected_ref, accepted=False, work_consumed=10, allowance=10))


class WorldAdditionsTest(unittest.TestCase):
    def test_constant_nulls_are_constant(self):
        for null, ok in (('const_pos', True), ('const_neg', False)):
            w = W.World(task_seed=1, reward_seed=2, null=null)
            for _ in range(10):
                t, cands, meta = w.task()
                self.assertEqual(w.draw(meta, cands[3].ref), (ok, Fraction(3 if ok else 10)))

    def test_delay_control_resolves_everything_in_order(self):
        c = MBXController(MBXConfig(**SMALL))
        W.train(c, W.World(task_seed=2, reward_seed=3), 55, delay_block=50)
        self.assertEqual((c.pending_count(), c.state.step), (0, 55))

    def test_perturbations_change_only_the_pool(self):
        ev = W.eval_set(9001, 8)
        for kind in W.PERTURBATIONS:
            for e in ev:
                t, cands, meta = W.perturb(e, kind, 0)
                self.assertEqual(t, e[0])
                self.assertEqual([c.ref for c in cands[:3]], [c.ref for c in e[1][:3]])
                self.assertIn(meta['useful_ref'], {c.ref for c in cands})
                self.assertEqual([c.shortlist_rank for c in cands], list(range(len(cands))))
                kept = {c.ref: c for c in e[1]}
                for c in cands:
                    if c.ref in kept:
                        self.assertEqual(c.record, kept[c.ref].record)
                        self.assertEqual(c.outputs, kept[c.ref].outputs)

    def test_perturbation_sizes(self):
        e = W.eval_set(9001, 1)[0]
        n = len(e[1])
        sizes = {k: len(W.perturb(e, k, 0)[1]) for k in W.PERTURBATIONS}
        self.assertEqual(sizes, {'add_irrelevant': n + 1, 'remove_unrelated': n - 1, 'near_duplicate': n + 1,
                                 'reorder': n, 'shrink': 7, 'grow': n + 3})


if __name__ == '__main__':
    unittest.main()
